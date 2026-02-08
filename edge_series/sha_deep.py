#!/usr/bin/env python3
"""
Cryptographic Hash Inversion Challenge using FF1 GA approach
Target: Find preimage for SHA-256 hash (256 bits output)
"""

import time
import random
import statistics
import numpy as np
import hashlib
import secrets
from typing import List, Tuple, Dict, Callable
from dataclasses import dataclass
import threading
from multiprocessing import Value, Array

@dataclass
class CryptoConfig:
    """Configuration for crypto challenge using FF1 approach"""
    K_POOL: int = 10000                   # Larger population for harder problem
    ELITE_SIZE: int = 500                 # More elites
    
    MUTATION_STRENGTH: float = 0.7
    MUTATION_DECAY: float = 0.96
    MUTATION_INCREASE: float = 1.4
    MUTATION_MIN: float = 0.2
    MUTATION_MAX: float = 1.5
    
    STAGNATION_ROUNDS: int = 5
    DIVERSITY_INJECTION_RATE: float = 0.5
    
    # Position learning parameters
    POSITION_LEARNING_RATE: float = 0.1
    POSITION_DECAY: float = 0.97
    GLOBAL_WEIGHT_DECAY: float = 0.995
    MIN_POSITION_WEIGHT: float = 0.1
    MAX_POSITION_WEIGHT: float = 0.9
    
    MAX_ROUNDS: int = 200
    INPUT_SIZE: int = 32  # 32 bytes = 256 bits input
    
    # Pattern mining
    PATTERN_MINING: bool = True
    PATTERN_SIZES: List[int] = None
    
    def __post_init__(self):
        if self.PATTERN_SIZES is None:
            self.PATTERN_SIZES = [1, 2, 3, 4, 8, 16]

class CryptoManager:
    """Manages adaptive learning for crypto challenge"""
    
    def __init__(self, config: CryptoConfig):
        self.config = config
        self.input_size = config.INPUT_SIZE
        
        # Byte-level learning
        self.byte_weights = np.ones(self.input_size, dtype=np.float32)
        self.byte_frequency = [{} for _ in range(self.input_size)]
        self.byte_performance = np.zeros(self.input_size, dtype=np.float32)
        
        # Pattern discovery
        self.successful_patterns = {}  # pattern -> success count
        self.pattern_positions = {}    # position -> [successful patterns]
        
        # Bit-level statistics
        self.bit_correlation = np.zeros((self.input_size * 8, 256), dtype=np.float32)
        
        self.generation_count = 0
        self.learning_history = []
        self.lock = threading.RLock()
        
        print(f"   🧠 Crypto Manager initialized for {self.input_size}-byte inputs")
    
    def generate_adaptive_input(self) -> bytes:
        """Generate input using learned patterns and correlations"""
        with self.lock:
            self.generation_count += 1
            
            if random.random() < 0.7 and len(self.successful_patterns) > 0:
                # Pattern-guided generation
                input_bytes = bytearray(self.input_size)
                
                # Fill with learned byte patterns
                for i in range(self.input_size):
                    weight = self.byte_weights[i]
                    
                    if random.random() < weight and self.byte_frequency[i]:
                        # Use frequency-weighted selection
                        bytes_list = list(self.byte_frequency[i].keys())
                        weights = list(self.byte_frequency[i].values())
                        if sum(weights) > 0:
                            input_bytes[i] = random.choices(bytes_list, weights=weights)[0]
                        else:
                            input_bytes[i] = random.randint(0, 255)
                    else:
                        # Exploration
                        if random.random() < 0.3:
                            # Common patterns
                            patterns = [0x00, 0xFF, 0x55, 0xAA, 0x0F, 0xF0]
                            input_bytes[i] = random.choice(patterns)
                        else:
                            input_bytes[i] = random.randint(0, 255)
                
                # Apply successful patterns
                if self.config.PATTERN_MINING and random.random() < 0.5:
                    pattern_items = list(self.successful_patterns.items())
                    if pattern_items:
                        # Sort by success count
                        pattern_items.sort(key=lambda x: x[1], reverse=True)
                        # Apply top pattern
                        pattern, _ = pattern_items[0]
                        pos = random.randint(0, max(0, self.input_size - len(pattern)))
                        input_bytes[pos:pos+len(pattern)] = pattern
                
                return bytes(input_bytes)
            else:
                # Pure exploration
                return secrets.token_bytes(self.input_size)
    
    def learn_from_improvement(self, old_input: bytes, new_input: bytes, 
                              old_distance: int, new_distance: int):
        """Learn patterns that reduce hash distance"""
        if new_distance >= old_distance:
            return
        
        improvement = (old_distance - new_distance) / old_distance if old_distance > 0 else 1.0
        
        with self.lock:
            # Learn byte positions
            for i in range(min(len(old_input), len(new_input))):
                if old_input[i] != new_input[i]:
                    # This byte change contributed
                    learning_factor = improvement * self.config.POSITION_LEARNING_RATE
                    self.byte_weights[i] = min(
                        self.config.MAX_POSITION_WEIGHT,
                        self.byte_weights[i] + learning_factor
                    )
                    
                    # Track byte frequency
                    if new_input[i] not in self.byte_frequency[i]:
                        self.byte_frequency[i][new_input[i]] = 0
                    self.byte_frequency[i][new_input[i]] += improvement
                    
                    self.byte_performance[i] += improvement
            
            # Mine patterns if enabled
            if self.config.PATTERN_MINING and improvement > 0.1:
                for size in self.config.PATTERN_SIZES:
                    for start in range(len(new_input) - size + 1):
                        pattern = new_input[start:start+size]
                        pattern_key = pattern
                        
                        if pattern_key not in self.successful_patterns:
                            self.successful_patterns[pattern_key] = 0
                        self.successful_patterns[pattern_key] += improvement
                        
                        if start not in self.pattern_positions:
                            self.pattern_positions[start] = []
                        self.pattern_positions[start].append(pattern)
            
            # Record learning event
            self.learning_history.append({
                'generation': self.generation_count,
                'improvement': improvement,
                'old_distance': old_distance,
                'new_distance': new_distance
            })
    
    def apply_global_decay(self):
        """Apply decay to prevent overfitting"""
        with self.lock:
            self.byte_weights *= self.config.GLOBAL_WEIGHT_DECAY
            self.byte_weights = np.maximum(self.config.MIN_POSITION_WEIGHT, self.byte_weights)
            
            # Decay pattern success counts
            for pattern in list(self.successful_patterns.keys()):
                self.successful_patterns[pattern] *= 0.99
                if self.successful_patterns[pattern] < 0.01:
                    del self.successful_patterns[pattern]

