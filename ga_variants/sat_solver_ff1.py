#!/usr/bin/env python3
"""
3-SAT Solver using FF1 GA approach
Tests 256 variables with 160 clauses
"""

import time
import random
import statistics
import numpy as np
from typing import List, Tuple, Dict, Callable
from dataclasses import dataclass
import threading
from multiprocessing import Value, Array
import secrets

@dataclass
class SATConfig:
    """Configuration for SAT solver using FF1 approach"""
    K_POOL: int = 8000                    # Population size
    ELITE_SIZE: int = 400                 # Elite pool size
    
    MUTATION_STRENGTH: float = 0.6
    MUTATION_DECAY: float = 0.97
    MUTATION_INCREASE: float = 1.3
    MUTATION_MIN: float = 0.15
    MUTATION_MAX: float = 1.2
    
    STAGNATION_ROUNDS: int = 4
    DIVERSITY_INJECTION_RATE: float = 0.4
    
    # Position learning parameters
    POSITION_LEARNING_RATE: float = 0.08
    POSITION_DECAY: float = 0.98
    GLOBAL_WEIGHT_DECAY: float = 0.998
    MIN_POSITION_WEIGHT: float = 0.05
    MAX_POSITION_WEIGHT: float = 0.75
    
    MAX_ROUNDS: int = 100
    DETAILED_LOGGING: bool = True
    
    # Brute force thresholds
    BRUTE_FORCE_THRESHOLD: int = 5
    SMART_LOCAL_SEARCH_THRESHOLD: int = 10

class AdaptiveSATManager:
    """Manages adaptive learning for SAT variables"""
    
    def __init__(self, config: SATConfig, n_vars: int):
        self.config = config
        self.n_vars = n_vars
        self.bytes_needed = (n_vars + 7) // 8
        
        # Position importance weights for each variable
        self.variable_weights = np.ones(n_vars, dtype=np.float32)
        self.variable_usage_stats = np.zeros(n_vars, dtype=np.float32)
        self.variable_performance = np.zeros(n_vars, dtype=np.float32)
        
        # Track successful variable assignments
        self.successful_assignments = {}  # var_idx -> {True: count, False: count}
        
        self.generation_count = 0
        self.learning_history = []
        self.lock = threading.RLock()
        
        print(f"   🧠 Adaptive SAT Manager initialized for {n_vars} variables")
    
    def generate_adaptive_assignment(self) -> bytes:
        """Generate assignment using learned patterns"""
        with self.lock:
            self.generation_count += 1
            
            assignment_bytes = bytearray(self.bytes_needed)
            
            # Choose generation strategy
            if random.random() < 0.8 and len(self.successful_assignments) > 0:
                # Use learned patterns
                for byte_idx in range(self.bytes_needed):
                    byte_val = 0
                    for bit_idx in range(8):
                        var_idx = byte_idx * 8 + bit_idx
                        if var_idx >= self.n_vars:
                            break
                        
                        weight = self.variable_weights[var_idx]
                        
                        # Higher weight = more likely to use learned assignment
                        if random.random() < weight and var_idx in self.successful_assignments:
                            stats = self.successful_assignments[var_idx]
                            true_count = stats.get(True, 0)
                            false_count = stats.get(False, 0)
                            
                            if true_count + false_count > 0:
                                # Probabilistic assignment based on success
                                if random.random() < true_count / (true_count + false_count):
                                    byte_val |= (1 << bit_idx)
                            else:
                                # Random if no history
                                if random.random() < 0.5:
                                    byte_val |= (1 << bit_idx)
                        else:
                            # Random assignment
                            if random.random() < 0.5:
                                byte_val |= (1 << bit_idx)
                    
                    assignment_bytes[byte_idx] = byte_val
            else:
                # Pure random exploration
                assignment_bytes = bytearray(secrets.token_bytes(self.bytes_needed))
            
            return bytes(assignment_bytes)
    
    def learn_from_improvement(self, old_assignment: bytes, new_assignment: bytes, 
                              old_score: int, new_score: int, unsatisfied_clauses: List[Tuple[int, Tuple[int, int, int]]]):
        """Learn which variable changes led to improvement"""
        if new_score >= old_score:
            return
        
        improvement = (old_score - new_score) / old_score if old_score > 0 else 1.0
        
        with self.lock:
            # Identify which variables changed
            changed_vars = []
            for var_idx in range(self.n_vars):
                byte_idx = var_idx // 8
                bit_idx = var_idx % 8
                
                if byte_idx < len(old_assignment) and byte_idx < len(new_assignment):
                    old_bit = bool(old_assignment[byte_idx] & (1 << bit_idx))
                    new_bit = bool(new_assignment[byte_idx] & (1 << bit_idx))
                    
                    if old_bit != new_bit:
                        changed_vars.append((var_idx, new_bit))
                        
                        # Update variable importance
                        learning_factor = improvement * self.config.POSITION_LEARNING_RATE
                        self.variable_weights[var_idx] = min(
                            self.config.MAX_POSITION_WEIGHT,
                            self.variable_weights[var_idx] + learning_factor
                        )
                        self.variable_performance[var_idx] += improvement
                        self.variable_usage_stats[var_idx] += 1
                        
                        # Track successful assignments
                        if var_idx not in self.successful_assignments:
                            self.successful_assignments[var_idx] = {True: 0, False: 0}
                        self.successful_assignments[var_idx][new_bit] += improvement
            
            # Learn from variables in unsatisfied clauses
            for clause_idx, clause in unsatisfied_clauses:
                for lit in clause:
                    var_idx = abs(lit) - 1
                    if var_idx < self.n_vars:
                        # These variables are problematic
                        self.variable_weights[var_idx] *= 0.95
    
    def apply_global_weight_decay(self):
        """Apply weight decay to prevent overfitting"""
        with self.lock:
            self.variable_weights *= self.config.GLOBAL_WEIGHT_DECAY
            self.variable_weights = np.maximum(self.config.MIN_POSITION_WEIGHT, self.variable_weights)
    
    def reset_weights(self):
        """Reset weights when stuck"""
        with self.lock:
            self.variable_weights = np.full(self.n_vars, 0.3, dtype=np.float32)
            print("   🔄 Reset variable weights")

