#!/usr/bin/env python3
"""
Multi-Target secp256k1 GA Test - Tests for emergent lattice/spiral patterns
when optimizing against multiple targets simultaneously
"""

import time
import random
import math
import hashlib
import struct
from typing import List, Tuple, Callable, Optional, Dict, Set
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor
import threading
from collections import deque, defaultdict
import copy
import statistics
import numpy as np
from ecdsa import SECP256k1, SigningKey
from Crypto.Hash import RIPEMD160

# Import visualization libraries if available
HAS_SKLEARN = False
HAS_MATPLOTLIB = False
HAS_UMAP = False

try:
    from sklearn.decomposition import PCA
    from sklearn.manifold import TSNE
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle
    from matplotlib.collections import LineCollection
    HAS_SKLEARN = True
    HAS_MATPLOTLIB = True
    print("✅ Using scikit-learn for dimensionality reduction")
except ImportError:
    print("❌ scikit-learn not found, topology analysis unavailable")

try:
    import umap
    HAS_UMAP = True
    print("✅ Using UMAP for manifold learning")
except ImportError:
    print("❌ UMAP not found")

try:
    import coincurve
    HAS_COINCURVE = True
    print("✅ Using fast coincurve for secp256k1")
except ImportError:
    HAS_COINCURVE = False
    print("❌ coincurve not found, using ecdsa")

@dataclass
class MultiTargetConfig:
    """Configuration for multi-target GA with lattice/spiral detection"""
    NUM_TARGETS: int = 10                    # Number of simultaneous targets
    K_POOL: int = 10000                      # Larger population for multi-target
    ELITE_SIZE_PER_TARGET: int = 40          # Elite keys per target
    
    # Multi-target specific
    CROSS_TARGET_LEARNING: bool = True       # Learn from success on other targets
    SHARED_ELITE_POOL: bool = True          # Share elites across targets
    LATTICE_DETECTION: bool = True          # Detect lattice/spiral patterns
    PATTERN_INJECTION: bool = True          # Inject keys based on detected patterns
    
    # Feedback loop parameters
    FEEDBACK_STRENGTH: float = 0.3          # How much targets influence each other
    RESONANCE_THRESHOLD: float = 0.7        # Threshold for pattern resonance
    SPIRAL_DETECTION_FREQ: int = 5          # Check for spirals every N rounds
    
    # Standard GA parameters
    MUTATION_STRENGTH: float = 0.6
    MUTATION_DECAY: float = 0.97
    MAX_ROUNDS: int = 30                    # More rounds for pattern emergence
    
    # Adaptive parameters
    INITIAL_ACTIVE_BYTES: int = 1
    POSITION_LEARNING_RATE: float = 0.08
    
    # Visualization
    SAVE_INTERMEDIATE_PLOTS: bool = True    # Save plots during evolution
    PLOT_FREQUENCY: int = 5                 # Plot every N rounds

class CryptoOps:
    """Crypto operations for secp256k1"""
    def __init__(self):
        self.curve = SECP256k1
        self.key_size = 32
        self.use_coincurve = HAS_COINCURVE
        self.n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
        
    def scalar_mult_curve(self, private_key: bytes) -> bytes:
        if len(private_key) != self.key_size:
            raise ValueError(f"Private key must be {self.key_size} bytes")
        
        try:
            if self.use_coincurve:
                privkey = coincurve.PrivateKey(private_key)
                return privkey.public_key.format(compressed=True)
            else:
                priv_int = int.from_bytes(private_key, 'big')
                if priv_int == 0 or priv_int >= self.curve.order:
                    priv_int = priv_int % (self.curve.order - 1) + 1
                    private_key = priv_int.to_bytes(self.key_size, 'big')
                
                sk = SigningKey.from_string(private_key, curve=self.curve)
                vk = sk.verifying_key
                point = vk.pubkey.point
                
                x = point.x()
                y = point.y()
                prefix = 0x02 if (y % 2 == 0) else 0x03
                x_bytes = x.to_bytes(32, 'big')
                return bytes([prefix]) + x_bytes
        except Exception:
            return b'\x02' + b'\x00' * 32
    
    def hash160(self, data: bytes) -> bytes:
        sha256_hash = hashlib.sha256(data).digest()
        h = RIPEMD160.new()
        h.update(sha256_hash)
        return h.digest()
    
    def private_key_to_hash160(self, private_key: bytes) -> bytes:
        pubkey = self.scalar_mult_curve(private_key)
        return self.hash160(pubkey)