class CryptoAtomics:
    """Thread-safe atomic operations for crypto challenge"""
    def __init__(self, config: CryptoConfig):
        self.config = config
        self.global_best_distance = Value('i', 256, lock=True)
        self.global_improvements = Value('L', 0, lock=True)
        self.global_evaluations = Value('L', 0, lock=True)
        self.best_input = Array('B', config.INPUT_SIZE, lock=True)
        self.mutation_strength = Value('f', config.MUTATION_STRENGTH, lock=True)
        self.start_time = Value('d', 0.0, lock=True)
        
        # Track hash collision statistics
        self.best_matching_bits = Value('i', 0, lock=True)
        self.best_matching_bytes = Value('i', 0, lock=True)
    
    def try_update_best(self, distance: int, new_input: bytes, matching_bits: int, matching_bytes: int) -> bool:
        with self.global_best_distance.get_lock():
            current_best = self.global_best_distance.value
            if distance < current_best:
                self.global_best_distance.value = distance
                with self.global_improvements.get_lock():
                    self.global_improvements.value += 1
                with self.best_input.get_lock():
                    for i, byte_val in enumerate(new_input[:self.config.INPUT_SIZE]):
                        self.best_input[i] = byte_val
                with self.best_matching_bits.get_lock():
                    self.best_matching_bits.value = matching_bits
                with self.best_matching_bytes.get_lock():
                    self.best_matching_bytes.value = matching_bytes
                return True
        return False
    
    def get_best_input(self) -> bytes:
        with self.best_input.get_lock():
            return bytes(self.best_input[:self.config.INPUT_SIZE])
    
    def increment_evals(self, count: int = 1) -> int:
        with self.global_evaluations.get_lock():
            self.global_evaluations.value += count
            return self.global_evaluations.value

def hamming_distance_256(h1: bytes, h2: bytes) -> Tuple[int, int, int]:
    """Calculate Hamming distance for 256-bit hashes"""
    if len(h1) != 32 or len(h2) != 32:
        return 256, 0, 0
    
    distance = 0
    matching_bits = 0
    matching_bytes = 0
    
    for i in range(32):
        xor_byte = h1[i] ^ h2[i]
        byte_distance = bin(xor_byte).count('1')
        distance += byte_distance
        matching_bits += (8 - byte_distance)
        if h1[i] == h2[i]:
            matching_bytes += 1
    
    return distance, matching_bits, matching_bytes

