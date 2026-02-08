#!/usr/bin/env python3
"""
ECC SHAPE DISCOVERY ENGINE
Unbiased GA probe to empirically determine the true geometric shape of ECC
"""

import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import seaborn as sns
from sklearn.manifold import TSNE, MDS
from sklearn.decomposition import PCA
import umap
import json
import os
from typing import List, Dict, Tuple
import hashlib
from dataclasses import dataclass
from collections import defaultdict
import warnings
warnings.filterwarnings('ignore')

# Import your existing crypto ops
from ecdsa import SECP256k1, SigningKey
from Crypto.Hash import RIPEMD160

@dataclass
class GeometricProbe:
    """Unbiased probe for discovering ECC geometry"""
    
    def __init__(self):
        self.distance_matrix = []
        self.convergence_patterns = []
        self.dimensional_data = defaultdict(list)
        self.shape_fingerprints = {}
        
    def create_unbiased_fitness(self):
        """
        UNBIASED FITNESS: Based purely on distance distribution statistics
        Not optimizing for any particular target - just mapping the space
        """
        def fitness(key_batch: List[bytes], reference_points: List[bytes]) -> Dict:
            """
            Calculate geometric properties without bias toward any target
            """
            # Generate hash160s for all keys
            hashes = [self.key_to_hash160(key) for key in key_batch]
            
            # Calculate all pairwise distances (build distance matrix)
            distances = []
            for i, h1 in enumerate(hashes):
                for j, h2 in enumerate(hashes[i+1:], i+1):
                    dist = hamming_distance_160(h1, h2)
                    distances.append({
                        'dist': dist,
                        'key_dist': hamming_distance_256(key_batch[i], key_batch[j]),
                        'i': i, 'j': j
                    })
            
            # Statistical properties of the distribution
            dist_values = [d['dist'] for d in distances]
            
            return {
                'mean_dist': np.mean(dist_values),
                'std_dist': np.std(dist_values),
                'min_dist': np.min(dist_values),
                'max_dist': np.max(dist_values),
                'distribution': np.histogram(dist_values, bins=20)[0],
                'correlation': self.calculate_correlation(distances),
                'dimensionality': self.estimate_local_dimension(hashes),
                'topology_signature': self.extract_topology(distances)
            }
        
        return fitness
    
    def calculate_correlation(self, distances: List[Dict]) -> float:
        """Check if key distance correlates with hash distance"""
        if not distances:
            return 0.0
        
        key_dists = [d['key_dist'] for d in distances]
        hash_dists = [d['dist'] for d in distances]
        
        # Correlation coefficient
        if len(set(key_dists)) > 1 and len(set(hash_dists)) > 1:
            return np.corrcoef(key_dists, hash_dists)[0, 1]
        return 0.0
    
    def estimate_local_dimension(self, points: List[bytes]) -> float:
        """Estimate intrinsic dimensionality using correlation dimension"""
        if len(points) < 10:
            return 0.0
            
        # Build distance matrix
        n = len(points)
        dist_matrix = np.zeros((n, n))
        
        for i in range(n):
            for j in range(i+1, n):
                dist = hamming_distance_160(points[i], points[j])
                dist_matrix[i, j] = dist
                dist_matrix[j, i] = dist
        
        # Correlation dimension estimation
        epsilons = np.logspace(0, 2, 20)
        correlations = []
        
        for eps in epsilons:
            count = np.sum(dist_matrix < eps) - n  # Exclude diagonal
            correlations.append(count / (n * (n - 1)))
        
        # Fit log-log slope
        valid_indices = [i for i, c in enumerate(correlations) if 0.1 < c < 0.9]
        if len(valid_indices) > 2:
            log_eps = np.log(epsilons[valid_indices])
            log_corr = np.log([correlations[i] for i in valid_indices])
            slope, _ = np.polyfit(log_eps, log_corr, 1)
            return slope
        
        return 0.0
    
    def extract_topology(self, distances: List[Dict]) -> Dict:
        """Extract topological features"""
        dist_values = [d['dist'] for d in distances]
        
        # Persistent homology proxy - look for gaps in distance distribution
        sorted_dists = sorted(dist_values)
        gaps = []
        for i in range(1, len(sorted_dists)):
            gap = sorted_dists[i] - sorted_dists[i-1]
            if gap > 1:
                gaps.append((sorted_dists[i-1], gap))
        
        # Clustering coefficient proxy
        threshold = np.percentile(dist_values, 25)
        close_pairs = sum(1 for d in dist_values if d < threshold)
        clustering = close_pairs / len(dist_values) if dist_values else 0
        
        return {
            'gaps': gaps[:5],  # Top 5 gaps
            'clustering': clustering,
            'distance_entropy': self.calculate_entropy(dist_values)
        }
    
    def calculate_entropy(self, values: List[float]) -> float:
        """Shannon entropy of distance distribution"""
        if not values:
            return 0.0
        
        hist, _ = np.histogram(values, bins=20)
        hist = hist[hist > 0]  # Remove zeros
        probs = hist / hist.sum()
        
        return -np.sum(probs * np.log2(probs))
    
    def test_known_shapes(self, data: Dict) -> Dict[str, float]:
        """Compare against known geometric objects"""
        
        shapes = {
            'random': self.test_random_shape,
            'sphere': self.test_sphere_shape,
            'torus': self.test_torus_shape,
            'saddle': self.test_saddle_shape,
            'fractal': self.test_fractal_shape,
            'strange_attractor': self.test_attractor_shape,
            'fiber_bundle': self.test_fiber_shape,
            'calabi_yau': self.test_calabi_yau_shape,
            'klein_bottle': self.test_klein_shape,
            'hypercube': self.test_hypercube_shape
        }
        
        scores = {}
        for shape_name, test_func in shapes.items():
            scores[shape_name] = test_func(data)
        
        return scores
    
    def test_random_shape(self, data: Dict) -> float:
        """Test against random distribution"""
        # Random should have normal distribution around 80 bits
        expected_mean = 80
        expected_std = np.sqrt(160 * 0.25)  # Binomial std
        
        mean_diff = abs(data['mean_dist'] - expected_mean) / expected_mean
        std_diff = abs(data['std_dist'] - expected_std) / expected_std
        
        return 1.0 - (mean_diff + std_diff) / 2
    
    def test_sphere_shape(self, data: Dict) -> float:
        """Test against spherical distribution"""
        # Sphere has characteristic distance distribution
        clustering = data['topology_signature']['clustering']
        dimension = data['dimensionality']
        
        # Sphere has high clustering and integer dimension
        sphere_score = clustering * (1.0 - abs(dimension - round(dimension)))
        return sphere_score
    
    def test_torus_shape(self, data: Dict) -> float:
        """Test against toroidal distribution"""
        # Torus has bimodal distance distribution
        dist_entropy = data['topology_signature']['distance_entropy']
        gaps = len(data['topology_signature']['gaps'])
        
        # Torus has moderate entropy and few gaps
        torus_score = (dist_entropy / 4.0) * (1.0 if 1 <= gaps <= 3 else 0.5)
        return min(1.0, torus_score)
    
    def test_fractal_shape(self, data: Dict) -> float:
        """Test against fractal distribution"""
        # Fractals have non-integer dimension
        dimension = data['dimensionality']
        fractional_part = abs(dimension - int(dimension))
        
        # Check for self-similarity in distribution
        dist_hist = data['distribution']
        if len(dist_hist) > 10:
            # Rough self-similarity check
            first_half = dist_hist[:len(dist_hist)//2]
            second_half = dist_hist[len(dist_hist)//2:]
            
            if len(first_half) == len(second_half):
                similarity = 1.0 - np.mean(np.abs(first_half - second_half)) / (np.mean(dist_hist) + 1)
            else:
                similarity = 0.5
        else:
            similarity = 0.5
        
        return fractional_part * similarity
    
    def test_attractor_shape(self, data: Dict) -> float:
        """Test against strange attractor"""
        # Attractors have convergence to specific values
        std_ratio = data['std_dist'] / data['mean_dist'] if data['mean_dist'] > 0 else 1
        
        # Check for basin behavior (low std relative to mean)
        basin_score = 1.0 - min(1.0, std_ratio)
        
        # Attractors have moderate dimensionality
        dim_score = 1.0 - abs(data['dimensionality'] - 2.5) / 2.5
        
        return basin_score * dim_score
    
    def test_fiber_shape(self, data: Dict) -> float:
        """Test against fiber bundle"""
        # Fibers show strong correlation structure
        correlation = abs(data['correlation'])
        gaps = data['topology_signature']['gaps']
        
        # Fibers have layers (gaps) and correlation
        fiber_score = correlation * (1.0 if len(gaps) > 2 else 0.5)
        return fiber_score
    
    def test_calabi_yau_shape(self, data: Dict) -> float:
        """Test against Calabi-Yau manifold"""
        # CY manifolds have dimension 6 and complex topology
        dimension = data['dimensionality']
        entropy = data['topology_signature']['distance_entropy']
        
        # Higher dimensional with high entropy
        cy_score = (1.0 - abs(dimension - 6) / 6) * (entropy / 5.0)
        return min(1.0, cy_score)
    
    def test_klein_shape(self, data: Dict) -> float:
        """Test against Klein bottle"""
        # Klein bottle has non-orientable topology
        # Look for asymmetry in distribution
        dist_hist = data['distribution']
        if len(dist_hist) > 2:
            asymmetry = np.abs(dist_hist - dist_hist[::-1]).mean() / (np.mean(dist_hist) + 1)
        else:
            asymmetry = 0
        
        return asymmetry
    
    def test_hypercube_shape(self, data: Dict) -> float:
        """Test against hypercube"""
        # Hypercube has discrete distance levels
        gaps = data['topology_signature']['gaps']
        dimension = data['dimensionality']
        
        # Many gaps and integer dimension
        hypercube_score = (len(gaps) / 10.0) * (1.0 - abs(dimension - round(dimension)))
        return min(1.0, hypercube_score)
    
    def test_saddle_shape(self, data: Dict) -> float:
        """Test against saddle point geometry"""
        # Saddle has negative curvature - distances spread out
        mean_dist = data['mean_dist']
        std_dist = data['std_dist']
        
        # High spread relative to mean
        spread_score = min(1.0, std_dist / (mean_dist + 1))
        return spread_score
    
    def visualize_shape(self, samples: List[Tuple[bytes, bytes]], output_dir: str = "ecc_shape_analysis"):
        """Generate multiple visualizations of the discovered shape"""
        
        os.makedirs(output_dir, exist_ok=True)
        
        # Extract keys and hashes
        keys = [s[0] for s in samples]
        hashes = [s[1] for s in samples]
        
        # Build distance matrices
        n = len(samples)
        key_distances = np.zeros((n, n))
        hash_distances = np.zeros((n, n))
        
        for i in range(n):
            for j in range(i+1, n):
                key_dist = hamming_distance_256(keys[i], keys[j])
                hash_dist = hamming_distance_160(hashes[i], hashes[j])
                
                key_distances[i, j] = key_dist
                key_distances[j, i] = key_dist
                
                hash_distances[i, j] = hash_dist
                hash_distances[j, i] = hash_dist
        
        # 1. Distance correlation plot
        plt.figure(figsize=(10, 8))
        plt.scatter(key_distances.flatten(), hash_distances.flatten(), alpha=0.5)
        plt.xlabel('Private Key Hamming Distance')
        plt.ylabel('Hash160 Hamming Distance')
        plt.title('ECC Shape: Key vs Hash Distance Correlation')
        plt.savefig(f'{output_dir}/correlation_plot.png', dpi=300)
        plt.close()
        
        # 2. Distance distribution
        plt.figure(figsize=(12, 6))
        
        plt.subplot(1, 2, 1)
        plt.hist(key_distances.flatten(), bins=50, alpha=0.7, label='Key distances')
        plt.xlabel('Hamming Distance')
        plt.ylabel('Frequency')
        plt.title('Private Key Distance Distribution')
        plt.legend()
        
        plt.subplot(1, 2, 2)
        plt.hist(hash_distances.flatten(), bins=50, alpha=0.7, label='Hash distances', color='orange')
        plt.xlabel('Hamming Distance')
        plt.ylabel('Frequency')
        plt.title('Hash160 Distance Distribution')
        plt.legend()
        
        plt.tight_layout()
        plt.savefig(f'{output_dir}/distance_distributions.png', dpi=300)
        plt.close()
        
        # 3. 3D embedding using multiple methods
        methods = {
            'PCA': PCA(n_components=3),
            'TSNE': TSNE(n_components=3, perplexity=min(30, n-1)),
            'MDS': MDS(n_components=3, dissimilarity='precomputed'),
            'UMAP': umap.UMAP(n_components=3, n_neighbors=min(15, n-1))
        }
        
        fig = plt.figure(figsize=(16, 12))
        
        for idx, (method_name, method) in enumerate(methods.items()):
            ax = fig.add_subplot(2, 2, idx+1, projection='3d')
            
            try:
                if method_name == 'MDS':
                    embedding = method.fit_transform(hash_distances)
                elif method_name == 'UMAP':
                    # UMAP needs different input
                    hash_vectors = np.array([list(h) for h in hashes])
                    embedding = method.fit_transform(hash_vectors)
                else:
                    # Convert hashes to vectors
                    hash_vectors = np.array([list(h) for h in hashes])
                    embedding = method.fit_transform(hash_vectors)
                
                # Color by distance from center
                center = embedding.mean(axis=0)
                distances_from_center = np.linalg.norm(embedding - center, axis=1)
                
                scatter = ax.scatter(embedding[:, 0], embedding[:, 1], embedding[:, 2], 
                                   c=distances_from_center, cmap='viridis', s=50, alpha=0.6)
                
                ax.set_title(f'{method_name} Projection of ECC Shape')
                ax.set_xlabel('Component 1')
                ax.set_ylabel('Component 2')
                ax.set_zlabel('Component 3')
                
                plt.colorbar(scatter, ax=ax, label='Distance from center')
                
            except Exception as e:
                print(f"Warning: {method_name} failed: {e}")
        
        plt.tight_layout()
        plt.savefig(f'{output_dir}/3d_projections.png', dpi=300)
        plt.close()
        
        # 4. Heatmap of distance matrix
        plt.figure(figsize=(10, 8))
        sns.heatmap(hash_distances, cmap='viridis', cbar_kws={'label': 'Hamming Distance'})
        plt.title('Hash160 Distance Matrix Heatmap')
        plt.xlabel('Sample Index')
        plt.ylabel('Sample Index')
        plt.savefig(f'{output_dir}/distance_heatmap.png', dpi=300)
        plt.close()
        
        # 5. Radial distance plot (to detect attractor behavior)
        plt.figure(figsize=(10, 6))
        
        # Calculate average distance from each point to all others
        avg_distances = hash_distances.mean(axis=1)
        
        plt.subplot(1, 2, 1)
        plt.hist(avg_distances, bins=30, alpha=0.7)
        plt.xlabel('Average Distance to Other Points')
        plt.ylabel('Frequency')
        plt.title('Distribution of Average Distances')
        
        plt.subplot(1, 2, 2)
        # Sort by average distance and plot
        sorted_indices = np.argsort(avg_distances)
        plt.plot(avg_distances[sorted_indices], 'o-', markersize=4)
        plt.xlabel('Point Index (sorted)')
        plt.ylabel('Average Distance')
        plt.title('Radial Structure of ECC Shape')
        
        plt.tight_layout()
        plt.savefig(f'{output_dir}/radial_structure.png', dpi=300)
        plt.close()
        
        # 6. Phase space plot (if we detect cycles)
        plt.figure(figsize=(10, 10))
        
        # Use first two PCA components for phase space
        pca_2d = PCA(n_components=2)
        hash_vectors = np.array([list(h) for h in hashes])
        embedding_2d = pca_2d.fit_transform(hash_vectors)
        
        # Create trajectory by sorting by some metric (e.g., distance from origin in key space)
        key_magnitudes = [int.from_bytes(k, 'big') for k in keys]
        trajectory_order = np.argsort(key_magnitudes)
        
        plt.subplot(2, 2, 1)
        plt.scatter(embedding_2d[:, 0], embedding_2d[:, 1], c=range(len(embedding_2d)), 
                   cmap='plasma', s=50, alpha=0.6)
        plt.plot(embedding_2d[trajectory_order, 0], embedding_2d[trajectory_order, 1], 
                'k-', alpha=0.3, linewidth=0.5)
        plt.xlabel('PCA Component 1')
        plt.ylabel('PCA Component 2')
        plt.title('Phase Space Trajectory')
        plt.colorbar(label='Sample Order')
        
        # Subplot 2: Distance vs Key magnitude
        plt.subplot(2, 2, 2)
        min_distances = hash_distances[hash_distances > 0].min(axis=1)
        plt.scatter(key_magnitudes, min_distances, alpha=0.5)
        plt.xlabel('Private Key Magnitude')
        plt.ylabel('Minimum Hash Distance')
        plt.title('Key Magnitude vs Hash Clustering')
        plt.yscale('log')
        plt.xscale('log')
        
        # Subplot 3: Persistence diagram proxy
        plt.subplot(2, 2, 3)
        sorted_distances = np.sort(hash_distances.flatten())
        plt.plot(sorted_distances, alpha=0.7)
        plt.xlabel('Distance Rank')
        plt.ylabel('Distance Value')
        plt.title('Distance Persistence')
        
        # Subplot 4: Local dimension estimate
        plt.subplot(2, 2, 4)
        # Estimate local dimension for different radii
        radii = np.linspace(10, 100, 20)
        dimensions = []
        
        for r in radii:
            points_within = (hash_distances < r).sum(axis=1)
            points_within = points_within[points_within > 1]  # At least 2 points
            
            if len(points_within) > 10:
                # Log-log slope gives dimension
                log_counts = np.log(points_within)
                log_r = np.log(r)
                dim_estimate = np.mean(log_counts) / log_r if log_r != 0 else 0
                dimensions.append(dim_estimate)
            else:
                dimensions.append(np.nan)
        
        plt.plot(radii, dimensions, 'o-')
        plt.xlabel('Radius')
        plt.ylabel('Estimated Local Dimension')
        plt.title('Scale-Dependent Dimensionality')
        plt.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(f'{output_dir}/phase_space_analysis.png', dpi=300)
        plt.close()
        
        print(f"Visualizations saved to {output_dir}/")
        
        return {
            'key_distance_matrix': key_distances,
            'hash_distance_matrix': hash_distances,
            'average_distances': avg_distances,
            'embeddings': embedding_2d
        }
    
    def key_to_hash160(self, private_key: bytes) -> bytes:
        """Convert private key to hash160 (implement your existing method)"""
        # This should use your existing crypto ops
        from ecdsa import SECP256k1, SigningKey
        sk = SigningKey.from_string(private_key, curve=SECP256k1)
        vk = sk.verifying_key
        pubkey = b'\x02' + vk.pubkey.point.x().to_bytes(32, 'big')  # Simplified
        
        sha256_hash = hashlib.sha256(pubkey).digest()
        h = RIPEMD160.new()
        h.update(sha256_hash)
        return h.digest()
    
    def generate_analysis_report(self, all_results: List[Dict], output_file: str = "ecc_shape_report.json"):
        """Generate comprehensive report of discovered shape"""
        
        # Aggregate shape scores across all tests
        shape_scores = defaultdict(list)
        for result in all_results:
            for shape, score in result['shape_scores'].items():
                shape_scores[shape].append(score)
        
        # Average scores
        avg_shape_scores = {shape: np.mean(scores) for shape, scores in shape_scores.items()}
        
        # Find best matching shapes
        sorted_shapes = sorted(avg_shape_scores.items(), key=lambda x: x[1], reverse=True)
        
        report = {
            'discovered_shape': {
                'best_match': sorted_shapes[0][0],
                'confidence': sorted_shapes[0][1],
                'second_best': sorted_shapes[1][0],
                'all_scores': dict(sorted_shapes)
            },
            'geometric_properties': {
                'average_dimension': np.mean([r['dimensionality'] for r in all_results]),
                'dimension_std': np.std([r['dimensionality'] for r in all_results]),
                'convergence_distance': np.mean([r['mean_dist'] for r in all_results]),
                'distance_variance': np.mean([r['std_dist'] for r in all_results]),
                'correlation_strength': np.mean([r['correlation'] for r in all_results])
            },
            'topological_features': {
                'has_attractor': avg_shape_scores['strange_attractor'] > 0.7,
                'is_fractal': avg_shape_scores['fractal'] > 0.7,
                'has_fiber_structure': avg_shape_scores['fiber_bundle'] > 0.7,
                'dimensionality_type': 'integer' if abs(np.mean([r['dimensionality'] for r in all_results]) - 
                                                       round(np.mean([r['dimensionality'] for r in all_results]))) < 0.1 
                                                   else 'fractional'
            },
            'summary': self.generate_summary(sorted_shapes, all_results)
        }
        
        # Save report
        with open(output_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        # Print summary
        print("\n" + "="*80)
        print("ECC SHAPE DISCOVERY REPORT")
        print("="*80)
        print(f"Best Match: {report['discovered_shape']['best_match']} "
              f"(confidence: {report['discovered_shape']['confidence']:.2%})")
        print(f"Dimensionality: {report['geometric_properties']['average_dimension']:.2f} "
              f"({report['topological_features']['dimensionality_type']})")
        print(f"Has Attractor Properties: {report['topological_features']['has_attractor']}")
        print(f"Has Fractal Properties: {report['topological_features']['is_fractal']}")
        print(f"Has Fiber Structure: {report['topological_features']['has_fiber_structure']}")
        print("="*80)
        
        return report
    
    def generate_summary(self, sorted_shapes: List[Tuple[str, float]], results: List[Dict]) -> str:
        """Generate human-readable summary"""
        
        top_shape = sorted_shapes[0][0]
        
        summaries = {
            'strange_attractor': "ECC exhibits strange attractor behavior with convergence to ~40-bit basins",
            'fractal': "ECC has fractal structure with self-similar patterns at multiple scales",
            'fiber_bundle': "ECC forms fiber bundles with parallel ~40-bit wide fibers",
            'torus': "ECC has toroidal topology with wrapped dimensions",
            'calabi_yau': "ECC resembles a high-dimensional Calabi-Yau manifold",
            'random': "ECC appears random (this would be surprising!)",
            'sphere': "ECC has spherical topology in hash space",
            'hypercube': "ECC has discrete hypercube structure",
            'klein_bottle': "ECC has non-orientable topology like a Klein bottle",
            'saddle': "ECC has saddle-point geometry with negative curvature"
        }
        
        return summaries.get(top_shape, "Unknown geometric structure discovered")


def hamming_distance_160(h1: bytes, h2: bytes) -> int:
    """Hamming distance for 160-bit values"""
    if len(h1) != 20 or len(h2) != 20:
        return 160
    return sum(bin(b1 ^ b2).count('1') for b1, b2 in zip(h1, h2))

def hamming_distance_256(k1: bytes, k2: bytes) -> int:
    """Hamming distance for 256-bit values"""
    if len(k1) != 32 or len(k2) != 32:
        return 256
    return sum(bin(b1 ^ b2).count('1') for b1, b2 in zip(k1, k2))


# Example usage function
def discover_ecc_shape(num_samples: int = 1000, curves_to_test: List[str] = None):
    """
    Main function to discover the shape of ECC
    """
    probe = GeometricProbe()
    
    if curves_to_test is None:
        curves_to_test = ['secp256k1']  # Add more curves as needed
    
    all_results = []
    all_samples = []
    
    for curve_name in curves_to_test:
        print(f"\nTesting {curve_name}...")
        
        # Generate random samples
        samples = []
        for i in range(num_samples):
            # Generate random private key
            private_key = os.urandom(32)
            hash160 = probe.key_to_hash160(private_key)
            samples.append((private_key, hash160))
        
        all_samples.extend(samples)
        
        # Run unbiased fitness
        fitness_func = probe.create_unbiased_fitness()
        
        # Test in batches
        batch_size = 50
        for i in range(0, len(samples), batch_size):
            batch = samples[i:i+batch_size]
            keys = [s[0] for s in batch]
            
            # Get geometric properties
            properties = fitness_func(keys, keys)
            
            # Test against known shapes
            shape_scores = probe.test_known_shapes(properties)
            
            properties['shape_scores'] = shape_scores
            all_results.append(properties)
    
    # Visualize the discovered shape
    print("\nGenerating visualizations...")
    probe.visualize_shape(all_samples[:500])  # Use subset for visualization
    
    # Generate report
    report = probe.generate_analysis_report(all_results)
    
    return report, probe


if __name__ == "__main__":
    # Discover the shape of ECC
    print("Starting ECC Shape Discovery Engine...")
    print("This will empirically determine the geometric shape of ECC operations")
    
    report, probe = discover_ecc_shape(num_samples=2000)
    
    print("\nShape discovery complete! Check the generated PNG files and report.")