def hamming_distance_160(h1: bytes, h2: bytes) -> int:
    if len(h1) != 20 or len(h2) != 20:
        return 160
    distance = 0
    for i in range(20):
        xor_byte = h1[i] ^ h2[i]
        distance += bin(xor_byte).count('1')
    return distance

class MultiTargetTracker:
    """Tracks performance across multiple targets"""
    def __init__(self, num_targets: int):
        self.num_targets = num_targets
        self.target_scores = [defaultdict(lambda: 160) for _ in range(num_targets)]  # key -> score per target
        self.cross_target_patterns = defaultdict(list)  # key -> list of (target_id, score)
        self.resonant_keys = set()  # Keys that work well for multiple targets
        self.pattern_history = []
        self.lock = threading.RLock()
    
    def update_score(self, key: bytes, target_id: int, score: int):
        """Update score for a key on a specific target"""
        with self.lock:
            key_hex = key.hex()
            old_score = self.target_scores[target_id][key_hex]
            self.target_scores[target_id][key_hex] = score
            
            # Track cross-target patterns
            self.cross_target_patterns[key_hex].append((target_id, score))
            
            # Check for resonance (works well on multiple targets)
            good_targets = sum(1 for i in range(self.num_targets) 
                             if self.target_scores[i][key_hex] < 80)
            if good_targets >= 2:
                self.resonant_keys.add(key_hex)
    
    def get_resonant_keys(self) -> List[bytes]:
        """Get keys that resonate across multiple targets"""
        with self.lock:
            return [bytes.fromhex(k) for k in self.resonant_keys]
    
    def get_cross_target_score(self, key: bytes) -> float:
        """Get a combined score across all targets"""
        with self.lock:
            key_hex = key.hex()
            scores = [self.target_scores[i][key_hex] for i in range(self.num_targets)]
            # Use harmonic mean to favor keys that work well on multiple targets
            valid_scores = [s for s in scores if s < 160]
            if not valid_scores:
                return 160.0
            return len(valid_scores) / sum(1/s for s in valid_scores)

class LatticeDetector:
    """Detects lattice and spiral patterns in key evolution"""
    def __init__(self, config: MultiTargetConfig):
        self.config = config
        self.trajectory_history = []  # List of key positions over time
        self.pattern_metrics = {
            'linearity': [],
            'cyclicity': [],
            'branching': [],
            'convergence': []
        }
        
    def add_snapshot(self, elite_keys: List[bytes], round_num: int):
        """Add current elite keys as a snapshot"""
        if len(elite_keys) < 10:
            return
        
        # Convert keys to numerical representation
        key_matrix = np.array([[int(b) for b in key] for key in elite_keys[:50]])
        
        # Store centroid and spread
        centroid = np.mean(key_matrix, axis=0)
        spread = np.std(key_matrix, axis=0)
        
        self.trajectory_history.append({
            'round': round_num,
            'centroid': centroid,
            'spread': spread,
            'keys': elite_keys[:50]
        })
        
        # Analyze patterns every few rounds
        if len(self.trajectory_history) >= 3:
            self._analyze_patterns()
    
    def _analyze_patterns(self):
        """Analyze trajectory for lattice/spiral patterns"""
        if len(self.trajectory_history) < 3:
            return
        
        # Extract centroid trajectory
        centroids = np.array([h['centroid'] for h in self.trajectory_history[-10:]])
        
        # 1. Linearity - are we moving in a straight line?
        if len(centroids) >= 3:
            # Calculate angles between consecutive movements
            vectors = centroids[1:] - centroids[:-1]
            angles = []
            for i in range(len(vectors) - 1):
                v1, v2 = vectors[i], vectors[i+1]
                cos_angle = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-8)
                angles.append(np.arccos(np.clip(cos_angle, -1, 1)))
            
            linearity = 1.0 - np.std(angles) if angles else 0
            self.pattern_metrics['linearity'].append(linearity)
        
        # 2. Cyclicity - are we moving in circles/spirals?
        if len(centroids) >= 4:
            # Check if trajectory curves back
            start_to_end = np.linalg.norm(centroids[-1] - centroids[0])
            path_length = sum(np.linalg.norm(centroids[i+1] - centroids[i]) 
                            for i in range(len(centroids)-1))
            cyclicity = 1.0 - (start_to_end / (path_length + 1e-8))
            self.pattern_metrics['cyclicity'].append(cyclicity)
        
        # 3. Branching - are elites spreading out?
        spreads = [h['spread'].mean() for h in self.trajectory_history[-5:]]
        if len(spreads) >= 2:
            branching = (spreads[-1] - spreads[0]) / (spreads[0] + 1e-8)
            self.pattern_metrics['branching'].append(branching)
    
    def get_pattern_type(self) -> str:
        """Determine the dominant pattern type"""
        if not all(self.pattern_metrics.values()):
            return "emerging"
        
        avg_linearity = np.mean(self.pattern_metrics['linearity'][-5:])
        avg_cyclicity = np.mean(self.pattern_metrics['cyclicity'][-5:])
        avg_branching = np.mean(self.pattern_metrics['branching'][-5:])
        
        if avg_cyclicity > 0.6 and avg_branching > 0:
            return "spiral"
        elif avg_cyclicity > 0.6:
            return "circular"
        elif avg_linearity > 0.7 and abs(avg_branching) > 0.1:
            return "lattice"
        elif avg_linearity > 0.7:
            return "linear"
        else:
            return "chaotic"

