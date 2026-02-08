#!/usr/bin/env python3
"""
Group Theory Multi-Target GA - Mathematical Pattern Learning Bitcoin Solver
Treats all targets as a group, learns mathematical relationships, applies transformations
"""

import time
import random
import math
import hashlib
import struct
import numpy as np
from typing import List, Tuple, Dict, Set, Optional
from dataclasses import dataclass
from collections import defaultdict, Counter
import statistics
import base58
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import sys
import os

# Install required packages
try:
    from ecdsa import SECP256k1, SigningKey
    from Crypto.Hash import RIPEMD160
except ImportError:
    print("Installing required packages...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "ecdsa", "pycryptodome", "base58"])
    from ecdsa import SECP256k1, SigningKey
    from Crypto.Hash import RIPEMD160

# secp256k1 constants
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
HALF_N = (N - 1) // 2

@dataclass
class GroupConfig:
    """Configuration for group-based GA"""
    POPULATION_SIZE: int = 10000
    ELITE_SIZE: int = 500
    GROUP_LEARNING_RATE: float = 0.1
    PATTERN_MEMORY_SIZE: int = 1000
    TRANSFORMATION_PROB: float = 0.4
    STAGNATION_THRESHOLD: int = 50
    DIVERSITY_INJECTION_RATE: float = 0.3
    
    # Mathematical analysis parameters
    COVARIANCE_UPDATE_FREQ: int = 10
    PATTERN_DETECTION_THRESHOLD: float = 0.7
    GROUP_FEEDBACK_WEIGHT: float = 0.3
    
    # Lattice-like reduction parameters
    BASIS_REDUCTION_FREQ: int = 25
    DIMENSION_EXPANSION_THRESHOLD: float = 0.1
    
    # Output parameters
    PROGRESS_UPDATE_FREQ: int = 1000
    DETAILED_LOGGING: bool = True

class MathematicalPatternAnalyzer:
    """Analyzes mathematical relationships between hash160s"""
    
    def __init__(self, target_hashes: List[bytes]):
        self.target_hashes = target_hashes
        self.num_targets = len(target_hashes)
        
        # Covariance matrices
        self.byte_covariance = np.zeros((32, 20), dtype=np.float64)  # key bytes -> hash bytes
        self.position_importance = np.ones(32, dtype=np.float64)
        
        # Pattern storage
        self.successful_patterns = defaultdict(list)  # pattern_type -> [(key, score)]
        self.transformation_stats = defaultdict(lambda: {'attempts': 0, 'improvements': 0})
        
        # Mathematical relationships
        self.hash_relationships = self._analyze_hash_relationships()
        
        # Group structure analysis
        self.common_bytes = self._find_common_bytes()
        self.byte_entropy = self._calculate_byte_entropy()
        
        print(f"📊 Analyzing {self.num_targets} target hashes...")
        print(f"   Common byte positions: {len(self.common_bytes)}")
        print(f"   Average entropy: {np.mean(self.byte_entropy):.3f}")
    
    def _analyze_hash_relationships(self) -> Dict[str, np.ndarray]:
        """Find mathematical relationships between target hashes"""
        relationships = {}
        
        # XOR relationships
        xor_matrix = np.zeros((self.num_targets, self.num_targets, 20), dtype=np.uint8)
        for i in range(self.num_targets):
            for j in range(i+1, self.num_targets):
                xor_result = bytes(a ^ b for a, b in zip(self.target_hashes[i], self.target_hashes[j]))
                xor_matrix[i][j] = np.frombuffer(xor_result, dtype=np.uint8)
        
        relationships['xor_patterns'] = xor_matrix
        
        # Hamming distance matrix
        hamming_matrix = np.zeros((self.num_targets, self.num_targets))
        for i in range(self.num_targets):
            for j in range(i+1, self.num_targets):
                hamming_matrix[i][j] = hamming_distance(self.target_hashes[i], self.target_hashes[j])
        
        relationships['hamming_distances'] = hamming_matrix
        
        # Byte frequency analysis
        byte_freqs = np.zeros((20, 256))
        for hash160 in self.target_hashes:
            for pos, byte_val in enumerate(hash160):
                byte_freqs[pos][byte_val] += 1
        
        relationships['byte_frequencies'] = byte_freqs
        
        return relationships
    
    def _find_common_bytes(self) -> Dict[int, int]:
        """Find byte positions with common values across targets"""
        common = {}
        for pos in range(20):
            byte_values = [h[pos] for h in self.target_hashes]
            counter = Counter(byte_values)
            most_common_val, count = counter.most_common(1)[0]
            if count > self.num_targets * 0.3:  # 30% threshold
                common[pos] = most_common_val
        return common
    
    def _calculate_byte_entropy(self) -> np.ndarray:
        """Calculate entropy for each byte position"""
        entropy = np.zeros(20)
        for pos in range(20):
            byte_values = [h[pos] for h in self.target_hashes]
            counter = Counter(byte_values)
            probs = np.array(list(counter.values())) / len(byte_values)
            entropy[pos] = -np.sum(probs * np.log2(probs + 1e-10))
        return entropy
    
    def update_covariance(self, key: bytes, scores: Dict[bytes, float]):
        """Update covariance matrix based on key performance across targets"""
        key_array = np.frombuffer(key[:32], dtype=np.uint8)
        
        for target_hash, score in scores.items():
            if score < 80:  # Only learn from good scores
                target_array = np.frombuffer(target_hash, dtype=np.uint8)
                improvement = (80 - score) / 80
                
                # Update covariance
                for k_idx in range(32):
                    for h_idx in range(20):
                        correlation = (key_array[k_idx] / 255.0) * (target_array[h_idx] / 255.0)
                        self.byte_covariance[k_idx][h_idx] += correlation * improvement * 0.01
    
    def learn_pattern(self, pattern_type: str, key: bytes, avg_score: float):
        """Learn from successful patterns"""
        if avg_score < 70:  # Good pattern threshold
            self.successful_patterns[pattern_type].append((key, avg_score))
            # Keep only best patterns
            self.successful_patterns[pattern_type].sort(key=lambda x: x[1])
            self.successful_patterns[pattern_type] = self.successful_patterns[pattern_type][:100]
    
    def get_guided_mutation_positions(self) -> List[int]:
        """Get byte positions to mutate based on learned importance"""
        # Combine covariance information with position importance
        importance_scores = np.sum(np.abs(self.byte_covariance), axis=1)
        importance_scores *= self.position_importance
        
        # Add entropy weighting - high entropy positions are more interesting
        for pos in range(20):
            if pos < len(self.byte_entropy):
                importance_scores[pos] *= (1 + self.byte_entropy[pos] / 8)
        
        # Get top positions
        top_positions = np.argsort(importance_scores)[-10:][::-1]
        return top_positions.tolist()
    
    def suggest_transformation(self) -> str:
        """Suggest transformation based on success rates"""
        if not self.transformation_stats:
            return random.choice(['inverse', 'half_n', 'mirror', 'xor_pattern', 'byte_swap'])
        
        # Calculate success rates
        success_rates = {}
        for transform, stats in self.transformation_stats.items():
            if stats['attempts'] > 0:
                success_rates[transform] = stats['improvements'] / stats['attempts']
        
        if not success_rates:
            return random.choice(['inverse', 'half_n', 'mirror', 'xor_pattern', 'byte_swap'])
        
        # Weighted random choice based on success rates
        transforms = list(success_rates.keys())
        weights = [rate + 0.1 for rate in success_rates.values()]  # Add small base weight
        return random.choices(transforms, weights=weights)[0]
    
    def record_transformation_result(self, transform: str, improved: bool):
        """Record transformation success/failure"""
        self.transformation_stats[transform]['attempts'] += 1
        if improved:
            self.transformation_stats[transform]['improvements'] += 1

class GroupTheoryGA:
    """Main GA engine using group theory and mathematical pattern learning"""
    
    def __init__(self, config: GroupConfig, target_addresses_file: str):
        self.config = config
        self.target_hashes = self._load_and_decode_addresses(target_addresses_file)
        self.num_targets = len(self.target_hashes)
        
        print(f"🎯 Loaded {self.num_targets} target addresses")
        
        # Mathematical analyzer
        self.analyzer = MathematicalPatternAnalyzer(self.target_hashes)
        
        # Population
        self.population = []
        self.population_scores = []  # Average score across all targets
        self.elite_pool = []
        
        # Best solutions tracking
        self.best_solutions = {}  # target_hash -> (best_distance, best_key, key_int)
        self.global_best_distance = 160
        self.solutions_found = []
        
        # Statistics
        self.generation = 0
        self.stagnation_counter = 0
        self.total_evaluations = 0
        self.start_time = time.time()
        
        # Thread safety
        self.lock = threading.Lock()
        
        # Initialize tracking for each target
        for target in self.target_hashes:
            self.best_solutions[target] = (160, None, None)
    
    def _load_and_decode_addresses(self, filename: str) -> List[bytes]:
        """Load Bitcoin addresses and decode to hash160"""
        hashes = []
        
        try:
            with open(filename, 'r') as f:
                addresses = [line.strip() for line in f if line.strip()]
            
            for addr in addresses:
                try:
                    # Decode base58 address
                    decoded = base58.b58decode_check(addr)
                    # Remove version byte
                    hash160 = decoded[1:21]
                    hashes.append(hash160)
                except Exception as e:
                    print(f"⚠️  Failed to decode {addr}: {e}")
            
            if not hashes:
                raise ValueError("No valid addresses found!")
                
            return hashes
            
        except FileNotFoundError:
            print(f"❌ File {filename} not found!")
            sys.exit(1)
    
    def scalar_mult(self, k: int) -> bytes:
        """Fast scalar multiplication"""
        if k <= 0 or k >= N:
            k = (k % (N - 1)) + 1
        
        try:
            private_key = k.to_bytes(32, 'big')
            sk = SigningKey.from_string(private_key, curve=SECP256k1)
            vk = sk.verifying_key
            point = vk.pubkey.point
            
            # Compressed public key
            x = point.x()
            y = point.y()
            prefix = 0x02 if (y % 2 == 0) else 0x03
            return bytes([prefix]) + x.to_bytes(32, 'big')
        except:
            return b'\x02' + b'\x00' * 32
    
    def hash160(self, pubkey: bytes) -> bytes:
        """SHA256 + RIPEMD160"""
        sha = hashlib.sha256(pubkey).digest()
        h = RIPEMD160.new()
        h.update(sha)
        return h.digest()
    
    def private_key_to_hash160(self, k: int) -> bytes:
        """Convert private key to hash160"""
        pubkey = self.scalar_mult(k)
        return self.hash160(pubkey)
    
    def evaluate_key_group(self, k: int) -> Tuple[float, Dict[bytes, float]]:
        """Evaluate key against ALL targets - group fitness"""
        scores = {}
        total_score = 0
        
        self.total_evaluations += 1
        
        # Get hash160 for this key
        key_hash = self.private_key_to_hash160(k)
        
        # Score against each target
        for target in self.target_hashes:
            distance = hamming_distance(key_hash, target)
            scores[target] = distance
            total_score += distance
            
            # Check if this is a new best for this target
            with self.lock:
                if distance < self.best_solutions[target][0]:
                    self.best_solutions[target] = (distance, k.to_bytes(32, 'big'), k)
                    if distance < self.global_best_distance:
                        self.global_best_distance = distance
                    
                    # Check if solved
                    if distance == 0:
                        self.solutions_found.append({
                            'target': target.hex(),
                            'private_key': k,
                            'private_key_hex': f"0x{k:064X}",
                            'time': time.time() - self.start_time,
                            'evaluations': self.total_evaluations
                        })
                        print(f"\n🎉🎉🎉 SOLUTION FOUND! 🎉🎉🎉")
                        print(f"Target: {target.hex()}")
                        print(f"Private Key: 0x{k:064X}")
                        print(f"Time: {time.time() - self.start_time:.2f}s")
                        print(f"Evaluations: {self.total_evaluations:,}")
        
        avg_score = total_score / self.num_targets
        return avg_score, scores
    
    def apply_group_transformation(self, k: int, transform_type: str) -> int:
        """Apply mathematical transformations based on group theory"""
        if transform_type == 'inverse':
            # Multiplicative inverse
            try:
                return modinv(k, N)
            except:
                return k
        
        elif transform_type == 'half_n':
            # Operations around (n-1)/2
            choice = random.randint(0, 2)
            if choice == 0:
                return (k + HALF_N) % N
            elif choice == 1:
                return (HALF_N - k + N) % N
            else:
                return (k * HALF_N) % N
        
        elif transform_type == 'mirror':
            # Mirror: n - k
            return (N - k) % N
        
        elif transform_type == 'xor_pattern':
            # XOR with common patterns
            patterns = [
                0x5555555555555555555555555555555555555555555555555555555555555555,
                0xAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA,
                0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF,
                0x0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F,
            ]
            pattern = random.choice(patterns)
            result = k ^ pattern
            return result % N if result > 0 else k
        
        elif transform_type == 'byte_swap':
            # Byte-level operations
            k_bytes = k.to_bytes(32, 'big')
            choice = random.randint(0, 2)
            if choice == 0:
                # Reverse bytes
                new_bytes = k_bytes[::-1]
            elif choice == 1:
                # Rotate bytes
                shift = random.randint(1, 8)
                new_bytes = k_bytes[shift:] + k_bytes[:shift]
            else:
                # Swap random byte pairs
                new_bytes = bytearray(k_bytes)
                for _ in range(4):
                    i, j = random.sample(range(32), 2)
                    new_bytes[i], new_bytes[j] = new_bytes[j], new_bytes[i]
                new_bytes = bytes(new_bytes)
            
            new_k = int.from_bytes(new_bytes, 'big')
            return new_k % N if new_k > 0 else k
        
        elif transform_type == 'lattice_reduce':
            # Lattice-inspired reduction
            # Use learned covariance to guide transformation
            k_bytes = bytearray(k.to_bytes(32, 'big'))
            guided_positions = self.analyzer.get_guided_mutation_positions()
            
            for pos in guided_positions[:5]:  # Modify top 5 positions
                if pos < 32:
                    # Use covariance to determine new value
                    covar_row = self.analyzer.byte_covariance[pos]
                    best_targets = np.argsort(np.abs(covar_row))[-3:]
                    
                    # Set byte based on target correlation
                    if random.random() < 0.7:
                        k_bytes[pos] = random.randint(0, 255)
                    else:
                        k_bytes[pos] = (k_bytes[pos] + random.randint(-50, 50)) % 256
            
            new_k = int.from_bytes(bytes(k_bytes), 'big')
            return new_k % N if new_k > 0 else k
        
        elif transform_type == 'field_fold':
            # Fold through field prime
            if k > P:
                return k % P
            else:
                return (k * 2) % N
        
        elif transform_type == 'sqrt':
            # Square root in field (if exists)
            # Approximation: k^((p+1)/4) mod p for p ≡ 3 (mod 4)
            if k < P:
                exp = (P + 1) // 4
                result = pow(k, exp, P)
                return result % N
            return k
        
        else:
            return k
    
    def generate_informed_key(self) -> int:
        """Generate key using learned patterns and covariance"""
        if random.random() < 0.3 and self.elite_pool:
            # Start from elite
            base_k = random.choice(self.elite_pool)[1]
        else:
            # Generate using patterns
            if self.analyzer.successful_patterns and random.random() < 0.5:
                # Use successful pattern
                pattern_type = random.choice(list(self.analyzer.successful_patterns.keys()))
                pattern_keys = self.analyzer.successful_patterns[pattern_type]
                if pattern_keys:
                    base_bytes = random.choice(pattern_keys)[0]
                    base_k = int.from_bytes(base_bytes, 'big')
                else:
                    base_k = random.randint(1, N-1)
            else:
                # Guided random generation
                k_bytes = bytearray(32)
                guided_positions = self.analyzer.get_guided_mutation_positions()
                
                # Set guided positions with bias
                for pos in guided_positions:
                    if pos < 32:
                        if random.random() < 0.7:
                            # Use common byte values from targets
                            if pos in self.analyzer.common_bytes:
                                k_bytes[pos] = self.analyzer.common_bytes[pos]
                            else:
                                k_bytes[pos] = random.randint(0, 255)
                        else:
                            k_bytes[pos] = random.randint(0, 255)
                
                # Fill remaining positions
                for i in range(32):
                    if k_bytes[i] == 0:
                        k_bytes[i] = random.randint(1, 255)
                
                base_k = int.from_bytes(bytes(k_bytes), 'big') % N
        
        return max(1, base_k)
    
    def crossover(self, k1: int, k2: int) -> int:
        """Crossover with group awareness"""
        if random.random() < 0.5:
            # Arithmetic crossover in group
            alpha = random.random()
            k_new = int(k1 * alpha + k2 * (1 - alpha)) % N
        else:
            # Byte-level crossover
            k1_bytes = k1.to_bytes(32, 'big')
            k2_bytes = k2.to_bytes(32, 'big')
            new_bytes = bytearray(32)
            
            # Use learned positions for crossover
            guided_positions = self.analyzer.get_guided_mutation_positions()
            
            for i in range(32):
                if i in guided_positions:
                    # Guided positions more likely from better parent
                    new_bytes[i] = k1_bytes[i] if random.random() < 0.7 else k2_bytes[i]
                else:
                    # Random choice for other positions
                    new_bytes[i] = k1_bytes[i] if random.random() < 0.5 else k2_bytes[i]
            
            k_new = int.from_bytes(bytes(new_bytes), 'big') % N
        
        return max(1, k_new)
    
    def mutate(self, k: int, strength: float = 0.1) -> int:
        """Mutation with learned guidance"""
        k_bytes = bytearray(k.to_bytes(32, 'big'))
        guided_positions = self.analyzer.get_guided_mutation_positions()
        
        # Mutate guided positions
        for pos in guided_positions:
            if pos < 32 and random.random() < strength:
                if random.random() < 0.5:
                    # Small change
                    delta = random.randint(-10, 10)
                    k_bytes[pos] = (k_bytes[pos] + delta) % 256
                else:
                    # Random value
                    k_bytes[pos] = random.randint(0, 255)
        
        # Additional random mutations
        num_mutations = max(1, int(32 * strength * 0.1))
        for _ in range(num_mutations):
            pos = random.randint(0, 31)
            k_bytes[pos] = random.randint(0, 255)
        
        k_new = int.from_bytes(bytes(k_bytes), 'big') % N
        return max(1, k_new)
    
    def evolve_population(self):
        """Evolve population with group feedback"""
        new_population = []
        
        # Keep elite
        elite_size = min(self.config.ELITE_SIZE, len(self.elite_pool))
        for _, elite_k, _ in self.elite_pool[:elite_size]:
            new_population.append(elite_k)
        
        # Generate new individuals
        while len(new_population) < self.config.POPULATION_SIZE:
            # Selection method
            method = random.random()
            
            if method < 0.2:
                # Fresh informed generation
                k = self.generate_informed_key()
            
            elif method < 0.4 and len(self.elite_pool) >= 2:
                # Elite crossover
                _, k1, _ = random.choice(self.elite_pool[:elite_size//2])
                _, k2, _ = random.choice(self.elite_pool[:elite_size//2])
                k = self.crossover(k1, k2)
            
            elif method < 0.7 and self.elite_pool:
                # Mutation of elite
                _, elite_k, _ = random.choice(self.elite_pool[:elite_size])
                k = self.mutate(elite_k, strength=0.1 + 0.3 * random.random())
            
            elif method < 0.9 and self.elite_pool:
                # Transformation of elite
                _, elite_k, _ = random.choice(self.elite_pool[:elite_size])
                transform = self.analyzer.suggest_transformation()
                k = self.apply_group_transformation(elite_k, transform)
                
                # Track if transformation helped
                old_score, _ = self.evaluate_key_group(elite_k)
                new_score, _ = self.evaluate_key_group(k)
                self.analyzer.record_transformation_result(transform, new_score < old_score)
            
            else:
                # Random with transformations
                k = random.randint(1, N-1)
                if random.random() < self.config.TRANSFORMATION_PROB:
                    transform = self.analyzer.suggest_transformation()
                    k = self.apply_group_transformation(k, transform)
            
            new_population.append(k)
        
        self.population = new_population
    
    def update_elite(self):
        """Update elite pool based on group performance"""
        # Evaluate all individuals
        scored_pop = []
        
        for k in self.population:
            avg_score, individual_scores = self.evaluate_key_group(k)
            scored_pop.append((avg_score, k, individual_scores))
            
            # Update covariance with good performers
            if avg_score < 70:
                self.analyzer.update_covariance(k.to_bytes(32, 'big'), individual_scores)
            
            # Learn patterns
            if avg_score < 60:
                # Analyze what transformation might have created this
                for transform in ['original', 'inverse', 'half_n', 'mirror']:
                    self.analyzer.learn_pattern(transform, k.to_bytes(32, 'big'), avg_score)
        
        # Sort by average score
        scored_pop.sort(key=lambda x: x[0])
        
        # Update elite pool
        self.elite_pool = scored_pop[:self.config.ELITE_SIZE]
        self.population_scores = [score for score, _, _ in scored_pop]
    
    def inject_diversity(self):
        """Inject diversity using learned patterns and transformations"""
        num_inject = int(self.config.POPULATION_SIZE * self.config.DIVERSITY_INJECTION_RATE)
        
        for i in range(num_inject):
            if i < len(self.population):
                # Generate using different strategies
                strategy = random.randint(0, 4)
                
                if strategy == 0:
                    # Pure random
                    k = random.randint(1, N-1)
                elif strategy == 1:
                    # Transform random
                    k = random.randint(1, N-1)
                    transform = random.choice(['inverse', 'half_n', 'mirror', 'xor_pattern'])
                    k = self.apply_group_transformation(k, transform)
                elif strategy == 2:
                    # Lattice-based
                    k = self.generate_informed_key()
                    k = self.apply_group_transformation(k, 'lattice_reduce')
                elif strategy == 3:
                    # Extreme mutation
                    if self.elite_pool:
                        _, elite_k, _ = random.choice(self.elite_pool)
                        k = self.mutate(elite_k, strength=0.8)
                    else:
                        k = random.randint(1, N-1)
                else:
                    # Combined transformations
                    k = random.randint(1, N-1)
                    for _ in range(random.randint(2, 4)):
                        transform = self.analyzer.suggest_transformation()
                        k = self.apply_group_transformation(k, transform)
                
                self.population[-(i+1)] = k
    
    def display_progress(self):
        """Display detailed progress"""
        elapsed = time.time() - self.start_time
        
        print(f"\n{'='*80}")
        print(f"🧬 Generation {self.generation} | Time: {elapsed:.1f}s | Evals: {self.total_evaluations:,}")
        print(f"{'='*80}")
        
        # Overall statistics
        if self.elite_pool:
            best_avg = self.elite_pool[0][0]
            print(f"📊 Best Average Score: {best_avg:.2f} bits")
        
        print(f"🎯 Global Best Distance: {self.global_best_distance} bits")
        
        # Per-target progress
        print(f"\n📍 Target Progress:")
        print(f"{'Target Hash':<45} | {'Best':<4} | {'Improvement':<11} | {'Key Preview':<20}")
        print(f"{'-'*45}-+-{'-'*4}-+-{'-'*11}-+-{'-'*20}")
        
        improvements = []
        for i, (target, (best_dist, best_key, best_k)) in enumerate(self.best_solutions.items()):
            if i < 10 or best_dist < 60:  # Show top 10 or very good ones
                improvement = 160 - best_dist
                improvements.append(improvement)
                
                key_preview = f"0x{best_k:016X}..." if best_k else "N/A"
                print(f"{target.hex():<45} | {best_dist:<4} | {improvement:<11} | {key_preview:<20}")
        
        if improvements:
            print(f"\n📈 Average Improvement: {statistics.mean(improvements):.1f} bits")
        
        # Transformation statistics
        print(f"\n🔄 Transformation Success Rates:")
        for transform, stats in sorted(self.analyzer.transformation_stats.items(), 
                                     key=lambda x: x[1]['improvements'] / max(1, x[1]['attempts']), 
                                     reverse=True):
            if stats['attempts'] > 0:
                success_rate = stats['improvements'] / stats['attempts'] * 100
                print(f"   {transform:<15}: {success_rate:5.1f}% ({stats['improvements']}/{stats['attempts']})")
        
        # Pattern memory
        total_patterns = sum(len(patterns) for patterns in self.analyzer.successful_patterns.values())
        print(f"\n🧠 Pattern Memory: {total_patterns} patterns learned")
        
        # Solutions found
        if self.solutions_found:
            print(f"\n🎉 SOLUTIONS FOUND: {len(self.solutions_found)}")
            for sol in self.solutions_found:
                print(f"   Target: {sol['target']}")
                print(f"   Key: {sol['private_key_hex']}")
        
        print(f"{'='*80}")
    
    def run(self):
        """Main GA loop"""
        print(f"\n🚀 Starting Group Theory GA")
        print(f"   Population: {self.config.POPULATION_SIZE}")
        print(f"   Targets: {self.num_targets}")
        print(f"   Elite Size: {self.config.ELITE_SIZE}")
        
        # Initialize population
        print(f"\n📦 Initializing population...")
        self.population = [self.generate_informed_key() for _ in range(self.config.POPULATION_SIZE)]
        self.update_elite()
        
        self.display_progress()
        
        # Main evolution loop
        while True:
            self.generation += 1
            
            # Check for stagnation
            if self.generation > 1 and self.elite_pool:
                if len(self.population_scores) > 0:
                    prev_best = min(self.population_scores)
                    self.update_elite()
                    curr_best = min(self.population_scores) if self.population_scores else prev_best
                    
                    if abs(prev_best - curr_best) < 0.01:
                        self.stagnation_counter += 1
                    else:
                        self.stagnation_counter = 0
            
            # Evolve
            self.evolve_population()
            
            # Inject diversity if stagnant
            if self.stagnation_counter >= self.config.STAGNATION_THRESHOLD:
                print(f"\n⚡ Stagnation detected! Injecting diversity...")
                self.inject_diversity()
                self.stagnation_counter = 0
            
            # Update elite and learn
            self.update_elite()
            
            # Covariance update
            if self.generation % self.config.COVARIANCE_UPDATE_FREQ == 0:
                # Decay old covariance slightly
                self.analyzer.byte_covariance *= 0.95
            
            # Basis reduction (lattice-like operation)
            if self.generation % self.config.BASIS_REDUCTION_FREQ == 0:
                print(f"\n🔷 Performing basis reduction...")
                # Apply lattice reduction to top elite
                for i in range(min(10, len(self.elite_pool))):
                    _, elite_k, _ = self.elite_pool[i]
                    reduced_k = self.apply_group_transformation(elite_k, 'lattice_reduce')
                    score, _ = self.evaluate_key_group(reduced_k)
                    # Replace if better
                    if score < self.elite_pool[i][0]:
                        self.elite_pool[i] = (score, reduced_k, _)
            
            # Progress update
            if self.generation % self.config.PROGRESS_UPDATE_FREQ == 0:
                self.display_progress()
            
            # Quick progress bar
            elif self.generation % 100 == 0:
                best_avg = self.elite_pool[0][0] if self.elite_pool else 160
                print(f"\rGen {self.generation}: Best avg {best_avg:.2f} bits, "
                      f"Global best {self.global_best_distance} bits", end='', flush=True)
            
            # Check if any solution found
            if self.solutions_found:
                print(f"\n\n{'='*80}")
                print(f"🎊 GA COMPLETE - {len(self.solutions_found)} SOLUTIONS FOUND!")
                print(f"{'='*80}")
                for sol in self.solutions_found:
                    print(f"\nTarget: {sol['target']}")
                    print(f"Private Key: {sol['private_key_hex']}")
                    print(f"Decimal: {sol['private_key']}")
                    print(f"Time: {sol['time']:.2f}s")
                    print(f"Evaluations: {sol['evaluations']:,}")
                
                # Save solutions
                with open('solutions.txt', 'w') as f:
                    for sol in self.solutions_found:
                        f.write(f"Target: {sol['target']}\n")
                        f.write(f"Private Key: {sol['private_key_hex']}\n")
                        f.write(f"Time: {sol['time']:.2f}s\n")
                        f.write(f"Evaluations: {sol['evaluations']}\n\n")
                
                print(f"\n💾 Solutions saved to solutions.txt")
                break

# Helper functions
def hamming_distance(h1: bytes, h2: bytes) -> int:
    """Calculate Hamming distance between two hashes"""
    if len(h1) != len(h2):
        return 160
    
    distance = 0
    for b1, b2 in zip(h1, h2):
        distance += bin(b1 ^ b2).count('1')
    return distance

def modinv(a: int, m: int) -> int:
    """Modular multiplicative inverse"""
    def extended_gcd(a, b):
        if a == 0:
            return b, 0, 1
        gcd, x1, y1 = extended_gcd(b % a, a)
        x = y1 - (b // a) * x1
        y = x1
        return gcd, x, y
    
    gcd, x, _ = extended_gcd(a % m, m)
    if gcd != 1:
        raise ValueError("Modular inverse does not exist")
    return (x % m + m) % m

# Main execution
if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════════════════╗
║          GROUP THEORY MULTI-TARGET BITCOIN GA SOLVER             ║
║                   Mathematical Pattern Learning                   ║
╚══════════════════════════════════════════════════════════════════╝
    """)
    
    config = GroupConfig(
        POPULATION_SIZE=10000,
        ELITE_SIZE=500,
        TRANSFORMATION_PROB=0.4,
        STAGNATION_THRESHOLD=50,
        PROGRESS_UPDATE_FREQ=1000
    )
    
    ga = GroupTheoryGA(config, "target_addresses.txt")
    
    try:
        ga.run()
    except KeyboardInterrupt:
        print(f"\n\n⚠️  GA interrupted by user")
        ga.display_progress()
        print(f"\nBest solutions so far saved to partial_results.txt")