class CryptoEngine:
    """Crypto challenge solver using FF1 GA approach"""
    
    def __init__(self, config: CryptoConfig):
        self.config = config
        self.manager = CryptoManager(config)
        self.atomics = CryptoAtomics(config)
        
        # Population
        self.population = []
        self.scores = []
        self.elite_inputs = []
        self.elite_scores = []
        
        self.target_hash = None
        self.stagnation_count = 0
        self.last_best_distance = 256
    
    def evaluate_input(self, input_data: bytes) -> Tuple[int, int, int]:
        """Evaluate input and return (distance, matching_bits, matching_bytes)"""
        self.atomics.increment_evals(1)
        
        # Compute SHA-256
        hash_result = hashlib.sha256(input_data).digest()
        
        # Calculate distance
        distance, matching_bits, matching_bytes = hamming_distance_256(hash_result, self.target_hash)
        
        # Try to update global best
        improved = self.atomics.try_update_best(distance, input_data, matching_bits, matching_bytes)
        
        return distance, matching_bits, matching_bytes
    
    def mutate_input(self, input_data: bytes, strength: float) -> bytes:
        """Mutate input using various strategies"""
        mutated = bytearray(input_data)
        
        # Byte-level mutations weighted by importance
        for i in range(len(mutated)):
            if random.random() < strength * self.manager.byte_weights[i]:
                mutation_type = random.random()
                
                if mutation_type < 0.3:
                    # Small delta
                    delta = random.randint(-10, 10)
                    mutated[i] = (mutated[i] + delta) & 0xFF
                elif mutation_type < 0.6:
                    # Bit flip
                    bit = random.randint(0, 7)
                    mutated[i] ^= (1 << bit)
                elif mutation_type < 0.8:
                    # Use learned byte value
                    if self.manager.byte_frequency[i]:
                        bytes_list = list(self.manager.byte_frequency[i].keys())
                        mutated[i] = random.choice(bytes_list)
                else:
                    # Random byte
                    mutated[i] = random.randint(0, 255)
        
        # Pattern-based mutations
        if self.config.PATTERN_MINING and random.random() < strength * 0.5:
            if self.manager.successful_patterns:
                # Apply a successful pattern
                pattern = random.choice(list(self.manager.successful_patterns.keys()))
                pos = random.randint(0, max(0, len(mutated) - len(pattern)))
                mutated[pos:pos+len(pattern)] = pattern
        
        # Block swaps
        if random.random() < strength * 0.3:
            block_size = random.randint(1, min(8, len(mutated) // 4))
            if len(mutated) >= 2 * block_size:
                pos1 = random.randint(0, len(mutated) - block_size)
                pos2 = random.randint(0, len(mutated) - block_size)
                if pos1 != pos2:
                    temp = mutated[pos1:pos1+block_size]
                    mutated[pos1:pos1+block_size] = mutated[pos2:pos2+block_size]
                    mutated[pos2:pos2+block_size] = temp
        
        return bytes(mutated)
    
    def crossover(self, parent1: bytes, parent2: bytes) -> bytes:
        """Crossover with byte importance awareness"""
        child = bytearray(self.config.INPUT_SIZE)
        
        for i in range(self.config.INPUT_SIZE):
            # Use byte weights to decide inheritance
            weight = self.manager.byte_weights[i]
            
            if random.random() < weight:
                # Inherit from parent with better local performance
                if i in self.manager.byte_frequency:
                    freq = self.manager.byte_frequency[i]
                    p1_score = freq.get(parent1[i], 0) if i < len(parent1) else 0
                    p2_score = freq.get(parent2[i], 0) if i < len(parent2) else 0
                    
                    if p1_score > p2_score:
                        child[i] = parent1[i] if i < len(parent1) else 0
                    else:
                        child[i] = parent2[i] if i < len(parent2) else 0
                else:
                    # Random choice
                    if random.random() < 0.5:
                        child[i] = parent1[i] if i < len(parent1) else 0
                    else:
                        child[i] = parent2[i] if i < len(parent2) else 0
            else:
                # Random inheritance
                if random.random() < 0.5:
                    child[i] = parent1[i] if i < len(parent1) else 0
                else:
                    child[i] = parent2[i] if i < len(parent2) else 0
        
        return bytes(child)
    
    def update_elite_pool(self):
        """Update elite pool with best inputs"""
        if not self.population:
            return
        
        # Sort by score (distance)
        scored_inputs = list(zip(self.scores, self.population))
        scored_inputs.sort(key=lambda x: x[0])
        
        # Select elite
        self.elite_inputs = []
        self.elite_scores = []
        seen_inputs = set()
        
        for score, input_data in scored_inputs:
            if len(self.elite_inputs) >= self.config.ELITE_SIZE:
                break
            
            # Avoid duplicates
            input_bytes = bytes(input_data)
            if input_bytes not in seen_inputs:
                self.elite_inputs.append(input_data)
                self.elite_scores.append(score)
                seen_inputs.add(input_bytes)
    
    def inject_diversity(self):
        """Inject fresh inputs to break out of local optima"""
        num_to_inject = int(len(self.population) * self.config.DIVERSITY_INJECTION_RATE)
        
        # Sort by score (worst first)
        indices = sorted(range(len(self.scores)), key=lambda i: self.scores[i], reverse=True)
        
        for idx in indices[:num_to_inject]:
            fresh_input = self.manager.generate_adaptive_input()
            distance, _, _ = self.evaluate_input(fresh_input)
            self.population[idx] = fresh_input
            self.scores[idx] = distance
    
    def run_hash_inversion(self, target_hash_hex: str) -> Dict:
        """Run GA to find preimage for given hash"""
        
        # Parse target
        try:
            self.target_hash = bytes.fromhex(target_hash_hex.replace('0x', ''))
            if len(self.target_hash) != 32:
                raise ValueError("Target hash must be 64 hex characters (32 bytes)")
        except Exception as e:
            return {'error': f"Invalid target hash: {e}"}
        
        with self.atomics.start_time.get_lock():
            self.atomics.start_time.value = time.time()
        
        print(f"   Target: {target_hash_hex}")
        
        # Initialize population
        print(f"   Initializing population of {self.config.K_POOL}...")
        self.population = []
        self.scores = []
        
        for _ in range(self.config.K_POOL):
            input_data = self.manager.generate_adaptive_input()
            distance, _, _ = self.evaluate_input(input_data)
            self.population.append(input_data)
            self.scores.append(distance)
        
        self.update_elite_pool()
        
        best_distance = min(self.scores)
        print(f"   Initial best: {best_distance} bits distance")
        
        # Evolution loop
        for round_num in range(self.config.MAX_ROUNDS):
            round_start = time.time()
            
            # Get current stats
            with self.atomics.global_best_distance.get_lock():
                current_best = self.atomics.global_best_distance.value
            with self.atomics.best_matching_bits.get_lock():
                matching_bits = self.atomics.best_matching_bits.value
            with self.atomics.best_matching_bytes.get_lock():
                matching_bytes = self.atomics.best_matching_bytes.value
            
            if round_num % 10 == 0:
                print(f"   Round {round_num}: Distance = {current_best} bits, "
                      f"Matching = {matching_bits}/256 bits ({matching_bytes}/32 bytes)")
            
            # Check for solution
            if current_best == 0:
                print(f"   ✅ COLLISION FOUND!")
                break
            
            # Evolution step
            new_population = []
            new_scores = []
            mutation_strength = self.atomics.mutation_strength.value
            
            # Keep elite
            for elite in self.elite_inputs[:self.config.ELITE_SIZE // 2]:
                new_population.append(elite)
                distance, _, _ = self.evaluate_input(elite)
                new_scores.append(distance)
            
            # Generate offspring
            while len(new_population) < self.config.K_POOL:
                # Tournament selection
                tournament_size = 7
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
                old_distance, _, _ = self.evaluate_input(child)
                mutated = self.mutate_input(child, mutation_strength)
                new_distance, _, _ = self.evaluate_input(mutated)
                
                # Learn from improvement
                if new_distance < old_distance:
                    self.manager.learn_from_improvement(child, mutated, old_distance, new_distance)
                
                new_population.append(mutated)
                new_scores.append(new_distance)
            
            self.population = new_population
            self.scores = new_scores
            
            # Update elite pool
            self.update_elite_pool()
            
            # Apply decay
            self.manager.apply_global_decay()
            
            # Check stagnation
            if current_best == self.last_best_distance:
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
                    print(f"      💉 Injected diversity (stagnation: {self.stagnation_count} rounds)")
            else:
                self.stagnation_count = 0
                self.last_best_distance = current_best
                
                # Decay mutation on improvement
                with self.atomics.mutation_strength.get_lock():
                    self.atomics.mutation_strength.value = max(
                        self.config.MUTATION_MIN,
                        self.atomics.mutation_strength.value * self.config.MUTATION_DECAY
                    )
                
                print(f"   ⭐ Improvement! Distance: {current_best} bits")
        
        # Collect final results
        elapsed_time = time.time() - self.atomics.start_time.value
        final_distance = self.atomics.global_best_distance.value
        total_evals = self.atomics.global_evaluations.value
        improvements = self.atomics.global_improvements.value
        best_input = self.atomics.get_best_input()
        final_matching_bits = self.atomics.best_matching_bits.value
        final_matching_bytes = self.atomics.best_matching_bytes.value
        
        # Compute final hash
        final_hash = hashlib.sha256(best_input).digest()
        
        return {
            'solved': final_distance == 0,
            'final_distance': final_distance,
            'matching_bits': final_matching_bits,
            'matching_bytes': final_matching_bytes,
            'total_evaluations': total_evals,
            'improvements': improvements,
            'time_elapsed': elapsed_time,
            'rounds_completed': round_num + 1,
            'best_input': best_input.hex(),
            'best_hash': final_hash.hex(),
            'target_hash': target_hash_hex,
            'elite_mean': statistics.mean(self.elite_scores) if self.elite_scores else 256,
            'patterns_discovered': len(self.manager.successful_patterns)
        }

def run_crypto_test():
    """Run crypto hash inversion test"""
    print("🔐 CRYPTOGRAPHIC HASH INVERSION CHALLENGE")
    print("=" * 70)
    print("📊 Target: Find SHA-256 preimage (256-bit security)")
    print("🎯 This should be computationally infeasible!")
    print("=" * 70)
    
    # Configuration
    config = CryptoConfig()
    
    # Generate a random target hash
    print("\n🎲 Generating random target...")
    random_input = secrets.token_bytes(32)
    target_hash = hashlib.sha256(random_input).digest()
    target_hash_hex = target_hash.hex()
    
    print(f"   Original input: {random_input.hex()}")
    print(f"   Target hash: {target_hash_hex}")
    
    # Create and run solver
    print("\n🚀 Starting GA evolution...")
    print("   This is a one-way function - we shouldn't be able to reverse it!")
    
    engine = CryptoEngine(config)
    results = engine.run_hash_inversion(target_hash_hex)
    
    # Print results
    print("\n" + "=" * 70)
    print("📊 RESULTS")
    print("=" * 70)
    
    if results['solved']:
        print("🚨🚨🚨 IMPOSSIBLE! FOUND PREIMAGE! 🚨🚨🚨")
        print(f"   Input: {results['best_input']}")
        print(f"   Hash: {results['best_hash']}")
        print(f"   Time: {results['time_elapsed']:.2f}s")
        print("\n   ⚠️  This would break SHA-256!")
    else:
        print(f"❌ Could not find preimage (as expected)")
        print(f"   Best distance: {results['final_distance']} bits")
        print(f"   Matching: {results['matching_bits']}/256 bits ({results['matching_bytes']}/32 bytes)")
        print(f"   Time: {results['time_elapsed']:.2f}s")
        print(f"   Evaluations: {results['total_evaluations']:,}")
        print(f"   Improvements: {results['improvements']:,}")
        print(f"   Rounds: {results['rounds_completed']}")
        print(f"   Patterns discovered: {results['patterns_discovered']}")
        
        # Show best attempt
        print(f"\n   Best attempt:")
        print(f"   Input: {results['best_input']}")
        print(f"   Hash:  {results['best_hash']}")
        print(f"   Target:{results['target_hash']}")
        
        # Calculate collision probability
        bits_to_match = results['final_distance']
        probability = 2 ** bits_to_match
        print(f"\n   📈 To find exact preimage: ~2^{bits_to_match} attempts needed")
        print(f"   That's approximately {probability:.2e} hash evaluations!")
    
    # Performance statistics
    print(f"\n📈 Performance:")
    print(f"   Speed: {results['total_evaluations']/results['time_elapsed']:,.0f} hashes/sec")
    print(f"   Improvement rate: {results['improvements']/results['rounds_completed']:.2f} per round")
    
    # Test partial preimage attack
    print("\n🔬 Testing partial preimage resistance...")
    print("   Can we find inputs that match first N bits?")
    
    # Count prefix matches
    best_hash_bytes = bytes.fromhex(results['best_hash'])
    target_hash_bytes = bytes.fromhex(results['target_hash'])
    
    matching_hex_prefix = 0
    for i in range(min(len(best_hash_bytes), len(target_hash_bytes))):
        if best_hash_bytes[i] == target_hash_bytes[i]:
            matching_hex_prefix += 2  # 2 hex chars per byte
        else:
            # Check nibble match
            if (best_hash_bytes[i] >> 4) == (target_hash_bytes[i] >> 4):
                matching_hex_prefix += 1
            break
    
    print(f"   Best prefix match: {matching_hex_prefix} hex characters")
    print(f"   Expected by chance: ~1-2 hex characters")
    
    if matching_hex_prefix > 4:
        print(f"   ⚠️  Unusually good prefix match! GA found structure?")
    
    return results

if __name__ == "__main__":
    results = run_crypto_test()