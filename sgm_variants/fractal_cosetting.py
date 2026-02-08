"""
Fractal Cosetting Experiment
===========================

This script implements a variant of the Sparse Gradient Mutation (SGM) coalition
locking algorithm where causal dimensions are locked in *groups* rather than
individually.  Parameters are partitioned into fixed‑size groups (cosets); once
a single dimension in a group meets the locking criterion, the entire group is
frozen.  This models a simple form of "fractal cosetting" in which deeper
layers of the parameter substrate (groups of coordinates) become immutable
simultaneously.  The remaining free subspace is thus forced to adapt more
rapidly, amplifying plasticity in a shrinking manifold.

We compare this fractal cosetting variant against a baseline SGM system with
no locking.  A sequence of non‑overlapping synthetic tasks is trained and
retention ratios are reported.

Usage: ``python3 fractal_cosetting_experiment.py``.
"""

import numpy as np
from typing import List, Tuple


class SparseRegionTask:
    """Synthetic task with activity in a specific dimension range.

    Each task has its own weight matrix ``W`` and target vector ``target``.
    The loss is mean squared error between ``tanh(x @ W)`` and ``target``.
    Only a contiguous slice of the input vector participates in the dot
    product, which makes tasks non‑overlapping when ranges do not overlap.
    """

    def __init__(self, input_dim: int, active_region: Tuple[float, float], seed: int = None) -> None:
        if seed is not None:
            np.random.seed(seed)
        self.input_dim = input_dim
        start = int(input_dim * active_region[0])
        end = int(input_dim * active_region[1])
        self.active_start = start
        self.active_end = end
        # initialise a small weight matrix for active region only
        self.W = np.zeros((input_dim, 32))
        self.W[start:end] = np.random.randn(end - start, 32) * 0.1
        # random target to regress to
        self.target = np.random.randn(32) * 0.3

    def loss(self, x: np.ndarray) -> float:
        """Compute the task loss for an input vector ``x``."""
        return np.mean((np.tanh(x @ self.W) - self.target) ** 2)


class SGMBaseline:
    """Baseline evolutionary optimiser without any locking.

    This class performs a simple evolutionary search over a population of
    parameter vectors.  There is no notion of locked dimensions; all
    coordinates remain mutable throughout training.  It serves as a
    comparison point for the fractal cosetting variant.
    """

    def __init__(self, dim: int) -> None:
        self.dim = dim
        self.pop: List[np.ndarray] = []
        self.best_x: np.ndarray | None = None
        self.best_loss: float = float('inf')

    def init_pop(self) -> None:
        self.pop = [np.random.randn(self.dim) * 0.3 for _ in range(30)]
        self.best_x = self.pop[0].copy()
        self.best_loss = float('inf')

    def step(self, task: SparseRegionTask, n_evals: int) -> float:
        """Perform evolutionary optimisation on ``task`` for ``n_evals`` evaluations.

        Returns the best loss achieved during the optimisation.
        """
        if not self.pop:
            self.init_pop()
        # evaluate initial fitness
        fitness = [task.loss(ind) for ind in self.pop]
        evals = len(self.pop)
        while evals < n_evals:
            # select top 6 elites
            elite_idx = np.argsort(fitness)[:6]
            elites = [self.pop[i].copy() for i in elite_idx]
            # update global best
            best_idx = int(elite_idx[0])
            if fitness[best_idx] < self.best_loss:
                self.best_loss = fitness[best_idx]
                self.best_x = self.pop[best_idx].copy()
            # generate children
            new_pop = list(elites)
            while len(new_pop) < len(self.pop) and evals < n_evals:
                parent = elites[np.random.randint(len(elites))]
                child = parent.copy()
                # mutate a small subset of coordinates
                mutate_idx = np.random.choice(self.dim, 5, replace=False)
                child[mutate_idx] += np.random.randn(5) * 0.1
                new_pop.append(child)
                evals += 1
            self.pop = new_pop
            fitness = [task.loss(ind) for ind in self.pop]
        return self.best_loss

    def reset(self) -> None:
        """Reset the internal state between tasks."""
        self.pop = []
        self.best_x = None
        self.best_loss = float('inf')


