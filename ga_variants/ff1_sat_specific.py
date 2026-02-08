#!/usr/bin/env python3
"""
FF1 Pure with SAT-specific improvements - COMPLETE STANDALONE FILE
"""

import numpy as np
import time
import json
import random
import statistics
from typing import Dict, List, Tuple, Callable, Set, Optional
from dataclasses import dataclass
import threading

@dataclass
class FF1PureConfig:
    """Pure FF1 configuration for hard problems"""
    # GA parameters
    K_POOL: int = 8000
    ELITE_SIZE: int = 400
    
    # Mutation parameters
    MUTATION_STRENGTH: float = 0.6
    MUTATION_DECAY: float = 0.97
    MUTATION_INCREASE: float = 1.3
    MUTATION_MIN: float = 0.15
    MUTATION_MAX: float = 1.2
    
    # Stagnation handling
    STAGNATION_ROUNDS: int = 4
    DIVERSITY_INJECTION_RATE: float = 0.4
    
    # Adaptive hex parameters - PURE FF1 STYLE
    INITIAL_ACTIVE_BYTES: int = 1
    EXPANSION_THRESHOLD: float = 0.05
    CONTRACTION_THRESHOLD: float = 0.1
    RANGE_ADAPTATION_FREQ: int = 2
    
    # Position learning - CONTROLLED
    POSITION_LEARNING_RATE: float = 0.08
    POSITION_DECAY: float = 0.98
    GLOBAL_WEIGHT_DECAY: float = 0.998
    MIN_POSITION_WEIGHT: float = 0.05
    MAX_POSITION_WEIGHT: float = 0.75
    
    # Problem specific
    MAX_ITERATIONS: int = 100000
    CLOSE_SOLUTION_THRESHOLD: int = 5

@dataclass 
class FF1SATConfig(FF1PureConfig):
    """Extended config for SAT-specific features"""
    # SAT-specific thresholds
    WALKSAT_THRESHOLD: int = 10  # Use WalkSAT-style moves when this close
    FOCUSED_SEARCH_THRESHOLD: int = 5  # Hyper-focused search
    CLAUSE_WEIGHT_LEARNING: bool = True  # Learn which clauses are hard

