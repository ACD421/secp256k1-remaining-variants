#!/usr/bin/env python3

import hashlib
import sys
from collections import defaultdict

# Copy the Bitcoin functions from the main script
def sha256(data):
    if isinstance(data, str):
        data = data.encode('utf-8')
    return hashlib.sha256(data).digest()

def ripemd160(data):
    return hashlib.new('ripemd160', data).digest()

def base58_encode(data):
    alphabet = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
    result = ''
    x = int.from_bytes(data, 'big')
    while x > 0:
        x, remainder = divmod(x, 58)
        result = alphabet[remainder] + result
    for byte in data:
        if byte == 0:
            result = '1' + result
        else:
            break
    return result

def point_multiply(k, point=None):
    """Simplified secp256k1 point multiplication"""
    Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
    Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
    p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
    
    if point is None:
        point = (Gx, Gy)
    
    if k == 0:
        return None
    if k == 1:
        return point
    
    result = None
    addend = point
    
    while k:
        if k & 1:
            if result is None:
                result = addend
            else:
                result = point_add(result, addend, p)
        addend = point_double(addend, p)
        k >>= 1
    
    return result

def point_add(p1, p2, mod):
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    
    x1, y1 = p1
    x2, y2 = p2
    
    if x1 == x2:
        if y1 == y2:
            return point_double(p1, mod)
        else:
            return None
    
    s = ((y2 - y1) * pow(x2 - x1, mod - 2, mod)) % mod
    x3 = (s * s - x1 - x2) % mod
    y3 = (s * (x1 - x3) - y1) % mod
    
    return (x3, y3)

def point_double(point, mod):
    x, y = point
    s = ((3 * x * x) * pow(2 * y, mod - 2, mod)) % mod
    x3 = (s * s - 2 * x) % mod
    y3 = (s * (x - x3) - y) % mod
    return (x3, y3)

def private_key_to_address(private_key_hex):
    try:
        private_key_int = int(private_key_hex, 16)
        public_point = point_multiply(private_key_int)
        if public_point is None:
            return None
        
        x, y = public_point
        public_key = b'\x04' + x.to_bytes(32, 'big') + y.to_bytes(32, 'big')
        sha = sha256(public_key)
        ripe = ripemd160(sha)
        versioned = b'\x00' + ripe
        checksum = sha256(sha256(versioned))[:4]
        address_bytes = versioned + checksum
        
        return base58_encode(address_bytes)
    except:
        return None

# ISOLATION TESTING FUNCTIONS

def hamming_distance(s1, s2):
    """Calculate Hamming distance between two strings"""
    if len(s1) != len(s2):
        # For different lengths, count the difference + character differences
        min_len = min(len(s1), len(s2))
        diff_count = abs(len(s1) - len(s2))
        char_diff = sum(c1 != c2 for c1, c2 in zip(s1[:min_len], s2[:min_len]))
        return diff_count + char_diff
    return sum(c1 != c2 for c1, c2 in zip(s1, s2))

def test_known_vectors():
    """Test against known Bitcoin test vectors"""
    print("=== TESTING KNOWN VECTORS ===")
    
    test_cases = [
        {
            'private_key': '18e14a7b6a307f426a94f8114701e7c8e774e7f9a47e2c2035db29a206321725',
            'expected_address': '16UwLL9Risc3QfPqBUvKofHmBQ7wMtjvM'
        },
        {
            'private_key': '1e99423a4ed27608a15a2616a2b0e9e52ced330ac530edcc32c8ffc6a526aedd',
            'expected_address': '1J7mdg5rbQyUHENYdx39WVWK7fsLpEoXZy'
        },
        {
            'private_key': '0000000000000000000000000000000000000000000000000000000000000001',
            'expected_address': '1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH'
        }
    ]
    
    for i, test in enumerate(test_cases):
        print(f"\nTest Vector {i+1}:")
        print(f"Private Key: {test['private_key']}")
        
        generated_address = private_key_to_address(test['private_key'])
        print(f"Generated:   {generated_address}")
        print(f"Expected:    {test['expected_address']}")
        
        if generated_address == test['expected_address']:
            print("✓ PASS")
        else:
            print("✗ FAIL - Bitcoin functions may be broken!")
            return False
    
    print("\n✓ All test vectors passed - Bitcoin functions are working correctly")
    return True

def test_your_address_format():
    """Validate your target address format"""
    print("\n=== TESTING YOUR ADDRESS FORMAT ===")
    
    address = input("Enter your Bitcoin address: ").strip()
    
    # Basic validation
    print(f"Address: {address}")
    print(f"Length: {len(address)}")
    
    if len(address) < 26 or len(address) > 35:
        print(f"⚠ Address length {len(address)} is unusual (normal: 26-35)")
    else:
        print(f"✓ Address length is normal")
    
    if not address.startswith('1'):
        print(f"⚠ Address doesn't start with '1' (P2PKH)")
        if address.startswith('3'):
            print("  This is a P2SH address (multisig/script)")
        elif address.startswith('bc1'):
            print("  This is a Bech32 address (segwit)")
    else:
        print("✓ Address starts with '1' (P2PKH)")
    
    # Check for valid base58 characters
    alphabet = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
    invalid_chars = [c for c in address if c not in alphabet]
    if invalid_chars:
        print(f"✗ Invalid characters found: {invalid_chars}")
    else:
        print("✓ All characters are valid base58")
    
    return address

