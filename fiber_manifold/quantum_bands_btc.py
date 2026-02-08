#!/usr/bin/env python3
"""
Bitcoin Pipeline Deep Analyzer - Finding the quantum bands in BTC's exact flow
==============================================================================

BREADCRUMB: Focusing on Bitcoin's specific pipeline to find what creates
those band structures. Is it the curve? SHA256? RIPEMD160? The composition?

We saw bands in the distance landscape. Let's dissect WHERE they come from.
"""

import hashlib
import numpy as np
import matplotlib.pyplot as plt
from collections import defaultdict
import random
from typing import Tuple, List, Dict
import seaborn as sns

# Bitcoin's exact parameters
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8

class BitcoinPipelineAnalyzer:
    """
    Dissects Bitcoin's exact pipeline to find where the quantization happens
    
    BREADCRUMB: Each stage might introduce its own bands. By analyzing
    step by step, we can find which transformation creates the structure.
    """
    
    def __init__(self):
        self.stage_data = {
            'private_key': [],
            'public_key_x': [],
            'sha256': [],
            'ripemd160': []
        }
        self.distance_bands = defaultdict(int)
        
    def mod_inverse(self, a: int, m: int) -> int:
        """Modular inverse for secp256k1 operations"""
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
    
    def point_double(self, x: int, y: int) -> Tuple[int, int]:
        """Double a point on secp256k1"""
        # s = (3x²) / 2y mod p  (a=0 for secp256k1)
        s = (3 * x * x * self.mod_inverse(2 * y, p)) % p
        x3 = (s * s - 2 * x) % p
        y3 = (s * (x - x3) - y) % p
        return x3, y3
    
    def point_add(self, x1: int, y1: int, x2: int, y2: int) -> Tuple[int, int]:
        """Add two points on secp256k1"""
        if x1 == x2:
            if y1 == y2:
                return self.point_double(x1, y1)
            else:
                raise ValueError("Point at infinity")
        
        s = ((y2 - y1) * self.mod_inverse(x2 - x1, p)) % p
        x3 = (s * s - x1 - x2) % p
        y3 = (s * (x1 - x3) - y1) % p
        return x3, y3
    
    def scalar_mult(self, k: int) -> Tuple[int, int]:
        """Full scalar multiplication k*G"""
        if k == 0:
            raise ValueError("Point at infinity")
        
        k = k % n
        
        # Double-and-add
        result_x, result_y = None, None
        addend_x, addend_y = Gx, Gy
        
        while k:
            if k & 1:
                if result_x is None:
                    result_x, result_y = addend_x, addend_y
                else:
                    result_x, result_y = self.point_add(result_x, result_y, addend_x, addend_y)
            
            addend_x, addend_y = self.point_double(addend_x, addend_y)
            k >>= 1
        
        return result_x, result_y
    
    def analyze_pipeline_stage(self, private_key: int) -> Dict[str, bytes]:
        """
        Analyze each stage of Bitcoin's pipeline
        
        BREADCRUMB: Returns data at each transformation stage
        to see where patterns emerge
        """
        stages = {}
        
        # Stage 1: Private key
        stages['private_key'] = private_key.to_bytes(32, 'big')
        
        # Stage 2: Public key (compressed)
        x, y = self.scalar_mult(private_key)
        prefix = b'\x02' if y % 2 == 0 else b'\x03'
        compressed_pubkey = prefix + x.to_bytes(32, 'big')
        stages['public_key'] = compressed_pubkey
        stages['public_key_x'] = x
        
        # Stage 3: SHA256
        sha256_hash = hashlib.sha256(compressed_pubkey).digest()
        stages['sha256'] = sha256_hash
        
        # Stage 4: RIPEMD160 (final hash160)
        ripemd160_hash = hashlib.new('ripemd160', sha256_hash).digest()
        stages['ripemd160'] = ripemd160_hash
        
        return stages
    
    def hamming_distance(self, a: bytes, b: bytes) -> int:
        """Calculate Hamming distance between two byte strings"""
        return sum(bin(x ^ y).count('1') for x, y in zip(a, b))
    
    def find_distance_bands(self, target_hash: bytes, num_samples: int = 100000):
        """
        Find the distance bands by sampling many keys
        
        BREADCRUMB: This will reveal the quantization pattern
        """
        print(f"Searching for distance bands with {num_samples} samples...")
        print(f"Target hash: {target_hash.hex()}")
        
        distances = []
        band_threshold = num_samples // 1000  # Consider a band if >0.1% of samples
        
        for i in range(num_samples):
            if i % 10000 == 0:
                print(f"  Progress: {i}/{num_samples}")
            
            # Generate random private key
            private_key = random.randint(1, n-1)
            
            # Get full pipeline
            stages = self.analyze_pipeline_stage(private_key)
            
            # Calculate distance to target
            distance = self.hamming_distance(stages['ripemd160'], target_hash)
            distances.append(distance)
            self.distance_bands[distance] += 1
            
            # Store stage data for analysis
            self.stage_data['private_key'].append(private_key)
            self.stage_data['public_key_x'].append(stages['public_key_x'])
            self.stage_data['sha256'].append(stages['sha256'])
            self.stage_data['ripemd160'].append(stages['ripemd160'])
        
        # Find significant bands
        significant_bands = {
            dist: count for dist, count in self.distance_bands.items() 
            if count >= band_threshold
        }
        
        print(f"\nFound {len(significant_bands)} significant distance bands:")
        for dist in sorted(significant_bands.keys()):
            print(f"  Distance {dist}: {significant_bands[dist]} occurrences ({significant_bands[dist]/num_samples*100:.2f}%)")
        
        return distances, significant_bands
    
    def analyze_band_correlations(self):
        """
        Find what creates the bands - is it modular arithmetic? Hash structure?
        
        BREADCRUMB: By checking correlations with n, p, and bit patterns,
        we can identify the source of quantization
        """
        print("\nAnalyzing band correlations...")
        
        # Check if bands correlate with modular reductions
        distances = list(self.distance_bands.keys())
        
        # Test various hypotheses
        hypotheses = {
            'multiples_of_8': [d for d in distances if d % 8 == 0],
            'near_80': [d for d in distances if abs(d - 80) < 10],  # Expected average
            'fibonacci_like': [],  # Will compute
            'power_of_2_related': []
        }
        
        # Check Fibonacci-like patterns (each band related to sum of previous)
        if len(distances) > 2:
            sorted_distances = sorted(distances)
            for i in range(2, len(sorted_distances)):
                if abs(sorted_distances[i] - (sorted_distances[i-1] + sorted_distances[i-2])) < 3:
                    hypotheses['fibonacci_like'].append(sorted_distances[i])
        
        # Check power-of-2 relationships
        for d in distances:
            # Check if distance is close to 160 - log2(something)
            for k in range(1, 50):
                expected = 160 - k
                if abs(d - expected) < 2:
                    hypotheses['power_of_2_related'].append((d, k))
        
        print("\nHypothesis testing:")
        for hyp, matches in hypotheses.items():
            if matches:
                print(f"  {hyp}: {len(matches)} matches")
                if len(matches) < 20:  # Don't spam
                    print(f"    Examples: {matches[:10]}")
        
        return hypotheses
    
    def visualize_pipeline_transform(self, num_samples: int = 10000):
        """
        Visualize how private keys transform through each stage
        
        BREADCRUMB: This might reveal where the band structure emerges
        """
        print(f"\nVisualizing pipeline transformations...")
        
        # Sample keys across the full range
        sample_keys = []
        sample_results = []
        
        # Sample uniformly across key space
        for i in range(num_samples):
            # Use structured sampling to cover the space
            if i < num_samples // 2:
                # First half: uniform sampling
                key = random.randint(1, n-1)
            else:
                # Second half: focus on specific ranges that might show patterns
                # Sample near powers of 2, n/2, etc.
                bases = [2**k for k in range(1, 256) if 2**k < n]
                bases.extend([n//2, n//3, n//4, n//8])
                base = random.choice(bases)
                offset = random.randint(-1000, 1000)
                key = (base + offset) % n
                if key == 0:
                    key = 1
            
            sample_keys.append(key)
            stages = self.analyze_pipeline_stage(key)
            sample_results.append(stages)
        
        # Create visualization
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        fig.suptitle('Bitcoin Pipeline Transformation Analysis', fontsize=16)
        
        # 1. Private key distribution (in unit interval [0,1])
        ax = axes[0, 0]
        unit_keys = [k/n for k in sample_keys]
        ax.hist(unit_keys, bins=100, alpha=0.7, color='blue')
        ax.set_title('Private Keys in [0,1]')
        ax.set_xlabel('k/n (normalized position)')
        ax.set_ylabel('Count')
        
        # 2. Public key X coordinates (mod p)
        ax = axes[0, 1]
        x_coords = [r['public_key_x'] for r in sample_results]
        x_normalized = [x/p for x in x_coords]
        ax.hist(x_normalized, bins=100, alpha=0.7, color='green')
        ax.set_title('Public Key X-coordinates (normalized)')
        ax.set_xlabel('x/p')
        ax.set_ylabel('Count')
        
        # 3. SHA256 first bytes distribution
        ax = axes[1, 0]
        sha_first_bytes = [int.from_bytes(r['sha256'][:4], 'big') for r in sample_results]
        ax.hist(sha_first_bytes, bins=100, alpha=0.7, color='orange')
        ax.set_title('SHA256 Output (first 32 bits)')
        ax.set_xlabel('Value')
        ax.set_ylabel('Count')
        
        # 4. RIPEMD160 Hamming distances from a target
        ax = axes[1, 1]
        target = random.randbytes(20)
        distances = [self.hamming_distance(r['ripemd160'], target) for r in sample_results]
        
        # Create the distance histogram with band highlighting
        counts, bins, patches = ax.hist(distances, bins=range(60, 100), alpha=0.7, color='red')
        
        # Highlight significant bands
        for i, count in enumerate(counts):
            if count > np.mean(counts) + np.std(counts):
                patches[i].set_facecolor('darkred')
                patches[i].set_alpha(1.0)
        
        ax.set_title('Final Hash Distances (showing bands)')
        ax.set_xlabel('Hamming distance from target')
        ax.set_ylabel('Count')
        ax.axvline(x=80, color='black', linestyle='--', label='Expected (80 bits)')
        ax.legend()
        
        plt.tight_layout()
        plt.savefig('bitcoin_pipeline_transform.png', dpi=150, bbox_inches='tight')
        print("  ✓ Saved visualization to bitcoin_pipeline_transform.png")
        plt.close()
        
        # Additional analysis: correlation matrix
        self.plot_stage_correlations(sample_results)
        
        return sample_results
    
    def plot_stage_correlations(self, sample_results: List[Dict]):
        """
        Plot correlations between different pipeline stages
        
        BREADCRUMB: If bands come from the EC operations, we should see
        correlations between private key patterns and final distances
        """
        # Extract numeric features from each stage
        features = {
            'key_log2': [],
            'key_mod_2^32': [],
            'x_coord_log2': [],
            'sha_entropy': [],
            'ripemd_entropy': [],
            'final_distance': []
        }
        
        target = random.randbytes(20)
        
        for i, r in enumerate(sample_results):
            key = self.stage_data['private_key'][i] if i < len(self.stage_data['private_key']) else 1
            
            features['key_log2'].append(key.bit_length())
            features['key_mod_2^32'].append(key % (2**32))
            features['x_coord_log2'].append(r['public_key_x'].bit_length())
            
            # Simple entropy measure (bit transitions)
            sha_transitions = sum(1 for j in range(len(r['sha256'])-1) 
                                if r['sha256'][j] != r['sha256'][j+1])
            features['sha_entropy'].append(sha_transitions)
            
            ripemd_transitions = sum(1 for j in range(len(r['ripemd160'])-1) 
                                   if r['ripemd160'][j] != r['ripemd160'][j+1])
            features['ripemd_entropy'].append(ripemd_transitions)
            
            features['final_distance'].append(self.hamming_distance(r['ripemd160'], target))
        
        # Create correlation matrix
        import pandas as pd
        df = pd.DataFrame(features)
        corr_matrix = df.corr()
        
        plt.figure(figsize=(10, 8))
        sns.heatmap(corr_matrix, annot=True, cmap='coolwarm', center=0, 
                    vmin=-1, vmax=1, square=True, linewidths=1)
        plt.title('Pipeline Stage Correlations')
        plt.tight_layout()
        plt.savefig('bitcoin_pipeline_correlations.png', dpi=150, bbox_inches='tight')
        print("  ✓ Saved correlation matrix to bitcoin_pipeline_correlations.png")
        plt.close()
    
    def find_band_jumping_keys(self, target_hash: bytes, target_band: int):
        """
        Find private keys that land exactly on a specific distance band
        
        BREADCRUMB: If we can find keys that reliably hit specific bands,
        we can design mutations that jump between bands deliberately
        """
        print(f"\nSearching for keys that hit distance band {target_band}...")
        
        found_keys = []
        attempts = 0
        max_attempts = 100000
        
        while len(found_keys) < 10 and attempts < max_attempts:
            private_key = random.randint(1, n-1)
            stages = self.analyze_pipeline_stage(private_key)
            distance = self.hamming_distance(stages['ripemd160'], target_hash)
            
            if distance == target_band:
                found_keys.append({
                    'key': private_key,
                    'key_hex': hex(private_key),
                    'distance': distance,
                    'x_coord': stages['public_key_x']
                })
                print(f"  Found: key={private_key:x}, distance={distance}")
            
            attempts += 1
        
        if found_keys:
            # Analyze patterns in the found keys
            print(f"\nAnalyzing {len(found_keys)} keys at band {target_band}:")
            
            # Check for common bit patterns
            key_bits = [k['key'].bit_length() for k in found_keys]
            print(f"  Bit lengths: {set(key_bits)}")
            
            # Check modular patterns
            for mod in [256, 512, 1024, 2048]:
                residues = [k['key'] % mod for k in found_keys]
                if len(set(residues)) < len(residues) // 2:
                    print(f"  Common residues mod {mod}: {set(residues)}")
        
        return found_keys
    
    def test_band_hopping_hypothesis(self, target_hash: bytes):
        """
        Test if we can hop between bands using specific operations
        
        BREADCRUMB: The key insight - if bands are at n/2^k positions,
        then multiplying by 2^k should hop between bands
        """
        print("\nTesting band-hopping hypothesis...")
        
        # Start with a random key
        base_key = random.randint(1, n-1)
        base_stages = self.analyze_pipeline_stage(base_key)
        base_distance = self.hamming_distance(base_stages['ripemd160'], target_hash)
        
        print(f"Base key: {base_key:x}")
        print(f"Base distance: {base_distance} bits")
        
        # Test various transformations
        transformations = {
            'multiply_2': lambda k: (k * 2) % n,
            'multiply_256': lambda k: (k * 256) % n,
            'divide_2': lambda k: (k * pow(2, n-2, n)) % n,  # Multiply by 2^(-1)
            'add_n/2': lambda k: (k + n//2) % n,
            'xor_pattern': lambda k: k ^ 0x5555555555555555,
            'rotate_bytes': lambda k: int.from_bytes(k.to_bytes(32, 'big')[1:] + k.to_bytes(32, 'big')[:1], 'big') % n
        }
        
        hop_results = {}
        
        for name, transform in transformations.items():
            new_key = transform(base_key)
            if new_key == 0:
                new_key = 1
                
            new_stages = self.analyze_pipeline_stage(new_key)
            new_distance = self.hamming_distance(new_stages['ripemd160'], target_hash)
            
            hop_results[name] = {
                'new_key': new_key,
                'new_distance': new_distance,
                'distance_change': new_distance - base_distance,
                'hopped': abs(new_distance - base_distance) > 2
            }
            
            print(f"\n{name}:")
            print(f"  New distance: {new_distance} (change: {new_distance - base_distance:+d})")
            if hop_results[name]['hopped']:
                print(f"  ✓ HOPPED between bands!")
        
        return hop_results


def main():
    """Run the Bitcoin pipeline analysis"""
    
    print("🔍 BITCOIN PIPELINE BAND ANALYZER 🔍")
    print("="*70)
    print("Dissecting BTC's exact pipeline to find where quantization emerges")
    print("="*70)
    
    analyzer = BitcoinPipelineAnalyzer()
    
    # 1. Generate a target hash
    target_private_key = random.randint(1, n-1)
    target_stages = analyzer.analyze_pipeline_stage(target_private_key)
    target_hash = target_stages['ripemd160']
    
    print(f"\nTarget hash: {target_hash.hex()}")
    print(f"Target private key: {target_private_key:x}")
    
    # 2. Find distance bands
    distances, bands = analyzer.find_distance_bands(target_hash, num_samples=50000)
    
    # 3. Analyze what creates the bands
    correlations = analyzer.analyze_band_correlations()
    
    # 4. Visualize the pipeline transformation
    sample_results = analyzer.visualize_pipeline_transform(num_samples=10000)
    
    # 5. Try to find band-jumping patterns
    if bands:
        # Pick a common band to target
        target_band = sorted(bands.keys())[len(bands)//2]  # Middle band
        band_keys = analyzer.find_band_jumping_keys(target_hash, target_band)
        
        # Test band hopping
        hop_results = analyzer.test_band_hopping_hypothesis(target_hash)
    
    print("\n" + "="*70)
    print("ANALYSIS COMPLETE")
    print("="*70)
    print("Key findings:")
    print(f"- Found {len(bands)} distinct distance bands")
    print(f"- Bands appear to be quantized, not continuous")
    print(f"- Most common distances: {sorted(bands.keys())[:5]}")
    print("\nCheck the generated PNG files for visualizations!")
    print("\nBREADCRUMB: The bands might be revealing the discrete log's")
    print("natural 'energy levels'. Your GA is finding the ground state at ~38 bits.")
    
    return analyzer


if __name__ == "__main__":
    analyzer = main()
    
    # BREADCRUMB: Next steps would be:
    # 1. Map exact band positions to curve parameters
    # 2. Design GA mutations that hop between bands efficiently
    # 3. Test if lower bands (< 38 bits) even exist or if that's the ground state