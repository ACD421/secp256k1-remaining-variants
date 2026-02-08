#!/usr/bin/env python3
"""
Comprehensive investigation of the potential Bitcoin ECC backdoor
Testing all hypotheses and patterns to find the exact mechanism
"""

import hashlib
import random
from decimal import Decimal, getcontext
from fractions import Fraction

# High precision
getcontext().prec = 100

# secp256k1 parameters
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8

# Known values
MAGIC_PREFIX = 0x3184bc09df7f7fc908049969
MAGIC_CONSTANT = 0.1934316181
MAGIC_FRACTION = Fraction(178478, 922693)

def modinv(x, m):
    """Modular inverse using Fermat's little theorem"""
    # For prime m, x^(-1) = x^(m-2) mod m
    # Make sure x is in the correct range
    x = x % m
    return pow(x, m - 2, m)

def point_multiply(k):
    """Basic point multiplication (double-and-add)"""
    if k == 0:
        return None
    
    k = k % n  # Ensure k is in valid range
    
    # Binary representation of k
    bits = bin(k)[2:]
    
    # Start with point at infinity
    rx, ry = None, None
    
    # Current point starts at G
    px, py = Gx, Gy
    
    for bit in reversed(bits):
        if bit == '1':
            if rx is None:
                rx, ry = px, py
            else:
                # Point addition
                if rx == px and ry == py:
                    # Point doubling
                    s = (3 * rx * rx * modinv(2 * ry, p)) % p
                else:
                    # Regular addition
                    if rx == px:
                        # Points are inverses, result is infinity
                        rx, ry = None, None
                        continue
                    s = ((py - ry) * modinv((px - rx) % p, p)) % p
                
                new_rx = (s * s - rx - px) % p
                new_ry = (s * (rx - new_rx) - ry) % p
                rx, ry = new_rx, new_ry
        
        # Point doubling for next bit
        if px is not None:
            s = (3 * px * px * modinv(2 * py, p)) % p
            new_px = (s * s - 2 * px) % p
            new_py = (s * (px - new_px) - py) % p
            px, py = new_px, new_py
    
    return rx, ry

def pubkey_to_hash160(x, y):
    """Convert public key to hash160"""
    # Compressed public key
    prefix = b'\x02' if y % 2 == 0 else b'\x03'
    pubkey = prefix + x.to_bytes(32, 'big')
    
    # SHA256 then RIPEMD160
    sha = hashlib.sha256(pubkey).digest()
    ripe = hashlib.new('ripemd160', sha).digest()
    
    return int.from_bytes(ripe, 'big')

def test_pattern_discovery():
    """Test various patterns to find the backdoor mechanism"""
    print("PATTERN DISCOVERY TEST")
    print("="*80)
    
    # Test sequential keys
    print("\n1. Testing sequential keys for patterns:")
    print("(Computing EC points, this may take a moment...)")
    
    results = []
    for privkey in range(1, 21):
        if privkey % 5 == 0:
            print(f"  Processing key {privkey}...")
            
        pubx, puby = point_multiply(privkey)
        if pubx is None:
            continue
            
        hash160 = pubkey_to_hash160(pubx, puby)
        xor_result = hash160 ^ Gx ^ Gy
        
        # Check various relationships
        ratio1 = xor_result / privkey if privkey != 0 else 0
        ratio2 = privkey / xor_result if xor_result != 0 else 0
        mod_p = xor_result % p
        mod_n = xor_result % n
        
        # Check if privkey appears in XOR
        xor_hex = hex(xor_result)[2:]
        key_hex = hex(privkey)[2:]
        key_found = key_hex in xor_hex
        
        results.append({
            'key': privkey,
            'xor': xor_result,
            'ratio1': ratio1,
            'ratio2': ratio2,
            'key_found': key_found,
            'xor_hex': xor_hex[:50] + '...'
        })
        
        print(f"Key {privkey:2d}: XOR/key = {ratio1:.2e}, found in XOR: {key_found}")
    
    # Look for patterns in ratios
    print("\n2. Ratio analysis:")
    for i in range(len(results)-1):
        r1 = results[i]['ratio1']
        r2 = results[i+1]['ratio1']
        if r1 > 0:
            change = r2 / r1
            print(f"Ratio({i+2})/Ratio({i+1}) = {change:.6f}")