def test_specific_seed():
    """Test a specific seed you want to check"""
    print("\n=== TESTING SPECIFIC SEED ===")
    
    seed = input("Enter a seed to test: ").strip()
    target = input("Enter your target address: ").strip()
    
    print(f"\nTesting seed: '{seed}'")
    
    # Generate private key
    private_key = hashlib.sha256(seed.encode('utf-8')).hexdigest()
    print(f"Private key: {private_key}")
    
    # Generate address
    address = private_key_to_address(private_key)
    print(f"Generated address: {address}")
    print(f"Target address:    {target}")
    
    # Calculate Hamming distance
    if address and target:
        hamming = hamming_distance(address, target)
        print(f"Hamming distance: {hamming}")
        
        # Show character-by-character comparison
        print("\nCharacter comparison:")
        max_len = max(len(address), len(target))
        addr_padded = address.ljust(max_len)
        target_padded = target.ljust(max_len)
        
        for i, (a, t) in enumerate(zip(addr_padded, target_padded)):
            match = "✓" if a == t else "✗"
            print(f"  {i:2d}: '{a}' vs '{t}' {match}")
    
    return address, target

def test_pattern_variations():
    """Test variations of a base pattern"""
    print("\n=== TESTING PATTERN VARIATIONS ===")
    
    base_pattern = input("Enter base pattern (e.g., 'mtgox-user123-1298975169'): ").strip()
    target = input("Enter your target address: ").strip()
    
    variations = []
    
    # Case variations
    variations.extend([
        base_pattern.upper(),
        base_pattern.lower(),
        base_pattern.capitalize()
    ])
    
    # Spacing variations
    variations.extend([
        base_pattern.replace('-', ''),
        base_pattern.replace('-', '_'),
        base_pattern.replace('-', ' '),
        base_pattern.replace('-', '.')
    ])
    
    # Timestamp decimal variations if it looks like a timestamp
    if '.' in base_pattern:
        base_no_decimal = base_pattern.split('.')[0]
        variations.extend([
            base_no_decimal,
            base_no_decimal + '.0',
            base_no_decimal + '.00',
            base_no_decimal + '.000'
        ])
    
    # Remove duplicates
    variations = list(dict.fromkeys(variations))
    
    print(f"\nTesting {len(variations)} variations...")
    
    best_matches = []
    
    for i, variation in enumerate(variations):
        private_key = hashlib.sha256(variation.encode('utf-8')).hexdigest()
        address = private_key_to_address(private_key)
        
        if address:
            hamming = hamming_distance(address, target)
            best_matches.append((variation, address, hamming))
            
            print(f"{i+1:2d}. '{variation}'")
            print(f"    -> {address}")
            print(f"    Hamming: {hamming}")
            
            if address == target:
                print("    🎉 EXACT MATCH FOUND!")
                return variation
    
    # Sort by best Hamming distance
    best_matches.sort(key=lambda x: x[2])
    
    print(f"\nBest matches (lowest Hamming distance):")
    for i, (seed, addr, hamming) in enumerate(best_matches[:5]):
        print(f"{i+1}. Hamming {hamming}: '{seed}' -> {addr}")
    
    return None

def hamming_distance_search():
    """Search patterns and show Hamming distances"""
    print("\n=== HAMMING DISTANCE SEARCH ===")
    
    target = input("Enter your target address: ").strip()
    
    # Generate some test patterns
    test_patterns = []
    
    # Basic Mt. Gox patterns
    for user_id in range(1, 100):
        for ts_base in [1298975169, 1298975170, 1298975171]:
            test_patterns.extend([
                f"mtgox-user{user_id}-{ts_base}",
                f"mtgox-user{user_id:02d}-{ts_base}",
                f"mtgox-user{user_id:03d}-{ts_base}",
                f"mtgox-user{user_id}-{ts_base}.0",
                f"mtgox-user{user_id}-{ts_base}.664",
                f"mtgox-user{user_id}"
            ])
    
    print(f"Testing {len(test_patterns)} patterns with Hamming distance analysis...")
    
    results = []
    
    for i, pattern in enumerate(test_patterns):
        if i % 100 == 0:
            print(f"Progress: {i}/{len(test_patterns)}")
        
        private_key = hashlib.sha256(pattern.encode('utf-8')).hexdigest()
        address = private_key_to_address(private_key)
        
        if address:
            hamming = hamming_distance(address, target)
            results.append((pattern, address, hamming))
            
            # Show very close matches
            if hamming <= 3:
                print(f"🔥 CLOSE MATCH (Hamming {hamming}): '{pattern}' -> {address}")
            
            # Show exact match
            if hamming == 0:
                print(f"🎉 EXACT MATCH: '{pattern}' -> {address}")
                return pattern
    
    # Sort by Hamming distance and show best matches
    results.sort(key=lambda x: x[2])
    
    print(f"\nTop 10 closest matches:")
    for i, (pattern, addr, hamming) in enumerate(results[:10]):
        print(f"{i+1:2d}. Hamming {hamming:2d}: '{pattern}' -> {addr}")
    
    return results

def main():
    print("🔍 Mt. Gox Wallet Isolation Testing & Hamming Distance Analyzer")
    print("=" * 60)
    
    while True:
        print("\nChoose a test:")
        print("1. Test known Bitcoin vectors (verify functions work)")
        print("2. Validate your target address format")
        print("3. Test a specific seed")
        print("4. Test pattern variations")
        print("5. Hamming distance search")
        print("6. Exit")
        
        choice = input("\nEnter choice (1-6): ").strip()
        
        if choice == '1':
            test_known_vectors()
        elif choice == '2':
            test_your_address_format()
        elif choice == '3':
            test_specific_seed()
        elif choice == '4':
            test_pattern_variations()
        elif choice == '5':
            hamming_distance_search()
        elif choice == '6':
            print("Goodbye!")
            break
        else:
            print("Invalid choice, please try again.")

if __name__ == "__main__":
    main()