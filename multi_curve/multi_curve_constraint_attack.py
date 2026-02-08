#!/usr/bin/env python3
"""
Multi-Curve Constraint Attack
Uses near-miss patterns across curves to triangulate private keys
"""

import numpy as np
from ecdsa import SECP256k1, NIST224p, NIST256p, NIST384p, NIST521p
from ecdsa.ellipticcurve import Point
from Crypto.Hash import RIPEMD160
import hashlib
import random
from collections import defaultdict
import time
import pickle

# Target address to attack
TARGET_HASH160 = bytes.fromhex("3ee4133d991f52fdf6a25c9834e0745ac74248a4")

class CurveConstraintNetwork:
    """Network that learns how curves constrain the keyspace"""
    
    def __init__(self):
        # For each curve, store which key ranges produce hashes close to target
        self.curve_constraints = defaultdict(lambda: defaultdict(list))
        self.key_ranges = defaultdict(list)
        self.constraint_intersections = {}
        
    def add_constraint(self, curve_name, private_key, hash160, distance):
        """Record that this private key produces a hash at this distance from target"""
        # Group by distance buckets
        distance_bucket = distance // 5  # 0-4 bits off = bucket 0, 5-9 = bucket 1, etc
        
        self.curve_constraints[curve_name][distance_bucket].append({
            'key': private_key,
            'hash': hash160,
            'distance': distance,
            'key_bits': private_key.bit_length()
        })
        
        # Track key magnitude ranges that produce close hashes
        key_magnitude = private_key.bit_length()
        self.key_ranges[curve_name].append((key_magnitude, distance))
    
    def find_constraint_intersection(self, curves_to_use):
        """Find key ranges that satisfy constraints from multiple curves"""
        if len(curves_to_use) < 2:
            return None
            
        # For each curve, find the key magnitude ranges that produce close hashes
        magnitude_constraints = {}
        
        for curve in curves_to_use:
            if curve not in self.key_ranges:
                continue
                
            # Find the key magnitudes that produce closest hashes
            ranges = self.key_ranges[curve]
            sorted_ranges = sorted(ranges, key=lambda x: x[1])  # Sort by distance
            
            # Take top 10% closest
            top_count = max(1, len(sorted_ranges) // 10)
            top_ranges = sorted_ranges[:top_count]
            
            # Find the magnitude range
            magnitudes = [r[0] for r in top_ranges]
            if magnitudes:
                magnitude_constraints[curve] = (min(magnitudes), max(magnitudes))
        
        if len(magnitude_constraints) < 2:
            return None
            
        # Find intersection of magnitude ranges
        min_mag = max(mc[0] for mc in magnitude_constraints.values())
        max_mag = min(mc[1] for mc in magnitude_constraints.values())
        
        if min_mag <= max_mag:
            return (min_mag, max_mag)
        return None
    
    def get_search_hints(self):
        """Analyze all constraints to suggest search ranges"""
        hints = []
        
        # Look at the best keys from each curve
        for curve, buckets in self.curve_constraints.items():
            if 0 in buckets:  # Closest matches
                for entry in buckets[0]:
                    hints.append({
                        'curve': curve,
                        'reference_key': entry['key'],
                        'distance': entry['distance'],
                        'magnitude': entry['key_bits']
                    })
        
        # Sort by distance
        hints.sort(key=lambda x: x['distance'])
        return hints

class MultiCurveConstraintAttack:
    def __init__(self, target_hash160):
        self.target = target_hash160
        self.curves = {
            'secp256k1': SECP256k1,
            'P-224': NIST224p,
            'P-256': NIST256p,
            'P-384': NIST384p,
            'P-521': NIST521p
        }
        
        self.network = CurveConstraintNetwork()
        self.best_matches = defaultdict(list)
        
    def hash160(self, pubkey_bytes):
        """Compute RIPEMD160(SHA256(pubkey))"""
        sha256_hash = hashlib.sha256(pubkey_bytes).digest()
        h = RIPEMD160.new()
        h.update(sha256_hash)
        return h.digest()
    
    def encode_public_key(self, x, y, curve_name, compressed=True):
        """Properly encode public key with correct byte size for each curve"""
        byte_sizes = {
            'secp256k1': 32,
            'P-224': 28,
            'P-256': 32,
            'P-384': 48,
            'P-521': 66
        }
        
        byte_size = byte_sizes[curve_name]
        
        if compressed:
            prefix = 0x02 if y % 2 == 0 else 0x03
            x_bytes = x.to_bytes(byte_size, 'big')
            return bytes([prefix]) + x_bytes
        else:
            x_bytes = x.to_bytes(byte_size, 'big')
            y_bytes = y.to_bytes(byte_size, 'big')
            return bytes([0x04]) + x_bytes + y_bytes
    
    def hamming_distance(self, hash1, hash2):
        """Calculate bit-wise distance between two hashes"""
        distance = 0
        for b1, b2 in zip(hash1, hash2):
            distance += bin(b1 ^ b2).count('1')
        return distance
    
    def collect_curve_constraints(self, curve_name, num_samples=10000000):
        """Collect near-misses to build constraint map"""
        print(f"\n  Collecting constraints from {curve_name}...")
        
        curve = self.curves[curve_name]
        generator = curve.generator
        order = curve.order
        
        closest_distance = 160
        closest_key = None
        
        for i in range(num_samples):
            if i % 100000 == 0 and i > 0:
                print(f"    Sampled {i}/{num_samples}, closest: {closest_distance} bits")
            
            # Generate random private key
            private_key = random.randint(1, order - 1)
            
            # Compute public key
            public_point = private_key * generator
            x, y = public_point.x(), public_point.y()
            
            # Encode and hash
            pubkey_bytes = self.encode_public_key(x, y, curve_name)
            hash_result = self.hash160(pubkey_bytes)
            
            # Calculate distance
            distance = self.hamming_distance(hash_result, self.target)
            
            # Record constraint
            self.network.add_constraint(curve_name, private_key, hash_result, distance)
            
            # Track best matches
            if distance < closest_distance:
                closest_distance = distance
                closest_key = private_key
                print(f"    New best: {distance} bits off, key magnitude: {private_key.bit_length()} bits")
                
                if distance == 0:
                    print(f"    *** EXACT MATCH FOUND! Private key = {private_key} ***")
                    return private_key
            
            # Keep top matches
            if distance <= 20:  # Within 20 bits
                self.best_matches[curve_name].append({
                    'key': private_key,
                    'distance': distance,
                    'hash': hash_result
                })
        
        print(f"    Best match: {closest_distance} bits off")
        return None
    
    def exploit_constraints(self):
        """Use multi-curve constraints to find the private key"""
        print("\nPhase 2: Exploiting multi-curve constraints...")
        
        # Get search hints from the network
        hints = self.network.get_search_hints()
        
        if not hints:
            print("  No good hints found")
            return None
            
        print(f"  Found {len(hints)} search hints")
        print(f"  Best hint: {hints[0]['distance']} bits off on {hints[0]['curve']}")
        
        # Find constraint intersection
        intersection = self.network.find_constraint_intersection(list(self.curves.keys()))
        
        if intersection:
            min_bits, max_bits = intersection
            print(f"  Key magnitude constrained to {min_bits}-{max_bits} bits")
            
            # Search in the constrained range
            search_range = range(2**(min_bits-1), 2**max_bits)
            print(f"  Searching {max_bits - min_bits + 1} bit range...")
        else:
            # Use hints to guide search
            ref_key = hints[0]['reference_key']
            magnitude = hints[0]['magnitude']
            
            # Search around the reference key
            search_range = range(max(1, ref_key - 10000000), ref_key + 10000000)
            print(f"  Searching around reference key (magnitude {magnitude} bits)...")
        
        # Test on secp256k1 (Bitcoin's curve)
        curve = self.curves['secp256k1']
        generator = curve.generator
        
        best_distance = 160
        best_key = None
        
        for i, test_key in enumerate(search_range):
            if i % 100000 == 0 and i > 0:
                print(f"    Tested {i} keys, best: {best_distance} bits off")
            
            try:
                # Compute public key
                public_point = test_key * generator
                x, y = public_point.x(), public_point.y()
                
                # Encode and hash
                pubkey_bytes = self.encode_public_key(x, y, 'secp256k1')
                hash_result = self.hash160(pubkey_bytes)
                
                distance = self.hamming_distance(hash_result, self.target)
                
                if distance < best_distance:
                    best_distance = distance
                    best_key = test_key
                    print(f"    New best: {distance} bits off at key {test_key}")
                
                if distance == 0:
                    print(f"\n*** PRIVATE KEY FOUND: {test_key} ***")
                    return test_key
                    
            except Exception as e:
                continue
        
        print(f"\n  Best found: {best_distance} bits off")
        return best_key
    
    def run_attack(self):
        """Execute the constraint-based attack"""
        print("="*60)
        print("MULTI-CURVE CONSTRAINT ATTACK")
        print(f"Target: {self.target.hex()}")
        print("="*60)
        
        start_time = time.time()
        
        # Phase 1: Collect constraints from each curve
        print("\nPhase 1: Collecting constraints from each curve...")
        
        for curve_name in self.curves:
            exact_match = self.collect_curve_constraints(curve_name, num_samples=10000000)
            if exact_match:
                print(f"\n*** SUCCESS! Private key = {exact_match} ***")
                return exact_match
        
        # Analyze constraint patterns
        print("\n  Constraint analysis:")
        for curve in self.curves:
            ranges = self.network.key_ranges[curve]
            if ranges:
                distances = [r[1] for r in ranges]
                avg_distance = np.mean(distances)
                print(f"    {curve}: average distance = {avg_distance:.1f} bits")
        
        # Phase 2: Exploit constraints
        private_key = self.exploit_constraints()
        
        if private_key and self.hamming_distance(
            self.hash160(self.encode_public_key(
                (private_key * self.curves['secp256k1'].generator).x(),
                (private_key * self.curves['secp256k1'].generator).y(),
                'secp256k1'
            )), 
            self.target
        ) == 0:
            print(f"\n*** SUCCESS! Private key = {private_key} ***")
        else:
            print("\nAttack did not find exact private key")
            print(f"Best candidate: {private_key}")
        
        elapsed = time.time() - start_time
        print(f"\nAttack completed in {elapsed:.2f} seconds")
        
        # Save results
        with open('constraint_attack_results.pkl', 'wb') as f:
            pickle.dump({
                'constraints': dict(self.network.curve_constraints),
                'best_matches': dict(self.best_matches),
                'target': self.target,
                'time': elapsed
            }, f)
        print("Results saved to constraint_attack_results.pkl")

if __name__ == "__main__":
    attack = MultiCurveConstraintAttack(TARGET_HASH160)
    attack.run_attack()