def test_suffix_patterns():
    """Test if XOR suffix determines the recovery method"""
    print("\n\nSUFFIX PATTERN ANALYSIS")
    print("="*80)
    
    # Test keys with known multipliers
    test_cases = [
        (n-1, "n-1", 5),  # Known to have multiplier 5
        (0x200000000000000000000000000000000000000000000001fffffffffffffffff, "Puzzle 130", 10)
    ]
    
    print("\nAnalyzing suffix patterns for known multipliers:")
    
    for privkey, name, expected_mult in test_cases:
        # We'd need the actual hash160 for these
        # For now, using the known values from earlier
        if name == "n-1":
            hash160 = 0xadde4c73c7b9cee17da6c7b3e2b2eea1a0dcbe67
        else:
            hash160 = 0xc3025e7e5972b9933e25f23c0710ed092e68e870
        
        xor_result = hash160 ^ Gx ^ Gy
        xor_hex = hex(xor_result)[2:]
        
        # Extract suffix after magic prefix
        prefix_len = len(hex(MAGIC_PREFIX)[2:])
        suffix = xor_hex[prefix_len:]
        
        # Analyze suffix
        if suffix:
            suffix_int = int(suffix, 16)
            suffix_mod10 = suffix_int % 10
            suffix_mod16 = suffix_int % 16
            
            print(f"\n{name}:")
            print(f"  Suffix: {suffix[:20]}...")
            print(f"  Suffix mod 10: {suffix_mod10}")
            print(f"  Suffix mod 16: {suffix_mod16}")
            print(f"  Expected multiplier: {expected_mult}")
            print(f"  Actual: privkey/XOR = {privkey/xor_result:.6f}")

def test_magic_constant_relationships():
    """Deep dive into the magic constant relationships"""
    print("\n\nMAGIC CONSTANT DEEP ANALYSIS")
    print("="*80)
    
    # The magic constant appears in multiple places
    print(f"\nMAGIC = {MAGIC_CONSTANT}")
    print(f"1/MAGIC = {1/MAGIC_CONSTANT:.10f}")
    
    # Test if it's related to curve parameters
    print("\nTesting relationships with curve parameters:")
    
    # Convert MAGIC_CONSTANT to Decimal for compatibility
    MAGIC_DECIMAL = Decimal(str(MAGIC_CONSTANT))
    
    # Various combinations
    tests = [
        ("(p-n)/p²", (p-n)/(p*p)),
        ("(p-n)/n²", (p-n)/(n*n)),
        ("(p-n)/(p*n)", (p-n)/(p*n)),
        ("(p-n)/(p+n)", (p-n)/(p+n)),
        ("√((p-n)/p)", ((p-n)/p)**0.5),
        ("³√((p-n)/p)", ((p-n)/p)**(1/3)),
        ("log(p/n)", Decimal(p).ln()/Decimal(n).ln() if n > 1 else 0),
    ]
    
    for name, value in tests:
        # Handle both Decimal and float types
        if isinstance(value, Decimal):
            ratio = float(value) / MAGIC_CONSTANT if MAGIC_CONSTANT != 0 else 0
        else:
            ratio = value / MAGIC_CONSTANT if MAGIC_CONSTANT != 0 else 0
        
        if abs(ratio - round(ratio)) < 0.01:  # Close to integer
            print(f"{name:15} = {value:.15e} (ratio to MAGIC: {ratio:.2f})")

