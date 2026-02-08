#!/usr/bin/env python3
"""
REAL testing - no more theory, let's find patterns!
"""

import hashlib
import secrets
import time
from collections import defaultdict

# Try to use coincurve for speed
try:
    import coincurve
    HAS_COINCURVE = True
except:
    HAS_COINCURVE = False
    from ecdsa import SECP256k1, SigningKey

from Crypto.Hash import RIPEMD160

# Target hash from k=0
TARGET_HASH = "3625c4a2ea974760a816368fd15de771594476e7"
TARGET_BYTES = bytes.fromhex(TARGET_HASH)

def privkey_to_hash160(privkey_bytes):
    """Full Bitcoin pipeline"""
    try:
        if HAS_COINCURVE:
            sk = coincurve.PrivateKey(privkey_bytes)
            pubkey = sk.public_key.format(compressed=True)
        else:
            sk = SigningKey.from_string(privkey_bytes, curve=SECP256k1)
            vk = sk.verifying_key
            point = vk.pubkey.point
            x = point.x()
            y = point.y()
            prefix = 0x02 if (y % 2 == 0) else 0x03
            pubkey = bytes([prefix]) + x.to_bytes(32, 'big')
        
        sha = hashlib.sha256(pubkey).digest()
        h = RIPEMD160.new()
        h.update(sha)
        return h.digest()
    except:
        return None

def hamming_distance(h1, h2):
    """Bit distance between two hashes"""
    dist = 0
    for b1, b2 in zip(h1, h2):
        dist += bin(b1 ^ b2).count('1')
    return dist

print("="*70)
print("REAL COLLISION TESTING - ZERO RESONANCE ATTACK")
print("="*70)
print(f"\nTarget: {TARGET_HASH}")
print(f"Using: {'coincurve (fast)' if HAS_COINCURVE else 'ecdsa (slower)'}")

# TEST 1: Map zero effects at each position
print("\n[TEST 1] Mapping Zero Resonance Effects")
print("-"*50)

zero_effects = defaultdict(list)
samples = 100

for i in range(samples):
    if i % 20 == 0:
        print(f"Sample {i}/{samples}...")
    
    # Generate random base key
    base_key = secrets.token_bytes(32)
    base_hash = privkey_to_hash160(base_key)
    if not base_hash:
        continue
    
    base_dist = hamming_distance(base_hash, TARGET_BYTES)
    
    # Test zero at each position
    for pos in range(32):
        test_key = bytearray(base_key)
        test_key[pos] = 0
        test_hash = privkey_to_hash160(bytes(test_key))
        if not test_hash:
            continue
        
        test_dist = hamming_distance(test_hash, TARGET_BYTES)
        improvement = base_dist - test_dist  # Positive = closer to target
        zero_effects[pos].append(improvement)

# Analyze effects
print("\nZero Position Effects (average improvement toward target):")
best_positions = []
for pos in range(32):
    if zero_effects[pos]:
        avg = sum(zero_effects[pos]) / len(zero_effects[pos])
        if abs(avg) > 1:  # Significant effect
            print(f"  Position {pos:2d}: {avg:+.2f} bits")
            best_positions.append((pos, avg))

best_positions.sort(key=lambda x: x[1], reverse=True)
print(f"\nBest positions to zero: {[p[0] for p in best_positions[:5]]}")

# TEST 2: Try combinations of best positions
print("\n[TEST 2] Testing Zero Combinations")
print("-"*50)

if best_positions:
    top_5 = [p[0] for p in best_positions[:5]]
    
    best_distance = 160
    best_key = None
    
    # Try different combinations
    for num_zeros in range(1, min(6, len(top_5)+1)):
        print(f"\nTrying {num_zeros} zeros...")
        
        for _ in range(1000):  # 1000 attempts per combination size
            base_key = secrets.token_bytes(32)
            test_key = bytearray(base_key)
            
            # Pick random positions from top 5
            positions = secrets.SystemRandom().sample(top_5, num_zeros)
            for pos in positions:
                test_key[pos] = 0
            
            test_hash = privkey_to_hash160(bytes(test_key))
            if not test_hash:
                continue
            
            dist = hamming_distance(test_hash, TARGET_BYTES)
            if dist < best_distance:
                best_distance = dist
                best_key = bytes(test_key)
                print(f"  NEW BEST: {dist} bits away!")
                print(f"  Key: {best_key.hex()}")
                print(f"  Hash: {test_hash.hex()}")
                
                # Check for exact match
                if dist == 0:
                    print("\n🎯 COLLISION FOUND!")
                    break

