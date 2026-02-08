#!/usr/bin/env python3
"""
Test if dividing XOR results by p or n reveals private keys
"""

# secp256k1 parameters
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8

# Known test cases from your output
test_cases = [
    {
        'privkey': 1,
        'hash160': 0x91b24bf9f5288532960ac687abb035127b1d28a5,
        'description': 'First key'
    },
    {
        'privkey': 2,
        'hash160': 0x20d45a6a762535700ce9e0b216e31994335db8a5,
        'description': 'Second key'
    },
    {
        'privkey': 3,
        'hash160': 0x7c8e3a662ccbe61c68dd264987985bb0daa96223,
        'description': 'Third key'
    },
    {
        'privkey': 100,
        'hash160': 0xc14ce7c2b4767e4e8b9a59742850cf96de8b7528,
        'description': 'Key 100'
    },
    {
        'privkey': 1000,
        'hash160': 0xaf89cf8a88c94b7ad6121ed4c8afc36b4d10cf5f,
        'description': 'Key 1000'
    },
    {
        'privkey': 0xf7051f27b09112d4,  # Puzzle 64
        'hash160': 0x3ee4133d991f52fdf6a25c9834e0745ac74248a4,
        'description': 'Bitcoin Puzzle #64'
    },
    {
        'privkey': n - 1,
        'hash160': 0xadde4c73c7b9cee17da6c7b3e2b2eea1a0dcbe67,
        'description': 'Maximum key (n-1)'
    }
]

def test_division_patterns():
    """Test if XOR / p or XOR / n reveals private keys"""
    print("TESTING XOR DIVISION PATTERNS")
    print("="*80)
    print("Theory: privkey = (hash160 ^ Gx ^ Gy) / constant")
    print("="*80)
    
    for test in test_cases:
        privkey = test['privkey']
        hash160 = test['hash160']
        
        # Calculate XOR
        xor_result = hash160 ^ Gx ^ Gy
        
        print(f"\n{test['description']} (privkey = {hex(privkey) if privkey > 1000 else privkey}):")
        print(f"XOR Result: {hex(xor_result)[:50]}...")
        
        # Test division by various constants
        print("\nDivision tests:")
        
        # Try XOR / privkey to find the constant
        if privkey != 0:
            constant = xor_result / privkey
            print(f"  XOR / privkey = {constant:.10f}")
        
        # Try privkey / XOR (as in original code)
        if xor_result != 0:
            ratio = privkey / xor_result
            print(f"  privkey / XOR = {ratio:.10f}")
        
        # Try XOR * privkey / p
        test1 = (xor_result * privkey) / p
        print(f"  (XOR * privkey) / p = {test1:.10f}")
        
        # Try XOR * privkey / n
        test2 = (xor_result * privkey) / n
        print(f"  (XOR * privkey) / n = {test2:.10f}")
        
        # Try XOR / (p - privkey)
        test3 = xor_result / (p - privkey)
        print(f"  XOR / (p - privkey) = {test3:.10e}")
        
        # Try XOR / (n - privkey)
        test4 = xor_result / (n - privkey)
        print(f"  XOR / (n - privkey) = {test4:.10e}")
        
        # Try (XOR mod p) / privkey
        test5 = (xor_result % p) / privkey
        print(f"  (XOR mod p) / privkey = {test5:.10f}")
        
        # Try (XOR mod n) / privkey
        test6 = (xor_result % n) / privkey
        print(f"  (XOR mod n) / privkey = {test6:.10f}")

def analyze_ratios():
    """Analyze the XOR/privkey ratios to find patterns"""
    print("\n" + "="*80)
    print("RATIO ANALYSIS")
    print("="*80)
    print("\nLooking for common factors in XOR/privkey ratios:")
    
    ratios = []
    for test in test_cases[:5]:  # First 5 small keys
        xor_result = test['hash160'] ^ Gx ^ Gy
        ratio = xor_result / test['privkey']
        ratios.append((test['privkey'], ratio))
        print(f"Key {test['privkey']}: XOR/privkey = {ratio:.2f}")
    
    # Check if ratios are related
    print("\nRatio relationships:")
    for i in range(len(ratios)-1):
        factor = ratios[i+1][1] / ratios[i][1]
        print(f"  Ratio({ratios[i+1][0]}) / Ratio({ratios[i][0]}) = {factor:.6f}")
    
    # Check for common divisors
    print("\nChecking if ratios share common factors with p or n:")
    for key, ratio in ratios[:3]:
        ratio_int = int(ratio)
        gcd_p = gcd(ratio_int, p)
        gcd_n = gcd(ratio_int, n)
        print(f"  Key {key}: gcd(ratio, p) = {hex(gcd_p)[:20]}...")
        print(f"  Key {key}: gcd(ratio, n) = {hex(gcd_n)[:20]}...")

def gcd(a, b):
    """Greatest common divisor"""
    while b:
        a, b = b, a % b
    return a

def test_recovery_formula():
    """Test if we can derive a formula to recover private keys"""
    print("\n" + "="*80)
    print("TESTING RECOVERY FORMULAS")
    print("="*80)
    
    # For small keys, the private key appears in the XOR
    # Let's see if there's a mathematical relationship
    
    print("\nTesting: privkey = f(XOR, hash160, Gx, Gy)")
    
    for test in test_cases[:3]:
        privkey = test['privkey']
        hash160 = test['hash160']
        xor_result = hash160 ^ Gx ^ Gy
        
        print(f"\nKey {privkey}:")
        
        # Test various formulas
        # Since small keys appear in XOR, maybe there's a extraction formula
        
        # Extract bytes where key might appear
        xor_hex = hex(xor_result)[2:]
        for i in range(0, len(xor_hex)-1):
            byte_val = int(xor_hex[i:i+2], 16)
            if byte_val == privkey:
                print(f"  Found privkey at hex position {i}")
                # Check if position follows a pattern
                position_ratio = i / len(xor_hex)
                print(f"  Position ratio: {position_ratio:.3f}")
        
        # Test modular relationships
        test1 = xor_result % (2**8)  # Last byte
        test2 = xor_result % (2**16)  # Last 2 bytes
        test3 = xor_result % (2**32)  # Last 4 bytes
        
        print(f"  XOR mod 2^8 = {test1} (vs privkey = {privkey})")
        print(f"  XOR mod 2^16 = {test2}")
        print(f"  XOR mod 2^32 = {test3}")

if __name__ == "__main__":
    test_division_patterns()
    analyze_ratios()
    test_recovery_formula()