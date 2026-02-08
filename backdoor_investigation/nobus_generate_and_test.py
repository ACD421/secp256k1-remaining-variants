#!/usr/bin/env python3
"""
NOBUS Backdoor Verification - Generate and Test New Keypairs
Test if the discovered patterns hold for randomly generated keys
"""

import os
import hashlib
import hmac

# secp256k1 parameters
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8

PRIME = 673

def modinv(a, m):
    """Modular inverse"""
    def egcd(a, b):
        if a == 0:
            return b, 0, 1
        gcd, x1, y1 = egcd(b % a, a)
        x = y1 - (b // a) * x1
        y = x1
        return gcd, x, y
    gcd, x, _ = egcd(a % m, m)
    return x % m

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
            s = (3 * x1 * x1 * modinv(2 * y1, p)) % p
        else:
            return None
    else:
        # Point addition
        s = ((y2 - y1) * modinv((x2 - x1) % p, p)) % p
    
    x3 = (s * s - x1 - x2) % p
    y3 = (s * (x1 - x3) - y1) % p
    
    return (x3, y3)

def point_multiply(k, point):
    """Multiply point by scalar k"""
    if k == 0:
        return None
    
    result = None
    addend = point
    
    while k:
        if k & 1:
            result = point_add(result, addend)
        addend = point_add(addend, addend)
        k >>= 1
    
    return result

def generate_private_key():
    """Generate a random private key"""
    while True:
        private_key = int.from_bytes(os.urandom(32), 'big')
        if 0 < private_key < n:
            return private_key

def private_to_public(private_key):
    """Convert private key to public key"""
    point = point_multiply(private_key, (Gx, Gy))
    return point

def test_multiplier_patterns(private_key, public_key):
    """Test which multiplier pattern matches this keypair"""
    px = public_key[0]
    px_mod = px % PRIME
    k_mod = private_key % PRIME
    
    # Calculate what multiplier was actually used
    if px_mod != 0:
        actual_multiplier = (k_mod * modinv(px_mod, PRIME)) % PRIME
    else:
        actual_multiplier = None
    
    # Test our three discovered patterns
    patterns = {
        "Range-based": None,
        "Px mod 3": None,
        "QR + Px": None
    }
    
    # Pattern 1: Range-based
    if px_mod < 50:
        patterns["Range-based"] = 448
    elif px_mod < 100:
        patterns["Range-based"] = 609
    else:
        patterns["Range-based"] = 259
    
    # Pattern 2: Px mod 3
    px_mod_3 = px_mod % 3
    if px_mod_3 == 2:
        patterns["Px mod 3"] = 448
    elif px_mod_3 == 1:
        patterns["Px mod 3"] = 609
    else:  # px_mod_3 == 0
        patterns["Px mod 3"] = 259
    
    # Pattern 3: QR + Px
    # Check if Px is a quadratic residue mod 673
    y_squared = (px_mod * px_mod * px_mod + 7) % PRIME
    is_qr = pow(y_squared, (PRIME - 1) // 2, PRIME) == 1
    
    if is_qr:
        patterns["QR + Px"] = 259
    else:
        if px_mod < 50:
            patterns["QR + Px"] = 448
        else:
            patterns["QR + Px"] = 609
    
    return px_mod, k_mod, actual_multiplier, patterns

def main():
    print("=== NOBUS BACKDOOR VERIFICATION ===")
    print("Generating random Bitcoin keypairs to test if patterns hold...\n")
    
    # First, verify our original examples
    print("First, verifying our original examples:")
    print("-" * 70)
    
    original_examples = [
        ("Puzzle #69", 297274491920375905804, 0x4babadccc6cfd5f0e5e7fd2a50aa7d677ce0aa16fdce26a0d0882eed03e7ba53),
        ("Puzzle #80", 1103873984953507439627945351144005829577, 0x633cbe3ec02b9401c5effa144c5b4d22f87940259634858fc7e59b1c09937852),
        ("Real 256-bit", 0x8e28c8dd3b8e13caeb709612a661c1c27d2fec6927ec2cc534a0d06d2f7f862a, 0xd656cfcea28953f95ad1571f63e85dc2f29416689633beb2047d2f2357693d61)
    ]
    
    for name, k, px in original_examples:
        px_mod = px % PRIME
        k_mod = k % PRIME
        mult = (k_mod * modinv(px_mod, PRIME)) % PRIME
        print(f"{name}: Px≡{px_mod}, k≡{k_mod}, multiplier={mult}")
    
    print("\n" + "="*70)
    print("Now testing with newly generated keypairs:\n")
    
    # Track pattern success
    pattern_matches = {
        "Range-based": {"correct": 0, "total": 0},
        "Px mod 3": {"correct": 0, "total": 0},
        "QR + Px": {"correct": 0, "total": 0}
    }
    
    # List to store results for analysis
    results = []
    
    # Generate and test multiple keypairs
    num_tests = 20
    for i in range(num_tests):
        print(f"Test {i+1}:")
        
        # Generate a new keypair
        private_key = generate_private_key()
        public_key = private_to_public(private_key)
        
        # Test the patterns
        px_mod, k_mod, actual_mult, predicted_mults = test_multiplier_patterns(private_key, public_key)
        
        print(f"  Private key: {hex(private_key)[:16]}...")
        print(f"  Px mod 673 = {px_mod}")
        print(f"  k mod 673 = {k_mod}")
        print(f"  Actual multiplier: {actual_mult}")
        
        # Check each pattern
        for pattern_name, predicted_mult in predicted_mults.items():
            pattern_matches[pattern_name]["total"] += 1
            
            if predicted_mult == actual_mult:
                print(f"  {pattern_name}: {predicted_mult} ✓")
                pattern_matches[pattern_name]["correct"] += 1
            else:
                print(f"  {pattern_name}: {predicted_mult} ✗")
        
        # Store result for analysis
        results.append({
            "px_mod": px_mod,
            "k_mod": k_mod,
            "mult": actual_mult,
            "px_mod_3": px_mod % 3
        })
        
        print()
    
    # Summary
    print("="*70)
    print("SUMMARY:\n")
    
    for pattern_name, stats in pattern_matches.items():
        success_rate = stats["correct"] / stats["total"] * 100 if stats["total"] > 0 else 0
        print(f"{pattern_name}: {stats['correct']}/{stats['total']} = {success_rate:.1f}% success")
    
    # Analyze the actual multipliers found
    print("\n" + "="*70)
    print("MULTIPLIER DISTRIBUTION:\n")
    
    mult_counts = {}
    for r in results:
        mult = r["mult"]
        if mult not in mult_counts:
            mult_counts[mult] = 0
        mult_counts[mult] += 1
    
    print("Multipliers found:")
    for mult, count in sorted(mult_counts.items()):
        print(f"  {mult}: {count} times")
    
    # Check if our special multipliers appear
    special_mults = [448, 259, 609]
    print(f"\nOur special multipliers {special_mults}:")
    for m in special_mults:
        if m in mult_counts:
            print(f"  {m}: appeared {mult_counts[m]} times")
        else:
            print(f"  {m}: did NOT appear")
    
    print("\n" + "="*70)
    print("CONCLUSION:\n")
    
    # Determine if patterns hold
    any_pattern_works = any(stats["correct"] == stats["total"] for stats in pattern_matches.values())
    
    if any_pattern_works:
        print("✓ At least one pattern holds for all generated keys!")
        print("The NOBUS backdoor is CONFIRMED!")
    else:
        print("✗ None of the patterns hold for randomly generated keys.")
        print("The patterns might only work for specific 'backdoored' keys.")
        print("Or we need more examples to find the true pattern.")

if __name__ == "__main__":
    main()