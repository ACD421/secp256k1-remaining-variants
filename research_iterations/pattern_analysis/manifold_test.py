#!/usr/bin/env python3
"""
ECC Transformation Manifold Test - NO GA INVOLVED
Tests if mathematical transformations alone create exploitable structure
"""

import numpy as np
import hashlib
from typing import List, Tuple, Dict
import random
from ecdsa import SECP256k1, SigningKey
import umap
import matplotlib.pyplot as plt
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
import seaborn as sns

# secp256k1 parameters
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F

def modinv(a: int, m: int) -> int:
    """Modular inverse"""
    def extended_gcd(a, b):
        if a == 0:
            return b, 0, 1
        gcd, x1, y1 = extended_gcd(b % a, a)
        x = y1 - (b // a) * x1
        y = x1
        return gcd, x, y
    
    gcd, x, _ = extended_gcd(a % m, m)
    if gcd != 1:
        return None
    return (x % m + m) % m

def apply_transformations(key_int: int) -> Dict[str, int]:
    """Apply all transformations that showed promise in GA results"""
    transforms = {}
    
    # Original
    transforms['original'] = key_int
    
    # Fractional curve order additions
    fractions = [256, 128, 64, 32, 16, 8, 512, 1024, 17, 257]
    for frac in fractions:
        transforms[f'add_n/{frac}'] = (key_int + N // frac) % N
        transforms[f'sub_n/{frac}'] = (key_int - N // frac) % N
        transforms[f'xor_n/{frac}'] = key_int ^ (N // frac)
    
    # Multiplicative inverses
    if key_int % N != 0:
        inv = modinv(key_int, N)
        if inv:
            transforms['inverse_1/k'] = inv
            transforms['inverse_2/k'] = (2 * inv) % N
            for mult in [3, 4, 5, 7, 8, 11]:
                if (key_int * mult) % N != 0:
                    inv_mult = modinv((key_int * mult) % N, N)
                    if inv_mult:
                        transforms[f'inverse_1/{mult}k'] = inv_mult
    
    # Mirror and complement
    transforms['mirror_n-k'] = (N - key_int) % N
    transforms['complement'] = (N - key_int - 1) % N
    
    # XOR patterns
    patterns = [
        (0x5555555555555555555555555555555555555555555555555555555555555555, 'xor_5555'),
        (0xAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA, 'xor_aaaa'),
        (0x3333333333333333333333333333333333333333333333333333333333333333, 'xor_3333'),
        (0xCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCC, 'xor_cccc'),
        (0x0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F, 'xor_0f0f'),
        (0xF0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0F0, 'xor_f0f0'),
        (0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF, 'xor_ffff'),
    ]
    
    for pattern, name in patterns:
        result = key_int ^ pattern
        if 0 < result < N:
            transforms[name] = result
    
    # Mathematical operations
    if key_int < N // 2:
        transforms['double'] = (key_int * 2) % N
    transforms['half'] = (key_int * modinv(2, N)) % N if modinv(2, N) else key_int
    transforms['square'] = (key_int * key_int) % N
    transforms['sqrt'] = int(pow(key_int, (N + 1) // 4, N))  # Only valid for some curves
    
    # Add half order
    transforms['add_half_n'] = (key_int + N // 2) % N
    
    # Bit operations
    transforms['rotate_left_1'] = ((key_int << 1) | (key_int >> 255)) & ((1 << 256) - 1)
    transforms['rotate_right_1'] = ((key_int >> 1) | (key_int << 255)) & ((1 << 256) - 1)
    
    # Field arithmetic
    transforms['mod_p'] = key_int % P
    
    # Endianness
    key_bytes = key_int.to_bytes(32, 'big')
    transforms['byte_reverse'] = int.from_bytes(key_bytes[::-1], 'big')
    
    # Remove any invalid results
    valid_transforms = {}
    for name, value in transforms.items():
        if 0 < value < N:
            valid_transforms[name] = value
    
    return valid_transforms

def generate_test_data(n_random: int = 10000, n_true: int = 100):
    """Generate random keys and true key pairs"""
    print(f"Generating {n_random} random keys and {n_true} true key pairs...")
    
    # Random keys (not from ECC)
    random_keys = []
    for _ in range(n_random):
        key = random.randint(1, N-1)
        random_keys.append(key)
    
    # True private keys (with known public keys)
    true_keys = []
    true_pubkeys = []
    for _ in range(n_true):
        sk = SigningKey.generate(curve=SECP256k1)
        private_key_int = int.from_bytes(sk.to_string(), 'big')
        true_keys.append(private_key_int)
        # Get public key for verification
        vk = sk.verifying_key
        true_pubkeys.append(vk.to_string())
    
    return random_keys, true_keys, true_pubkeys

def create_feature_vectors(keys: List[int]) -> np.ndarray:
    """Convert keys to feature vectors for UMAP"""
    # Use multiple representations
    vectors = []
    
    for key in keys:
        features = []
        
        # Bit representation (sample bits)
        for bit_pos in [0, 1, 2, 4, 8, 16, 32, 64, 128, 255]:
            features.append(float((key >> bit_pos) & 1))
        
        # Byte representation (sample bytes)
        key_bytes = key.to_bytes(32, 'big')
        for byte_pos in [0, 1, 2, 4, 8, 16, 31]:
            features.append(float(key_bytes[byte_pos]) / 255.0)
        
        # Mathematical properties
        features.append(float(key % 256) / 255.0)
        features.append(float(key % 65536) / 65535.0)
        features.append(float(bin(key).count('1')) / 256.0)  # Hamming weight
        features.append(float(key % 1000000) / 1000000.0)
        
        # Curve-specific properties
        features.append(float(key % 1009) / 1009.0)  # Small prime
        features.append(float(key % 65537) / 65537.0)  # Fermat prime
        
        vectors.append(features)
    
    return np.array(vectors)

def compute_distances(key1: int, key2: int) -> int:
    """Compute bit distance between two keys"""
    xor = key1 ^ key2
    return bin(xor).count('1')

def analyze_manifold_structure():
    """Main analysis function"""
    # Generate test data
    random_keys, true_keys, true_pubkeys = generate_test_data(n_random=5000, n_true=50)
    
    print("\nApplying transformations to random keys...")
    all_points = []
    labels = []
    types = []
    
    # Track which keys get close to true keys
    close_encounters = []
    
    # Process random keys and their transforms
    sample_size = min(1000, len(random_keys))  # Limit for visualization
    for i, key in enumerate(random_keys[:sample_size]):
        if i % 100 == 0:
            print(f"Processing random key {i}/{sample_size}")
        
        transforms = apply_transformations(key)
        
        for transform_name, transformed_key in transforms.items():
            all_points.append(transformed_key)
            labels.append(f'random_{i}_{transform_name}')
            types.append('random_transformed' if transform_name != 'original' else 'random_original')
            
            # Check distance to all true keys
            for j, true_key in enumerate(true_keys):
                dist = compute_distances(transformed_key, true_key)
                if dist < 120:  # If within 2^120
                    close_encounters.append({
                        'random_idx': i,
                        'true_idx': j,
                        'transform': transform_name,
                        'distance': dist,
                        'random_key': key,
                        'transformed_key': transformed_key,
                        'true_key': true_key
                    })
    
    # Add true keys
    for i, key in enumerate(true_keys):
        all_points.append(key)
        labels.append(f'true_{i}')
        types.append('true_key')
    
    print(f"\nTotal points for analysis: {len(all_points)}")
    print(f"Close encounters found: {len(close_encounters)}")
    
    # Report close encounters
    if close_encounters:
        print("\n🚨 CLOSE ENCOUNTERS DETECTED!")
        close_encounters.sort(key=lambda x: x['distance'])
        for encounter in close_encounters[:10]:  # Top 10
            print(f"   Random key {encounter['random_idx']} with transform '{encounter['transform']}'")
            print(f"   Distance to true key {encounter['true_idx']}: 2^{encounter['distance']}")
            print(f"   Random: 0x{encounter['random_key']:064x}")
            print(f"   Transformed: 0x{encounter['transformed_key']:064x}")
            print(f"   True: 0x{encounter['true_key']:064x}")
            print()
    
    # Create feature vectors
    print("\nCreating feature vectors...")
    feature_vectors = create_feature_vectors(all_points)
    
    # UMAP embedding
    print("\nRunning UMAP...")
    reducer = umap.UMAP(n_neighbors=15, min_dist=0.1, n_components=2, random_state=42)
    embedding = reducer.fit_transform(feature_vectors)
    
    # Create visualization
    plt.figure(figsize=(20, 6))
    
    # Plot 1: All points
    plt.subplot(1, 3, 1)
    type_to_color = {
        'random_original': 'lightblue',
        'random_transformed': 'blue',
        'true_key': 'red'
    }
    
    for point_type, color in type_to_color.items():
        mask = np.array(types) == point_type
        plt.scatter(embedding[mask, 0], embedding[mask, 1], 
                   c=color, s=10 if 'random' in point_type else 100,
                   alpha=0.3 if 'random' in point_type else 1.0,
                   label=point_type)
    
    # Highlight close encounters
    if close_encounters:
        close_points = []
        for encounter in close_encounters[:20]:  # Top 20
            # Find the index of this transformed key
            for idx, label in enumerate(labels):
                if (label == f"random_{encounter['random_idx']}_{encounter['transform']}"):
                    close_points.append(idx)
                    break
        
        if close_points:
            plt.scatter(embedding[close_points, 0], embedding[close_points, 1],
                       c='green', s=200, marker='*', edgecolors='black',
                       label=f'Close encounters (<2^120)', zorder=5)
    
    plt.title('UMAP: Random Keys + Transforms vs True Keys')
    plt.legend()
    
    # Plot 2: Focus on best transforms
    plt.subplot(1, 3, 2)
    
    # Find which transforms work best
    transform_stats = {}
    for encounter in close_encounters:
        transform = encounter['transform']
        if transform not in transform_stats:
            transform_stats[transform] = []
        transform_stats[transform].append(encounter['distance'])
    
    # Get best transforms
    best_transforms = []
    for transform, distances in transform_stats.items():
        avg_dist = np.mean(distances)
        best_transforms.append((transform, avg_dist, len(distances)))
    best_transforms.sort(key=lambda x: x[1])
    
    print("\n📊 BEST TRANSFORMATIONS:")
    print(f"{'Transform':<20} | {'Avg 2^x':<10} | {'Count':<10}")
    print("-" * 45)
    for transform, avg_dist, count in best_transforms[:10]:
        print(f"{transform:<20} | 2^{avg_dist:<8.1f} | {count:<10}")
    
    # Plot just best transform types
    if best_transforms:
        best_transform_name = best_transforms[0][0]
        
        # Plot original random, best transform, and true keys
        orig_mask = np.array([t == 'random_original' for t in types])
        best_mask = np.array([best_transform_name in l for l in labels])
        true_mask = np.array([t == 'true_key' for t in types])
        
        plt.scatter(embedding[orig_mask, 0], embedding[orig_mask, 1],
                   c='lightgray', s=10, alpha=0.3, label='Random original')
        plt.scatter(embedding[best_mask, 0], embedding[best_mask, 1],
                   c='blue', s=20, alpha=0.5, label=f'Transform: {best_transform_name}')
        plt.scatter(embedding[true_mask, 0], embedding[true_mask, 1],
                   c='red', s=100, marker='*', label='True keys')
        
        plt.title(f'Best Transform: {best_transform_name}')
        plt.legend()
    
    # Plot 3: Distance distribution
    plt.subplot(1, 3, 3)
    
    # Calculate minimum distance from each random key to nearest true key
    min_distances_original = []
    min_distances_best = []
    
    for i in range(min(100, len(random_keys))):
        key = random_keys[i]
        
        # Original distance
        min_dist_orig = min(compute_distances(key, true_key) for true_key in true_keys[:10])
        min_distances_original.append(min_dist_orig)
        
        # Best transformed distance
        transforms = apply_transformations(key)
        min_dist_transform = 256
        for _, transformed_key in transforms.items():
            for true_key in true_keys[:10]:
                dist = compute_distances(transformed_key, true_key)
                min_dist_transform = min(min_dist_transform, dist)
        min_distances_best.append(min_dist_transform)
    
    plt.hist(min_distances_original, bins=30, alpha=0.5, label='Original', density=True)
    plt.hist(min_distances_best, bins=30, alpha=0.5, label='Best transform', density=True)
    plt.axvline(x=128, color='red', linestyle='--', label='Expected random')
    plt.xlabel('Bit distance to nearest true key')
    plt.ylabel('Density')
    plt.title('Distance Distribution')
    plt.legend()
    
    plt.tight_layout()
    plt.savefig('ecc_manifold_test.png', dpi=300, bbox_inches='tight')
    plt.show()
    
    # Statistical test
    print("\n📈 STATISTICAL ANALYSIS:")
    print(f"Original keys - Mean distance: {np.mean(min_distances_original):.1f} bits")
    print(f"Original keys - Min distance: {np.min(min_distances_original)} bits")
    print(f"Transformed keys - Mean distance: {np.mean(min_distances_best):.1f} bits")
    print(f"Transformed keys - Min distance: {np.min(min_distances_best)} bits")
    print(f"Improvement: {np.mean(min_distances_original) - np.mean(min_distances_best):.1f} bits")
    
    # The killer statistic
    close_count = sum(1 for d in min_distances_best if d < 120)
    print(f"\n🎯 Keys within 2^120 of a true key: {close_count}/{len(min_distances_best)}")
    
    if close_count > len(min_distances_best) * 0.001:  # More than 0.1% get suspiciously close
        print("\n🚨🚨🚨 CRITICAL DISCOVERY 🚨🚨🚨")
        print("Random keys with transforms are getting FAR closer to true keys than expected!")
        print("This suggests a FUNDAMENTAL MATHEMATICAL VULNERABILITY in secp256k1!")
    else:
        print("\n✅ No systematic vulnerability detected")
        print("Transforms don't create exploitable paths to true keys")
    
    return close_encounters, transform_stats

if __name__ == "__main__":
    print("🔬 ECC TRANSFORMATION MANIFOLD TEST")
    print("=" * 50)
    print("Testing if mathematical transformations alone create")
    print("exploitable structure in secp256k1 - NO GA INVOLVED!")
    print("=" * 50)
    
    close_encounters, transform_stats = analyze_manifold_structure()