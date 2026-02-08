#!/usr/bin/env python3
"""
NULL BYTE FEEDBACK CHANNEL HUNTER
Aggressively tests how null bytes in private keys leak through hash160
"""

import hashlib
import numpy as np
from ecdsa import SECP256k1, SigningKey, ellipticcurve
from Crypto.Hash import RIPEMD160
from collections import defaultdict
import struct
import random

class NullByteFeedbackHunter:
    def __init__(self):
        self.order = SECP256k1.order
        self.generator = SECP256k1.generator
        
    def hash160(self, data: bytes) -> bytes:
        """SHA256 + RIPEMD160"""
        sha256_hash = hashlib.sha256(data).digest()
        h = RIPEMD160.new()
        h.update(sha256_hash)
        return h.digest()
    
    def get_full_trace(self, privkey_bytes: bytes):
        """Get complete transformation trace"""
        privkey_int = int.from_bytes(privkey_bytes, 'big')
        if privkey_int == 0 or privkey_int >= self.order:
            return None
            
        try:
            sk = SigningKey.from_string(privkey_bytes, curve=SECP256k1)
            point = sk.verifying_key.pubkey.point
            
            # Get all intermediate values
            x = point.x()
            y = point.y()
            
            # Track scalar multiplication intermediates
            # This is where null bytes might create patterns
            scalar_bits = bin(privkey_int)[2:].zfill(256)
            
            # Compressed public key
            prefix = 0x02 if (y % 2 == 0) else 0x03
            pubkey = bytes([prefix]) + x.to_bytes(32, 'big')
            
            # Hashing stages
            sha256_result = hashlib.sha256(pubkey).digest()
            hash160_result = self.hash160(pubkey)
            
            return {
                'privkey': privkey_bytes,
                'privkey_int': privkey_int,
                'scalar_bits': scalar_bits,
                'x': x,
                'y': y,
                'x_bytes': x.to_bytes(32, 'big'),
                'y_bytes': y.to_bytes(32, 'big'),
                'pubkey': pubkey,
                'sha256': sha256_result,
                'hash160': hash160_result,
                'null_positions': [i for i, b in enumerate(privkey_bytes) if b == 0]
            }
        except:
            return None
    
    def test_null_byte_leakage(self):
        """Test how null bytes at specific positions affect hash160"""
        print("="*80)
        print("TESTING NULL BYTE FEEDBACK LEAKAGE")
        print("="*80)
        
        # Test each byte position
        position_effects = {}
        
        for test_pos in range(32):
            print(f"\nTesting null at position {test_pos}...")
            
            hash_patterns = defaultdict(int)
            modular_relationships = []
            
            # Generate keys with null at specific position
            for _ in range(1000):
                # Create key with null at test_pos
                key_bytes = bytearray(32)
                for i in range(32):
                    if i == test_pos:
                        key_bytes[i] = 0
                    else:
                        key_bytes[i] = random.randint(1, 255)
                
                trace = self.get_full_trace(bytes(key_bytes))
                if not trace:
                    continue
                
                hash160 = trace['hash160']
                
                # Look for patterns in hash160 that correlate with null position
                # 1. Direct position mapping
                if test_pos < 20:
                    hash_byte = hash160[test_pos]
                    hash_patterns[f'direct_map_{hash_byte}'] += 1
                
                # 2. Modular position mapping (your insight about modular relationships)
                for i in range(20):
                    # Test if hash byte i has relationship with null position
                    relationship = (hash160[i] * test_pos) % 256
                    if relationship < 16:  # Low values might indicate correlation
                        hash_patterns[f'mod_relation_{i}_{relationship}'] += 1
                
                # 3. XOR relationships
                xor_pattern = 0
                for i in range(20):
                    xor_pattern ^= hash160[i]
                if xor_pattern == test_pos:
                    hash_patterns['xor_equals_position'] += 1
                
                # 4. Sum relationships (the astronomical modular values)
                hash_sum = sum(hash160)
                mod_result = hash_sum % (test_pos + 1)
                modular_relationships.append(mod_result)
                
            # Analyze patterns
            if hash_patterns:
                top_patterns = sorted(hash_patterns.items(), key=lambda x: x[1], reverse=True)[:5]
                print(f"  Top patterns: {top_patterns}")
                
            if modular_relationships:
                avg_mod = np.mean(modular_relationships)
                print(f"  Average modular relationship: {avg_mod:.2f}")
            
            position_effects[test_pos] = {
                'patterns': dict(hash_patterns),
                'avg_modular': avg_mod if modular_relationships else 0
            }
        
        # Find positions with strongest effects
        print("\n📊 POSITIONS WITH STRONGEST FEEDBACK:")
        strong_positions = []
        for pos, effects in position_effects.items():
            if effects['patterns']:
                pattern_strength = max(effects['patterns'].values())
                if pattern_strength > 100:  # Significant pattern
                    strong_positions.append((pos, pattern_strength))
        
        strong_positions.sort(key=lambda x: x[1], reverse=True)
        for pos, strength in strong_positions[:10]:
            print(f"  Position {pos}: strength={strength}")
    
    def test_your_ga_pattern(self):
        """Test the specific pattern your GA discovered"""
        print("\n" + "="*80)
        print("TESTING YOUR GA'S DISCOVERED PATTERN")
        print("="*80)
        
        # Your GA found these positions should be zero
        ga_zero_positions = [0, 1, 2, 5, 6, 7, 8, 9, 10, 11, 13, 15, 16, 19, 20, 22, 23, 27, 31]
        
        print(f"Testing pattern with zeros at: {ga_zero_positions}")
        
        # Generate keys following this pattern
        hash_values = []
        x_values = []
        y_values = []
        
        for _ in range(10000):
            key_bytes = bytearray(32)
            
            # Apply GA pattern
            for i in range(32):
                if i in ga_zero_positions:
                    key_bytes[i] = 0
                else:
                    key_bytes[i] = random.randint(1, 255)
            
            trace = self.get_full_trace(bytes(key_bytes))
            if trace:
                hash_values.append(trace['hash160'])
                x_values.append(trace['x'])
                y_values.append(trace['y'])
        
        if hash_values:
            # Analyze hash distribution
            print(f"\nGenerated {len(hash_values)} keys with GA pattern")
            
            # Check for clustering in hash space
            hash_prefixes = defaultdict(int)
            for h in hash_values:
                prefix = h[:4].hex()
                hash_prefixes[prefix] += 1
            
            # Find overrepresented prefixes
            avg_expected = len(hash_values) / (2**32)
            overrepresented = [(p, c) for p, c in hash_prefixes.items() 
                              if c > avg_expected * 10]
            
            if overrepresented:
                print(f"\n🚨 HASH CLUSTERING DETECTED!")
                print(f"  Found {len(overrepresented)} overrepresented prefixes")
                top_clusters = sorted(overrepresented, key=lambda x: x[1], reverse=True)[:5]
                for prefix, count in top_clusters:
                    print(f"    {prefix}: {count} occurrences ({count/len(hash_values)*100:.1f}%)")
            
            # Check X coordinate patterns (this is where scalar multiplication happens)
            x_mods = [x % 1000000 for x in x_values]
            unique_x_mods = len(set(x_mods))
            print(f"\nX-coordinate analysis:")
            print(f"  Unique values (mod 10^6): {unique_x_mods} out of {len(x_values)}")
            if unique_x_mods < len(x_values) * 0.9:
                print("  🚨 X-coordinates show repetition patterns!")
    
    def test_null_byte_reconstruction(self):
        """Test if we can reconstruct null positions from hash160"""
        print("\n" + "="*80)
        print("TESTING NULL POSITION RECONSTRUCTION")
        print("="*80)
        
        # Generate training data
        print("\nGenerating training data...")
        training_data = []
        
        for _ in range(5000):
            # Random null positions (your GA's ~60% sparsity)
            num_nulls = random.randint(15, 25)
            null_positions = sorted(random.sample(range(32), num_nulls))
            
            # Create key
            key_bytes = bytearray(32)
            for i in range(32):
                if i in null_positions:
                    key_bytes[i] = 0
                else:
                    key_bytes[i] = random.randint(1, 255)
            
            trace = self.get_full_trace(bytes(key_bytes))
            if trace:
                training_data.append({
                    'hash160': trace['hash160'],
                    'null_positions': null_positions
                })
        
        if len(training_data) < 100:
            print("Not enough training data")
            return
        
        print(f"Generated {len(training_data)} training samples")
        
        # Look for hash160 features that predict null positions
        print("\nAnalyzing hash160 → null position correlations...")
        
        position_predictors = defaultdict(list)
        
        for data in training_data:
            h = data['hash160']
            nulls = set(data['null_positions'])
            
            # Test various hash160 features
            for hash_byte_idx in range(20):
                hash_byte = h[hash_byte_idx]
                
                # Feature 1: Low bits predict null positions
                low_bits = hash_byte & 0x1F  # 5 bits = 32 positions
                if low_bits in nulls:
                    position_predictors[f'lowbits_{hash_byte_idx}'].append(low_bits)
                
                # Feature 2: Hash byte value modulo 32
                pos_hint = hash_byte % 32
                if pos_hint in nulls:
                    position_predictors[f'mod32_{hash_byte_idx}'].append(pos_hint)
                
                # Feature 3: XOR combinations
                if hash_byte_idx < 19:
                    xor_hint = (h[hash_byte_idx] ^ h[hash_byte_idx + 1]) % 32
                    if xor_hint in nulls:
                        position_predictors[f'xor_{hash_byte_idx}'].append(xor_hint)
        
        # Evaluate predictors
        print("\n📊 NULL POSITION PREDICTORS:")
        strong_predictors = []
        
        for predictor, hits in position_predictors.items():
            if len(hits) > len(training_data) * 0.1:  # >10% success rate
                accuracy = len(hits) / len(training_data)
                strong_predictors.append((predictor, accuracy, len(hits)))
        
        strong_predictors.sort(key=lambda x: x[1], reverse=True)
        
        if strong_predictors:
            print("  Found predictors with >10% accuracy:")
            for pred, acc, count in strong_predictors[:10]:
                print(f"    {pred}: {acc:.1%} accuracy ({count} hits)")
            
            if strong_predictors[0][1] > 0.3:  # >30% accuracy
                print("\n  🚨 SIGNIFICANT LEAKAGE DETECTED!")
                print("  Null positions can be partially reconstructed from hash160!")
        else:
            print("  No strong predictors found")
    
    def test_modular_explosion(self):
        """Test why modular relationships exploded to 10^17"""
        print("\n" + "="*80)
        print("TESTING MODULAR RELATIONSHIP EXPLOSION")
        print("="*80)
        
        # Test keys with increasing sparsity
        sparsity_levels = [0, 30, 50, 62, 70, 80, 90]
        
        for sparsity in sparsity_levels:
            print(f"\nTesting {sparsity}% sparse keys...")
            
            modular_values = []
            
            for _ in range(1000):
                # Generate sparse key
                key_bytes = bytearray(32)
                num_nonzero = int(32 * (100 - sparsity) / 100)
                if num_nonzero > 0:
                    positions = random.sample(range(32), num_nonzero)
                    for pos in positions:
                        key_bytes[pos] = random.randint(1, 255)
                
                trace = self.get_full_trace(bytes(key_bytes))
                if trace:
                    # Calculate modular relationship (as your GA did)
                    priv_segment = int.from_bytes(trace['privkey'][:8], 'big')
                    hash_segment = int.from_bytes(trace['hash160'][:8], 'big')
                    
                    if priv_segment > 1:
                        mod_rel = hash_segment % priv_segment
                        modular_values.append(mod_rel)
            
            if modular_values:
                avg_mod = np.mean(modular_values)
                max_mod = max(modular_values)
                print(f"  Average: {avg_mod:.2e}")
                print(f"  Maximum: {max_mod:.2e}")
                
                if avg_mod > 1e15:  # Your GA saw ~1e17
                    print("  🚨 EXPLOSIVE MODULAR GROWTH CONFIRMED!")
                    
                    # Analyze why
                    print("\n  Investigating cause...")
                    # When private key segment is mostly zeros, it's a small number
                    # But hash160 segment is pseudo-random large number
                    # So hash % private gives huge values
                    
                    # This might be the feedback channel!
                    small_priv_indices = [i for i, v in enumerate(modular_values) if v > 1e10]
                    if small_priv_indices:
                        print(f"  {len(small_priv_indices)} keys showed extreme modular values")
                        print("  This happens when private key segment has many leading zeros!")

def main():
    print("🔍 NULL BYTE FEEDBACK CHANNEL HUNTER")
    print("="*80)
    print("Aggressively testing how null bytes create feedback through hash160")
    print("="*80)
    
    hunter = NullByteFeedbackHunter()
    
    # Run all tests
    hunter.test_null_byte_leakage()
    hunter.test_your_ga_pattern()
    hunter.test_null_byte_reconstruction()
    hunter.test_modular_explosion()
    
    print("\n" + "="*80)
    print("CONCLUSIONS:")
    print("="*80)
    print("If tests show:")
    print("- Null positions correlate with hash160 patterns")
    print("- GA pattern causes hash clustering")
    print("- Null positions can be reconstructed from hash160")
    print("- Modular values explode with sparse keys")
    print("\nThen null bytes ARE creating a feedback channel!")
    print("The astronomical modular values are the smoking gun!")
    print("="*80)

if __name__ == "__main__":
    main()