class SATAtomics:
    """Thread-safe atomic operations for SAT solver"""
    def __init__(self, config: SATConfig, n_vars: int):
        self.config = config
        self.n_vars = n_vars
        self.bytes_needed = (n_vars + 7) // 8
        
        self.global_best_score = Value('i', 999999, lock=True)
        self.global_improvements = Value('L', 0, lock=True)
        self.global_evaluations = Value('L', 0, lock=True)
        self.best_assignment = Array('B', self.bytes_needed, lock=True)
        self.mutation_strength = Value('f', config.MUTATION_STRENGTH, lock=True)
        self.start_time = Value('d', 0.0, lock=True)
    
    def try_update_best(self, new_score: int, new_assignment: bytes) -> bool:
        with self.global_best_score.get_lock():
            current_best = self.global_best_score.value
            if new_score < current_best:
                self.global_best_score.value = new_score
                with self.global_improvements.get_lock():
                    self.global_improvements.value += 1
                with self.best_assignment.get_lock():
                    for i, byte_val in enumerate(new_assignment[:self.bytes_needed]):
                        self.best_assignment[i] = byte_val
                return True
        return False
    
    def get_best_assignment(self) -> bytes:
        with self.best_assignment.get_lock():
            return bytes(self.best_assignment[:self.bytes_needed])
    
    def increment_evals(self, count: int = 1) -> int:
        with self.global_evaluations.get_lock():
            self.global_evaluations.value += count
            return self.global_evaluations.value

def three_sat_fitness(solution: bytes, clauses: List[Tuple[int, int, int]], 
                     return_unsatisfied_clauses: bool = False) -> float:
    """3-SAT fitness function"""
    n_vars = max(abs(lit) for clause in clauses for lit in clause)
    
    # Decode solution as boolean assignments
    assignments = {}
    for i in range(n_vars):
        byte_idx = i // 8
        bit_idx = i % 8
        if byte_idx < len(solution):
            assignments[i + 1] = bool(solution[byte_idx] & (1 << bit_idx))
        else:
            assignments[i + 1] = False
    
    # Count unsatisfied clauses
    unsatisfied = 0
    unsatisfied_clauses = []
    for clause_idx, clause in enumerate(clauses):
        satisfied = False
        for lit in clause:
            var = abs(lit)
            value = assignments.get(var, False)
            if lit < 0:
                value = not value
            if value:
                satisfied = True
                break
        if not satisfied:
            unsatisfied += 1
            if return_unsatisfied_clauses:
                unsatisfied_clauses.append((clause_idx, clause))
    
    if return_unsatisfied_clauses:
        return unsatisfied, unsatisfied_clauses
    return unsatisfied