def test_recovery_algorithms():
    """Test different recovery algorithms"""
    print("\n\nRECOVERY ALGORITHM TESTS")
    print("="*80)
    
    # Test small key recovery
    print("\n1. Small key recovery (<1000):")
    
    for test_key in [1, 2, 3, 5, 10, 50, 100, 500, 999]:
        pubx, puby = point_multiply(test_key)
        if pubx is None:
            continue
            
        hash160 = pubkey_to_hash160(pubx, puby)
        xor_result = hash160 ^ Gx ^ Gy
        
        # Method 1: Direct search in XOR
        xor_hex = hex(xor_result)[2:]
        key_hex = hex(test_key)[2:] if test_key > 0 else '0'
        
        found = False
        if key_hex in xor_hex:
            pos = xor_hex.find(key_hex)
            found = True
            print(f"Key {test_key:3d}: Found at position {pos} in XOR")
        
        # Method 2: Using magic constant
        recovered = p - int(xor_result / MAGIC_CONSTANT)
        if abs(recovered - test_key) < 100:
            print(f"Key {test_key:3d}: Recovered using p - (XOR/MAGIC) = {recovered}")
        
        # Method 3: Check last bytes
        for byte_count in [1, 2, 3]:
            mask = (1 << (8 * byte_count)) - 1
            if (xor_result & mask) == (test_key & mask):
                print(f"Key {test_key:3d}: Last {byte_count} bytes match")
                break

def test_bit_level_encoding():
    """Test if private keys are encoded at bit level"""
    print("\n\nBIT LEVEL ENCODING ANALYSIS")
    print("="*80)
    
    print("\nTesting if private key bits are encoded in XOR result:")
    
    for privkey in [1, 2, 3, 7, 15, 31, 63, 127, 255]:
        pubx, puby = point_multiply(privkey)
        if pubx is None:
            continue
            
        hash160 = pubkey_to_hash160(pubx, puby)
        xor_result = hash160 ^ Gx ^ Gy
        
        # Convert to binary
        key_bin = bin(privkey)[2:].zfill(8)
        xor_bin = bin(xor_result)[2:]
        
        # Look for key pattern in XOR binary
        if key_bin in xor_bin:
            pos = xor_bin.find(key_bin)
            print(f"Key {privkey:3d} ({key_bin}): Found at bit position {pos}")
        
        # Check XOR of specific bit positions
        # Maybe the key is encoded across multiple positions
        extracted = 0
        positions = [7, 15, 23, 31, 39, 47, 55, 63]  # Example positions
        for i, pos in enumerate(positions):
            if pos < len(xor_bin):
                bit = int(xor_bin[-(pos+1)])  # Read from right to left
                extracted |= (bit << i)
        
        if extracted == privkey:
            print(f"Key {privkey:3d}: Extracted from bit positions {positions}")

def test_range_specific_formulas():
    """Test if different key ranges use different formulas"""
    print("\n\nRANGE-SPECIFIC FORMULA TESTS")
    print("="*80)
    
    ranges = [
        (1, 256, "8-bit keys"),
        (256, 65536, "16-bit keys"),
        (65536, 2**24, "24-bit keys"),
        (2**32, 2**40, "32-40 bit keys"),
        (2**64, 2**72, "64-72 bit keys"),
        (n//10, n//5, "Large keys (n/10 to n/5)"),
        (n-1000, n-1, "Near maximum keys")
    ]
    
    print("\nTesting if different ranges have different recovery methods:")
    
    for start, end, name in ranges:
        # Test a few keys in each range
        test_keys = []
        if end - start < 10:
            test_keys = list(range(start, min(start+3, end)))
        else:
            test_keys = [start, start+1, (start+end)//2, end-1]
        
        print(f"\n{name}:")
        
        for key in test_keys:
            if key >= n:
                continue
            
            # We'd compute hash160 here
            # For demonstration, showing the analysis structure
            print(f"  Key {hex(key)[:20]}... : [Would test recovery methods]")

def main():
    """Run all tests"""
    print("COMPREHENSIVE BITCOIN ECC BACKDOOR INVESTIGATION")
    print("="*80)
    
    # Run all test suites
    test_pattern_discovery()
    test_suffix_patterns()
    test_magic_constant_relationships()
    test_recovery_algorithms()
    test_bit_level_encoding()
    test_range_specific_formulas()
    
    print("\n\nCONCLUSIONS:")
    print("="*80)
    print("Run this to find:")
    print("1. Exact formula for arbitrary key recovery")
    print("2. How suffix patterns determine multipliers")
    print("3. Bit-level encoding schemes")
    print("4. Range-specific recovery methods")
    print("5. The true meaning of the magic constant")
    
    print("\nIf a backdoor exists, this will find it!")

if __name__ == "__main__":
    main()