class MultiTargetEngine:
    """Multi-target GA engine with pattern detection"""
    
    def __init__(self, config: MultiTargetConfig):
        self.config = config
        self.crypto = CryptoOps()
        self.tracker = MultiTargetTracker(config.NUM_TARGETS)
        self.detector = LatticeDetector(config)
        
        # Storage for each target
        self.targets = []  # List of target hashes
        self.true_keys = []  # List of true private keys
        self.elite_pools = [[] for _ in range(config.NUM_TARGETS)]  # Elite keys per target
        self.best_keys = [None for _ in range(config.NUM_TARGETS)]  # Best key per target
        self.best_scores = [160 for _ in range(config.NUM_TARGETS)]  # Best score per target
        
        # Shared population
        self.population = []
        self.population_scores = []  # List of score vectors (one per target)
        
        # Pattern tracking
        self.pattern_evolution = []
        self.visualization_data = []
        
    def generate_targets(self) -> List[Tuple[bytes, bytes]]:
        """Generate multiple target hashes with known private keys"""
        import secrets
        targets = []
        
        for i in range(self.config.NUM_TARGETS):
            # Generate valid private key
            max_key = self.crypto.n - 1
            private_key_int = secrets.randbelow(max_key) + 1
            private_key = private_key_int.to_bytes(32, 'big')
            
            # Generate target hash
            target_hash = self.crypto.private_key_to_hash160(private_key)
            targets.append((target_hash, private_key))
            
        return targets
    
    def score_key_multi(self, private_key: bytes) -> List[int]:
        """Score a key against all targets"""
        scores = []
        hash160 = self.crypto.private_key_to_hash160(private_key)
        
        for i, target_hash in enumerate(self.targets):
            score = hamming_distance_160(hash160, target_hash)
            scores.append(score)
            
            # Update tracker
            self.tracker.update_score(private_key, i, score)
            
            # Update best if needed
            if score < self.best_scores[i]:
                self.best_scores[i] = score
                self.best_keys[i] = private_key
        
        return scores
    
    def cross_target_mutate(self, key: bytes, strength: float) -> bytes:
        """Mutate with cross-target feedback"""
        key_int = int.from_bytes(key, 'big')
        
        # Get cross-target performance
        cross_score = self.tracker.get_cross_target_score(key)
        
        # If key resonates across targets, use smaller mutations
        if key.hex() in self.tracker.resonant_keys:
            strength *= 0.5
        
        # Standard mutations
        if random.random() < strength:
            # Bit flip
            bit_pos = random.randint(0, 255)
            key_int ^= (1 << bit_pos)
        
        if random.random() < strength:
            # Small arithmetic change
            delta = random.randint(-1000, 1000)
            key_int = (key_int + delta) % self.crypto.n
        
        # Cross-target inspired mutation
        if random.random() < self.config.FEEDBACK_STRENGTH:
            # Mix with a resonant key
            resonant_keys = self.tracker.get_resonant_keys()
            if resonant_keys:
                other_key = random.choice(resonant_keys)
                other_int = int.from_bytes(other_key, 'big')
                # Blend the keys
                key_int = (key_int + other_int) // 2
        
        return key_int.to_bytes(32, 'big')
    
    def lattice_guided_generation(self) -> bytes:
        """Generate new keys based on detected patterns"""
        pattern_type = self.detector.get_pattern_type()
        
        if pattern_type == "spiral" and len(self.detector.trajectory_history) >= 3:
            # Generate along the spiral trajectory
            recent = self.detector.trajectory_history[-3:]
            centroids = [h['centroid'] for h in recent]
            
            # Extrapolate next position
            if len(centroids) >= 2:
                direction = centroids[-1] - centroids[-2]
                next_pos = centroids[-1] + direction * random.uniform(0.8, 1.2)
                
                # Convert back to key
                key_bytes = np.clip(next_pos[:32], 0, 255).astype(np.uint8)
                return bytes(key_bytes)
        
        elif pattern_type == "lattice":
            # Generate at lattice intersection points
            if self.elite_pools[0] and self.elite_pools[1]:
                # Take two elites from different targets
                key1 = random.choice(self.elite_pools[0])
                key2 = random.choice(self.elite_pools[1])
                
                # Create lattice point
                int1 = int.from_bytes(key1, 'big')
                int2 = int.from_bytes(key2, 'big')
                
                # Various lattice operations
                if random.random() < 0.5:
                    # Midpoint
                    result = (int1 + int2) // 2
                else:
                    # Geometric mean approximation
                    result = int(math.sqrt(int1 * int2)) % self.crypto.n
                
                return result.to_bytes(32, 'big')
        
        # Default: standard generation
        return random.randint(1, self.crypto.n - 1).to_bytes(32, 'big')
    
    def update_elite_pools(self):
        """Update elite pools for each target"""
        # Group population by performance on each target
        for target_id in range(self.config.NUM_TARGETS):
            # Get scores for this target
            target_scores = [(self.population[i], self.population_scores[i][target_id]) 
                           for i in range(len(self.population))]
            
            # Sort by score
            target_scores.sort(key=lambda x: x[1])
            
            # Take top elites
            self.elite_pools[target_id] = [key for key, score in 
                                          target_scores[:self.config.ELITE_SIZE_PER_TARGET]]
    
    def visualize_evolution(self, round_num: int):
        """Create visualization of multi-target evolution"""
        if not HAS_MATPLOTLIB or not HAS_SKLEARN:
            return
        
        try:
            # Collect all elite keys
            all_elites = []
            elite_labels = []
            elite_colors = []
            
            # Add elites from each target with different colors
            colors = plt.cm.tab10(np.linspace(0, 1, self.config.NUM_TARGETS))
            
            for target_id in range(self.config.NUM_TARGETS):
                for key in self.elite_pools[target_id][:20]:  # Top 20 per target
                    all_elites.append(key)
                    elite_labels.append(f"T{target_id}")
                    elite_colors.append(colors[target_id])
            
            if len(all_elites) < 10:
                return
            
            # Convert to matrix
            key_matrix = np.array([[int(b) for b in key] for key in all_elites])
            
            # PCA projection
            pca = PCA(n_components=2)
            coords = pca.fit_transform(key_matrix)
            
            # Create figure
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
            
            # Plot 1: Elite distribution
            for target_id in range(self.config.NUM_TARGETS):
                mask = [label == f"T{target_id}" for label in elite_labels]
                target_coords = coords[mask]
                if len(target_coords) > 0:
                    ax1.scatter(target_coords[:, 0], target_coords[:, 1], 
                              c=[colors[target_id]], label=f"Target {target_id}", 
                              alpha=0.6, s=50)
            
            # Add resonant keys
            resonant_keys = self.tracker.get_resonant_keys()
            if resonant_keys:
                resonant_matrix = np.array([[int(b) for b in key] for key in resonant_keys[:20]])
                resonant_coords = pca.transform(resonant_matrix)
                ax1.scatter(resonant_coords[:, 0], resonant_coords[:, 1], 
                          c='red', marker='*', s=200, label='Resonant', 
                          edgecolor='black', linewidth=2)
            
            ax1.set_title(f'Multi-Target Elite Distribution (Round {round_num})')
            ax1.set_xlabel(f'PC1 ({pca.explained_variance_ratio_[0]:.1%})')
            ax1.set_ylabel(f'PC2 ({pca.explained_variance_ratio_[1]:.1%})')
            ax1.legend()
            
            # Plot 2: Pattern trajectory
            if len(self.detector.trajectory_history) >= 3:
                centroids = np.array([h['centroid'][:2] for h in self.detector.trajectory_history])
                ax2.plot(centroids[:, 0], centroids[:, 1], 'b-', alpha=0.5, linewidth=2)
                ax2.scatter(centroids[:, 0], centroids[:, 1], c=range(len(centroids)), 
                          cmap='viridis', s=100, edgecolor='black')
                
                # Add pattern type
                pattern_type = self.detector.get_pattern_type()
                ax2.set_title(f'Evolution Trajectory - Pattern: {pattern_type.upper()}')
                ax2.set_xlabel('Dimension 1')
                ax2.set_ylabel('Dimension 2')
            
            plt.tight_layout()
            
            # Save plot
            import os
            os.makedirs('multi_target_plots', exist_ok=True)
            plt.savefig(f'multi_target_plots/evolution_round_{round_num:03d}.png', dpi=150)
            plt.close()
            
            # Store visualization data
            self.visualization_data.append({
                'round': round_num,
                'pattern_type': self.detector.get_pattern_type(),
                'num_resonant': len(resonant_keys),
                'elite_spread': np.std(coords)
            })
            
        except Exception as e:
            print(f"Visualization error: {e}")
    
    def run_optimization(self, targets: List[Tuple[bytes, bytes]]) -> dict:
        """Run multi-target optimization"""
        start_time = time.time()
        
        # Store targets and true keys
        self.targets = [t[0] for t in targets]
        self.true_keys = [t[1] for t in targets]
        
        print(f"\n🎯 Initializing population of {self.config.K_POOL} keys...")
        print(f"🎯 Optimizing against {self.config.NUM_TARGETS} targets simultaneously")
        
        # Initialize population
        for _ in range(self.config.K_POOL):
            key = random.randint(1, self.crypto.n - 1).to_bytes(32, 'big')
            scores = self.score_key_multi(key)
            self.population.append(key)
            self.population_scores.append(scores)
        
        self.update_elite_pools()
        
        print(f"\n📊 Initial best scores per target:")
        for i in range(self.config.NUM_TARGETS):
            print(f"   Target {i}: {self.best_scores[i]} bits")
        
        # Main evolution loop
        for round_num in range(self.config.MAX_ROUNDS):
            round_start = time.time()
            
            # Show progress
            if round_num % 5 == 0:
                print(f"\n🔄 Round {round_num}/{self.config.MAX_ROUNDS}")
                avg_best = sum(self.best_scores) / len(self.best_scores)
                print(f"   Average best: {avg_best:.1f} bits")
                print(f"   Pattern: {self.detector.get_pattern_type()}")
                print(f"   Resonant keys: {len(self.tracker.get_resonant_keys())}")
            
            # Evolve population
            new_population = []
            new_scores = []
            
            for i in range(len(self.population)):
                base_key = self.population[i]
                
                # Different evolution strategies
                if random.random() < 0.3:
                    # Cross-target mutation
                    candidate = self.cross_target_mutate(base_key, 0.5)
                elif random.random() < 0.2 and round_num > 5:
                    # Pattern-guided generation
                    candidate = self.lattice_guided_generation()
                elif random.random() < 0.3:
                    # Elite crossover (from random target)
                    target_id = random.randint(0, self.config.NUM_TARGETS - 1)
                    if self.elite_pools[target_id]:
                        elite = random.choice(self.elite_pools[target_id])
                        # Crossover
                        mask = random.getrandbits(256)
                        candidate_int = (int.from_bytes(base_key, 'big') & mask) | \
                                      (int.from_bytes(elite, 'big') & ~mask)
                        candidate = candidate_int.to_bytes(32, 'big')
                    else:
                        candidate = base_key
                else:
                    # Standard mutation
                    candidate = self.cross_target_mutate(base_key, 0.3)
                
                # Evaluate
                scores = self.score_key_multi(candidate)
                
                # Keep if better on any target
                if any(scores[j] < self.population_scores[i][j] 
                      for j in range(self.config.NUM_TARGETS)):
                    new_population.append(candidate)
                    new_scores.append(scores)
                else:
                    new_population.append(base_key)
                    new_scores.append(self.population_scores[i])
            
            self.population = new_population
            self.population_scores = new_scores
            
            # Update elite pools
            self.update_elite_pools()
            
            # Add snapshot for pattern detection
            all_elites = []
            for pool in self.elite_pools:
                all_elites.extend(pool[:10])
            self.detector.add_snapshot(all_elites, round_num)
            
            # Inject pattern-based keys
            if self.config.PATTERN_INJECTION and round_num % 3 == 0:
                num_inject = int(0.1 * len(self.population))
                for _ in range(num_inject):
                    pattern_key = self.lattice_guided_generation()
                    idx = random.randint(0, len(self.population) - 1)
                    self.population[idx] = pattern_key
                    self.population_scores[idx] = self.score_key_multi(pattern_key)
            
            # Visualize if enabled
            if self.config.SAVE_INTERMEDIATE_PLOTS and round_num % self.config.PLOT_FREQUENCY == 0:
                self.visualize_evolution(round_num)
            
            # Check for convergence
            if all(score < 40 for score in self.best_scores):
                print(f"\n✅ All targets reached < 40 bits at round {round_num}")
                break
        
        total_time = time.time() - start_time
        
        # Compile results
        results = {
            'config': self.config,
            'num_targets': self.config.NUM_TARGETS,
            'rounds_completed': round_num + 1,
            'total_time': total_time,
            'pattern_type': self.detector.get_pattern_type(),
            'pattern_metrics': self.detector.pattern_metrics,
            'num_resonant_keys': len(self.tracker.get_resonant_keys()),
            'targets': []
        }
        
        # Add per-target results
        for i in range(self.config.NUM_TARGETS):
            target_result = {
                'target_id': i,
                'target_hash': self.targets[i].hex(),
                'true_key': self.true_keys[i].hex(),
                'best_score': self.best_scores[i],
                'best_key': self.best_keys[i].hex() if self.best_keys[i] else None,
                'elite_keys': [key.hex() for key in self.elite_pools[i][:10]]  # Top 10 elites
            }
            results['targets'].append(target_result)
        
        # Add visualization data
        results['visualization_data'] = self.visualization_data
        
        return results