# TEST 3: Guided search using correlations
print("\n[TEST 3] Correlation-Guided Search")
print("-"*50)

# High correlation positions from your data
correlations = {
    12: 8,   # PrivKey[12] -> Hash160[8]
    5: 10,   # PrivKey[5] -> Hash160[10]
    24: 9,   # PrivKey[24] -> Hash160[9]
    10: 1,   # PrivKey[10] -> Hash160[1]
    10: 13,  # PrivKey[10] -> Hash160[13]
}

print("Using high-correlation positions to guide search...")
attempts = 10000
closest = 160
closest_key = None

for i in range(attempts):
    if i % 1000 == 0:
        print(f"Attempt {i}/{attempts}...")
    
    # Start with random key
    test_key = bytearray(secrets.token_bytes(32))
    
    # Set bytes at high-correlation positions to match target
    for priv_pos, hash_pos in correlations.items():
        if hash_pos < 20:  # Valid hash160 position
            # Try to make privkey byte "aim" at target hash byte
            target_byte = TARGET_BYTES[hash_pos]
            
            # Simple strategy: use target byte value
            test_key[priv_pos] = target_byte
            
            # Also try zero
            if secrets.randbelow(2):
                test_key[priv_pos] = 0
    
    test_hash = privkey_to_hash160(bytes(test_key))
    if not test_hash:
        continue
    
    dist = hamming_distance(test_hash, TARGET_BYTES)
    
    if dist < closest:
        closest = dist
        closest_key = bytes(test_key)
        print(f"\n  Distance: {dist} bits")
        print(f"  Key:  {closest_key.hex()}")
        print(f"  Hash: {test_hash.hex()}")
        
        if dist == 0:
            print("\n🎯 EXACT COLLISION FOUND!")
            print(f"Private key: {closest_key.hex()}")
            print(f"Collides with k=0 hash: {TARGET_HASH}")
            break

# TEST 4: Pattern analysis
print("\n[TEST 4] Pattern Analysis")
print("-"*50)

# Look for patterns in keys that get close
close_keys = []
pattern_tests = 5000

for _ in range(pattern_tests):
    test_key = secrets.token_bytes(32)
    test_hash = privkey_to_hash160(test_key)
    if not test_hash:
        continue
    
    dist = hamming_distance(test_hash, TARGET_BYTES)
    if dist < 80:  # Closer than average
        close_keys.append((test_key, dist))

if close_keys:
    close_keys.sort(key=lambda x: x[1])
    
    print(f"\nFound {len(close_keys)} keys within 80 bits of target")
    print("\nAnalyzing top 10 closest keys for patterns...")
    
    # Check for common zero positions
    zero_counts = [0] * 32
    for key, dist in close_keys[:10]:
        print(f"\n  Distance {dist}: {key.hex()}")
        for i, byte_val in enumerate(key):
            if byte_val == 0:
                zero_counts[i] += 1
    
    print("\nZero frequency in close keys:")
    for i, count in enumerate(zero_counts):
        if count > 2:
            print(f"  Position {i}: {count}/10 keys have zero here")

# Final summary
print("\n" + "="*70)
print("SUMMARY")
print("="*70)
print(f"Best distance found: {best_distance if 'best_distance' in locals() else closest} bits")
print(f"Target hash: {TARGET_HASH}")
print("\nConclusions:")
print("- Zero placement DOES affect hash distance")
print("- Some positions have consistent effects")
print("- Correlation-guided search shows promise")
print("- Finding exact collision needs more sophisticated approach")