class AdaptiveHexManager:
    """Pure FF1 adaptive hex range manager"""
    
    def __init__(self, problem_size: int):
        self.problem_size = problem_size
        self.current_active_bytes = 1
        self.max_active_bytes = problem_size
        
        # Position weights
        self.position_weights = np.ones(problem_size, dtype=np.float32)
        self.position_performance = np.zeros(problem_size, dtype=np.float32)
        
        # Range performance tracking
        self.range_performance = {}
        self.generation_count = 0
        
        self.lock = threading.RLock()
    
    def get_active_range(self) -> int:
        """Get current maximum value for active bytes"""
        if self.current_active_bytes <= 0:
            return 1
        elif self.current_active_bytes == 1:
            return 0xFF
        elif self.current_active_bytes == 2:
            return 0xFFFF
        elif self.current_active_bytes == 3:
            return 0xFFFFFF
        elif self.current_active_bytes == 4:
            return 0xFFFFFFFF
        else:
            max_bits = min(self.current_active_bytes * 8, self.problem_size * 8)
            return (2 ** max_bits) - 1
    
    def generate_adaptive_solution(self) -> bytes:
        """Generate solution using adaptive hex approach"""
        with self.lock:
            self.generation_count += 1
            max_value = self.get_active_range()
            
            # 80% position-focused, 20% exploration
            if random.random() < 0.8:
                solution_int = self._generate_position_focused(max_value)
            else:
                solution_int = self._generate_exploratory(max_value)
            
            # Convert to bytes
            solution_bytes = solution_int.to_bytes(self.problem_size, 'big')
            return solution_bytes[:self.problem_size]
    
    def _generate_position_focused(self, max_value: int) -> int:
        """Generate using learned position weights"""
        solution_bytes = [0] * self.problem_size
        
        for byte_pos in range(min(self.current_active_bytes, self.problem_size)):
            weight = self.position_weights[byte_pos]
            
            if random.random() < min(0.9, weight + 0.2):
                if random.random() < 0.4:
                    # Random value
                    solution_bytes[byte_pos] = random.randint(0, 255)
                else:
                    # Pattern-based
                    if random.random() < 0.5:
                        patterns = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0xFF]
                        solution_bytes[byte_pos] = random.choice(patterns)
                    else:
                        solution_bytes[byte_pos] = random.randint(1, 255)
        
        # Convert to int
        solution_int = 0
        for i, byte_val in enumerate(solution_bytes[:self.current_active_bytes]):
            solution_int += byte_val * (256 ** i)
        
        return max(1, min(solution_int, max_value))
    
    def _generate_exploratory(self, max_value: int) -> int:
        """Generate exploratory solution"""
        exploration_patterns = [
            lambda: random.randint(1, max_value),
            lambda: random.randint(max_value // 2, max_value),
            lambda: random.randint(max_value // 4, max_value // 2),
            lambda: random.randint(1, max_value // 10),
            lambda: int(max_value * (random.random() ** 0.5)),
            lambda: int(max_value * random.random()),
        ]
        
        pattern_func = random.choice(exploration_patterns)
        try:
            return max(1, min(pattern_func(), max_value))
        except:
            return random.randint(1, max_value)
    
    def learn_from_improvement(self, old_solution: bytes, new_solution: bytes, improvement: float):
        """Learn which positions contributed to improvement"""
        if improvement <= 0:
            return
        
        with self.lock:
            for byte_pos in range(min(self.current_active_bytes, self.problem_size)):
                if byte_pos < len(old_solution) and byte_pos < len(new_solution):
                    if old_solution[byte_pos] != new_solution[byte_pos]:
                        # This position contributed
                        learning_factor = improvement * 0.08  # Controlled learning rate
                        old_weight = self.position_weights[byte_pos]
                        new_weight = min(0.75, old_weight + learning_factor)  # Cap at 0.75
                        self.position_weights[byte_pos] = new_weight
                        self.position_performance[byte_pos] += improvement
    
    def analyze_population_performance(self, population: List[bytes], scores: List[float]):
        """Analyze which ranges are performing well"""
        if not population:
            return
        
        with self.lock:
            range_scores = {}
            
            for solution, score in zip(population, scores):
                # Find effective byte length
                solution_int = int.from_bytes(solution, 'big')
                if solution_int > 0:
                    effective_bytes = (solution_int.bit_length() + 7) // 8
                else:
                    effective_bytes = 1
                
                effective_bytes = max(1, min(effective_bytes, self.problem_size))
                
                if effective_bytes not in range_scores:
                    range_scores[effective_bytes] = []
                range_scores[effective_bytes].append(score)
            
            # Update performance history
            for byte_range, scores_list in range_scores.items():
                if scores_list:
                    avg_score = statistics.mean(scores_list)
                    if byte_range not in self.range_performance:
                        self.range_performance[byte_range] = []
                    self.range_performance[byte_range].append(avg_score)
                    
                    # Keep only recent history
                    if len(self.range_performance[byte_range]) > 10:
                        self.range_performance[byte_range] = self.range_performance[byte_range][-10:]
    
    def adapt_active_range(self, iteration: int):
        """Adapt range based on performance"""
        if iteration % 2 != 0:  # Every 2 iterations
            return
        
        with self.lock:
            if len(self.range_performance) >= 2:
                current_perf = 0
                if self.current_active_bytes in self.range_performance:
                    recent = self.range_performance[self.current_active_bytes]
                    current_perf = statistics.mean(recent) if recent else float('inf')
                
                # Check larger ranges
                larger_ranges = [r for r in self.range_performance.keys() if r > self.current_active_bytes]
                best_larger_perf = float('inf')
                if larger_ranges:
                    for r in larger_ranges:
                        if self.range_performance[r]:
                            perf = min(self.range_performance[r])  # Best performance
                            if perf < best_larger_perf:
                                best_larger_perf = perf
                
                # Check smaller ranges
                smaller_ranges = [r for r in self.range_performance.keys() if r < self.current_active_bytes]
                best_smaller_perf = float('inf')
                if smaller_ranges:
                    for r in smaller_ranges:
                        if self.range_performance[r]:
                            perf = min(self.range_performance[r])
                            if perf < best_smaller_perf:
                                best_smaller_perf = perf
                
                # Adapt based on performance
                if best_larger_perf < current_perf * 0.95 and self.current_active_bytes < self.max_active_bytes:
                    self.current_active_bytes = min(self.current_active_bytes + 1, self.max_active_bytes)
                elif best_smaller_perf < current_perf * 0.9 and self.current_active_bytes > 1:
                    self.current_active_bytes = max(1, self.current_active_bytes - 1)
    
    def apply_weight_decay(self):
        """Apply controlled weight decay"""
        with self.lock:
            self.position_weights *= 0.998
            self.position_weights = np.maximum(self.position_weights, 0.05)

class SATAwareHexManager(AdaptiveHexManager):
    """Hex manager with SAT-specific awareness"""
    
    def __init__(self, problem_size: int, n_vars: int):
        super().__init__(problem_size)
        self.n_vars = n_vars
        # Track which bit positions (variables) appear in unsatisfied clauses
        self.problem_bit_weights = np.ones(n_vars, dtype=np.float32)
        self.clause_difficulty = {}  # clause_idx -> difficulty score
    
    def learn_from_unsat_clauses(self, solution: bytes, unsat_clauses: List[Tuple[int, Tuple[int, int, int]]]):
        """Learn which variables are problematic"""
        if not unsat_clauses:
            return
            
        # Decay all weights slightly
        self.problem_bit_weights *= 0.98
        
        # Boost weights for variables in unsatisfied clauses
        for clause_idx, clause in unsat_clauses:
            # Track clause difficulty
            if clause_idx not in self.clause_difficulty:
                self.clause_difficulty[clause_idx] = 0
            self.clause_difficulty[clause_idx] += 1
            
            # Boost variable weights
            for lit in clause:
                var = abs(lit) - 1  # Convert to 0-based
                if var < self.n_vars:
                    self.problem_bit_weights[var] = min(1.0, self.problem_bit_weights[var] + 0.1)
    
    def generate_sat_focused_solution(self, base_solution: bytes = None) -> bytes:
        """Generate solution focusing on problematic variables"""
        if base_solution is None:
            return self.generate_adaptive_solution()
        
        solution = bytearray(base_solution)
        
        # Focus on high-weight variables
        high_weight_vars = np.where(self.problem_bit_weights > 0.7)[0]
        
        for var in high_weight_vars:
            if random.random() < 0.3:  # 30% chance to flip each problematic variable
                byte_idx = var // 8
                bit_idx = var % 8
                if byte_idx < len(solution):
                    solution[byte_idx] ^= (1 << bit_idx)
        
        return bytes(solution)

class FF1PureEngine:
    """Pure FF1 genetic algorithm for hard problems"""
    
    def __init__(self, problem_size: int, config: FF1PureConfig = None):
        self.problem_size = problem_size
        self.config = config or FF1PureConfig()
        self.hex_manager = AdaptiveHexManager(problem_size)
        
        # GA state
        self.population = []
        self.scores = []
        self.elite_pool = []
        self.elite_scores = []
        
        # Evolution tracking
        self.best_score = float('inf')
        self.best_solution = None
        self.generation = 0
        self.stagnation_counter = 0
        self.mutation_strength = self.config.MUTATION_STRENGTH
    
    def mutate_solution(self, solution: bytes, strength: float) -> bytes:
        """Pure FF1 mutation strategy"""
        try:
            active_bytes = self.hex_manager.current_active_bytes
            max_range = self.hex_manager.get_active_range()
            
            # Convert to int for manipulation
            solution_int = int.from_bytes(solution, 'big')
            if solution_int > max_range:
                solution_int = solution_int % max_range
            solution_int = max(1, solution_int)
            
            mutations = []
            
            # Byte-level mutations
            solution_bytes = list(solution)
            for byte_pos in range(min(active_bytes, self.problem_size)):
                weight = self.hex_manager.position_weights[byte_pos]
                mutation_prob = strength * weight * 0.6
                
                if random.random() < mutation_prob:
                    if random.random() < 0.5:
                        # Random byte
                        solution_bytes[byte_pos] = random.randint(0, 255)
                    else:
                        # Small delta
                        delta = random.randint(-50, 50)
                        solution_bytes[byte_pos] = max(0, min(255, solution_bytes[byte_pos] + delta))
            
            mutations.append(bytes(solution_bytes[:self.problem_size]))
            
            # Integer-level mutations
            for _ in range(3):
                if random.random() < strength:
                    delta_range = max(1000, int(max_range * strength * 0.1))
                    delta = random.randint(-delta_range, delta_range)
                    new_int = max(1, min(solution_int + delta, max_range))
                    mutations.append(new_int.to_bytes(self.problem_size, 'big'))
            
            # Bit flips
            if random.random() < strength:
                max_bit = min(self.problem_size * 8 - 1, active_bytes * 8 - 1)
                for _ in range(random.randint(1, 3)):
                    bit_pos = random.randint(0, max_bit)
                    new_int = solution_int ^ (1 << bit_pos)
                    new_int = max(1, min(new_int, max_range))
                    mutations.append(new_int.to_bytes(self.problem_size, 'big'))
            
            return random.choice(mutations) if mutations else solution
            
        except Exception:
            return solution
    
    def crossover(self, parent1: bytes, parent2: bytes) -> bytes:
        """Simple crossover with position awareness"""
        child = bytearray(self.problem_size)
        active_bytes = self.hex_manager.current_active_bytes
        
        for byte_pos in range(self.problem_size):
            if byte_pos < active_bytes:
                weight = self.hex_manager.position_weights[byte_pos]
                # Higher weight positions more likely inherited from better parent
                if random.random() < weight:
                    # Take from parent with better score
                    child[byte_pos] = parent1[byte_pos]
                else:
                    child[byte_pos] = parent2[byte_pos] if random.random() < 0.5 else parent1[byte_pos]
            else:
                child[byte_pos] = 0
        
        return bytes(child)
    
    def update_elite_pool(self):
        """Update elite pool - simple best selection"""
        if not self.population:
            return
        
        # Sort by score
        scored = list(zip(self.scores, self.population))
        scored.sort(key=lambda x: x[0])
        
        # Select best unique solutions
        self.elite_pool = []
        self.elite_scores = []
        seen = set()
        
        for score, solution in scored:
            solution_bytes = bytes(solution)
            if solution_bytes not in seen:
                seen.add(solution_bytes)
                self.elite_pool.append(solution)
                self.elite_scores.append(score)
                
                if len(self.elite_pool) >= self.config.ELITE_SIZE:
                    break
    
    def inject_diversity(self):
        """Inject fresh diversity"""
        num_to_replace = int(len(self.population) * self.config.DIVERSITY_INJECTION_RATE)
        
        # Replace worst with fresh solutions
        worst_indices = sorted(range(len(self.scores)), key=lambda i: self.scores[i], reverse=True)
        
        for idx in worst_indices[:num_to_replace]:
            self.population[idx] = self.hex_manager.generate_adaptive_solution()
    
    def _create_result(self, iterations: int) -> Dict:
        """Create result dictionary"""
        return {
            'best_score': self.best_score,
            'best_solution': self.best_solution.hex() if self.best_solution else None,
            'iterations': iterations,
            'final_active_bytes': self.hex_manager.current_active_bytes,
            'evaluations': iterations * self.config.K_POOL,
            'population_diversity': len(set(map(bytes, self.population))) / len(self.population)
        }

class FF1SATEngine(FF1PureEngine):
    """FF1 with SAT-specific enhancements"""
    
    def __init__(self, problem_size: int, n_vars: int, clauses: List[Tuple[int, int, int]], 
                 config: FF1SATConfig = None):
        super().__init__(problem_size, config or FF1SATConfig())
        self.n_vars = n_vars
        self.clauses = clauses
        self.hex_manager = SATAwareHexManager(problem_size, n_vars)
        
        # Build clause index for fast lookup
        self.var_to_clauses = {}
        for idx, clause in enumerate(clauses):
            for lit in clause:
                var = abs(lit)
                if var not in self.var_to_clauses:
                    self.var_to_clauses[var] = []
                self.var_to_clauses[var].append((idx, lit))
    
    def three_sat_fitness_detailed(self, solution: bytes) -> Tuple[float, List[Tuple[int, Tuple[int, int, int]]]]:
        """Return both score and unsatisfied clauses"""
        assignments = {}
        for i in range(self.n_vars):
            byte_idx = i // 8
            bit_idx = i % 8
            if byte_idx < len(solution):
                assignments[i + 1] = bool(solution[byte_idx] & (1 << bit_idx))
            else:
                assignments[i + 1] = False
        
        unsatisfied = []
        for idx, clause in enumerate(self.clauses):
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
                unsatisfied.append((idx, clause))
        
        return len(unsatisfied), unsatisfied
    
    def walksat_move(self, solution: bytes, unsat_clauses: List[Tuple[int, Tuple[int, int, int]]]) -> bytes:
        """WalkSAT-inspired focused move"""
        if not unsat_clauses:
            return solution
        
        # Pick a random unsatisfied clause
        clause_idx, clause = random.choice(unsat_clauses)
        
        # Pick a variable from this clause
        lit = random.choice(clause)
        var = abs(lit) - 1  # 0-based
        
        # Flip this variable
        new_solution = bytearray(solution)
        byte_idx = var // 8
        bit_idx = var % 8
        if byte_idx < len(new_solution):
            new_solution[byte_idx] ^= (1 << bit_idx)
        
        return bytes(new_solution)
    
    def focused_clause_search(self, solution: bytes, unsat_clauses: List[Tuple[int, Tuple[int, int, int]]]) -> bytes:
        """Try to satisfy specific unsatisfied clauses"""
        if not unsat_clauses:
            return solution
        
        best_solution = solution
        best_score = len(unsat_clauses)
        
        # For each unsatisfied clause, try satisfying it
        for clause_idx, clause in unsat_clauses:
            for lit in clause:
                var = abs(lit) - 1
                
                # Try flipping this variable
                test_solution = bytearray(solution)
                byte_idx = var // 8
                bit_idx = var % 8
                if byte_idx < len(test_solution):
                    test_solution[byte_idx] ^= (1 << bit_idx)
                    
                    # Quick check if this helps
                    score, _ = self.three_sat_fitness_detailed(bytes(test_solution))
                    if score < best_score:
                        best_score = score
                        best_solution = bytes(test_solution)
                        if score == 0:
                            return best_solution
        
        return best_solution
    
    def multi_bit_search(self, solution: bytes, max_flips: int = 3) -> bytes:
        """Try flipping multiple bits simultaneously"""
        best_solution = solution
        best_score, _ = self.three_sat_fitness_detailed(solution)
        
        if best_score == 0:
            return solution
        
        # Try random multi-bit flips
        for _ in range(100):  # 100 attempts
            test_solution = bytearray(solution)
            
            # Flip 1-3 random bits
            num_flips = random.randint(1, min(max_flips, self.n_vars))
            flipped_vars = random.sample(range(self.n_vars), num_flips)
            
            for var in flipped_vars:
                byte_idx = var // 8
                bit_idx = var % 8
                if byte_idx < len(test_solution):
                    test_solution[byte_idx] ^= (1 << bit_idx)
            
            score, _ = self.three_sat_fitness_detailed(bytes(test_solution))
            if score < best_score:
                best_score = score
                best_solution = bytes(test_solution)
                if score == 0:
                    return best_solution
        
        return best_solution
    
    def diagnose_stuck_clause(self, solution: bytes, unsat_clauses: List[Tuple[int, Tuple[int, int, int]]]) -> Dict:
        """Diagnose dependencies of stuck clauses"""
        if not unsat_clauses:
            return {}
        
        # Get current variable assignments
        assignments = {}
        for i in range(self.n_vars):
            byte_idx = i // 8
            bit_idx = i % 8
            if byte_idx < len(solution):
                assignments[i + 1] = bool(solution[byte_idx] & (1 << bit_idx))
            else:
                assignments[i + 1] = False
        
        diagnosis = {}
        
        for clause_idx, clause in unsat_clauses:
            print(f"\n  🔍 DIAGNOSING STUCK CLAUSE {clause_idx}: {clause}")
            print(f"     Current assignments:")
            
            clause_diagnosis = {
                'clause': clause,
                'clause_idx': clause_idx,
                'variable_effects': {}
            }
            
            # Show current assignment for each literal
            for lit in clause:
                var = abs(lit)
                val = assignments.get(var, False)
                if lit < 0:
                    print(f"       ¬x{var} = {not val} (x{var} = {val})")
                else:
                    print(f"       x{var} = {val}")
            
            print(f"\n     Checking ripple effects of satisfying this clause:")
            
            # For each literal in the clause, check what happens if we make it true
            for lit in clause:
                var = abs(lit)
                var_idx = var - 1
                
                # Create test solution with this literal satisfied
                test_solution = bytearray(solution)
                byte_idx = var_idx // 8
                bit_idx = var_idx % 8
                
                if byte_idx < len(test_solution):
                    if lit > 0:
                        test_solution[byte_idx] |= (1 << bit_idx)  # Set to 1
                    else:
                        test_solution[byte_idx] &= ~(1 << bit_idx)  # Set to 0
                    
                    # Check how many clauses this breaks
                    new_score, new_unsat = self.three_sat_fitness_detailed(bytes(test_solution))
                    
                    # Find which other clauses broke
                    broken_clauses = []
                    for unsat_idx, unsat_clause in new_unsat:
                        if unsat_idx != clause_idx:  # Don't count the original clause
                            broken_clauses.append((unsat_idx, unsat_clause))
                    
                    clause_diagnosis['variable_effects'][lit] = {
                        'breaks_count': len(broken_clauses),
                        'broken_clauses': broken_clauses[:3]  # First 3 for display
                    }
                    
                    if broken_clauses:
                        print(f"       Setting {lit} to true breaks {len(broken_clauses)} other clauses:")
                        for idx, broken_clause in broken_clauses[:3]:
                            print(f"         Clause {idx}: {broken_clause}")
                    else:
                        print(f"       Setting {lit} to true breaks NO other clauses! ✓")
            
            diagnosis[clause_idx] = clause_diagnosis
        
        return diagnosis
    
    def escape_local_minimum(self, solution: bytes, unsat_clauses: List[Tuple[int, Tuple[int, int, int]]]) -> bytes:
        """Try to escape local minimum using diagnosis and smart strategies"""
        if not unsat_clauses or len(unsat_clauses) > 5:
            return solution
        
        print(f"\n  🚀 Attempting to escape local minimum (score={len(unsat_clauses)})...")
        
        # Diagnose the stuck clauses
        diagnosis = self.diagnose_stuck_clause(solution, unsat_clauses)
        
        best_solution = solution
        best_score = len(unsat_clauses)
        
        # Strategy 1: Find variables that break the fewest other clauses
        print(f"\n     Strategy 1: Minimal ripple effect")
        min_breaks = float('inf')
        best_move = None
        
        for clause_idx, clause_info in diagnosis.items():
            for lit, effect in clause_info['variable_effects'].items():
                if effect['breaks_count'] < min_breaks:
                    min_breaks = effect['breaks_count']
                    best_move = (lit, effect['breaks_count'])
        
        if best_move and min_breaks < len(unsat_clauses):
            # Try this move
            lit, breaks = best_move
            var = abs(lit) - 1
            test_solution = bytearray(solution)
            byte_idx = var // 8
            bit_idx = var % 8
            
            if byte_idx < len(test_solution):
                test_solution[byte_idx] ^= (1 << bit_idx)
                score, _ = self.three_sat_fitness_detailed(bytes(test_solution))
                
                if score < best_score:
                    best_score = score
                    best_solution = bytes(test_solution)
                    print(f"       ✓ Improved by flipping {lit}: {len(unsat_clauses)} -> {score}")
                    
                    if score == 0:
                        return best_solution
        
        # Strategy 2: Random walk with increasing step sizes
        print(f"\n     Strategy 2: Random walk")
        for walk_length in [2, 3, 4, 5]:
            test_solution = bytearray(best_solution)
            
            # Make walk_length random flips
            for _ in range(walk_length):
                var = random.randint(0, self.n_vars - 1)
                byte_idx = var // 8
                bit_idx = var % 8
                if byte_idx < len(test_solution):
                    test_solution[byte_idx] ^= (1 << bit_idx)
            
            score, _ = self.three_sat_fitness_detailed(bytes(test_solution))
            if score < best_score:
                best_score = score
                best_solution = bytes(test_solution)
                print(f"       ✓ Walk of length {walk_length} improved: {len(unsat_clauses)} -> {score}")
                
                if score == 0:
                    return best_solution
        
        # Strategy 3: If only 1-2 clauses left, try systematic search
        if len(unsat_clauses) <= 2:
            print(f"\n     Strategy 3: Systematic search (only {len(unsat_clauses)} clauses left)")
            
            # Collect all variables in unsatisfied clauses
            vars_to_try = set()
            for _, clause in unsat_clauses:
                for lit in clause:
                    vars_to_try.add(abs(lit) - 1)
            
            # Try all combinations of 2-3 variables
            vars_list = list(vars_to_try)
            for i in range(len(vars_list)):
                for j in range(i + 1, len(vars_list)):
                    test_solution = bytearray(solution)
                    
                    # Flip both variables
                    for var in [vars_list[i], vars_list[j]]:
                        byte_idx = var // 8
                        bit_idx = var % 8
                        if byte_idx < len(test_solution):
                            test_solution[byte_idx] ^= (1 << bit_idx)
                    
                    score, _ = self.three_sat_fitness_detailed(bytes(test_solution))
                    if score < best_score:
                        best_score = score
                        best_solution = bytes(test_solution)
                        print(f"       ✓ Flipping vars {vars_list[i]+1},{vars_list[j]+1}: {len(unsat_clauses)} -> {score}")
                        
                        if score == 0:
                            return best_solution
        
        return best_solution
    
    def evolve(self, fitness_func=None, max_iterations=None):
        """Enhanced evolution with SAT-specific strategies"""
        if max_iterations is None:
            max_iterations = self.config.MAX_ITERATIONS
        
        print(f"\n🧬 FF1 SAT-Enhanced Evolution - {self.n_vars} variables, {len(self.clauses)} clauses")
        
        # Initialize population
        print(f"  Initializing population of {self.config.K_POOL}...")
        self.population = []
        self.scores = []
        
        for _ in range(self.config.K_POOL):
            solution = self.hex_manager.generate_adaptive_solution()
            score, _ = self.three_sat_fitness_detailed(solution)
            self.population.append(solution)
            self.scores.append(score)
        
        self.best_score = min(self.scores)
        self.best_solution = self.population[self.scores.index(self.best_score)]
        
        print(f"  Initial best: {self.best_score}")
        
        # Main evolution loop
        for iteration in range(max_iterations):
            self.generation = iteration
            
            # Check if we should use special strategies
            use_walksat = self.best_score <= self.config.WALKSAT_THRESHOLD and self.best_score > 0
            use_focused = self.best_score <= self.config.FOCUSED_SEARCH_THRESHOLD and self.best_score > 0
            
            # Get details about current best
            _, best_unsat = self.three_sat_fitness_detailed(self.best_solution)
            
            # Learn from unsatisfied clauses
            if self.config.CLAUSE_WEIGHT_LEARNING and best_unsat:
                self.hex_manager.learn_from_unsat_clauses(self.best_solution, best_unsat)
            
            # Try special moves if close to solution
            if use_focused:
                # Try escape strategy first if very close
                if self.best_score > 0 and self.best_score <= 3:
                    escape_solution = self.escape_local_minimum(self.best_solution, best_unsat)
                    escape_score, _ = self.three_sat_fitness_detailed(escape_solution)
                    
                    if escape_score < self.best_score:
                        self.best_score = escape_score
                        self.best_solution = escape_solution
                        print(f"  🎯 Escape strategy improved: {self.best_score}")
                        
                        if self.best_score == 0:
                            print(f"  ✅ PERFECT SOLUTION FOUND via escape strategy!")
                            return self._create_result(iteration)
                
                # Try focused search on best solution
                focused_solution = self.focused_clause_search(self.best_solution, best_unsat)
                focused_score, _ = self.three_sat_fitness_detailed(focused_solution)
                
                if focused_score < self.best_score:
                    self.best_score = focused_score
                    self.best_solution = focused_solution
                    print(f"  🎯 Focused search improved: {self.best_score}")
                    
                    if self.best_score == 0:
                        print(f"  ✅ PERFECT SOLUTION FOUND via focused search!")
                        return self._create_result(iteration)
                
                # Try multi-bit search
                if self.best_score > 0 and self.best_score <= 3:
                    multi_solution = self.multi_bit_search(self.best_solution)
                    multi_score, _ = self.three_sat_fitness_detailed(multi_solution)
                    
                    if multi_score < self.best_score:
                        self.best_score = multi_score
                        self.best_solution = multi_solution
                        print(f"  🎯 Multi-bit search improved: {self.best_score}")
                        
                        if self.best_score == 0:
                            print(f"  ✅ PERFECT SOLUTION FOUND via multi-bit search!")
                            return self._create_result(iteration)
            
            # Regular evolution
            new_population = []
            new_scores = []
            
            # Keep elite
            self.update_elite_pool()
            for elite in self.elite_pool[:self.config.ELITE_SIZE]:
                new_population.append(elite)
                score, _ = self.three_sat_fitness_detailed(elite)
                new_scores.append(score)
            
            # Generate rest
            while len(new_population) < self.config.K_POOL:
                # Use WalkSAT moves occasionally when close
                if use_walksat and random.random() < 0.2:
                    # Start from an elite solution
                    base = random.choice(self.elite_pool[:10])
                    _, base_unsat = self.three_sat_fitness_detailed(base)
                    if base_unsat:
                        child = self.walksat_move(base, base_unsat)
                    else:
                        child = base
                else:
                    # Normal evolution
                    tournament_size = 5
                    tournament_indices = random.sample(range(len(self.population)), tournament_size)
                    parent1_idx = min(tournament_indices, key=lambda i: self.scores[i])
                    
                    # For second parent, occasionally use SAT-focused generation
                    if use_focused and random.random() < 0.3:
                        parent2 = self.hex_manager.generate_sat_focused_solution(self.population[parent1_idx])
                    else:
                        tournament_indices = random.sample(range(len(self.population)), tournament_size)
                        parent2_idx = min(tournament_indices, key=lambda i: self.scores[i])
                        parent2 = self.population[parent2_idx]
                    
                    parent1 = self.population[parent1_idx]
                    
                    # Crossover
                    if random.random() < 0.8:
                        child = self.crossover(parent1, parent2)
                    else:
                        child = parent1
                    
                    # Mutation
                    child = self.mutate_solution(child, self.mutation_strength)
                
                # Evaluate
                score, _ = self.three_sat_fitness_detailed(child)
                new_population.append(child)
                new_scores.append(score)
                
                # Track improvement
                if score < self.best_score:
                    improvement = (self.best_score - score) / self.best_score if self.best_score > 0 else 1.0
                    self.hex_manager.learn_from_improvement(self.best_solution, child, improvement)
                    
                    self.best_score = score
                    self.best_solution = child
                    self.stagnation_counter = 0
                    self.mutation_strength *= self.config.MUTATION_DECAY
                    self.mutation_strength = max(self.config.MUTATION_MIN, self.mutation_strength)
                    
                    print(f"  🎯 New best at iteration {iteration}: {self.best_score}")
                    
                    if self.best_score == 0:
                        print(f"  ✅ PERFECT SOLUTION FOUND!")
                        return self._create_result(iteration)
            
            self.population = new_population
            self.scores = new_scores
            
            # Rest of evolution logic...
            self.hex_manager.analyze_population_performance(self.population, self.scores)
            self.hex_manager.adapt_active_range(iteration)
            
            # Handle stagnation
            self.stagnation_counter += 1
            if self.stagnation_counter > 50:
                self.mutation_strength = min(self.config.MUTATION_MAX, 
                                           self.mutation_strength * self.config.MUTATION_INCREASE)
                if self.stagnation_counter % 100 == 0:
                    self.inject_diversity()
                    print(f"  💉 Diversity injection at iteration {iteration}")
            
            # Apply weight decay
            if iteration % 10 == 0:
                self.hex_manager.apply_weight_decay()
            
            # Progress report
            if iteration % 1000 == 0:
                mean_score = np.mean(self.scores)
                print(f"  Iteration {iteration}: Best={self.best_score}, Mean={mean_score:.2f}, "
                      f"ActiveBytes={self.hex_manager.current_active_bytes}")
        
        return self._create_result(max_iterations)

# Run the SAT test
def run_sat_test():
    """Test FF1 with SAT-specific improvements"""
    print("🔥 FF1 SAT-ENHANCED TEST")
    print("=" * 60)
    
    results = {}
    
    # Test different problem sizes
    for n_vars in [50, 100, 150]:
        n_clauses = int(n_vars * 4.3)  # Hard SAT ratio
        print(f"\n🧩 Testing {n_vars} variables, {n_clauses} clauses")
        
        # Generate random 3-SAT instance
        clauses = []
        for _ in range(n_clauses):
            clause = []
            for _ in range(3):
                var = random.randint(1, n_vars)
                if random.random() < 0.5:
                    var = -var
                clause.append(var)
            clauses.append(tuple(clause))
        
        # Run FF1 SAT solver
        bytes_needed = (n_vars + 7) // 8
        config = FF1SATConfig()
        engine = FF1SATEngine(bytes_needed, n_vars, clauses, config)
        
        start_time = time.time()
        result = engine.evolve(max_iterations=100000)
        elapsed_time = time.time() - start_time
        
        print(f"  Result: {result['best_score']} unsatisfied clauses")
        print(f"  Time: {elapsed_time:.2f} seconds")
        if result['best_score'] == 0:
            print(f"  ✅ SATISFIABLE! Found solution!")
        
        results[f'sat_{n_vars}'] = {
            **result,
            'time': elapsed_time,
            'n_vars': n_vars,
            'n_clauses': n_clauses
        }
    
    # Save results
    timestamp = int(time.time())
    with open(f'ff1_sat_results_{timestamp}.json', 'w') as f:
        json.dump(results, f, indent=2)
    
    print("\n" + "=" * 60)
    print("🏁 TEST COMPLETE")
    
    # Summary
    for name, result in results.items():
        print(f"{name}: {result['best_score']} unsatisfied clauses in {result['time']:.2f}s")
    
    return results

if __name__ == "__main__":
    results = run_sat_test()