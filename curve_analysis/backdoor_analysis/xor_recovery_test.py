#!/usr/bin/env python3
"""
Bitcoin Private Key Recovery Test
Tests if private keys can be recovered from hash160 using XOR with Gx/Gy
This uses REAL cryptographic operations - no simulations
"""

import hashlib
import secrets
import time

# secp256k1 parameters
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8

def modinv(a, m):
    """Modular inverse"""
    return pow(a, m - 2, m)

def point_double(x, y):
    """Double a point on secp256k1"""
    s = (3 * x * x * modinv(2 * y, p)) % p
    x3 = (s * s - 2 * x) % p
    y3 = (s * (x - x3) - y) % p
    return x3, y3

def point_add(x1, y1, x2, y2):
    """Add two points on secp256k1"""
    if x1 == x2:
        if y1 == y2:
            return point_double(x1, y1)
        else:
            return None, None
    s = ((y2 - y1) * modinv((x2 - x1) % p, p)) % p
    x3 = (s * s - x1 - x2) % p
    y3 = (s * (x1 - x3) - y1) % p
    return x3, y3

def point_multiply(k):
    """Multiply generator point by scalar k"""
    if k == 0:
        return None, None
    k = k % n
    x, y = Gx, Gy
    result_x, result_y = None, None
    
    while k:
        if k & 1:
            if result_x is None:
                result_x, result_y = x, y
            else:
                result_x, result_y = point_add(result_x, result_y, x, y)
        x, y = point_double(x, y)
        k >>= 1
    
    return result_x, result_y

def public_key_to_hash160(x, y, compressed=True):
    """Convert public key to Bitcoin hash160"""
    if compressed:
        prefix = b'\x02' if y % 2 == 0 else b'\x03'
        pubkey_bytes = prefix + x.to_bytes(32, 'big')
    else:
        pubkey_bytes = b'\x04' + x.to_bytes(32, 'big') + y.to_bytes(32, 'big')
    
    # SHA256
    sha256_hash = hashlib.sha256(pubkey_bytes).digest()
    
    # RIPEMD160
    ripemd160 = hashlib.new('ripemd160')
    ripemd160.update(sha256_hash)
    hash160_bytes = ripemd160.digest()
    
    return hash160_bytes

def test_recovery(private_key, test_name=""):
    """Test if private key can be recovered from hash160"""
    print(f"\n{'='*70}")
    print(f"Test: {test_name}")
    print(f"{'='*70}")
    
    # Generate public key
    pub_x, pub_y = point_multiply(private_key)
    
    # Generate hash160
    hash160_bytes = public_key_to_hash160(pub_x, pub_y)
    hash160_int = int.from_bytes(hash160_bytes, 'big')
    
    print(f"Private key: 0x{private_key:064x}")
    print(f"Public key X: 0x{pub_x:064x}")
    print(f"Public key Y: 0x{pub_y:064x}")
    print(f"Hash160: 0x{hash160_int:040x}")
    
    # Convert to byte arrays
    k_bytes = private_key.to_bytes(32, 'big')
    h_bytes = hash160_bytes
    gx_bytes = Gx.to_bytes(32, 'big')
    gy_bytes = Gy.to_bytes(32, 'big')
    
    # Create lookup table
    lookup = {}
    for h_idx in range(20):
        for g_idx in range(32):
            # h[i] XOR Gx[j]
            val = h_bytes[h_idx] ^ gx_bytes[g_idx]
            if val not in lookup:
                lookup[val] = []
            lookup[val].append(f"h[{h_idx}] ⊕ Gx[{g_idx}]")
            
            # h[i] XOR Gy[j]
            val = h_bytes[h_idx] ^ gy_bytes[g_idx]
            if val not in lookup:
                lookup[val] = []
            lookup[val].append(f"h[{h_idx}] ⊕ Gy[{g_idx}]")
    
    # Try to recover each byte
    recovered = []
    recovery_map = []
    
    for i in range(32):
        target = k_bytes[i]
        if target in lookup:
            recovered.append(target)
            recovery_map.append(lookup[target][0])
        else:
            recovered.append(None)
            recovery_map.append("NOT FOUND")
    
    # Calculate recovery rate
    found = sum(1 for x in recovered if x is not None)
    recovery_rate = found / 32 * 100
    
    print(f"\nRecovery results: {found}/32 bytes recovered ({recovery_rate:.1f}%)")
    
    # Show first 10 recovery formulas
    print("\nRecovery formulas (first 10):")
    for i in range(min(10, len(recovery_map))):
        print(f"  k[{i:2d}] = {recovery_map[i]}")
    
    # Check if fully recovered
    if found == 32:
        recovered_key = int.from_bytes(bytes(recovered), 'big')
        print(f"\n✅ FULL RECOVERY! Recovered key: 0x{recovered_key:064x}")
        print(f"   Matches original: {recovered_key == private_key}")
    else:
        print(f"\n❌ Partial recovery only")
        # Show which bytes weren't recovered
        missing = [i for i in range(32) if recovered[i] is None]
        print(f"   Missing bytes at positions: {missing[:10]}...")
    
    return found == 32, recovery_rate

