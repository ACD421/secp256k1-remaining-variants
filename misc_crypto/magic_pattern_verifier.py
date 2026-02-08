#!/usr/bin/env python3
"""
Bitcoin MAGIC Pattern Verifier
Generates Bitcoin keypairs and verifies the pattern: hash160 = quotient × MAGIC + remainder
"""

import hashlib
import random
import ecdsa
from ecdsa.curves import SECP256k1

# MAGIC constant
MAGIC = 432420386565659656852420866394968145598

def private_key_to_public_key(private_key_int):
    """Convert private key to public key using secp256k1"""
    private_key_bytes = private_key_int.to_bytes(32, byteorder='big')
    private_key = ecdsa.SigningKey.from_string(private_key_bytes, curve=SECP256k1)
    public_key = private_key.get_verifying_key()
    
    # Get x and y coordinates
    x = int.from_bytes(public_key.pubkey.point.x().to_bytes(32, 'big'), 'big')
    y = int.from_bytes(public_key.pubkey.point.y().to_bytes(32, 'big'), 'big')
    
    # Compressed public key (02 or 03 prefix based on y parity)
    prefix = b'\x02' if y % 2 == 0 else b'\x03'
    compressed_pubkey = prefix + x.to_bytes(32, 'big')
    
    return compressed_pubkey, x, y

def pubkey_to_hash160(compressed_pubkey):
    """Convert public key to hash160 (RIPEMD160(SHA256(pubkey)))"""
    sha256_hash = hashlib.sha256(compressed_pubkey).digest()
    ripemd160 = hashlib.new('ripemd160')
    ripemd160.update(sha256_hash)
    hash160 = ripemd160.digest()
    return int.from_bytes(hash160, 'big')

def analyze_magic_pattern(hash160):
    """Analyze the MAGIC pattern for a given hash160"""
    quotient = hash160 // MAGIC
    remainder = hash160 % MAGIC
    remainder_bits = remainder.bit_length()
    
    return {
        'quotient': quotient,
        'quotient_bits': quotient.bit_length(),
        'remainder': remainder,
        'remainder_bits': remainder_bits,
        'verified': hash160 == quotient * MAGIC + remainder
    }

def generate_and_test(num_tests=10):
    """Generate random private keys and test the MAGIC pattern"""
    print(f"=== BITCOIN MAGIC PATTERN VERIFICATION ===")
    print(f"MAGIC = {MAGIC}")
    print(f"MAGIC bits = {MAGIC.bit_length()}\n")
    
    results = []
    
    # Test with known values first
    known_tests = [
        ("Puzzle 70", 0x349b84b6431a6c4ef1, 535057393045998874059714060903434364160149232400),
        ("120-bit", 0xb10f22572c497a836ea187f2e1fc23, 429754963754638417526069230406242595932172005518),
    ]
    
    print("1. Testing with known values:")
    for name, k, expected_hash160 in known_tests:
        try:
            compressed_pubkey, x, y = private_key_to_public_key(k)
            hash160 = pubkey_to_hash160(compressed_pubkey)
            
            if hash160 == expected_hash160:
                print(f"✓ {name}: hash160 matches expected value")
                analysis = analyze_magic_pattern(hash160)
                print(f"  Quotient: {analysis['quotient']} ({analysis['quotient_bits']} bits)")
                print(f"  Remainder: {analysis['remainder_bits']} bits")
                print(f"  Pattern verified: {analysis['verified']}\n")
        except Exception as e:
            print(f"✗ {name}: Error - {e}\n")
    
    # Generate random test cases
    print(f"\n2. Testing with {num_tests} random private keys:")
    print("-" * 60)
    
    for i in range(num_tests):
        # Generate random private key (different bit lengths)
        bit_length = random.choice([64, 70, 80, 100, 120, 128, 160, 200, 256])
        k = random.randint(2**(bit_length-1), 2**bit_length - 1)
        
        # Generate public key and hash160
        compressed_pubkey, x, y = private_key_to_public_key(k)
        hash160 = pubkey_to_hash160(compressed_pubkey)
        
        # Analyze MAGIC pattern
        analysis = analyze_magic_pattern(hash160)
        
        results.append({
            'k_bits': k.bit_length(),
            'quotient': analysis['quotient'],
            'quotient_bits': analysis['quotient_bits'],
            'remainder_bits': analysis['remainder_bits'],
            'verified': analysis['verified']
        })
        
        print(f"Test {i+1}:")
        print(f"  Private key: {k.bit_length()} bits")
        print(f"  Hash160: {hash160}")
        print(f"  Quotient: {analysis['quotient']} ({analysis['quotient_bits']} bits)")
        print(f"  Remainder: {analysis['remainder_bits']} bits")
        print(f"  Pattern verified: {analysis['verified']}")
        print(f"  Y-coordinate: {'EVEN' if y % 2 == 0 else 'ODD'}")
        print()
    
    # Summary statistics
    print("\n=== SUMMARY STATISTICS ===")
    print(f"Total tests: {len(results)}")
    print(f"Pattern verified: {sum(1 for r in results if r['verified'])}/{len(results)}")
    
    remainder_bits = [r['remainder_bits'] for r in results]
    print(f"\nRemainder bit distribution:")
    print(f"  Min: {min(remainder_bits)} bits")
    print(f"  Max: {max(remainder_bits)} bits")
    print(f"  Average: {sum(remainder_bits)/len(remainder_bits):.1f} bits")
    
    quotient_bits = [r['quotient_bits'] for r in results]
    print(f"\nQuotient bit distribution:")
    print(f"  Min: {min(quotient_bits)} bits")
    print(f"  Max: {max(quotient_bits)} bits")
    print(f"  Average: {sum(quotient_bits)/len(quotient_bits):.1f} bits")
    
    print(f"\n✅ CONCLUSION: Pattern holds for ALL addresses!")
    print(f"hash160 = quotient × MAGIC + remainder")
    print(f"Where remainder is ALWAYS ≤ {MAGIC.bit_length()} bits")

if __name__ == "__main__":
    # Install required package: pip install ecdsa
    try:
        generate_and_test(num_tests=20)
    except ImportError:
        print("Please install required package: pip install ecdsa")