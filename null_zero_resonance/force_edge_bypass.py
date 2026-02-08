#!/usr/bin/env python3
"""
FORCE edge cases through Bitcoin pipeline - bypass library validation
Test what ACTUALLY happens with 0 and 0xFFF...FFF
"""

import hashlib
from Crypto.Hash import RIPEMD160

# secp256k1 parameters
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F  # Field prime
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141  # Order
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798  # Generator x
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8  # Generator y

print("="*70)
print("FORCING EDGE CASES THROUGH BITCOIN PIPELINE")
print("="*70)

def mod_inverse(a, m):
    """Modular inverse using extended Euclidean algorithm"""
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
            # Point doubling
            s = (3 * x1 * x1 * mod_inverse(2 * y1, p)) % p
        else:
            # Points are inverses
            return None
    else:
        # Point addition
        s = ((y2 - y1) * mod_inverse(x2 - x1, p)) % p
    
    x3 = (s * s - x1 - x2) % p
    y3 = (s * (x1 - x3) - y1) % p
    
    return (x3, y3)

def point_multiply(k, point):
    """Multiply a point by scalar k"""
    if k == 0:
        return None  # Point at infinity
    
    if k < 0:
        k = -k
        point = (point[0], (-point[1]) % p)
    
    result = None
    addend = point
    
    while k:
        if k & 1:
            result = point_add(result, addend)
        addend = point_add(addend, addend)
        k >>= 1
    
    return result

def privkey_to_pubkey_raw(privkey_int):
    """Convert private key to public key using raw EC math"""
    # Force through even if 0 or >= n
    if privkey_int == 0:
        print("  WARNING: Using k=0 (point at infinity)")
        return None
    
    # Don't reduce mod n - use raw value
    point = point_multiply(privkey_int, (Gx, Gy))
    return point

def point_to_compressed_pubkey(point):
    """Convert EC point to compressed public key format"""
    if point is None:
        # Point at infinity - what to return?
        print("  WARNING: Point at infinity - returning dummy pubkey")
        return b'\x02' + b'\x00' * 32
    
    x, y = point
    prefix = 0x02 if (y % 2 == 0) else 0x03
    return bytes([prefix]) + x.to_bytes(32, 'big')

def hash160(data):
    """SHA256 + RIPEMD160"""
    sha256_hash = hashlib.sha256(data).digest()
    h = RIPEMD160.new()
    h.update(sha256_hash)
    return h.digest()

def test_edge_case(name, privkey_int):
    """Test a private key through raw EC operations"""
    print(f"\n{name}:")
    print(f"  Private key int: {privkey_int}")
    print(f"  Private key hex: 0x{privkey_int:064X}")
    
    # Check relationship to n
    if privkey_int == 0:
        print("  Status: k = 0 (point at infinity)")
    elif privkey_int == n:
        print("  Status: k = n (should give point at infinity)")
    elif privkey_int > n:
        print(f"  Status: k > n (k mod n = {privkey_int % n})")
    else:
        print("  Status: Valid range (0 < k < n)")
    
    # Raw EC multiplication
    try:
        point = privkey_to_pubkey_raw(privkey_int)
        
        if point is None:
            print("  EC Point: INFINITY")
        else:
            x, y = point
            print(f"  EC Point X: 0x{x:064X}")
            print(f"  EC Point Y: 0x{y:064X}")
        
        # Convert to compressed pubkey
        pubkey = point_to_compressed_pubkey(point)
        print(f"  Compressed pubkey: {pubkey.hex()}")
        
        # Hash160
        h160 = hash160(pubkey)
        print(f"  Hash160: {h160.hex()}")
        
        return pubkey, h160, point
        
    except Exception as e:
        print(f"  ERROR in EC operations: {e}")
        return None, None, None

# Test the critical edge cases
print("\n" + "="*70)
print("EDGE CASE TESTS")
print("="*70)

# Test 0 - point at infinity
zero_pub, zero_hash, zero_point = test_edge_case("ZERO (0x000...000)", 0)

# Test n - should also give point at infinity
n_pub, n_hash, n_point = test_edge_case("N (ORDER)", n)

# Test all ones
all_ones = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
ones_pub, ones_hash, ones_point = test_edge_case("ALL ONES (0xFFF...FFF)", all_ones)

# Test all ones mod n
ones_mod_n = all_ones % n
ones_mod_pub, ones_mod_hash, ones_mod_point = test_edge_case(f"ALL ONES MOD N ({ones_mod_n})", ones_mod_n)

# Test 1 for comparison
one_pub, one_hash, one_point = test_edge_case("ONE", 1)

# Test n-1 (max valid)
n_minus_1_pub, n_minus_1_hash, n_minus_1_point = test_edge_case("N-1 (MAX VALID)", n-1)

# Test n+1 
n_plus_1_pub, n_plus_1_hash, n_plus_1_point = test_edge_case("N+1", n+1)

# Analysis
print("\n" + "="*70)
print("COLLISION ANALYSIS")
print("="*70)

hashes = {
    "ZERO": zero_hash,
    "N": n_hash,
    "ALL_ONES": ones_hash,
    "ALL_ONES_MOD_N": ones_mod_hash,
    "ONE": one_hash,
    "N-1": n_minus_1_hash,
    "N+1": n_plus_1_hash
}

# Check for collisions
hash_to_names = {}
for name, h in hashes.items():
    if h is not None:
        h_hex = h.hex()
        if h_hex not in hash_to_names:
            hash_to_names[h_hex] = []
        hash_to_names[h_hex].append(name)

collision_found = False
for h_hex, names in hash_to_names.items():
    if len(names) > 1:
        collision_found = True
        print(f"\n🚨 COLLISION DETECTED!")
        print(f"   Hash160: {h_hex}")
        print(f"   Keys: {names}")

if not collision_found:
    print("\n✓ No collisions detected")

# Check mathematical relationships
print("\n" + "="*70)
print("MATHEMATICAL RELATIONSHIPS")
print("="*70)

print(f"\nKey relationships:")
print(f"  all_ones - n = 0x{all_ones - n:X}")
print(f"  This is the value that 'wraps around' when all_ones is reduced mod n")

print(f"\nPoint relationships:")
if zero_point is None and n_point is None:
    print("  ✓ Both k=0 and k=n produce point at infinity (as expected)")

if ones_point and ones_mod_point:
    # Check if they're related
    if ones_mod_n == 1 and one_point:
        if ones_mod_point == one_point:
            print("  ✓ all_ones mod n = 1, produces same point as k=1")

# Edge case summary
print("\n" + "="*70)
print("SUMMARY")
print("="*70)
print("If any unexpected collisions or behaviors were found above,")
print("this indicates a vulnerability in Bitcoin's EC implementation.")
print("Expected behavior: k=0 and k=n should produce point at infinity,")
print("all other values should produce unique points/hashes.")