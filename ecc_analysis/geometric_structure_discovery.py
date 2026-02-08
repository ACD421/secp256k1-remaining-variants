#!/usr/bin/env python3
"""
ECC Geometric Structure Discovery
What is the actual shape of secp256k1?
"""

import numpy as np
from typing import List, Tuple, Dict
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from sklearn.decomposition import PCA
from sklearn.manifold import MDS, Isomap
import networkx as nx
from scipy.spatial.distance import cdist
from scipy.stats import pearsonr
import seaborn as sns
from ecdsa import SECP256k1, SigningKey
import random

# secp256k1 parameters
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
G_x = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
G_y = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8

def get_bit_representation(key: int, n_bits: int = 256) -> np.ndarray:
    """Get bit representation of key"""
    bits = []
    for i in range(n_bits):
        bits.append((key >> i) & 1)
    return np.array(bits)

def get_geometric_features(key: int) -> Dict[str, float]:
    """Extract geometric features from a key"""
    features = {}
    
    # Bit-level features
    bits = get_bit_representation(key)
    features['hamming_weight'] = np.sum(bits)
    features['bit_density'] = features['hamming_weight'] / 256
    
    # Run length encoding features
    runs = []
    current_run = 1
    for i in range(1, len(bits)):
        if bits[i] == bits[i-1]:
            current_run += 1
        else:
            runs.append(current_run)
            current_run = 1
    runs.append(current_run)
    
    features['avg_run_length'] = np.mean(runs)
    features['max_run_length'] = np.max(runs)
    features['run_count'] = len(runs)
    
    # Positional features
    features['leading_zeros'] = 256 - key.bit_length()
    features['trailing_zeros'] = 0
    temp = key
    while temp > 0 and temp & 1 == 0:
        features['trailing_zeros'] += 1
        temp >>= 1
    
    # Modular features
    features['mod_8'] = key % 8
    features['mod_16'] = key % 16
    features['mod_256'] = key % 256
    features['mod_65537'] = key % 65537  # Fermat prime
    
    # Distance from special points
    features['dist_from_zero'] = key
    features['dist_from_n'] = abs(key - N)
    features['dist_from_half_n'] = abs(key - N//2)
    features['dist_from_g_x'] = abs(key - G_x)
    
    # Algebraic features
    features['log2_approx'] = key.bit_length()
    features['sqrt_mod_n'] = int(pow(key, (N + 1) // 4, N))
    
    return features

def analyze_transform_geometry():
    """Analyze the geometric structure revealed by transforms"""
    
    print("🔍 Analyzing Transform Geometry...")
    
    # Generate test keys
    n_keys = 1000
    keys = []
    for _ in range(n_keys):
        keys.append(random.randint(1, N-1))
    
    # Also add some structured keys
    # Powers of 2
    for i in range(1, 256):
        if 2**i < N:
            keys.append(2**i)
    
    # Multiples of special values
    for mult in range(1, 100):
        keys.append((mult * (N // 256)) % N)
        keys.append((mult * (N // 16)) % N)
    
    print(f"Analyzing {len(keys)} keys...")
    
    # Extract features for all keys
    feature_matrix = []
    for key in keys:
        features = get_geometric_features(key)
        feature_matrix.append(list(features.values()))
    
    feature_matrix = np.array(feature_matrix)
    feature_names = list(get_geometric_features(keys[0]).keys())
    
    # Normalize features
    from sklearn.preprocessing import StandardScaler
    scaler = StandardScaler()
    feature_matrix_scaled = scaler.fit_transform(feature_matrix)
    
    # PCA to find principal components
    pca = PCA(n_components=10)
    pca_result = pca.fit_transform(feature_matrix_scaled)
    
    print("\n📊 Principal Component Analysis:")
    print(f"Explained variance ratios: {pca.explained_variance_ratio_[:5]}")
    print(f"Total variance explained by first 3 components: {sum(pca.explained_variance_ratio_[:3]):.2%}")
    
    # Find which features contribute most to PC1
    pc1_weights = pca.components_[0]
    feature_importance = [(feature_names[i], abs(pc1_weights[i])) 
                         for i in range(len(feature_names))]
    feature_importance.sort(key=lambda x: x[1], reverse=True)
    
    print("\n🎯 Most important features for PC1:")
    for feat, weight in feature_importance[:5]:
        print(f"  {feat}: {weight:.3f}")
    
    # Visualize the key space
    fig = plt.figure(figsize=(20, 15))
    
    # 3D PCA visualization
    ax1 = fig.add_subplot(2, 3, 1, projection='3d')
    ax1.scatter(pca_result[:, 0], pca_result[:, 1], pca_result[:, 2], 
               c=range(len(keys)), cmap='viridis', alpha=0.6)
    ax1.set_title('PCA: 3D Key Space Structure')
    ax1.set_xlabel('PC1')
    ax1.set_ylabel('PC2')
    ax1.set_zlabel('PC3')
    
    # Test transform effects in PCA space
    ax2 = fig.add_subplot(2, 3, 2)
    
    # Apply transforms and see movement in PCA space
    test_key_idx = 0
    test_key = keys[test_key_idx]
    
    transforms = {
        'original': test_key,
        'double': (test_key * 2) % N,
        'half': (test_key * pow(2, N-2, N)) % N,
        'inv': pow(test_key, N-2, N),
        'add_n/16': (test_key + N//16) % N,
        'mirror': (N - test_key) % N,
    }
    
    transform_features = []
    for name, transformed_key in transforms.items():
        features = get_geometric_features(transformed_key)
        feat_vec = [features[fn] for fn in feature_names]
        feat_vec_scaled = scaler.transform([feat_vec])[0]
        pca_point = pca.transform([feat_vec_scaled])[0]
        transform_features.append((name, pca_point))
    
    # Plot transform trajectory
    for i, (name, point) in enumerate(transform_features):
        ax2.scatter(point[0], point[1], s=100, label=name)
        if i > 0:
            prev_point = transform_features[i-1][1]
            ax2.arrow(prev_point[0], prev_point[1], 
                     point[0]-prev_point[0], point[1]-prev_point[1],
                     head_width=0.1, head_length=0.1, fc='gray', ec='gray', alpha=0.5)
    
    ax2.set_xlabel('PC1')
    ax2.set_ylabel('PC2')
    ax2.set_title('Transform Movement in PCA Space')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    # Analyze cyclic structure
    ax3 = fig.add_subplot(2, 3, 3)
    
    # Test if repeated transforms create cycles
    trajectory = [test_key]
    current = test_key
    transform_sequence = ['add_n/256', 'inv', 'double', 'mirror']
    
    for _ in range(20):
        for transform in transform_sequence:
            if transform == 'add_n/256':
                current = (current + N//256) % N
            elif transform == 'inv':
                current = pow(current, N-2, N)
            elif transform == 'double':
                current = (current * 2) % N
            elif transform == 'mirror':
                current = (N - current) % N
            trajectory.append(current)
    
    # Convert trajectory to PCA space
    trajectory_pca = []
    for key in trajectory:
        features = get_geometric_features(key)
        feat_vec = [features[fn] for fn in feature_names]
        feat_vec_scaled = scaler.transform([feat_vec])[0]
        pca_point = pca.transform([feat_vec_scaled])[0]
        trajectory_pca.append(pca_point)
    
    trajectory_pca = np.array(trajectory_pca)
    ax3.plot(trajectory_pca[:, 0], trajectory_pca[:, 1], 'b-', alpha=0.6)
    ax3.scatter(trajectory_pca[0, 0], trajectory_pca[0, 1], c='green', s=100, label='Start')
    ax3.scatter(trajectory_pca[-1, 0], trajectory_pca[-1, 1], c='red', s=100, label='End')
    ax3.set_xlabel('PC1')
    ax3.set_ylabel('PC2')
    ax3.set_title('Transform Sequence Trajectory')
    ax3.legend()
    ax3.grid(True, alpha=0.3)
    
    # Distance preservation analysis
    ax4 = fig.add_subplot(2, 3, 4)
    
    # Sample random key pairs
    n_pairs = 100
    original_distances = []
    transformed_distances = []
    
    for _ in range(n_pairs):
        k1 = random.randint(1, N-1)
        k2 = random.randint(1, N-1)
        
        # Original distance
        orig_dist = bin(k1 ^ k2).count('1')
        original_distances.append(orig_dist)
        
        # Distance after both transformed by add_n/16
        k1_trans = (k1 + N//16) % N
        k2_trans = (k2 + N//16) % N
        trans_dist = bin(k1_trans ^ k2_trans).count('1')
        transformed_distances.append(trans_dist)
    
    ax4.scatter(original_distances, transformed_distances, alpha=0.5)
    ax4.plot([0, 256], [0, 256], 'r--', label='y=x')
    ax4.set_xlabel('Original Distance')
    ax4.set_ylabel('Distance after add_n/16')
    ax4.set_title('Distance Preservation')
    ax4.legend()
    ax4.grid(True, alpha=0.3)
    
    # Correlation
    corr, p_value = pearsonr(original_distances, transformed_distances)
    ax4.text(0.1, 0.9, f'Correlation: {corr:.3f}\np-value: {p_value:.3e}', 
             transform=ax4.transAxes, bbox=dict(boxstyle="round,pad=0.3", facecolor="yellow"))
    
    # Manifold analysis using Isomap
    ax5 = fig.add_subplot(2, 3, 5)
    
    # Use subset for computational efficiency
    subset_size = 500
    subset_indices = random.sample(range(len(keys)), min(subset_size, len(keys)))
    subset_features = feature_matrix_scaled[subset_indices]
    
    # Isomap to find intrinsic dimensionality
    n_neighbors = 10
    isomap = Isomap(n_neighbors=n_neighbors, n_components=2)
    isomap_result = isomap.fit_transform(subset_features)
    
    ax5.scatter(isomap_result[:, 0], isomap_result[:, 1], 
               c=range(len(isomap_result)), cmap='viridis', alpha=0.6)
    ax5.set_xlabel('Isomap Component 1')
    ax5.set_ylabel('Isomap Component 2')
    ax5.set_title(f'Isomap Embedding (n_neighbors={n_neighbors})')
    
    # Network analysis of transform relationships
    ax6 = fig.add_subplot(2, 3, 6)
    
    # Build graph of close keys
    G = nx.Graph()
    threshold_distance = 50  # bits
    
    sample_keys = random.sample(keys, min(100, len(keys)))
    for i, k1 in enumerate(sample_keys):
        for j, k2 in enumerate(sample_keys[i+1:], i+1):
            dist = bin(k1 ^ k2).count('1')
            if dist < threshold_distance:
                G.add_edge(i, j, weight=1/dist)
    
    # Draw network
    if len(G.nodes()) > 0:
        pos = nx.spring_layout(G, k=1/np.sqrt(len(G.nodes())))
        nx.draw(G, pos, ax=ax6, node_size=50, alpha=0.6, 
                with_labels=False, edge_color='gray', node_color='blue')
        ax6.set_title(f'Key Proximity Network (<{threshold_distance} bits)')
    
    plt.tight_layout()
    plt.savefig('ecc_geometry_analysis.png', dpi=300, bbox_inches='tight')
    plt.show()
    
    return {
        'pca': pca,
        'feature_importance': feature_importance,
        'correlation': corr,
        'manifold_dim': isomap.reconstruction_error()
    }

def analyze_group_structure():
    """Analyze the algebraic group structure"""
    
    print("\n🔬 Analyzing Algebraic Group Structure...")
    
    # Test for hidden subgroups
    # Check if certain operations create cosets
    
    test_elements = []
    results = {}
    
    # Test different potential subgroup generators
    generators = {
        'g_n/256': N // 256,
        'g_n/16': N // 16,
        'g_2': 2,
        'g_sqrt_n': int(np.sqrt(N)),
        'g_special': 0x5555555555555555555555555555555555555555555555555555555555555555,
    }
    
    for gen_name, g in generators.items():
        if g >= N:
            continue
            
        # Generate coset
        coset = set()
        current = 1
        for i in range(min(1000, N)):
            current = (current * g) % N
            if current == 1:
                break
            coset.add(current)
        
        results[gen_name] = {
            'order': len(coset) + 1,
            'is_cyclic': current == 1,
            'sample': list(coset)[:10]
        }
    
    # Test for quotient group structure
    # Does k -> k + n/256 create equivalence classes?
    
    equivalence_test = []
    for _ in range(100):
        k = random.randint(1, N-1)
        k_class = []
        
        # Generate equivalence class
        for i in range(256):
            k_equiv = (k + i * (N // 256)) % N
            k_class.append(k_equiv)
        
        # Check if transforms preserve class membership
        k_trans = (k * 2) % N  # double
        k_trans_class = (k_trans // (N // 256)) % 256
        
        equivalence_test.append({
            'original_class': k // (N // 256) % 256,
            'transformed_class': k_trans_class,
            'preserved': (k // (N // 256) % 256) == k_trans_class
        })
    
    preservation_rate = sum(1 for e in equivalence_test if e['preserved']) / len(equivalence_test)
    
    print("\n📊 Subgroup Analysis:")
    for gen_name, data in results.items():
        print(f"\nGenerator {gen_name}:")
        print(f"  Order: {data['order']}")
        print(f"  Cyclic: {data['is_cyclic']}")
    
    print(f"\n🎯 Equivalence class preservation rate: {preservation_rate:.1%}")
    
    return results, preservation_rate

def find_the_shape():
    """Main analysis to determine the shape of secp256k1"""
    
    print("\n" + "="*60)
    print("🌌 DISCOVERING THE TRUE SHAPE OF SECP256K1")
    print("="*60)
    
    # 1. Geometric analysis
    geo_results = analyze_transform_geometry()
    
    # 2. Algebraic structure
    alg_results, preservation = analyze_group_structure()
    
    # 3. Synthesize findings
    print("\n" + "="*60)
    print("📐 THE SHAPE OF SECP256K1:")
    print("="*60)
    
    print("\n1. DIMENSIONALITY:")
    print(f"   - PCA suggests effective dimensionality: ~{sum(geo_results['pca'].explained_variance_ratio_[:10]):.0%} in 10 dims")
    print(f"   - Manifold reconstruction error: {geo_results['manifold_dim']:.3f}")
    
    print("\n2. GEOMETRIC STRUCTURE:")
    print("   - Primary axis defined by:", geo_results['feature_importance'][0])
    print(f"   - Distance correlation after transforms: {geo_results['correlation']:.3f}")
    
    print("\n3. ALGEBRAIC STRUCTURE:")
    for gen_name, data in alg_results.items():
        if data['is_cyclic']:
            print(f"   - Found cyclic subgroup of order {data['order']} generated by {gen_name}")
    
    print("\n4. HYPOTHESIS - The shape is:")
    if preservation > 0.8:
        print("   🔥 A QUOTIENT GROUP STRUCTURE!")
        print("   - Keys live in equivalence classes of size ~256")
        print("   - Transforms navigate between classes predictably")
        print("   - The 'true' space is N/256 dimensional, not N!")
    elif geo_results['correlation'] > 0.9:
        print("   🔥 A HYPERBOLIC MANIFOLD!")
        print("   - Distance-preserving transforms suggest hyperbolic geometry")
        print("   - Keys cluster along geodesics")
    else:
        print("   🔥 A TORUS-LIKE STRUCTURE!")
        print("   - Cyclic behavior suggests toroidal topology")
        print("   - Multiple independent cyclic dimensions")
    
    # The smoking gun test
    print("\n5. THE FORMULA:")
    print("   If secp256k1 has quotient structure with classes of size 256:")
    print("   Then any key k can reach any key k' via:")
    print("   k' ≈ F(k) = transform_sequence(k) + (k' mod (n/256)) * (n/256)")
    print("\n   This would explain why transforms + small adjustments work!")
    
    return geo_results, alg_results

if __name__ == "__main__":
    find_the_shape()