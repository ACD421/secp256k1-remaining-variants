#!/usr/bin/env python3
"""
Complete test of XOR patterns with actual Bitcoin address generation
Tests the claim that hash160 ^ Gx ^ Gy produces predictable patterns
"""

import hashlib
import struct

# secp256k1 parameters
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
a = 0
b = 7

def modinv(x, m):
    """Modular inverse"""
    return pow(x, m - 2, m)

def point_add(x1, y1, x2, y2):
    """Add two points on secp256k1"""
    if x1 == x2:
        # Point doubling
        s = (3 * x1 * x1) * modinv(2 * y1, p) % p
    else:
        # Point addition
        s = ((y2 - y1) * modinv(x2 - x1, p)) % p
    
    x3 = (s * s - x1 - x2) % p
    y3 = (s * (x1 - x3) - y1) % p
    return x3, y3

def point_multiply(k):
    """Multiply generator point G by scalar k"""
    if k == 0:
        return None
    
    # Start with generator point
    x, y = Gx, Gy
    
    if k == 1:
        return x, y
    
    # Double and add algorithm
    result_x, result_y = None, None
    addend_x, addend_y = x, y
    
    while k:
        if k & 1:
            if result_x is None:
                result_x, result_y = addend_x, addend_y
            else:
                result_x, result_y = point_add(result_x, result_y, addend_x, addend_y)
        
        addend_x, addend_y = point_add(addend_x, addend_y, addend_x, addend_y)
        k >>= 1
    
    return result_x, result_y

def pubkey_to_hash160(x, y, compressed=True):
    """Convert public key to Bitcoin address hash160"""
    if compressed:
        # Compressed public key
        prefix = b'\x02' if y % 2 == 0 else b'\x03'
        pubkey = prefix + x.to_bytes(32, 'big')
    else:
        # Uncompressed public key
        pubkey = b'\x04' + x.to_bytes(32, 'big') + y.to_bytes(32, 'big')
    
    # SHA256
    sha256_hash = hashlib.sha256(pubkey).digest()
    
    # RIPEMD160
    ripemd160 = hashlib.new('ripemd160')
    ripemd160.update(sha256_hash)
    hash160 = ripemd160.digest()
    
    # Convert to integer for XOR operations
    return int.from_bytes(hash160, 'big')

def test_sequential_keys(start=1, count=10):
    """Test XOR patterns with sequential private keys"""
    print(f"\nTESTING KEYS {start} to {start+count-1}")
    print("="*80)
    
    magic_prefix = 0x3184bc09df7f7fc908049969
    results = []
    
    for i in range(count):
        privkey = start + i
        
        # Generate public key
        pubkey_x, pubkey_y = point_multiply(privkey)
        
        # Generate hash160
        hash160 = pubkey_to_hash160(pubkey_x, pubkey_y)
        
        # Compute XOR
        xor_result = hash160 ^ Gx ^ Gy
        xor_hex = hex(xor_result)
        
        # Check for magic prefix
        has_prefix = xor_hex.startswith(hex(magic_prefix))
        
        # Calculate ratios
        quotient = privkey // xor_result if xor_result != 0 else 0
        remainder = privkey % xor_result if xor_result != 0 else 0
        ratio = privkey / xor_result if xor_result != 0 else 0
        remainder_ratio = remainder / xor_result if xor_result != 0 else 0
        
        # Check if private key appears in XOR result
        privkey_hex = hex(privkey)[2:]
        key_in_xor = privkey_hex in xor_hex
        key_position = xor_hex.find(privkey_hex) if key_in_xor else -1
        
        result = {
            'privkey': privkey,
            'hash160': hash160,
            'xor_result': xor_result,
            'xor_hex': xor_hex,
            'has_prefix': has_prefix,
            'quotient': quotient,
            'remainder': remainder,
            'ratio': ratio,
            'remainder_ratio': remainder_ratio,
            'key_in_xor': key_in_xor,
            'key_position': key_position
        }
        
        results.append(result)
        
        # Print summary
        print(f"\nKey #{privkey}:")
        print(f"  Hash160: {hex(hash160)}")
        print(f"  XOR Result: {xor_hex[:60]}...")
        print(f"  Has Magic Prefix: {has_prefix}")
        print(f"  Remainder/XOR: {remainder_ratio:.6f} ({remainder_ratio*100:.2f}%)")
        
        if key_in_xor:
            print(f"  🎯 Private key '{privkey_hex}' found at position {key_position}!")
    
    return results

def analyze_patterns(results):
    """Analyze patterns in the results"""
    print("\n" + "="*80)
    print("PATTERN ANALYSIS:")
    print("="*80)
    
    # Check magic prefix
    all_have_prefix = all(r['has_prefix'] for r in results)
    print(f"\n1. Magic Prefix Test:")
    print(f"   All {len(results)} keys have prefix 0x3184bc09df7f7fc908049969: {all_have_prefix}")
    
    # Check remainder ratios
    print(f"\n2. Remainder Ratios:")
    remainder_ratios = [r['remainder_ratio'] for r in results]
    avg_remainder = sum(remainder_ratios) / len(remainder_ratios)
    print(f"   Average: {avg_remainder:.6f} ({avg_remainder*100:.2f}%)")
    print(f"   Min: {min(remainder_ratios):.6f} ({min(remainder_ratios)*100:.2f}%)")
    print(f"   Max: {max(remainder_ratios):.6f} ({max(remainder_ratios)*100:.2f}%)")
    
    # Check sequential increments
    print(f"\n3. XOR Sequential Increments:")
    for i in range(min(5, len(results)-1)):
        diff = results[i+1]['xor_result'] - results[i]['xor_result']
        print(f"   XOR({results[i+1]['privkey']}) - XOR({results[i]['privkey']}) = {hex(diff)}")
    
    # Check private key appearances
    print(f"\n4. Private Keys in XOR Results:")
    keys_found = [r for r in results if r['key_in_xor']]
    print(f"   {len(keys_found)} out of {len(results)} private keys found in their XOR results")
    for r in keys_found[:5]:  # Show first 5
        print(f"   Key {r['privkey']} at position {r['key_position']}")

def main():
    print("BITCOIN XOR PATTERN COMPREHENSIVE TEST")
    print("Testing claim: hash160 ^ Gx ^ Gy reveals patterns")
    
    # Test small sequential keys
    results1 = test_sequential_keys(1, 10)
    analyze_patterns(results1)
    
    # Test larger keys
    print("\n" + "="*80)
    results2 = test_sequential_keys(100, 5)
    
    # Test very large keys
    print("\n" + "="*80)
    print("\nTesting large keys:")
    large_keys = [1000, 10000, 100000, n-1]
    results3 = []
    
    for privkey in large_keys:
        pubkey_x, pubkey_y = point_multiply(privkey)
        hash160 = pubkey_to_hash160(pubkey_x, pubkey_y)
        xor_result = hash160 ^ Gx ^ Gy
        
        quotient = privkey // xor_result
        remainder = privkey % xor_result
        remainder_ratio = remainder / xor_result
        
        print(f"\nKey = {privkey}:")
        print(f"  XOR Result: {hex(xor_result)[:60]}...")
        print(f"  Quotient: {quotient}")
        print(f"  Remainder/XOR: {remainder_ratio:.6f} ({remainder_ratio*100:.2f}%)")
    
    print("\n" + "="*80)
    print("CONCLUSION:")
    print("Run this to see if the patterns hold across all keys!")
    print("If the magic prefix appears for ALL keys, that's extremely suspicious.")
    print("If remainder ratios cluster around ~3%, that's another red flag.")

if __name__ == "__main__":
    main()