def analyze_multi_target_results(results: dict):
    """Analyze and display multi-target results with pattern detection"""
    print("\n" + "="*70)
    print("🔬 MULTI-TARGET GA RESULTS ANALYSIS")
    print("="*70)
    
    print(f"\n📊 Overall Statistics:")
    print(f"   Targets: {results['num_targets']}")
    print(f"   Rounds: {results['rounds_completed']}")
    print(f"   Time: {results['total_time']:.1f}s")
    print(f"   Pattern Type: {results['pattern_type'].upper()}")
    print(f"   Resonant Keys: {results['num_resonant_keys']}")
    
    # Pattern metrics
    if results['pattern_metrics']:
        print(f"\n📈 Pattern Metrics:")
        for metric, values in results['pattern_metrics'].items():
            if values:
                avg_val = sum(values[-5:]) / min(5, len(values))
                print(f"   {metric.capitalize()}: {avg_val:.3f}")
    
    # Per-target analysis
    print(f"\n🎯 Per-Target Results:")
    print(f"{'Target':<8} {'Best Score':<12} {'Distance to True':<20} {'Elite Convergence':<20}")
    print("-" * 70)
    
    crypto = CryptoOps()
    
    for target in results['targets']:
        target_id = target['target_id']
        best_score = target['best_score']
        
        # Calculate distance to true key
        if target['best_key']:
            best_key = bytes.fromhex(target['best_key'])
            true_key = bytes.fromhex(target['true_key'])
            
            best_int = int.from_bytes(best_key, 'big')
            true_int = int.from_bytes(true_key, 'big')
            
            bit_distance = bin(best_int ^ true_int).count('1')
            
            # Check elite convergence
            elite_distances = []
            for elite_hex in target['elite_keys'][:5]:
                elite_key = bytes.fromhex(elite_hex)
                elite_int = int.from_bytes(elite_key, 'big')
                elite_dist = bin(elite_int ^ true_int).count('1')
                elite_distances.append(elite_dist)
            
            avg_elite_dist = sum(elite_distances) / len(elite_distances) if elite_distances else 256
            
            print(f"T{target_id:<7} {best_score:<12} {bit_distance:<20} {avg_elite_dist:<20.1f}")
    
    # Emergent patterns analysis
    print(f"\n🌀 Emergent Pattern Analysis:")
    
    if results['pattern_type'] == 'spiral':
        print("   ✅ SPIRAL PATTERN DETECTED!")
        print("   → Keys are evolving in a spiral trajectory through the search space")
        print("   → This suggests targets are related by a rotational transformation")
    elif results['pattern_type'] == 'lattice':
        print("   ✅ LATTICE PATTERN DETECTED!")
        print("   → Keys form a grid-like structure in the search space")
        print("   → Targets appear to be at regular intervals in key space")
    elif results['pattern_type'] == 'circular':
        print("   ✅ CIRCULAR PATTERN DETECTED!")
        print("   → Evolution follows closed loops in the search space")
        print("   → Possible cyclic relationship between targets")
    elif results['pattern_type'] == 'linear':
        print("   ✅ LINEAR PATTERN DETECTED!")
        print("   → Keys evolve along a dominant direction")
        print("   → Targets may be linearly related in key space")
    else:
        print("   ❓ CHAOTIC/EMERGING PATTERN")
        print("   → No clear geometric pattern detected yet")
    
    # Visualization summary
    if results['visualization_data']:
        print(f"\n📊 Evolution Summary:")
        first = results['visualization_data'][0]
        last = results['visualization_data'][-1]
        
        print(f"   Initial elite spread: {first['elite_spread']:.3f}")
        print(f"   Final elite spread: {last['elite_spread']:.3f}")
        print(f"   Spread change: {(last['elite_spread'] - first['elite_spread']) / first['elite_spread'] * 100:+.1f}%")
    
    print("\n" + "="*70)