class SGMFractalLocking:
    """SGM variant that locks groups of parameters (cosets) rather than single dims.

    Parameters are divided into contiguous groups of ``group_size``.  When a
    dimension meets the causal locking criterion, the entire group to which
    it belongs is marked as locked.  Locked groups are frozen: their
    coordinates are no longer mutated in subsequent optimisation steps, and
    their values are inherited when initialising new populations.  This
    introduces a hierarchical, fractal‑like structure into the locking
    mechanism, where deeper layers of the parameter substrate correspond to
    groups rather than single dimensions.
    """

    def __init__(self, dim: int, group_size: int = 8) -> None:
        self.dim = dim
        self.group_size = max(1, group_size)
        # compute group identifiers for each dimension
        self.group_id = np.array([i // self.group_size for i in range(dim)], dtype=int)
        self.lock = np.zeros(dim, dtype=np.float32)
        self.causal_sum = np.zeros(dim, dtype=np.float32)
        self.causal_count = np.ones(dim, dtype=np.float32)
        self.group_credits = np.zeros(dim, dtype=np.float32)
        self.pop: List[np.ndarray] = []
        self.best_x: np.ndarray | None = None
        self.best_loss: float = float('inf')

    def init_pop(self) -> None:
        """Initialise population.  Locked coordinates inherit their values from
        the best individual (if available)."""
        self.pop = []
        for _ in range(30):
            x = np.random.randn(self.dim) * 0.3
            # copy locked coordinates from best_x if available
            if self.best_x is not None:
                locked_idx = np.where(self.lock > 0.5)[0]
                x[locked_idx] = self.best_x[locked_idx]
            self.pop.append(x)

    def measure_causality(self, elite: List[np.ndarray], task: SparseRegionTask) -> None:
        """Update causal statistics and group credits based on the best elite.

        For each unlocked dimension, evaluate the change in loss when that
        coordinate is ablated.  Accumulate the change into ``causal_sum`` and
        ``causal_count``.  For a random subset of candidate dims, test groups
        jointly and credit dims whose group ablation increases loss beyond a
        threshold.
        """
        x = elite[0]
        base_loss = task.loss(x)
        # single‑dim causal contributions
        for d in range(self.dim):
            if self.lock[d] > 0.5:
                continue
            x_test = x.copy()
            x_test[d] = 0.0
            score = task.loss(x_test) - base_loss
            self.causal_sum[d] += score
            self.causal_count[d] += 1.0
        # average causal scores and candidate dims
        avg_causal = self.causal_sum / self.causal_count
        candidates = [d for d in range(self.dim)
                      if self.lock[d] < 0.5 and 0.0 < avg_causal[d] < 0.0001]
        # sample groups of candidates to detect coalition effects
        if len(candidates) >= 3:
            for _ in range(10):  # fewer trials than SGM for speed
                k = min(5, len(candidates))
                group = list(np.random.choice(candidates, k, replace=False))
                x_test = x.copy()
                for d in group:
                    x_test[d] = 0.0
                if task.loss(x_test) - base_loss > 0.0003:
                    for d in group:
                        self.group_credits[d] += 1.0

    def update_locks(self, elite: List[np.ndarray], task: SparseRegionTask) -> None:
        """Determine which groups to lock based on variance and causal scores.

        For each dimension, compute variance across the elite population and
        average causal impact.  If the variance is small and either the
        average causal impact exceeds a threshold or the dimension has
        accumulated sufficient group credits, then lock the entire group to
        which that dimension belongs.
        """
        self.measure_causality(elite, task)
        elite_arr = np.array(elite)
        # iterate over dims to decide locking
        for d in range(self.dim):
            if self.lock[d] > 0.5:
                continue
            # variance of the coordinate across elite individuals
            var = np.var(elite_arr[:, d])
            avg_causal = self.causal_sum[d] / self.causal_count[d]
            # decide to lock entire group
            if var < 0.15:
                if avg_causal > 0.00005 or self.group_credits[d] >= 2.0:
                    gid = self.group_id[d]
                    # lock all dims in this group
                    idx = np.where(self.group_id == gid)[0]
                    self.lock[idx] = 1.0

    def step(self, task: SparseRegionTask, n_evals: int) -> float:
        """Optimise the task under group‑based locking for ``n_evals`` evaluations."""
        if not self.pop:
            self.init_pop()
        # compute initial fitness
        fitness = [task.loss(ind) for ind in self.pop]
        evals = len(self.pop)
        while evals < n_evals:
            # select best elites
            elite_idx = np.argsort(fitness)[:6]
            elites = [self.pop[i].copy() for i in elite_idx]
            # update best
            best_idx = int(elite_idx[0])
            if fitness[best_idx] < self.best_loss:
                self.best_loss = fitness[best_idx]
                self.best_x = self.pop[best_idx].copy()
            # update locking based on elites
            self.update_locks(elites, task)
            # determine free dims
            mutable = np.where(self.lock < 0.5)[0]
            if len(mutable) < 5:
                # if too few, allow all dims to mutate
                mutable = np.arange(self.dim)
            # generate new population
            new_pop = list(elites)
            while len(new_pop) < len(self.pop) and evals < n_evals:
                parent = elites[np.random.randint(len(elites))]
                child = parent.copy()
                # mutate up to 5 coordinates among mutable dims
                selected = np.random.choice(mutable, min(5, len(mutable)), replace=False)
                child[selected] += np.random.randn(len(selected)) * 0.1
                # enforce locked dims remain equal to best_x if available
                if self.best_x is not None:
                    locked_idx = np.where(self.lock > 0.5)[0]
                    child[locked_idx] = self.best_x[locked_idx]
                new_pop.append(child)
                evals += 1
            self.pop = new_pop
            fitness = [task.loss(ind) for ind in self.pop]
        return self.best_loss

    def reset(self) -> None:
        """Reset state between tasks."""
        self.pop = []
        self.best_x = None
        self.best_loss = float('inf')
        # leave existing locks and causal statistics intact to maintain memory


def run_fractal_experiment(
    dims: int = 128,
    n_tasks: int = 4,
    group_size: int = 8,
    n_evals: int = 150,
    n_runs: int = 2,
) -> Tuple[List[float], List[float]]:
    """Run baseline and fractal locking experiments and compute retention ratios.

    Args:
        dims: Total dimensionality of the parameter vector.
        n_tasks: Number of sequential tasks to train.
        group_size: Size of parameter groups to lock in the fractal variant.
        n_evals: Number of mutation evaluations per task.
        n_runs: Number of independent runs to average over.

    Returns:
        Two lists of length ``n_runs`` containing average retention ratios
        across tasks (excluding the last task) for the baseline and fractal
        variants.
    """
    base_ret: List[float] = []
    fractal_ret: List[float] = []
    for run in range(n_runs):
        # set random seed for reproducibility
        np.random.seed(42 + run)
        # build tasks with non‑overlapping regions
        tasks: List[SparseRegionTask] = []
        for i in range(n_tasks):
            start = i / n_tasks
            end = (i + 1) / n_tasks
            tasks.append(SparseRegionTask(dims, (start, end), seed=run * 100 + i))
        # baseline model
        base_model = SGMBaseline(dims)
        base_during: List[float] = []
        for task in tasks:
            base_model.reset()
            base_model.step(task, n_evals)
            base_during.append(base_model.best_loss)
        # final losses for baseline using best_x
        base_final = [task.loss(base_model.best_x) for task in tasks]
        base_ratios = [
            base_final[i] / base_during[i] if base_during[i] > 0 else 1.0
            for i in range(n_tasks - 1)
        ]
        base_ret.append(float(np.mean(base_ratios)))
        # fractal locking model
        fractal_model = SGMFractalLocking(dims, group_size=group_size)
        fractal_during: List[float] = []
        for task in tasks:
            fractal_model.reset()
            fractal_model.step(task, n_evals)
            fractal_during.append(fractal_model.best_loss)
        fractal_final = [task.loss(fractal_model.best_x) for task in tasks]
        fractal_ratios = [
            fractal_final[i] / fractal_during[i] if fractal_during[i] > 0 else 1.0
            for i in range(n_tasks - 1)
        ]
        fractal_ret.append(float(np.mean(fractal_ratios)))
    return base_ret, fractal_ret


def main() -> None:
    dims = 128
    n_tasks = 4
    group_size = 8
    n_evals = 150
    n_runs = 2
    base_ret, fractal_ret = run_fractal_experiment(
        dims=dims, n_tasks=n_tasks, group_size=group_size, n_evals=n_evals, n_runs=n_runs
    )
    print("\nFractal cosetting experiment")
    print(f"Dimensions: {dims}, tasks: {n_tasks}, group_size: {group_size}, evals: {n_evals}, runs: {n_runs}")
    print(f"Baseline retention: {np.mean(base_ret):.2f} ± {np.std(base_ret):.2f}")
    print(f"Fractal locking retention: {np.mean(fractal_ret):.2f} ± {np.std(fractal_ret):.2f}")


if __name__ == "__main__":
    main()