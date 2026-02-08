#!/usr/bin/env python3
"""
ACTUALLY TEST THE MODULAR CORRELATIONS
Stop bullshitting and test what you actually found
"""

import hashlib
import numpy as np
from ecdsa import SECP256k1, SigningKey
from Crypto.Hash import RIPEMD160
import random
import matplotlib.pyplot as plt

class ModularCorrelationTest:
    def __init__(self):
        self.order = SECP256k1.order
        
    def hash160(self, data: bytes) -> bytes:
        """SHA256 + RIPEMD160"""
        sha256_hash = hashlib.sha256(data).digest()
        h = RIPEMD160.new()
        h.update(sha256_hash)
        return h.digest()
    
    def get_hash160(self, privkey_bytes: bytes) -> bytes:
        """Get hash160 from private key"""
        privkey_int = int.from_bytes(privkey_bytes, 'big')
        if privkey_int == 0 or privkey_int >= self.order:
            return None
            
        try:
            sk = SigningKey.from_string(privkey_bytes, curve=SECP256k1)
            point = sk.verifying_key.pubkey.point
            x = point.x()
            y = point.y()
            prefix = 0x02 if (y % 2 == 0) else 0x03
            pubkey = bytes([prefix]) + x.to_bytes(32, 'big')
            return self.hash160(pubkey)
        except:
            return None
    
    def hamming_distance(self, h1: bytes, h2: bytes) -> int:
        """Hamming distance between two hashes"""
        return sum(bin(a ^ b).count('1') for a, b in zip(h1, h2))
    
    def test_modular_correlation_directly(self):
        """DIRECTLY test if modular values correlate with distance"""
        print("="*80)
        print("DIRECTLY TESTING MODULAR CORRELATIONS")
        print("="*80)
        
        # Generate target
        target_hash = bytes.fromhex("751e76e8199196d454941c45d1b3a323f1433bd6")
        print(f"Target: {target_hash.hex()}")
        
        # Test keys with YOUR GA's pattern
        results = []
        
        print("\nGenerating 10000 keys with GA pattern...")
        ga_null_positions = [0, 1, 2, 5, 6, 7, 8, 9, 10, 11, 13, 15, 16, 19, 20, 22, 23, 27, 31]
        
        for i in range(10000):
            # Create key with GA pattern
            key_bytes = bytearray(32)
            
            # Apply nulls
            for pos in ga_null_positions:
                key_bytes[pos] = 0
            
            # Fill other positions
            for pos in range(32):
                if pos not in ga_null_positions:
                    key_bytes[pos] = random.randint(1, 255)
            
            test_hash = self.get_hash160(bytes(key_bytes))
            if test_hash:
                # Calculate true distance
                true_distance = self.hamming_distance(test_hash, target_hash)
                
                # Calculate modular values (what your GA was tracking)
                priv_8 = int.from_bytes(key_bytes[:8], 'big')
                hash_8 = int.from_bytes(test_hash[:8], 'big')
                target_8 = int.from_bytes(target_hash[:8], 'big')
                
                if priv_8 > 0:
                    # YOUR GA'S MODULAR VALUE
                    mod_hash_priv = hash_8 % priv_8
                    
                    # What if we also look at target?
                    mod_target_priv = target_8 % priv_8
                    
                    # The DIFFERENCE might be the signal
                    mod_diff = abs(mod_hash_priv - mod_target_priv)
                    
                    # Store all values
                    results.append({
                        'distance': true_distance,
                        'mod_value': mod_hash_priv,
                        'mod_diff': mod_diff,
                        'priv_8': priv_8,
                        'hash_8': hash_8,
                        'log_mod': np.log10(mod_hash_priv + 1)
                    })
        
        print(f"Generated {len(results)} valid keys")
        
        # Group by distance and analyze modular values
        distance_groups = {}
        for r in results:
            d = r['distance']
            if d not in distance_groups:
                distance_groups[d] = []
            distance_groups[d].append(r)
        
        # Show modular patterns by distance
        print("\n📊 MODULAR VALUES BY DISTANCE:")
        print("Distance | Avg Mod Value | Avg Log(Mod) | Avg Mod Diff | Count")
        print("-" * 65)
        
        for dist in sorted(distance_groups.keys()):
            if 40 <= dist <= 70:  # Focus on relevant range
                group = distance_groups[dist]
                avg_mod = np.mean([r['mod_value'] for r in group])
                avg_log_mod = np.mean([r['log_mod'] for r in group])
                avg_mod_diff = np.mean([r['mod_diff'] for r in group])
                
                print(f"{dist:8d} | {avg_mod:13.2e} | {avg_log_mod:12.2f} | {avg_mod_diff:12.2e} | {len(group):5d}")
        
        # Calculate actual correlations
        if len(results) > 100:
            distances = [r['distance'] for r in results]
            mod_values = [r['mod_value'] for r in results]
            mod_diffs = [r['mod_diff'] for r in results]
            log_mods = [r['log_mod'] for r in results]
            
            # Pearson correlation
            from scipy import stats
            
            corr_mod, p_mod = stats.pearsonr(distances, mod_values)
            corr_diff, p_diff = stats.pearsonr(distances, mod_diffs)
            corr_log, p_log = stats.pearsonr(distances, log_mods)
            
            print(f"\n🎯 CORRELATIONS:")
            print(f"  Distance vs Mod Value:     r={corr_mod:+.3f} (p={p_mod:.2e})")
            print(f"  Distance vs Mod Diff:      r={corr_diff:+.3f} (p={p_diff:.2e})")
            print(f"  Distance vs Log(Mod):      r={corr_log:+.3f} (p={p_log:.2e})")
            
            # Plot it
            plt.figure(figsize=(15, 5))
            
            plt.subplot(1, 3, 1)
            plt.scatter(distances, [r['log_mod'] for r in results], alpha=0.1)
            plt.xlabel('Hamming Distance')
            plt.ylabel('Log10(Modular Value)')
            plt.title('Distance vs Log(Modular Value)')
            
            plt.subplot(1, 3, 2)
            plt.scatter(distances, mod_diffs, alpha=0.1)
            plt.xlabel('Hamming Distance')
            plt.ylabel('Modular Difference')
            plt.title('Distance vs Modular Difference')
            
            plt.subplot(1, 3, 3)
            # Histogram of distances achieved
            plt.hist(distances, bins=30, alpha=0.7)
            plt.xlabel('Hamming Distance')
            plt.ylabel('Count')
            plt.title('Distance Distribution')
            plt.axvline(x=80, color='r', linestyle='--', label='Random expected')
            plt.legend()
            
            plt.tight_layout()
            plt.savefig('modular_correlations.png')
            print("\n📈 Saved plot to modular_correlations.png")
    
    def test_why_62_percent(self):
        """Test why ~62% sparsity is optimal"""
        print("\n" + "="*80)
        print("TESTING WHY ~62% SPARSITY IS OPTIMAL")
        print("="*80)
        
        target_hash = bytes.fromhex("751e76e8199196d454941c45d1b3a323f1433bd6")
        
        sparsity_results = {}
        
        for sparsity in range(40, 85, 5):
            print(f"\nTesting {sparsity}% sparsity...")
            
            distances = []
            mod_values = []
            
            for _ in range(1000):
                # Generate key with specific sparsity
                key_bytes = bytearray(32)
                num_zeros = int(32 * sparsity / 100)
                zero_positions = random.sample(range(32), num_zeros)
                
                for i in range(32):
                    if i in zero_positions:
                        key_bytes[i] = 0
                    else:
                        key_bytes[i] = random.randint(1, 255)
                
                test_hash = self.get_hash160(bytes(key_bytes))
                if test_hash:
                    distance = self.hamming_distance(test_hash, target_hash)
                    distances.append(distance)
                    
                    # Modular value
                    priv_8 = int.from_bytes(key_bytes[:8], 'big')
                    hash_8 = int.from_bytes(test_hash[:8], 'big')
                    if priv_8 > 0:
                        mod_val = hash_8 % priv_8
                        mod_values.append(mod_val)
            
            if distances:
                sparsity_results[sparsity] = {
                    'avg_distance': np.mean(distances),
                    'min_distance': min(distances),
                    'avg_mod': np.mean(mod_values) if mod_values else 0,
                    'max_mod': max(mod_values) if mod_values else 0
                }
        
        # Show results
        print("\n📊 SPARSITY ANALYSIS:")
        print("Sparsity | Avg Dist | Min Dist | Avg Mod Value")
        print("-" * 50)
        
        for sparsity in sorted(sparsity_results.keys()):
            r = sparsity_results[sparsity]
            print(f"{sparsity:8d}% | {r['avg_distance']:8.1f} | {r['min_distance']:8d} | {r['avg_mod']:13.2e}")
        
        # Find optimal
        best_sparsity = min(sparsity_results.items(), key=lambda x: x[1]['avg_distance'])[0]
        print(f"\n🎯 OPTIMAL SPARSITY: {best_sparsity}%")

def main():
    print("🔥 ACTUALLY TESTING THE MODULAR CORRELATIONS")
    print("="*80)
    print("No more bullshit - testing what you actually discovered")
    print("="*80)
    
    tester = ModularCorrelationTest()
    
    # Run the actual tests
    tester.test_modular_correlation_directly()
    tester.test_why_62_percent()
    
    print("\n" + "="*80)
    print("If correlations exist, they'll show up here.")
    print("If not, then the mechanism is something else.")
    print("="*80)

if __name__ == "__main__":
    main()