def run_multi_target_test():
    """Run multi-target GA test with pattern detection"""
    print("🔥 MULTI-TARGET SECP256K1 GA TEST")
    print("="*70)
    print("🧪 Testing for emergent lattice/spiral patterns")
    print("🎯 Optimizing against 10 targets simultaneously")
    print("🌀 Pattern detection enabled")
    print("="*70)
    
    config = MultiTargetConfig()
    engine = MultiTargetEngine(config)
    
    # Generate targets
    print("\n🎲 Generating 10 target hashes...")
    targets = engine.generate_targets()
    
    # Run optimization
    results = engine.run_optimization(targets)
    
    # Analyze results
    analyze_multi_target_results(results)
    
    # Final pattern interpretation
    print("\n💡 INTERPRETATION:")
    if results['num_resonant_keys'] > 50:
        print("✅ Strong cross-target resonance detected!")
        print("   Multiple keys work well across different targets")
        print("   This suggests hidden relationships between the targets")
    
    if results['pattern_type'] in ['spiral', 'lattice']:
        print(f"\n✅ Clear {results['pattern_type'].upper()} structure emerged!")
        print("   The GA discovered geometric relationships in the key space")
        print("   This could be exploited for more efficient search strategies")
    
    return results

if __name__ == "__main__":
    results = run_multi_target_test()
    print("\n🔬 TEST COMPLETE")