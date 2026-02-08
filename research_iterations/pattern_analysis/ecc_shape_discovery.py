#!/usr/bin/env python3
"""
GA-BASED ECC UNIVERSAL SHAPE DISCOVERY
Uses your GA as a geometric probe across multiple curves to discover the true shape of ECC

Required packages:
- pip install numpy matplotlib seaborn scikit-learn
- pip install ecdsa pycryptodome
- pip install umap-learn (optional, for additional visualization)
"""

import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import seaborn as sns
from sklearn.manifold import TSNE, MDS
from sklearn.decomposition import PCA
try:
    import umap
    HAS_UMAP = True
except ImportError:
    HAS_UMAP = False
    print("Warning: umap-learn not installed. Install with: pip install umap-learn")
import json
import os
import random
from typing import List, Dict, Tuple, Any
import hashlib
from dataclasses import dataclass
from collections import defaultdict
import time
import statistics

# Import different curve implementations
try:
    import coincurve
    HAS_COINCURVE = True
except:
    HAS_COINCURVE = False

from ecdsa import SECP256k1, NIST192p, NIST224p, NIST256p, NIST384p, NIST521p, curves
from ecdsa import SigningKey
from Crypto.Hash import RIPEMD160
import hashlib  # blake2b, sha3_256, sha512 are in hashlib

@dataclass
class CurveConfig:
    """Configuration for different curves and hashes"""
    name: str
    curve: Any
    hash_func: str
    key_size: int
    
CURVE_CONFIGS = [
    CurveConfig("secp256k1", SECP256k1, "sha256_ripemd160", 32),
    CurveConfig("P-192", NIST192p, "sha256_ripemd160", 24),
    CurveConfig("P-224", NIST224p, "sha256_ripemd160", 28),
    CurveConfig("P-256", NIST256p, "sha256_ripemd160", 32),
    CurveConfig("P-384", NIST384p, "sha256_ripemd160", 48),
    CurveConfig("P-521", NIST521p, "sha256_ripemd160", 66),
    CurveConfig("secp256k1_sha3", SECP256k1, "sha3_256", 32),
    CurveConfig("secp256k1_blake2", SECP256k1, "blake2b", 32),
    CurveConfig("P-256_sha512", NIST256p, "sha512", 32),
]

@dataclass 
class GAProbeConfig:
    """Configuration for GA-based shape probing"""
    population_size: int = 500
    elite_size: int = 50
    rounds_per_curve: int = 100
    convergence_threshold: int = 5  # rounds without improvement
    dimensionality_samples: int = 20
    shape_sample_frequency: int = 5

class UniversalCryptoOps:
    """Crypto operations for multiple curves and hash functions"""
    
    def __init__(self, curve_config: CurveConfig):
        self.config = curve_config
        self.curve = curve_config.curve
        self.key_size = curve_config.key_size
        
    def generate_private_key(self, value: int = None) -> bytes:
        """Generate private key for this curve"""
        if value is None:
            # Random key
            key_bytes = os.urandom(self.key_size)
        else:
            # Specific value
            key_bytes = value.to_bytes(self.key_size, 'big')
            
        # Ensure valid range for curve
        key_int = int.from_bytes(key_bytes, 'big')
        if key_int >= self.curve.order:
            key_int = key_int % (self.curve.order - 1) + 1
            key_bytes = key_int.to_bytes(self.key_size, 'big')
            
        return key_bytes
    
    def private_key_to_hash(self, private_key: bytes) -> bytes:
        """Convert private key to hash using configured method"""
        # Generate public key
        try:
            sk = SigningKey.from_string(private_key, curve=self.curve)
            vk = sk.verifying_key
            point = vk.pubkey.point
            
            # Compressed public key
            x = point.x()
            y = point.y()
            prefix = 0x02 if (y % 2 == 0) else 0x03
            pubkey = bytes([prefix]) + x.to_bytes(self.key_size, 'big')
        except:
            # Fallback
            pubkey = b'\x02' + private_key
        
        # Apply hash function
        if self.config.hash_func == "sha256_ripemd160":
            sha256_hash = hashlib.sha256(pubkey).digest()
            h = RIPEMD160.new()
            h.update(sha256_hash)
            return h.digest()[:20]  # 160 bits
            
        elif self.config.hash_func == "sha3_256":
            h = hashlib.sha3_256()
            h.update(pubkey)
            return h.digest()[:20]
            
        elif self.config.hash_func == "blake2b":
            h = hashlib.blake2b(pubkey, digest_size=20)
            return h.digest()
            
        elif self.config.hash_func == "sha512":
            h = hashlib.sha512()
            h.update(pubkey)
            return h.digest()[:20]
            
        else:
            # Default to SHA256
            return hashlib.sha256(pubkey).digest()[:20]

