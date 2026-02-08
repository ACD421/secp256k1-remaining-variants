"""
Fractal Cosetting Extended Experiments
=====================================

This script performs a battery of experiments to probe the effect of "fractal
cosetting" at multiple grouping depths on the Sparse Gradient Mutation (SGM)
continual‐learning primitive.  Unlike the simple group‐locking tests in
``fractal_cosetting_experiment.py``, these experiments explore a range of
problem sizes and coset granularities to see how locking larger groups of
coordinates (i.e. deeper layers within the parameter substrate) influences
retention.  For each configuration the script trains a baseline evolutionary
optimizer (no locking) and a coset‐locking variant on a sequence of synthetic
tasks with disjoint active regions and records the average retention ratio.

Retention is defined as ``final_loss / best_training_loss`` for each task
(excluding the last task), and averaged over runs.  A ratio of 1.0 means
perfect memory, while values greater than 1.0 indicate forgetting.  Lower
numbers are better.

Usage: ``python3 fractal_deep_cosetting_experiments.py``

The experiments are parameterised via module‐level constants defined at
the top of the file.  Adjust ``DIMS_LIST``, ``GROUP_SIZES``, ``N_TASKS``,
``N_EVALS`` and ``N_RUNS`` to explore different scales.  For modest
computation budgets the default settings (128–512 dims, 4 tasks, 300
evaluations per task, 3 runs) strike a reasonable balance between runtime
and statistical stability.

Note: These tests are synthetic and meant to illustrate general trends.
Dense real‐data scenarios are much heavier; see ``dense_digit_tasks_experiment.py``
for an example of full‐feature binary classification tasks.
"""

import numpy as np
from typing import List, Tuple


class SparseRegionTask:
    """Synthetic task with activity restricted to a contiguous slice of
    the input vector.  Each task defines its own weight matrix and
    regression target.  When tasks have non‐overlapping active regions
    they rely on disjoint subsets of the parameter space, making it
    straightforward to isolate the effect of locking.
    """

    def __init__(self, input_dim: int, active_region: Tuple[float, float], seed: int = None) -> None:
        if seed is not None:
            np.random.seed(seed)
        self.input_dim = input_dim
        start = int(input_dim * active_region[0])
        end = int(input_dim * active_region[1])
        self.start = start
        self.end = end
        # weight matrix: only non‐zero in active region
        self.W = np.zeros((input_dim, 32))
        self.W[start:end] = np.random.randn(end - start, 32) * 0.1
        # target vector
        self.target = np.random.randn(32) * 0.3

    def loss(self, x: np.ndarray) -> float:
        return np.mean((np.tanh(x @ self.W) - self.target) ** 2)


class SGMBaseline:
    """Simple evolutionary optimizer without locking.  Maintains a
    population of solutions and applies Gaussian mutations to evolve
    towards lower loss.  All coordinates remain mutable.
    """

    def __init__(self, dim: int) -> None:
        self.dim = dim
        self.pop: List[np.ndarray] = []
        self.best_x: np.ndarray | None = None
        self.best_loss: float = float("inf")

    def init_pop(self) -> None:
        self.pop = [np.random.randn(self.dim) * 0.3 for _ in range(30)]
        self.best_x = self.pop[0].copy()
        self.best_loss = float("inf")

    def step(self, task: SparseRegionTask, n_evals: int) -> float:
        if not self.pop:
            self.init_pop()
        fitness = [task.loss(p) for p in self.pop]
        evals = len(self.pop)
        while evals < n_evals:
            # select top 6
            elite_idx = np.argsort(fitness)[:6]
            elites = [self.pop[i].copy() for i in elite_idx]
            # update best
            best_i = int(elite_idx[0])
            if fitness[best_i] < self.best_loss:
                self.best_loss = fitness[best_i]
                self.best_x = self.pop[best_i].copy()
            # mutate elites to refill population
            new_pop = list(elites)
            while len(new_pop) < len(self.pop) and evals < n_evals:
                parent = elites[np.random.randint(len(elites))]
                child = parent.copy()
                idx = np.random.choice(self.dim, 5, replace=False)
                child[idx] += np.random.randn(len(idx)) * 0.1
                new_pop.append(child)
                evals += 1
            self.pop = new_pop
            fitness = [task.loss(p) for p in self.pop]
        return self.best_loss

    def reset(self) -> None:
        self.pop = []
        self.best_x = None
        self.best_loss = float("inf")


