#!/usr/bin/env python3
"""
FF1 PURE - HARD PROBLEMS EDITION
Taking the pure FF1 adaptive hex approach to NP-complete problems
"""

import numpy as np
import time
import json
import secrets
import random
import math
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
    
    def evolve(self, fitness_func: Callable, max_iterations: int = None) -> Dict:
        """Run pure FF1 evolution"""
        if max_iterations is None:
            max_iterations = self.config.MAX_ITERATIONS
        
        print(f"\n🧬 FF1 Pure Evolution - Problem size: {self.problem_size} bytes")
        
        # Initialize population
        print(f"  Initializing population of {self.config.K_POOL}...")
        self.population = []
        self.scores = []
        
        for _ in range(self.config.K_POOL):
            solution = self.hex_manager.generate_adaptive_solution()
            score = fitness_func(solution)
            self.population.append(solution)
            self.scores.append(score)
        
        self.best_score = min(self.scores)
        self.best_solution = self.population[self.scores.index(self.best_score)]
        
        print(f"  Initial best: {self.best_score}")
        
        # Main evolution loop
        for iteration in range(max_iterations):
            self.generation = iteration
            
            # Evolve population
            new_population = []
            new_scores = []
            
            # Keep elite
            self.update_elite_pool()
            for elite in self.elite_pool[:self.config.ELITE_SIZE]:
                new_population.append(elite)
                new_scores.append(fitness_func(elite))
            
            # Generate rest through evolution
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
                child = self.mutate_solution(child, self.mutation_strength)
                
                # Evaluate
                score = fitness_func(child)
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
            
            # Analyze and adapt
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

# PROBLEM IMPLEMENTATIONS

def three_sat_fitness(solution: bytes, clauses: List[Tuple[int, int, int]]) -> float:
    """3-SAT fitness function"""
    n_vars = max(abs(lit) for clause in clauses for lit in clause)
    
    # Decode solution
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
    for clause in clauses:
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
    
    return unsatisfied

def graph_coloring_fitness(solution: bytes, edges: List[Tuple[int, int]], k_colors: int) -> float:
    """Graph coloring fitness function"""
    n_vertices = max(max(e) for e in edges) + 1
    
    # Decode solution
    colors = []
    for i in range(n_vertices):
        if i < len(solution):
            colors.append(solution[i] % k_colors)
        else:
            colors.append(0)
    
    # Count conflicts
    conflicts = 0
    for u, v in edges:
        if u < len(colors) and v < len(colors):
            if colors[u] == colors[v]:
                conflicts += 1
    
    return conflicts

def knapsack_fitness(solution: bytes, weights: List[int], values: List[int], capacity: int) -> float:
    """0/1 Knapsack fitness function"""
    n_items = len(weights)
    
    # Decode solution
    selected = []
    for i in range(n_items):
        byte_idx = i // 8
        bit_idx = i % 8
        if byte_idx < len(solution):
            selected.append(bool(solution[byte_idx] & (1 << bit_idx)))
        else:
            selected.append(False)
    
    # Calculate total weight and value
    total_weight = sum(w for i, w in enumerate(weights) if selected[i])
    total_value = sum(v for i, v in enumerate(values) if selected[i])
    
    # Penalty for exceeding capacity
    if total_weight > capacity:
        penalty = (total_weight - capacity) * max(values) * 2
        return -total_value + penalty
    
    return -total_value  # Negative because we want to maximize

def run_ff1_pure_test():
    """Run pure FF1 on hard problems"""
    print("🔥 FF1 PURE - HARD PROBLEMS TEST")
    print("=" * 60)
    print("Using clean FF1 adaptive hex approach on NP-complete problems")
    print("=" * 60)
    
    config = FF1PureConfig()
    results = {}
    
    # Test 1: 3-SAT
    print("\n🧩 3-SAT PROBLEM")
    for n_vars in [50, 100]:
        n_clauses = int(n_vars * 4.3)  # Hard SAT ratio
        print(f"\n  Testing {n_vars} variables, {n_clauses} clauses")
        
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
        
        # Create fitness function
        fitness = lambda x: three_sat_fitness(x, clauses)
        bytes_needed = (n_vars + 7) // 8
        
        # Run FF1
        engine = FF1PureEngine(bytes_needed, config)
        result = engine.evolve(fitness, max_iterations=50000)
        
        print(f"  Result: {result['best_score']} unsatisfied clauses")
        if result['best_score'] == 0:
            print(f"  ✅ SATISFIABLE! Found solution!")
        
        results[f'3sat_{n_vars}'] = result
    
    # Test 2: Graph Coloring
    print("\n\n🎨 GRAPH COLORING")
    for n_vertices in [50, 100]:
        n_edges = n_vertices * 5
        k_colors = 4
        
        print(f"\n  Testing {n_vertices} vertices, {n_edges} edges, {k_colors} colors")
        
        # Generate random graph
        edges = []
        for _ in range(n_edges):
            u = random.randint(0, n_vertices - 1)
            v = random.randint(0, n_vertices - 1)
            if u != v:
                edges.append((min(u, v), max(u, v)))
        edges = list(set(edges))
        
        fitness = lambda x: graph_coloring_fitness(x, edges, k_colors)
        
        engine = FF1PureEngine(n_vertices, config)
        result = engine.evolve(fitness, max_iterations=50000)
        
        print(f"  Result: {result['best_score']} conflicts")
        if result['best_score'] == 0:
            print(f"  ✅ VALID COLORING FOUND!")
        
        results[f'coloring_{n_vertices}'] = result
    
    # Test 3: Knapsack
    print("\n\n🎒 0/1 KNAPSACK")
    for n_items in [50, 100]:
        # Generate random knapsack instance
        weights = [random.randint(1, 100) for _ in range(n_items)]
        values = [random.randint(1, 100) for _ in range(n_items)]
        capacity = sum(weights) // 4  # 25% of total weight
        
        print(f"\n  Testing {n_items} items, capacity={capacity}")
        
        fitness = lambda x: knapsack_fitness(x, weights, values, capacity)
        bytes_needed = (n_items + 7) // 8
        
        engine = FF1PureEngine(bytes_needed, config)
        result = engine.evolve(fitness, max_iterations=20000)
        
        print(f"  Result: value={-result['best_score']}")
        
        results[f'knapsack_{n_items}'] = result
    
    # Save results
    timestamp = int(time.time())
    with open(f'ff1_pure_results_{timestamp}.json', 'w') as f:
        json.dump(results, f, indent=2)
    
    print("\n" + "=" * 60)
    print("🏁 FF1 PURE TEST COMPLETE")
    print("=" * 60)
    
    # Summary
    perfect_solutions = sum(1 for r in results.values() if r['best_score'] == 0)
    print(f"\nPerfect solutions found: {perfect_solutions}")
    
    return results

if __name__ == "__main__":
    results = run_ff1_pure_test()