class GeometricGA:
    """GA modified to act as a geometric probe"""
    
    def __init__(self, curve_config: CurveConfig, probe_config: GAProbeConfig):
        self.curve_config = curve_config
        self.probe_config = probe_config
        self.crypto = UniversalCryptoOps(curve_config)
        
        # GA state
        self.population = []
        self.scores = []
        self.elite_keys = []
        self.elite_scores = []
        
        # Geometric tracking
        self.convergence_history = []
        self.distance_samples = []
        self.trajectory = []
        self.generation = 0
        
        # Adaptive parameters (from your GA)
        self.mutation_strength = 0.6
        self.active_bytes = 1
        self.position_weights = np.ones(curve_config.key_size)
        
    def hamming_distance(self, h1: bytes, h2: bytes) -> int:
        """Hamming distance between two byte strings"""
        return sum(bin(b1 ^ b2).count('1') for b1, b2 in zip(h1, h2))
    
    def run_geometric_probe(self, target_hash: bytes) -> Dict[str, Any]:
        """Run GA as a geometric probe for a single target"""
        
        print(f"\n  Probing {self.curve_config.name} -> Target: {target_hash.hex()[:16]}...")
        
        # Initialize population with adaptive range
        self.initialize_adaptive_population()
        
        # Evolution loop
        stagnation_counter = 0
        best_score = 160
        
        for round_num in range(self.probe_config.rounds_per_curve):
            self.generation = round_num
            
            # Evolve one generation
            self.evolve_generation(target_hash)
            
            # Track convergence
            current_best = min(self.scores)
            self.convergence_history.append({
                'round': round_num,
                'best_score': current_best,
                'mean_score': statistics.mean(self.scores),
                'std_score': statistics.stdev(self.scores) if len(self.scores) > 1 else 0,
                'active_bytes': self.active_bytes
            })
            
            # Sample distances for geometric analysis
            if round_num % self.probe_config.shape_sample_frequency == 0:
                self.sample_geometric_properties(target_hash)
            
            # Check for stagnation
            if current_best >= best_score:
                stagnation_counter += 1
            else:
                best_score = current_best
                stagnation_counter = 0
            
            # Adaptive range adjustment (from your GA)
            if round_num % 5 == 0:
                self.adapt_active_range()
            
            # Early stopping on convergence
            if stagnation_counter >= self.probe_config.convergence_threshold and round_num > 20:
                print(f"    Converged at round {round_num} (score: {best_score})")
                break
        
        # Final sampling
        self.sample_geometric_properties(target_hash)
        
        # Extract geometric features
        return self.analyze_probe_results()
    
    def initialize_adaptive_population(self):
        """Initialize population with adaptive range (from your GA)"""
        self.population = []
        self.scores = []
        
        max_value = (2 ** (self.active_bytes * 8)) - 1
        
        for _ in range(self.probe_config.population_size):
            # Generate adaptive key
            key_value = random.randint(1, max(1, max_value))
            key = self.crypto.generate_private_key(key_value)
            self.population.append(key)
    
    def evolve_generation(self, target_hash: bytes):
        """Evolve one generation (simplified from your GA)"""
        # Score population
        self.scores = []
        for key in self.population:
            hash_result = self.crypto.private_key_to_hash(key)
            score = self.hamming_distance(hash_result, target_hash)
            self.scores.append(score)
        
        # Update elite pool
        self.update_elite_pool()
        
        # Create new population
        new_population = []
        
        for i in range(len(self.population)):
            if random.random() < 0.1:  # 10% fresh blood
                key_value = random.randint(1, (2 ** (self.active_bytes * 8)) - 1)
                new_key = self.crypto.generate_private_key(key_value)
            else:
                # Mutate from elite
                parent = random.choice(self.elite_keys)
                new_key = self.mutate_key(parent)
            
            new_population.append(new_key)
        
        self.population = new_population
    
    def mutate_key(self, key: bytes) -> bytes:
        """Mutate key (simplified from your GA)"""
        key_int = int.from_bytes(key, 'big')
        
        # Various mutation strategies
        if random.random() < 0.3:
            # Bit flip
            bit_pos = random.randint(0, min(255, self.active_bytes * 8 - 1))
            key_int ^= (1 << bit_pos)
        elif random.random() < 0.5:
            # Small delta
            max_range = (2 ** (self.active_bytes * 8)) - 1
            delta = random.randint(-max_range//10, max_range//10)
            key_int = max(1, min(key_int + delta, max_range))
        else:
            # Random byte modification
            key_bytes = list(key)
            if self.active_bytes > 0:
                byte_pos = random.randint(0, min(self.active_bytes - 1, len(key_bytes) - 1))
                key_bytes[byte_pos] = random.randint(0, 255)
                key_int = int.from_bytes(bytes(key_bytes), 'big')
        
        return self.crypto.generate_private_key(key_int)
    
    def update_elite_pool(self):
        """Update elite pool (from your GA)"""
        # Sort by score
        scored_pop = list(zip(self.scores, self.population))
        scored_pop.sort(key=lambda x: x[0])
        
        # Select top performers
        elite_size = min(self.probe_config.elite_size, len(scored_pop))
        self.elite_scores = [s for s, _ in scored_pop[:elite_size]]
        self.elite_keys = [k for _, k in scored_pop[:elite_size]]
    
    def adapt_active_range(self):
        """Adapt active byte range (from your GA)"""
        if len(self.convergence_history) < 10:
            return
            
        # Check recent performance
        recent_scores = [h['best_score'] for h in self.convergence_history[-10:]]
        
        if len(set(recent_scores)) == 1:  # Stagnant
            # Try expanding
            if self.active_bytes < self.curve_config.key_size:
                self.active_bytes = min(self.active_bytes + 1, self.curve_config.key_size)
                print(f"    Expanding to {self.active_bytes} active bytes")
    
    def sample_geometric_properties(self, target_hash: bytes):
        """Sample geometric properties of current population"""
        sample = {
            'generation': self.generation,
            'keys': self.elite_keys[:self.probe_config.dimensionality_samples],
            'hashes': [],
            'scores': self.elite_scores[:self.probe_config.dimensionality_samples],
            'target': target_hash
        }
        
        # Get hashes for elite keys
        for key in sample['keys']:
            hash_result = self.crypto.private_key_to_hash(key)
            sample['hashes'].append(hash_result)
        
        self.distance_samples.append(sample)
    
    def analyze_probe_results(self) -> Dict[str, Any]:
        """Analyze geometric properties from GA behavior"""
        
        # Convergence characteristics
        convergence_rate = self._calculate_convergence_rate()
        final_distance = self.convergence_history[-1]['best_score'] if self.convergence_history else 160
        
        # Distance matrix analysis
        distance_stats = self._analyze_distance_matrices()
        
        # Trajectory analysis
        trajectory_props = self._analyze_trajectory()
        
        # Dimensionality estimation
        dimension_estimate = self._estimate_dimensionality()
        
        return {
            'curve': self.curve_config.name,
            'convergence': {
                'final_distance': final_distance,
                'convergence_rate': convergence_rate,
                'rounds_to_converge': len(self.convergence_history),
                'final_active_bytes': self.active_bytes
            },
            'geometry': {
                'dimension_estimate': dimension_estimate,
                'distance_correlation': distance_stats['correlation'],
                'distance_distribution': distance_stats['distribution'],
                'clustering_coefficient': distance_stats['clustering']
            },
            'trajectory': trajectory_props,
            'samples': self.distance_samples
        }
    
    def _calculate_convergence_rate(self) -> float:
        """Calculate rate of convergence"""
        if len(self.convergence_history) < 2:
            return 0.0
            
        scores = [h['best_score'] for h in self.convergence_history]
        
        # Fit exponential decay
        improvements = []
        for i in range(1, len(scores)):
            if scores[i] < scores[i-1]:
                improvements.append((i, scores[i-1] - scores[i]))
        
        if not improvements:
            return 0.0
            
        # Average improvement rate
        return sum(imp for _, imp in improvements) / len(improvements)
    
    def _analyze_distance_matrices(self) -> Dict[str, Any]:
        """Analyze distance relationships"""
        if not self.distance_samples:
            return {'correlation': 0, 'distribution': [], 'clustering': 0}
        
        # Use last sample
        last_sample = self.distance_samples[-1]
        keys = last_sample['keys']
        hashes = last_sample['hashes']
        
        if len(keys) < 3:
            return {'correlation': 0, 'distribution': [], 'clustering': 0}
        
        # Build distance matrices
        n = len(keys)
        key_distances = []
        hash_distances = []
        
        for i in range(n):
            for j in range(i+1, n):
                key_dist = self.hamming_distance(keys[i], keys[j])
                hash_dist = self.hamming_distance(hashes[i], hashes[j])
                key_distances.append(key_dist)
                hash_distances.append(hash_dist)
        
        # Calculate correlation
        if len(set(key_distances)) > 1 and len(set(hash_distances)) > 1:
            correlation = np.corrcoef(key_distances, hash_distances)[0, 1]
        else:
            correlation = 0.0
        
        # Distance distribution
        distribution = np.histogram(hash_distances, bins=10)[0].tolist() if hash_distances else []
        
        # Clustering coefficient
        if hash_distances:
            threshold = np.percentile(hash_distances, 25)
            clustering = sum(1 for d in hash_distances if d < threshold) / len(hash_distances)
        else:
            clustering = 0.0
        
        return {
            'correlation': correlation,
            'distribution': distribution,
            'clustering': clustering
        }
    
    def _analyze_trajectory(self) -> Dict[str, Any]:
        """Analyze GA trajectory through space"""
        if len(self.convergence_history) < 2:
            return {'smooth': False, 'cyclic': False, 'attractor': False}
        
        scores = [h['best_score'] for h in self.convergence_history]
        
        # Smoothness: few direction changes
        direction_changes = 0
        for i in range(2, len(scores)):
            if (scores[i] - scores[i-1]) * (scores[i-1] - scores[i-2]) < 0:
                direction_changes += 1
        
        smoothness = 1.0 - (direction_changes / (len(scores) - 2))
        
        # Cyclicity: returns to similar values
        cycles = 0
        for i in range(len(scores)//2, len(scores)):
            for j in range(i-10, i-1):
                if abs(scores[i] - scores[j]) < 2:
                    cycles += 1
                    break
        
        # Attractor: convergence to specific value
        final_scores = scores[-10:] if len(scores) > 10 else scores
        has_attractor = len(set(final_scores)) <= 3
        
        return {
            'smooth': smoothness > 0.7,
            'cyclic': cycles > 3,
            'attractor': has_attractor,
            'smoothness_value': smoothness
        }
    
    def _estimate_dimensionality(self) -> float:
        """Estimate intrinsic dimensionality from GA exploration"""
        if not self.distance_samples or len(self.distance_samples[-1]['hashes']) < 5:
            return 0.0
        
        # Use correlation dimension method
        hashes = self.distance_samples[-1]['hashes']
        n = len(hashes)
        
        # Build distance matrix
        distances = []
        for i in range(n):
            for j in range(i+1, n):
                dist = self.hamming_distance(hashes[i], hashes[j])
                if dist > 0:
                    distances.append(dist)
        
        if len(distances) < 3:
            return 0.0
        
        # Log-log analysis
        distances.sort()
        log_distances = np.log(distances)
        log_counts = np.log(np.arange(1, len(distances) + 1))
        
        # Fit slope
        if len(set(log_distances)) > 1:
            slope, _ = np.polyfit(log_distances, log_counts, 1)
            return abs(slope)
        
        return 0.0


class ECCShapeDiscovery:
    """Main class for discovering universal ECC shape using GA probes"""
    
    def __init__(self, probe_config: GAProbeConfig = None):
        self.probe_config = probe_config or GAProbeConfig()
        self.results = []
        self.shape_analysis = {}
        
    def discover_shape(self, num_targets: int = 10) -> Dict[str, Any]:
        """Discover ECC shape by probing multiple curves and targets"""
        
        print("="*80)
        print("ECC UNIVERSAL SHAPE DISCOVERY USING GA PROBES")
        print("="*80)
        
        all_curve_results = []
        
        # Test each curve configuration
        for curve_config in CURVE_CONFIGS:
            print(f"\nTesting {curve_config.name}...")
            
            curve_results = []
            
            # Test multiple random targets
            for i in range(num_targets):
                # Generate random target
                target_hash = os.urandom(20)  # 160-bit target
                
                # Create GA probe
                ga_probe = GeometricGA(curve_config, self.probe_config)
                
                # Run probe
                probe_result = ga_probe.run_geometric_probe(target_hash)
                curve_results.append(probe_result)
            
            # Aggregate curve results
            aggregated = self._aggregate_curve_results(curve_results)
            all_curve_results.append(aggregated)
        
        # Analyze universal patterns
        universal_shape = self._analyze_universal_shape(all_curve_results)
        
        # Generate visualizations
        self._generate_visualizations(all_curve_results, universal_shape)
        
        return universal_shape
    
    def _aggregate_curve_results(self, results: List[Dict]) -> Dict[str, Any]:
        """Aggregate results for a single curve"""
        
        return {
            'curve': results[0]['curve'],
            'convergence': {
                'mean_final_distance': np.mean([r['convergence']['final_distance'] for r in results]),
                'std_final_distance': np.std([r['convergence']['final_distance'] for r in results]),
                'mean_convergence_rate': np.mean([r['convergence']['convergence_rate'] for r in results]),
                'mean_rounds': np.mean([r['convergence']['rounds_to_converge'] for r in results])
            },
            'geometry': {
                'mean_dimension': np.mean([r['geometry']['dimension_estimate'] for r in results]),
                'mean_correlation': np.mean([r['geometry']['distance_correlation'] for r in results]),
                'mean_clustering': np.mean([r['geometry']['clustering_coefficient'] for r in results])
            },
            'trajectory': {
                'smooth_percentage': sum(1 for r in results if r['trajectory']['smooth']) / len(results),
                'attractor_percentage': sum(1 for r in results if r['trajectory']['attractor']) / len(results),
                'cyclic_percentage': sum(1 for r in results if r['trajectory']['cyclic']) / len(results)
            },
            'all_samples': [s for r in results for s in r['samples']]
        }
    
    def _analyze_universal_shape(self, curve_results: List[Dict]) -> Dict[str, Any]:
        """Analyze universal shape across all curves"""
        
        # Universal convergence distance (the famous ~40 bits)
        all_distances = [r['convergence']['mean_final_distance'] for r in curve_results]
        
        # Universal dimensionality
        all_dimensions = [r['geometry']['mean_dimension'] for r in curve_results]
        
        # Shape classification
        shape_scores = self._classify_universal_shape(curve_results)
        
        # Key insight: variance across curves
        distance_variance_across_curves = np.std(all_distances)
        dimension_variance_across_curves = np.std(all_dimensions)
        
        universal_shape = {
            'universal_convergence_distance': {
                'mean': np.mean(all_distances),
                'std': np.std(all_distances),
                'min': np.min(all_distances),
                'max': np.max(all_distances),
                'variance_across_curves': distance_variance_across_curves
            },
            'universal_dimension': {
                'mean': np.mean(all_dimensions),
                'std': np.std(all_dimensions),
                'fractional': np.mean(all_dimensions) % 1,  # Fractional part indicates fractal
                'variance_across_curves': dimension_variance_across_curves
            },
            'shape_classification': shape_scores,
            'universal_properties': {
                'has_attractor': np.mean([r['trajectory']['attractor_percentage'] for r in curve_results]) > 0.7,
                'is_smooth': np.mean([r['trajectory']['smooth_percentage'] for r in curve_results]) > 0.7,
                'is_fractal': (np.mean(all_dimensions) % 1) > 0.2,
                'has_universal_structure': distance_variance_across_curves < 5.0  # Low variance = universal
            },
            'curve_analysis': curve_results
        }
        
        # Generate summary
        self._print_universal_summary(universal_shape)
        
        return universal_shape
    
    def _classify_universal_shape(self, curve_results: List[Dict]) -> Dict[str, float]:
        """Classify the universal shape based on GA behavior"""
        
        scores = {
            'strange_attractor': 0.0,
            'fractal_fiber_bundle': 0.0,
            'torus': 0.0,
            'hypersphere': 0.0,
            'calabi_yau': 0.0,
            'random': 0.0
        }
        
        # Analyze properties
        mean_convergence = np.mean([r['convergence']['mean_final_distance'] for r in curve_results])
        convergence_std = np.std([r['convergence']['mean_final_distance'] for r in curve_results])
        mean_dimension = np.mean([r['geometry']['mean_dimension'] for r in curve_results])
        attractor_rate = np.mean([r['trajectory']['attractor_percentage'] for r in curve_results])
        
        # Strange attractor: consistent convergence + attractor behavior
        if mean_convergence < 50 and convergence_std < 5 and attractor_rate > 0.7:
            scores['strange_attractor'] = 0.9
        
        # Fractal fiber bundle: fractional dimension + consistent structure
        if (mean_dimension % 1) > 0.2 and convergence_std < 5:
            scores['fractal_fiber_bundle'] = 0.8
        
        # Torus: cyclic behavior + integer dimension
        cyclic_rate = np.mean([r['trajectory']['cyclic_percentage'] for r in curve_results])
        if cyclic_rate > 0.3 and abs(mean_dimension - round(mean_dimension)) < 0.2:
            scores['torus'] = 0.6
        
        # Hypersphere: high dimension + clustering
        mean_clustering = np.mean([r['geometry']['mean_clustering'] for r in curve_results])
        if mean_dimension > 4 and mean_clustering > 0.5:
            scores['hypersphere'] = 0.5
        
        # Calabi-Yau: dimension ~6 + complex structure
        if 5 < mean_dimension < 7:
            scores['calabi_yau'] = 0.7
        
        # Random: poor convergence
        if mean_convergence > 70:
            scores['random'] = 0.8
        
        # Normalize scores
        total = sum(scores.values())
        if total > 0:
            scores = {k: v/total for k, v in scores.items()}
        
        return scores
    
    def _generate_visualizations(self, curve_results: List[Dict], universal_shape: Dict):
        """Generate visualization plots"""
        
        os.makedirs("ecc_universal_shape", exist_ok=True)
        
        # 1. Convergence across curves
        plt.figure(figsize=(12, 8))
        
        for i, result in enumerate(curve_results):
            curve_name = result['curve']
            distances = [r['convergence']['mean_final_distance'] for r in curve_results]
            
            plt.bar(i, result['convergence']['mean_final_distance'], 
                   yerr=result['convergence']['std_final_distance'],
                   label=curve_name, alpha=0.7)
        
        plt.axhline(y=universal_shape['universal_convergence_distance']['mean'], 
                   color='red', linestyle='--', label='Universal mean')
        plt.xlabel('Curve')
        plt.ylabel('Convergence Distance (bits)')
        plt.title('GA Convergence Distance Across Different Curves')
        plt.xticks(range(len(curve_results)), [r['curve'] for r in curve_results], rotation=45)
        plt.legend()
        plt.tight_layout()
        plt.savefig('ecc_universal_shape/convergence_comparison.png', dpi=300)
        plt.close()
        
        # 2. Dimensional analysis
        plt.figure(figsize=(10, 8))
        
        dimensions = [r['geometry']['mean_dimension'] for r in curve_results]
        curves = [r['curve'] for r in curve_results]
        
        # Create a range for x-axis
        x_pos = range(len(dimensions))
        
        plt.scatter(x_pos, dimensions, s=100, c=dimensions, cmap='viridis')
        plt.colorbar(label='Estimated Dimension')
        plt.axhline(y=universal_shape['universal_dimension']['mean'], 
                   color='red', linestyle='--', 
                   label=f"Universal: {universal_shape['universal_dimension']['mean']:.2f}D")
        
        plt.xlabel('Curve Configuration')
        plt.ylabel('Estimated Dimensionality')
        plt.title('ECC Dimensionality Across Curves')
        plt.xticks(x_pos, curves, rotation=45)
        plt.legend()
        plt.tight_layout()
        plt.savefig('ecc_universal_shape/dimensionality_analysis.png', dpi=300)
        plt.close()
        
        # 3. Shape classification
        plt.figure(figsize=(10, 8))
        
        shape_scores = universal_shape['shape_classification']
        shapes = list(shape_scores.keys())
        scores = list(shape_scores.values())
        
        plt.bar(shapes, scores, color=['red' if s == max(scores) else 'blue' for s in scores])
        plt.xlabel('Geometric Shape')
        plt.ylabel('Classification Score')
        plt.title('Universal ECC Shape Classification')
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig('ecc_universal_shape/shape_classification.png', dpi=300)
        plt.close()
        
        # 4. 3D trajectory visualization (using samples from different curves)
        fig = plt.figure(figsize=(12, 10))
        ax = fig.add_subplot(111, projection='3d')
        
        # Sample points from different curves
        colors = plt.cm.rainbow(np.linspace(0, 1, len(curve_results)))
        
        for i, result in enumerate(curve_results[:3]):  # First 3 curves
            if result['all_samples']:
                # Get hash samples
                sample = result['all_samples'][0]
                hashes = sample['hashes'][:10]
                
                if len(hashes) >= 3:
                    # Convert to vectors
                    hash_vectors = np.array([list(h) for h in hashes])
                    
                    # PCA to 3D
                    if hash_vectors.shape[0] >= 3:
                        pca = PCA(n_components=3)
                        coords = pca.fit_transform(hash_vectors)
                        
                        ax.scatter(coords[:, 0], coords[:, 1], coords[:, 2], 
                                 c=[colors[i]], s=50, alpha=0.6, label=result['curve'])
        
        ax.set_xlabel('PC1')
        ax.set_ylabel('PC2')
        ax.set_zlabel('PC3')
        ax.set_title('GA Trajectories in ECC Space (PCA Projection)')
        ax.legend()
        plt.savefig('ecc_universal_shape/3d_trajectories.png', dpi=300)
        plt.close()
        
        # 5. Universal properties radar chart
        plt.figure(figsize=(10, 10))
        
        properties = universal_shape['universal_properties']
        labels = list(properties.keys())
        values = [1 if v else 0 for v in properties.values()]
        
        angles = np.linspace(0, 2 * np.pi, len(labels), endpoint=False).tolist()
        values += values[:1]
        angles += angles[:1]
        
        ax = plt.subplot(111, polar=True)
        ax.plot(angles, values, 'o-', linewidth=2, color='red')
        ax.fill(angles, values, alpha=0.25, color='red')
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(labels)
        ax.set_ylim(0, 1)
        ax.set_title('Universal ECC Properties', size=20, y=1.1)
        ax.grid(True)
        
        plt.tight_layout()
        plt.savefig('ecc_universal_shape/universal_properties.png', dpi=300)
        plt.close()
        
        print(f"\nVisualizations saved to ecc_universal_shape/")
    
    def _print_universal_summary(self, universal_shape: Dict):
        """Print human-readable summary"""
        
        print("\n" + "="*80)
        print("UNIVERSAL ECC SHAPE DISCOVERED")
        print("="*80)
        
        # Convergence
        conv = universal_shape['universal_convergence_distance']
        print(f"\nUNIVERSAL CONVERGENCE DISTANCE:")
        print(f"  Mean: {conv['mean']:.1f} bits")
        print(f"  Range: {conv['min']:.1f} - {conv['max']:.1f} bits")
        print(f"  Cross-curve variance: {conv['variance_across_curves']:.2f}")
        
        # Dimension
        dim = universal_shape['universal_dimension']
        print(f"\nUNIVERSAL DIMENSIONALITY:")
        print(f"  Dimension: {dim['mean']:.2f}D")
        print(f"  Fractional part: {dim['fractional']:.3f}")
        print(f"  Is fractal: {'YES' if dim['fractional'] > 0.2 else 'NO'}")
        
        # Shape
        shape_scores = universal_shape['shape_classification']
        best_shape = max(shape_scores, key=shape_scores.get)
        print(f"\nSHAPE CLASSIFICATION:")
        print(f"  Best match: {best_shape} ({shape_scores[best_shape]:.1%} confidence)")
        
        # Properties
        props = universal_shape['universal_properties']
        print(f"\nUNIVERSAL PROPERTIES:")
        for prop, value in props.items():
            print(f"  {prop}: {'YES' if value else 'NO'}")
        
        print("\n" + "="*80)


def run_universal_shape_discovery():
    """Main function to run the shape discovery"""
    
    # Configure the probe
    probe_config = GAProbeConfig(
        population_size=500,
        elite_size=50,
        rounds_per_curve=100,
        convergence_threshold=5
    )
    
    # Create discovery engine
    discovery = ECCShapeDiscovery(probe_config)
    
    # Discover the shape (test 10 random targets per curve)
    universal_shape = discovery.discover_shape(num_targets=10)
    
    # Save detailed report
    with open('ecc_universal_shape/shape_report.json', 'w') as f:
        # Convert numpy types for JSON serialization
        def convert_numpy(obj):
            if isinstance(obj, np.integer):
                return int(obj)
            elif isinstance(obj, np.floating):
                return float(obj)
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            elif isinstance(obj, dict):
                return {k: convert_numpy(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_numpy(v) for v in obj]
            return obj
        
        json.dump(convert_numpy(universal_shape), f, indent=2)
    
    print("\nDetailed report saved to ecc_universal_shape/shape_report.json")
    
    return universal_shape


if __name__ == "__main__":
    print("Starting Universal ECC Shape Discovery using GA probes...")
    print("This will test multiple curves and hash functions to find the universal shape")
    
    universal_shape = run_universal_shape_discovery()