class SATEngine:
    """SAT solver engine using FF1 GA approach"""
    
    def __init__(self, config: SATConfig, n_vars: int):
        self.config = config
        self.n_vars = n_vars
        self.bytes_needed = (n_vars + 7) // 8
        self.manager = AdaptiveSATManager(config, n_vars)
        self.atomics = SATAtomics(config, n_vars)
        
        # Population
        self.population = []
        self.scores = []
        self.elite_assignments = []
        self.elite_scores = []
        
        self.clauses = None
        self.stagnation_count = 0
        self.last_best_score = 999999
    
    def evaluate_assignment(self, assignment: bytes) -> int:
        """Evaluate assignment and update global best"""
        self.atomics.increment_evals(1)
        score = int(three_sat_fitness(assignment, self.clauses))
        improved = self.atomics.try_update_best(score, assignment)
        return score
    
    def mutate_assignment(self, assignment: bytes, strength: float) -> bytes:
        """Mutate assignment using variable importance weights"""
        mutated = bytearray(assignment)
        
        # Variable-level mutations
        num_mutations = max(1, int(self.n_vars * strength * 0.1))
        
        for _ in range(num_mutations):
            # Choose variables weighted by importance
            var_idx = random.randint(0, self.n_vars - 1)
            
            # Higher weight = more likely to mutate
            if random.random() < self.manager.variable_weights[var_idx] * strength:
                byte_idx = var_idx // 8
                bit_idx = var_idx % 8
                
                if byte_idx < len(mutated):
                    # Flip the bit
                    mutated[byte_idx] ^= (1 << bit_idx)
        
        # Sometimes do block mutations
        if random.random() < strength * 0.3:
            # Flip a contiguous block of variables
            block_size = random.randint(1, min(10, self.n_vars // 10))
            start_var = random.randint(0, max(0, self.n_vars - block_size))
            
            for var_idx in range(start_var, min(start_var + block_size, self.n_vars)):
                byte_idx = var_idx // 8
                bit_idx = var_idx % 8
                if byte_idx < len(mutated):
                    mutated[byte_idx] ^= (1 << bit_idx)
        
        return bytes(mutated)
    
    def smart_local_search(self, assignment: bytes, score: int) -> Tuple[bytes, int]:
        """Smart local search for small numbers of unsatisfied clauses"""
        if score == 0 or score > self.config.SMART_LOCAL_SEARCH_THRESHOLD:
            return assignment, score
        
        print(f"   🔍 Smart local search on {score} clauses...")
        best_assignment = assignment
        best_score = score
        
        # Get unsatisfied clauses
        _, unsatisfied_clauses = three_sat_fitness(assignment, self.clauses, return_unsatisfied_clauses=True)
        
        # Try flipping variables in unsatisfied clauses
        for clause_idx, clause in unsatisfied_clauses:
            for lit in clause:
                var_idx = abs(lit) - 1
                if var_idx >= self.n_vars:
                    continue
                
                # Try flipping this variable
                test_assignment = bytearray(best_assignment)
                byte_idx = var_idx // 8
                bit_idx = var_idx % 8
                
                if byte_idx < len(test_assignment):
                    test_assignment[byte_idx] ^= (1 << bit_idx)
                    test_score = self.evaluate_assignment(bytes(test_assignment))
                    
                    if test_score < best_score:
                        best_score = test_score
                        best_assignment = bytes(test_assignment)
                        print(f"      Improved: {score} -> {best_score}")
                        
                        if best_score == 0:
                            print(f"      ✅ SOLUTION FOUND!")
                            return best_assignment, 0
        
        return best_assignment, best_score
    
    def brute_force_remaining(self, assignment: bytes, score: int) -> Tuple[bytes, int]:
        """Brute force when very close to solution"""
        if score == 0 or score > self.config.BRUTE_FORCE_THRESHOLD:
            return assignment, score
        
        print(f"   🔥 Brute forcing {score} remaining clauses...")
        
        # Get unsatisfied clauses
        _, unsatisfied_clauses = three_sat_fitness(assignment, self.clauses, return_unsatisfied_clauses=True)
        
        # Get all variables involved
        involved_vars = set()
        for _, clause in unsatisfied_clauses:
            for lit in clause:
                involved_vars.add(abs(lit) - 1)
        
        involved_vars = sorted(list(involved_vars))[:15]  # Limit to 15 vars
        
        if len(involved_vars) <= 15:
            print(f"      Testing 2^{len(involved_vars)} combinations...")
            best_assignment = assignment
            best_score = score
            
            for combination in range(2 ** len(involved_vars)):
                test_assignment = bytearray(assignment)
                
                for i, var_idx in enumerate(involved_vars):
                    byte_idx = var_idx // 8
                    bit_idx = var_idx % 8
                    
                    if byte_idx < len(test_assignment):
                        # Clear bit
                        test_assignment[byte_idx] &= ~(1 << bit_idx)
                        # Set if combination says so
                        if combination & (1 << i):
                            test_assignment[byte_idx] |= (1 << bit_idx)
                
                test_score = self.evaluate_assignment(bytes(test_assignment))
                
                if test_score < best_score:
                    best_score = test_score
                    best_assignment = bytes(test_assignment)
                    
                    if best_score == 0:
                        print(f"      ✅ SOLUTION FOUND via brute force!")
                        return best_assignment, 0
        
        return best_assignment, best_score
    
    def crossover(self, parent1: bytes, parent2: bytes) -> bytes:
        """Crossover with variable importance awareness"""
        child = bytearray(self.bytes_needed)
        
        for var_idx in range(self.n_vars):
            byte_idx = var_idx // 8
            bit_idx = var_idx % 8
            
            if byte_idx < len(parent1) and byte_idx < len(parent2):
                # Use variable weights to decide inheritance
                weight = self.manager.variable_weights[var_idx]
                
                # Higher weight = more likely to inherit from better parent
                parent1_bit = bool(parent1[byte_idx] & (1 << bit_idx))
                parent2_bit = bool(parent2[byte_idx] & (1 << bit_idx))
                
                if random.random() < weight:
                    # Inherit from parent with better local performance
                    if var_idx in self.manager.successful_assignments:
                        stats = self.manager.successful_assignments[var_idx]
                        if stats.get(parent1_bit, 0) > stats.get(parent2_bit, 0):
                            if parent1_bit:
                                child[byte_idx] |= (1 << bit_idx)
                        elif parent2_bit:
                            child[byte_idx] |= (1 << bit_idx)
                    else:
                        # Random choice
                        if random.random() < 0.5:
                            if parent1_bit:
                                child[byte_idx] |= (1 << bit_idx)
                        elif parent2_bit:
                            child[byte_idx] |= (1 << bit_idx)
                else:
                    # Random inheritance
                    if random.random() < 0.5:
                        if parent1_bit:
                            child[byte_idx] |= (1 << bit_idx)
                    elif parent2_bit:
                        child[byte_idx] |= (1 << bit_idx)
        
        return bytes(child)
    
    def update_elite_pool(self):
        """Update elite pool with best assignments"""
        if not self.population:
            return
        
        # Sort by score
        scored_assignments = list(zip(self.scores, self.population))
        scored_assignments.sort(key=lambda x: x[0])
        
        # Select elite
        self.elite_assignments = []
        self.elite_scores = []
        seen_assignments = set()
        
        for score, assignment in scored_assignments:
            if len(self.elite_assignments) >= self.config.ELITE_SIZE:
                break
            
            # Avoid duplicates
            assignment_bytes = bytes(assignment)
            if assignment_bytes not in seen_assignments:
                self.elite_assignments.append(assignment)
                self.elite_scores.append(score)
                seen_assignments.add(assignment_bytes)
    
    def inject_diversity(self):
        """Inject fresh assignments to break out of local optima"""
        num_to_inject = int(len(self.population) * self.config.DIVERSITY_INJECTION_RATE)
        
        # Sort by score (worst first)
        indices = sorted(range(len(self.scores)), key=lambda i: self.scores[i], reverse=True)
        
        for idx in indices[:num_to_inject]:
            fresh_assignment = self.manager.generate_adaptive_assignment()
            fresh_score = self.evaluate_assignment(fresh_assignment)
            self.population[idx] = fresh_assignment
            self.scores[idx] = fresh_score
    
    def run_evolution(self, clauses: List[Tuple[int, int, int]], max_time: float = 300) -> Dict:
        """Run GA evolution to solve SAT"""
        self.clauses = clauses
        
        with self.atomics.start_time.get_lock():
            self.atomics.start_time.value = time.time()
        
        # Initialize population
        print(f"   Initializing population of {self.config.K_POOL}...")
        self.population = []
        self.scores = []
        
        for _ in range(self.config.K_POOL):
            assignment = self.manager.generate_adaptive_assignment()
            score = self.evaluate_assignment(assignment)
            self.population.append(assignment)
            self.scores.append(score)
        
        self.update_elite_pool()
        
        best_score = min(self.scores)
        print(f"   Initial best: {best_score} unsatisfied clauses")
        
        # Evolution loop
        for round_num in range(self.config.MAX_ROUNDS):
            round_start = time.time()
            
            # Check time limit
            elapsed = round_start - self.atomics.start_time.value
            if elapsed > max_time:
                print(f"   ⏱️  Time limit reached")
                break
            
            # Get current stats
            with self.atomics.global_best_score.get_lock():
                current_best = self.atomics.global_best_score.value
            
            if round_num % 5 == 0:
                print(f"   Round {round_num}: Best = {current_best} unsatisfied")
            
            # Check for solution
            if current_best == 0:
                print(f"   ✅ SOLUTION FOUND!")
                break
            
            # Try smart local search if close
            if current_best <= self.config.SMART_LOCAL_SEARCH_THRESHOLD:
                best_assignment = self.atomics.get_best_assignment()
                improved_assignment, improved_score = self.smart_local_search(best_assignment, current_best)
                
                if improved_score == 0:
                    break
            
            # Try brute force if very close
            if current_best <= self.config.BRUTE_FORCE_THRESHOLD:
                best_assignment = self.atomics.get_best_assignment()
                improved_assignment, improved_score = self.brute_force_remaining(best_assignment, current_best)
                
                if improved_score == 0:
                    break
            
            # Evolution step
            new_population = []
            new_scores = []
            mutation_strength = self.atomics.mutation_strength.value
            
            # Keep elite
            for elite in self.elite_assignments[:self.config.ELITE_SIZE // 2]:
                new_population.append(elite)
                new_scores.append(self.evaluate_assignment(elite))
            
            # Generate offspring
            while len(new_population) < self.config.K_POOL:
                # Tournament selection
                tournament_size = 5
                tournament_indices = random.sample(range(len(self.population)), tournament_size)
                parent1_idx = min(tournament_indices, key=lambda i: self.scores[i])
                
                tournament_indices = random.sample(range(len(self.population)), tournament_size)
                parent2_idx = min(tournament_indices, key=lambda i: self.scores[i])
                
                parent1 = self.population[parent1_idx]
                parent2 = self.population[parent2_idx]
                
                # Crossover
                if random.random() < 0.8:
                    child = self.crossover(parent1, parent2)
                else:
                    child = parent1 if self.scores[parent1_idx] < self.scores[parent2_idx] else parent2
                
                # Mutation
                old_score = self.evaluate_assignment(child)
                mutated = self.mutate_assignment(child, mutation_strength)
                new_score = self.evaluate_assignment(mutated)
                
                # Learn from improvement
                if new_score < old_score:
                    _, unsatisfied = three_sat_fitness(mutated, self.clauses, return_unsatisfied_clauses=True)
                    self.manager.learn_from_improvement(child, mutated, old_score, new_score, unsatisfied)
                
                new_population.append(mutated)
                new_scores.append(new_score)
            
            self.population = new_population
            self.scores = new_scores
            
            # Update elite pool
            self.update_elite_pool()
            
            # Apply weight decay
            self.manager.apply_global_weight_decay()
            
            # Check stagnation
            if current_best == self.last_best_score:
                self.stagnation_count += 1
                
                if self.stagnation_count >= self.config.STAGNATION_ROUNDS:
                    # Increase mutation
                    with self.atomics.mutation_strength.get_lock():
                        self.atomics.mutation_strength.value = min(
                            self.config.MUTATION_MAX,
                            self.atomics.mutation_strength.value * self.config.MUTATION_INCREASE
                        )
                    
                    # Inject diversity
                    self.inject_diversity()
                    
                    # Reset weights if heavily stagnated
                    if self.stagnation_count >= self.config.STAGNATION_ROUNDS * 3:
                        self.manager.reset_weights()
                        self.stagnation_count = 0
            else:
                self.stagnation_count = 0
                self.last_best_score = current_best
                
                # Decay mutation on improvement
                with self.atomics.mutation_strength.get_lock():
                    self.atomics.mutation_strength.value = max(
                        self.config.MUTATION_MIN,
                        self.atomics.mutation_strength.value * self.config.MUTATION_DECAY
                    )
        
        # Collect final results
        elapsed_time = time.time() - self.atomics.start_time.value
        final_score = self.atomics.global_best_score.value
        total_evals = self.atomics.global_evaluations.value
        improvements = self.atomics.global_improvements.value
        best_assignment = self.atomics.get_best_assignment()
        
        # Decode solution
        solution_vars = {}
        for i in range(self.n_vars):
            byte_idx = i // 8
            bit_idx = i % 8
            if byte_idx < len(best_assignment):
                solution_vars[i + 1] = bool(best_assignment[byte_idx] & (1 << bit_idx))
            else:
                solution_vars[i + 1] = False
        
        return {
            'solved': final_score == 0,
            'final_score': final_score,
            'total_evaluations': total_evals,
            'improvements': improvements,
            'time_elapsed': elapsed_time,
            'rounds_completed': round_num + 1,
            'solution': solution_vars if final_score == 0 else None,
            'best_assignment': best_assignment.hex(),
            'elite_mean': statistics.mean(self.elite_scores) if self.elite_scores else 999999
        }

def generate_random_3sat(n_vars: int, n_clauses: int) -> List[Tuple[int, int, int]]:
    """Generate random 3-SAT instance"""
    clauses = []
    for _ in range(n_clauses):
        clause = []
        vars_used = set()
        
        for _ in range(3):
            # Pick a variable not already in this clause
            var = random.randint(1, n_vars)
            while var in vars_used:
                var = random.randint(1, n_vars)
            vars_used.add(var)
            
            # Randomly negate
            if random.random() < 0.5:
                var = -var
            clause.append(var)
        
        clauses.append(tuple(clause))
    
    return clauses

def run_sat_test():
    """Run 3-SAT test with 256 variables and 160 clauses"""
    print("🧬 3-SAT SOLVER USING FF1 GA APPROACH")
    print("=" * 70)
    print("📊 Testing: 256 variables, 160 clauses")
    print("🎯 Target: Find satisfying assignment or prove unsatisfiable")
    print("=" * 70)
    
    # Configuration
    n_vars = 256
    n_clauses = 160
    config = SATConfig()
    
    # Generate random 3-SAT instance
    print("\n🎲 Generating random 3-SAT instance...")
    clauses = generate_random_3sat(n_vars, n_clauses)
    
    # Print instance statistics
    print(f"   Variables: {n_vars}")
    print(f"   Clauses: {n_clauses}")
    print(f"   Ratio: {n_clauses/n_vars:.2f}")
    print(f"   Problem size: {(n_vars + 7) // 8} bytes")
    
    # Create and run solver
    print("\n🚀 Starting GA evolution...")
    engine = SATEngine(config, n_vars)
    results = engine.run_evolution(clauses, max_time=300)
    
    # Print results
    print("\n" + "=" * 70)
    print("📊 RESULTS")
    print("=" * 70)
    
    if results['solved']:
        print("✅ SATISFIABLE! Found solution!")
        print(f"   Time: {results['time_elapsed']:.2f}s")
        print(f"   Evaluations: {results['total_evaluations']:,}")
        print(f"   Improvements: {results['improvements']:,}")
        print(f"   Rounds: {results['rounds_completed']}")
        
        # Verify solution
        solution = results['solution']
        unsatisfied = 0
        for clause in clauses:
            satisfied = False
            for lit in clause:
                var = abs(lit)
                value = solution[var]
                if lit < 0:
                    value = not value
                if value:
                    satisfied = True
                    break
            if not satisfied:
                unsatisfied += 1
        
        print(f"\n   ✓ Verification: {unsatisfied} unsatisfied clauses")
        if unsatisfied == 0:
            print("   ✅ Solution verified correct!")
        else:
            print("   ❌ Solution verification failed!")
    else:
        print(f"❌ Could not find solution")
        print(f"   Best found: {results['final_score']} unsatisfied clauses")
        print(f"   Time: {results['time_elapsed']:.2f}s")
        print(f"   Evaluations: {results['total_evaluations']:,}")
        print(f"   Improvements: {results['improvements']:,}")
        print(f"   Rounds: {results['rounds_completed']}")
        print(f"   Elite mean: {results['elite_mean']:.2f}")
    
    # Performance statistics
    print(f"\n📈 Performance:")
    print(f"   Speed: {results['total_evaluations']/results['time_elapsed']:,.0f} evals/sec")
    print(f"   Improvement rate: {results['improvements']/results['rounds_completed']:.2f} per round")
    
    return results

if __name__ == "__main__":
    results = run_sat_test()