class SGMFractalLocking:
    """SGM variant that locks contiguous groups (cosets) of parameters.

    Each dimension belongs to a group of size ``group_size``.  During
    optimisation we accumulate per‐dimension causal scores and group
    credits.  When a dimension exhibits low variance across the elite
    population and either its causal score exceeds a threshold or it has
    enough coalition credits, the entire group to which it belongs is
    locked.  Locked coordinates are copied from the best individual when
    initialising the population and are never mutated thereafter.
    """

    def __init__(self, dim: int, group_size: int = 8) -> None:
        self.dim = dim
        self.group_size = max(1, group_size)
        self.group_id = np.array([i // self.group_size for i in range(dim)], dtype=int)
        self.lock = np.zeros(dim, dtype=np.float32)
        self.causal_sum = np.zeros(dim, dtype=np.float32)
        self.causal_count = np.ones(dim, dtype=np.float32)
        self.group_credits = np.zeros(dim, dtype=np.float32)
        self.pop: List[np.ndarray] = []
        self.best_x: np.ndarray | None = None
        self.best_loss: float = float("inf")

    def init_pop(self) -> None:
        self.pop = []
        for _ in range(30):
            x = np.random.randn(self.dim) * 0.3
            if self.best_x is not None:
                locked_idx = np.where(self.lock > 0.5)[0]
                x[locked_idx] = self.best_x[locked_idx]
            self.pop.append(x)

    def measure_causality(self, elite: List[np.ndarray], task: SparseRegionTask) -> None:
        x = elite[0]
        base = task.loss(x)
        # update per‐dim causal scores
        for d in range(self.dim):
            if self.lock[d] > 0.5:
                continue
            x_test = x.copy()
            x_test[d] = 0.0
            diff = task.loss(x_test) - base
            self.causal_sum[d] += diff
            self.causal_count[d] += 1.0
        avg_causal = self.causal_sum / self.causal_count
        # candidate dims with low but positive causal impact
        candidates = [d for d in range(self.dim)
                      if self.lock[d] < 0.5 and 0.0 < avg_causal[d] < 0.0001]
        # coalition detection
        if len(candidates) >= 3:
            for _ in range(10):
                k = min(5, len(candidates))
                group = list(np.random.choice(candidates, k, replace=False))
                x_test = x.copy()
                for d in group:
                    x_test[d] = 0.0
                if task.loss(x_test) - base > 0.0003:
                    for d in group:
                        self.group_credits[d] += 1.0

    def update_locks(self, elite: List[np.ndarray], task: SparseRegionTask) -> None:
        self.measure_causality(elite, task)
        elite_arr = np.array(elite)
        for d in range(self.dim):
            if self.lock[d] > 0.5:
                continue
            var = np.var(elite_arr[:, d])
            avg_causal = self.causal_sum[d] / self.causal_count[d]
            # lock group when variance low and causal signal strong
            if var < 0.15:
                if avg_causal > 0.00005 or self.group_credits[d] >= 2.0:
                    gid = self.group_id[d]
                    idx = np.where(self.group_id == gid)[0]
                    self.lock[idx] = 1.0

    def step(self, task: SparseRegionTask, n_evals: int) -> float:
        if not self.pop:
            self.init_pop()
        fitness = [task.loss(p) for p in self.pop]
        evals = len(self.pop)
        while evals < n_evals:
            elite_idx = np.argsort(fitness)[:6]
            elites = [self.pop[i].copy() for i in elite_idx]
            best_i = int(elite_idx[0])
            if fitness[best_i] < self.best_loss:
                self.best_loss = fitness[best_i]
                self.best_x = self.pop[best_i].copy()
            self.update_locks(elites, task)
            mutable = np.where(self.lock < 0.5)[0]
            if len(mutable) < 5:
                mutable = np.arange(self.dim)
            new_pop = list(elites)
            while len(new_pop) < len(self.pop) and evals < n_evals:
                parent = elites[np.random.randint(len(elites))]
                child = parent.copy()
                sel = np.random.choice(mutable, min(5, len(mutable)), replace=False)
                child[sel] += np.random.randn(len(sel)) * 0.1
                # keep locked dims equal to best_x
                if self.best_x is not None:
                    locked_idx = np.where(self.lock > 0.5)[0]
                    child[locked_idx] = self.best_x[locked_idx]
                new_pop.append(child)
                evals += 1
            self.pop = new_pop
            fitness = [task.loss(p) for p in self.pop]
        return self.best_loss

    def reset(self) -> None:
        self.pop = []
        self.best_x = None
        self.best_loss = float("inf")


def run_experiment(
    dims: int,
    n_tasks: int,
    group_size: int,
    n_evals: int,
    n_runs: int,
) -> Tuple[float, float, float, float]:
    """Run baseline and fractal cosetting on synthetic tasks and return
    retention statistics.

    Args:
        dims: dimensionality of the parameter vector
        n_tasks: number of sequential tasks
        group_size: size of the contiguous groups for locking
        n_evals: mutation evaluations per task
        n_runs: number of independent runs

    Returns:
        Tuple of (baseline_mean, baseline_std, locking_mean, locking_std)
    """
    base_ratios: List[float] = []
    lock_ratios: List[float] = []
    for run in range(n_runs):
        np.random.seed(123 + run)
        # create disjoint tasks
        tasks = []
        for i in range(n_tasks):
            start = i / n_tasks
            end = (i + 1) / n_tasks
            tasks.append(SparseRegionTask(dims, (start, end), seed=run * 100 + i))
        # baseline training
        base_model = SGMBaseline(dims)
        base_during: List[float] = []
        for t in tasks:
            base_model.reset()
            base_model.step(t, n_evals)
            base_during.append(base_model.best_loss)
        base_final = [t.loss(base_model.best_x) for t in tasks]
        # compute retention for baseline: ratio of final to best per task (excluding last)
        _base_task_ratios = []
        for i in range(n_tasks - 1):
            if base_during[i] > 0:
                _base_task_ratios.append(base_final[i] / base_during[i])
            else:
                _base_task_ratios.append(1.0)
        base_ratios.append(float(np.mean(_base_task_ratios)))

        # coset locking training
        lock_model = SGMFractalLocking(dims, group_size=group_size)
        lock_during: List[float] = []
        for t in tasks:
            lock_model.reset()
            lock_model.step(t, n_evals)
            lock_during.append(lock_model.best_loss)
        lock_final = [t.loss(lock_model.best_x) for t in tasks]
        # compute retention for locking model
        _lock_task_ratios = []
        for i in range(n_tasks - 1):
            if lock_during[i] > 0:
                _lock_task_ratios.append(lock_final[i] / lock_during[i])
            else:
                _lock_task_ratios.append(1.0)
        lock_ratios.append(float(np.mean(_lock_task_ratios)))

    return (
        float(np.mean(base_ratios)), float(np.std(base_ratios)),
        float(np.mean(lock_ratios)), float(np.std(lock_ratios)),
    )


def main() -> None:
    # Experiment settings (modifiable)
    DIMS_LIST = [128, 256, 512]
    GROUP_SIZES = [8, 16, 32]
    N_TASKS = 4
    N_EVALS = 300
    N_RUNS = 3
    print("Fractal Cosetting Extended Experiments")
    print(f"Tasks: {N_TASKS}, Evaluations per task: {N_EVALS}, Runs: {N_RUNS}")
    print("\nResults (retention ratios, lower is better):")
    print(f"{'Dims':<6} | {'Group':<6} | {'Baseline':>12} | {'Locking':>12} | {'Improvement':>10}")
    print("-" * 60)
    for d in DIMS_LIST:
        for gs in GROUP_SIZES:
            b_mean, b_std, l_mean, l_std = run_experiment(
                dims=d,
                n_tasks=N_TASKS,
                group_size=gs,
                n_evals=N_EVALS,
                n_runs=N_RUNS,
            )
            improvement = (b_mean - l_mean) / b_mean * 100.0 if b_mean != 0 else 0.0
            print(
                f"{d:<6} | {gs:<6} | {b_mean:.3f}±{b_std:.3f} | {l_mean:.3f}±{l_std:.3f} | {improvement:+8.1f}%"
            )


if __name__ == "__main__":
    main()