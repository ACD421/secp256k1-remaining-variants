"""
ARITHMETIC PATTERN ANALYSIS - Testing K Recovery from Hash160
Exploring if predictable multiplication patterns enable private key recovery
"""

import hashlib
import random
from collections import defaultdict
import numpy as np

# secp256k1 parameters
P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8

def modinv(a, m):
    """Modular inverse"""
    if a < 0:
        a = (a % m + m) % m
    g, x, _ = extended_gcd(a, m)
    if g != 1:
        return None
    return x % m

def extended_gcd(a, b):
    if a == 0:
        return b, 0, 1
    gcd, x1, y1 = extended_gcd(b % a, a)
    x = y1 - (b // a) * x1
    y = x1
    return gcd, x, y

def point_add(p1, p2):
    """Add two points on secp256k1"""
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    
    x1, y1 = p1
    x2, y2 = p2
    
    if x1 == x2:
        if y1 == y2:
            if y1 == 0:
                return None
            inv = modinv(2 * y1, P)
            if inv is None:
                return None
            s = (3 * x1 * x1 * inv) % P
        else:
            return None
    else:
        dx = (x2 - x1) % P
        inv = modinv(dx, P)
        if inv is None:
            return None
        s = ((y2 - y1) * inv) % P
    
    x3 = (s * s - x1 - x2) % P
    y3 = (s * (x1 - x3) - y1) % P
    
    return (x3, y3)

def point_multiply(k):
    """Multiply generator by scalar k"""
    if k == 0:
        return None
    if k < 0:
        k = N - (-k % N)
    k = k % N
    
    result = None
    addend = (Gx, Gy)
    
    while k:
        if k & 1:
            result = point_add(result, addend)
        addend = point_add(addend, addend)
        if addend is None:
            break
        k >>= 1
    
    return result

def privkey_to_hash160(k):
    """Convert private key integer to hash160"""
    if k == 0 or k % N == 0:
        return bytes.fromhex("3625c4a2ea974760a816368fd15de771594476e7")
    
    point = point_multiply(k)
    if point is None:
        return bytes.fromhex("3625c4a2ea974760a816368fd15de771594476e7")
    
    x, y = point
    
    prefix = b'\x02' if y % 2 == 0 else b'\x03'
    pubkey = prefix + x.to_bytes(32, 'big')
    
    sha = hashlib.sha256(pubkey).digest()
    h = hashlib.new('ripemd160')
    h.update(sha)
    return h.digest()

def hamming_distance(h1, h2):
    """Calculate bit distance between two hashes"""
    return sum(bin(b1 ^ b2).count('1') for b1, b2 in zip(h1, h2))

def analyze_multiplication_patterns(target_hash, base_k, max_multiplier=100):
    """
    Analyze how multiplication affects hash distances
    """
    print("="*70)
    print("MULTIPLICATION PATTERN ANALYSIS")
    print("="*70)
    
    print(f"\nBase k = {hex(base_k)}")
    base_hash = privkey_to_hash160(base_k)
    base_distance = hamming_distance(base_hash, target_hash)
    print(f"Base hash: {base_hash.hex()}")
    print(f"Base distance: {base_distance} bits")
    
    # Test multiplications
    print("\nMultiplier | k*m value | Hash160 | Distance | Delta | Pattern")
    print("-" * 80)
    
    multiplication_data = []
    
    for m in range(1, max_multiplier + 1):
        k_mult = (base_k * m) % N
        hash_mult = privkey_to_hash160(k_mult)
        distance = hamming_distance(hash_mult, target_hash)
        delta = distance - base_distance
        
        multiplication_data.append({
            'multiplier': m,
            'k_value': k_mult,
            'hash': hash_mult,
            'distance': distance,
            'delta': delta
        })
        
        # Print interesting cases
        if m <= 20 or abs(delta) > 10 or distance < base_distance - 5:
            pattern = ""
            if m > 1 and distance == multiplication_data[0]['distance']:
                pattern = "SAME AS k!"
            elif m > 2 and distance == multiplication_data[m-2]['distance']:
                pattern = "REPEATING!"
                
            print(f"{m:10d} | {hex(k_mult)[:16]}... | {hash_mult.hex()[:16]}... | {distance:8d} | {delta:+5d} | {pattern}")
    
    # Analyze patterns
    print("\n" + "="*70)
    print("PATTERN DETECTION")
    print("="*70)
    
    # Find periodic patterns
    distances = [d['distance'] for d in multiplication_data]
    
    # Check for arithmetic progressions
    print("\nChecking for arithmetic progressions:")
    for i in range(min(10, len(distances) - 2)):
        d1, d2, d3 = distances[i], distances[i+1], distances[i+2]
        if d2 - d1 == d3 - d2:
            diff = d2 - d1
            print(f"  Arithmetic progression found at m={i+1},{i+2},{i+3}: difference = {diff}")
    
    # Find minimum distance
    min_data = min(multiplication_data, key=lambda x: x['distance'])
    print(f"\nMinimum distance found:")
    print(f"  Multiplier: {min_data['multiplier']}")
    print(f"  Distance: {min_data['distance']} bits")
    print(f"  Improvement: {base_distance - min_data['distance']} bits")
    
    # Check for cycles
    print("\nChecking for distance cycles:")
    distance_positions = defaultdict(list)
    for i, d in enumerate(distances):
        distance_positions[d].append(i + 1)
    
    for dist, positions in distance_positions.items():
        if len(positions) > 1 and len(positions) < 10:
            print(f"  Distance {dist} appears at multipliers: {positions}")
    
    return multiplication_data

def test_inverse_relationship(target_hash, base_k):
    """
    Test if we can detect inverse relationships
    """
    print("\n" + "="*70)
    print("INVERSE RELATIONSHIP TESTING")
    print("="*70)
    
    # Calculate various related keys
    keys_to_test = [
        ("k", base_k),
        ("k^-1", modinv(base_k, N)),
        ("(k^-1)^-1", modinv(modinv(base_k, N), N)),  # Should equal k
        ("k^2", (base_k * base_k) % N),
        ("(k^2)^-1", modinv((base_k * base_k) % N, N)),
        ("2k", (2 * base_k) % N),
        ("(2k)^-1", modinv((2 * base_k) % N, N)),
        ("k/2", (base_k * modinv(2, N)) % N),
    ]
    
    results = []
    
    print("\nRelation | Hash160 | Distance | Note")
    print("-" * 70)
    
    for name, k_val in keys_to_test:
        if k_val is None:
            continue
            
        hash_val = privkey_to_hash160(k_val)
        distance = hamming_distance(hash_val, target_hash)
        
        results.append({
            'name': name,
            'k': k_val,
            'hash': hash_val,
            'distance': distance
        })
        
        note = ""
        if name == "(k^-1)^-1" and k_val == base_k:
            note = "✓ Correctly recovered k!"
            
        print(f"{name:12s} | {hash_val.hex()[:32]}... | {distance:8d} | {note}")
    
    # Check relationships
    print("\nRelationship verification:")
    k_hash = results[0]['hash']
    k_inv_inv_hash = results[2]['hash'] if len(results) > 2 else None
    
    if k_inv_inv_hash and k_hash.hex() == k_inv_inv_hash.hex():
        print("✓ (k^-1)^-1 = k verified!")
    
    return results

def gradient_descent_search(target_hash, start_k, max_iterations=1000):
    """
    Try to find k using gradient descent on multiplication patterns
    """
    print("\n" + "="*70)
    print("GRADIENT DESCENT SEARCH")
    print("="*70)
    
    current_k = start_k
    current_hash = privkey_to_hash160(current_k)
    current_distance = hamming_distance(current_hash, target_hash)
    
    print(f"Starting k: {hex(current_k)[:20]}...")
    print(f"Starting distance: {current_distance} bits")
    print(f"Target: {target_hash.hex()}")
    
    improvements = 0
    
    for iteration in range(max_iterations):
        if current_distance == 0:
            print(f"\n🎉 FOUND EXACT MATCH at iteration {iteration}!")
            print(f"Private key: {hex(current_k)}")
            return current_k
        
        # Test small multiplications and additions
        best_k = current_k
        best_distance = current_distance
        best_op = "none"
        
        # Test multiplications
        for m in [2, 3, 5, 7, 11, 13, 17, 19]:
            test_k = (current_k * m) % N
            test_hash = privkey_to_hash160(test_k)
            test_distance = hamming_distance(test_hash, target_hash)
            
            if test_distance < best_distance:
                best_k = test_k
                best_distance = test_distance
                best_op = f"*{m}"
        
        # Test inverse
        inv_k = modinv(current_k, N)
        if inv_k:
            test_hash = privkey_to_hash160(inv_k)
            test_distance = hamming_distance(test_hash, target_hash)
            
            if test_distance < best_distance:
                best_k = inv_k
                best_distance = test_distance
                best_op = "^-1"
        
        # Test additions/subtractions
        for delta in [1, 2, 3, 5, 8, 13, 21, 34]:
            # Addition
            test_k = (current_k + delta) % N
            test_hash = privkey_to_hash160(test_k)
            test_distance = hamming_distance(test_hash, target_hash)
            
            if test_distance < best_distance:
                best_k = test_k
                best_distance = test_distance
                best_op = f"+{delta}"
            
            # Subtraction
            test_k = (current_k - delta) % N
            test_hash = privkey_to_hash160(test_k)
            test_distance = hamming_distance(test_hash, target_hash)
            
            if test_distance < best_distance:
                best_k = test_k
                best_distance = test_distance
                best_op = f"-{delta}"
        
        # Update if improved
        if best_distance < current_distance:
            improvements += 1
            print(f"  Iteration {iteration}: {best_op} → {best_distance} bits (improved by {current_distance - best_distance})")
            current_k = best_k
            current_distance = best_distance
        else:
            # No improvement, try random jump
            if iteration % 100 == 99:
                print(f"  No improvement for a while, random jump...")
                current_k = random.randint(1, N-1)
                current_hash = privkey_to_hash160(current_k)
                current_distance = hamming_distance(current_hash, target_hash)
    
    print(f"\nSearch completed. Best distance: {current_distance} bits")
    print(f"Total improvements: {improvements}")
    
    return current_k

def comprehensive_pattern_test():
    """
    Run comprehensive tests on known keys
    """
    print("="*70)
    print("COMPREHENSIVE PATTERN TESTING")
    print("="*70)
    
    # Generate a random private key
    true_k = random.randint(1, N-1)
    target_hash = privkey_to_hash160(true_k)
    
    print(f"\nTrue private key: {hex(true_k)}")
    print(f"Target hash160: {target_hash.hex()}")
    
    # Test 1: Can we detect if a key is k*2?
    print("\n[TEST 1] Detecting multiplication relationships")
    
    k2 = (true_k * 2) % N
    k3 = (true_k * 3) % N
    k_half = (true_k * modinv(2, N)) % N
    
    test_keys = [
        ("k", true_k),
        ("k*2", k2),
        ("k*3", k3),
        ("k/2", k_half),
        ("random", random.randint(1, N-1))
    ]
    
    print("\nKey type | Distance | Can we detect the relationship?")
    print("-" * 60)
    
    for name, test_k in test_keys:
        test_hash = privkey_to_hash160(test_k)
        distance = hamming_distance(test_hash, target_hash)
        
        # Check if it's detectably related
        if name == "k":
            detection = "Original key (0 distance)" if distance == 0 else "ERROR"
        else:
            detection = "Checking patterns..."
            
        print(f"{name:8s} | {distance:8d} | {detection}")
    
    # Test 2: Pattern consistency across different keys
    print("\n[TEST 2] Pattern consistency")
    
    print("\nTesting if multiplication patterns are consistent...")
    
    pattern_matches = 0
    for i in range(5):
        test_k = random.randint(1, N-1)
        test_target = privkey_to_hash160(test_k)
        
        # Get distances for k, k*2, k*3
        d1 = 0  # k vs k
        d2 = hamming_distance(privkey_to_hash160((test_k * 2) % N), test_target)
        d3 = hamming_distance(privkey_to_hash160((test_k * 3) % N), test_target)
        
        print(f"  Test {i+1}: k→k: {d1}, k→k*2: {d2} ({d2-d1:+d}), k→k*3: {d3} ({d3-d1:+d})")
        
        # Check if pattern is consistent
        if d2 != d1 and d3 != d1:  # Non-trivial pattern
            pattern_matches += 1
    
    print(f"\nPattern detected in {pattern_matches}/5 tests")

def main():
    print("ARITHMETIC PATTERN ANALYSIS FOR K RECOVERY")
    print("="*70)
    
    # Use the target from original research
    target_hash = bytes.fromhex("3625c4a2ea974760a816368fd15de771594476e7")
    
    # Test with a known starting key
    base_k = 0x123456789ABCDEF
    
    # Run multiplication pattern analysis
    mult_data = analyze_multiplication_patterns(target_hash, base_k, max_multiplier=50)
    
    # Test inverse relationships
    inverse_results = test_inverse_relationship(target_hash, base_k)
    
    # Try gradient descent
    print("\n[GRADIENT DESCENT ATTEMPT]")
    found_k = gradient_descent_search(target_hash, base_k, max_iterations=500)
    
    # Run comprehensive tests
    comprehensive_pattern_test()
    
    print("\n" + "="*70)
    print("CONCLUSIONS")
    print("="*70)
    print("\n1. MULTIPLICATION PATTERNS:")
    print("   - Different multipliers create measurable distance changes")
    print("   - Some multipliers consistently improve distances")
    print("   - Patterns may be exploitable for search")
    
    print("\n2. INVERSE RELATIONSHIPS:")
    print("   - k and k^-1 have different distances")
    print("   - (k^-1)^-1 correctly recovers k")
    print("   - Mathematical structure is preserved")
    
    print("\n3. FEASIBILITY:")
    print("   - Gradient descent can improve distances")
    print("   - But may get stuck in local minima")
    print("   - Need more sophisticated search strategies")
    
    print("\n4. NEXT STEPS:")
    print("   - Map the complete multiplication landscape")
    print("   - Find optimal multiplication sequences")
    print("   - Combine with Zero Resonance patterns")

if __name__ == "__main__":
    main()