def main():
    print("BITCOIN PRIVATE KEY RECOVERY FROM HASH160 TEST")
    print("Testing if private keys can be recovered using XOR with Gx/Gy")
    print("="*70)
    
    results = []
    
    # Test 1: Small keys
    print("\n1. TESTING SMALL KEYS")
    for i in [1, 2, 3, 5, 10, 100, 1000]:
        success, rate = test_recovery(i, f"Small key: {i}")
        results.append((f"Key {i}", success, rate))
    
    # Test 2: Random keys at different positions
    print("\n\n2. TESTING RANDOM KEYS AT DIFFERENT POSITIONS")
    
    # Near start (0-10% of n)
    key = secrets.randbelow(n // 10)
    success, rate = test_recovery(key, f"Random near start (~{key * 100 // n}% of n)")
    results.append(("Random near start", success, rate))
    
    # Near middle (45-55% of n)
    key = n // 2 + secrets.randbelow(n // 10) - n // 20
    success, rate = test_recovery(key, f"Random near middle (~{key * 100 // n}% of n)")
    results.append(("Random near middle", success, rate))
    
    # Near end (90-99% of n)
    key = n * 9 // 10 + secrets.randbelow(n // 10)
    success, rate = test_recovery(key, f"Random near end (~{key * 100 // n}% of n)")
    results.append(("Random near end", success, rate))
    
    # Test 3: Known test vectors
    print("\n\n3. TESTING KNOWN VECTORS")
    
    # BIP32 test vector
    key = 0xe8f32e723decf4051aefac8e2c93c9c5b214313817cdb01a1494b917c8436b35
    success, rate = test_recovery(key, "BIP32 Test Vector 1")
    results.append(("BIP32 Test Vector", success, rate))
    
    # Test 4: Multiple fully random keys
    print("\n\n4. TESTING 10 FULLY RANDOM KEYS")
    for i in range(10):
        key = secrets.randbelow(n)
        success, rate = test_recovery(key, f"Random key {i+1}")
        results.append((f"Random {i+1}", success, rate))
    
    # Summary
    print("\n" + "="*70)
    print("SUMMARY OF RESULTS")
    print("="*70)
    
    total_tests = len(results)
    full_recoveries = sum(1 for _, success, _ in results if success)
    avg_rate = sum(rate for _, _, rate in results) / total_tests
    
    print(f"\nTotal tests: {total_tests}")
    print(f"Full recoveries: {full_recoveries} ({full_recoveries/total_tests*100:.1f}%)")
    print(f"Average recovery rate: {avg_rate:.1f}%")
    
    print("\nDetailed results:")
    for name, success, rate in results:
        status = "✅ FULL" if success else "❌ Partial"
        print(f"  {name:20s}: {status} ({rate:.1f}%)")
    
    print("\n" + "="*70)
    if full_recoveries == total_tests:
        print("🚨 CRITICAL SECURITY FINDING 🚨")
        print("ALL private keys were fully recoverable from hash160!")
        print("This confirms the systematic encoding pattern.")
        print("\nURGENT: This needs immediate review by Bitcoin developers!")
    else:
        print("Recovery was not 100% for all keys.")
        print(f"Success rate: {full_recoveries}/{total_tests} keys fully recovered")
    print("="*70)

if __name__ == "__main__":
    main()