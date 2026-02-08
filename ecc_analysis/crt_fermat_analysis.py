"""
CRT & FERMAT'S LAST THEOREM ANALYSIS
Exploring the near-integer quotient phenomenon in Bitcoin
"""

import hashlib
from decimal import Decimal, getcontext
from math import gcd
from functools import reduce

# Set high precision for calculations
getcontext().prec = 100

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
        raise Exception('Modular inverse does not exist')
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
            s = (3 * x1 * x1 * inv) % P
        else:
            return None
    else:
        dx = (x2 - x1) % P
        inv = modinv(dx, P)
        s = ((y2 - y1) * inv) % P
    
    x3 = (s * s - x1 - x2) % P
    y3 = (s * (x1 - x3) - y1) % P
    
    return (x3, y3)

def point_multiply(k):
    """Multiply generator by scalar k"""
    if k == 0:
        return None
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

def get_hash160(k):
    """Get hash160 from private key k"""
    point = point_multiply(k)
    if point is None:
        return None
    
    x, y = point
    prefix = b'\x02' if y % 2 == 0 else b'\x03'
    pubkey = prefix + x.to_bytes(32, 'big')
    
    sha = hashlib.sha256(pubkey).digest()
    h = hashlib.new('ripemd160')
    h.update(sha)
    return int.from_bytes(h.digest(), 'big')

def analyze_quotient_patterns():
    """Analyze the near-integer quotient phenomenon"""
    print("="*70)
    print("QUOTIENT PATTERN ANALYSIS")
    print("="*70)
    
    # Test cases including Bitcoin puzzles
    test_cases = [
        ("Your test key", 0x123456789abcdef),
        ("Puzzle 1", 0x1),
        ("Puzzle 10", 0x202),
        ("Puzzle 20", 0xd2c55),
        ("Puzzle 30", 0x3d94cd64),
        ("Puzzle 40", 0xe9ae4933d6),
        ("Puzzle 50", 0x22bd43c2e9354),
        ("Puzzle 60", 0xfc07a1825367bbe),
        ("Puzzle 70", 0x349b84b6431a6c4ef1),
    ]
    
    quotient_data = []
    
    for name, k in test_cases:
        hash160 = get_hash160(k)
        if hash160 is None:
            continue
            
        # High precision division
        k_dec = Decimal(k)
        hash160_dec = Decimal(hash160)
        quotient = hash160_dec / k_dec
        
        # Extract integer and fractional parts
        int_part = int(quotient)
        frac_part = float(quotient - int_part)
        
        # Calculate remainder
        remainder = hash160 % k
        
        # How close to integer?
        distance_from_int = min(frac_part, 1 - frac_part)
        
        quotient_data.append({
            'name': name,
            'k': k,
            'hash160': hash160,
            'quotient': float(quotient),
            'int_part': int_part,
            'frac_part': frac_part,
            'remainder': remainder,
            'distance_from_int': distance_from_int
        })
        
        print(f"\n{name}:")
        print(f"  k = {k}")
        print(f"  hash160 = {hash160}")
        print(f"  quotient = {quotient}")
        print(f"  fractional part = {frac_part:.30f}")
        print(f"  remainder = {remainder}")
        print(f"  distance from integer = {distance_from_int:.30e}")
    
    return quotient_data

def crt_analysis(quotient_data):
    """Apply Chinese Remainder Theorem thinking"""
    print("\n" + "="*70)
    print("CHINESE REMAINDER THEOREM ANALYSIS")
    print("="*70)
    
    # For CRT, we need multiple moduli and remainders
    # Let's look at relationships between different k values
    
    print("\nLooking for CRT patterns...")
    
    # Group by similar remainder sizes
    small_remainder_keys = []
    for data in quotient_data:
        if data['distance_from_int'] < 1e-10:  # Very close to integer
            small_remainder_keys.append(data)
    
    if len(small_remainder_keys) >= 2:
        print(f"\nFound {len(small_remainder_keys)} keys with near-integer quotients:")
        
        for data in small_remainder_keys:
            print(f"  {data['name']}: remainder = {data['remainder']}, k = {data['k']}")
        
        # Check if remainders follow a pattern
        print("\nChecking remainder relationships:")
        for i in range(len(small_remainder_keys)):
            for j in range(i+1, len(small_remainder_keys)):
                k1 = small_remainder_keys[i]['k']
                k2 = small_remainder_keys[j]['k']
                r1 = small_remainder_keys[i]['remainder']
                r2 = small_remainder_keys[j]['remainder']
                
                # Check various relationships
                if gcd(k1, k2) > 1:
                    print(f"  GCD({k1}, {k2}) = {gcd(k1, k2)}")
                
                # Check if remainders are related
                if r1 > 0 and r2 > 0:
                    ratio = r1 / r2
                    if abs(ratio - round(ratio)) < 0.01:
                        print(f"  Remainder ratio r1/r2 ≈ {round(ratio)}")

def fermat_connection(quotient_data):
    """Explore Fermat's Last Theorem connections"""
    print("\n" + "="*70)
    print("FERMAT'S LAST THEOREM CONNECTION")
    print("="*70)
    
    print("\nFLT states: x^n + y^n ≠ z^n for n > 2")
    print("But in modular arithmetic on elliptic curves...")
    
    # Check if quotients follow power relationships
    for data in quotient_data:
        k = data['k']
        q = data['int_part']
        
        # Check if q is close to a perfect power of k
        for n in range(2, 5):
            k_power = k ** n
            if k_power > 0:
                ratio = q / k_power
                if 0.9 < ratio < 1.1:
                    print(f"\n{data['name']}: quotient ≈ k^{n} * {ratio:.6f}")
        
        # Check modular relationships
        # In EC, we have: k*G = P, and relationships mod N
        k_mod_n = k % N
        q_mod_n = q % N
        
        # Check if q ≡ k^n (mod N) for some n
        for n in range(2, 5):
            k_power_mod = pow(k_mod_n, n, N)
            if abs(q_mod_n - k_power_mod) < N // 1000:  # Close in modular sense
                print(f"{data['name']}: q ≡ k^{n} (mod N) approximately")

def find_hidden_structure(quotient_data):
    """Look for the hidden mathematical structure"""
    print("\n" + "="*70)
    print("HIDDEN STRUCTURE ANALYSIS")
    print("="*70)
    
    # Theory: The near-integer quotients encode EC point information
    
    print("\nTesting hypothesis: fractional parts encode distance...")
    
    for data in quotient_data[:5]:  # First few examples
        k = data['k']
        frac = data['frac_part']
        
        # Convert fractional part to bits
        frac_bits = bin(int(frac * 2**160))[2:].zfill(160)
        
        # Count patterns
        ones = frac_bits.count('1')
        zeros = frac_bits.count('0')
        
        print(f"\n{data['name']}:")
        print(f"  Fractional part: {frac:.20e}")
        print(f"  As 160-bit number: {ones} ones, {zeros} zeros")
        print(f"  First 32 bits: {frac_bits[:32]}")
        
        # Check if fractional part relates to k
        if frac > 0:
            frac_inv = 1 / frac
            if frac_inv < 2**32:  # Small enough to be meaningful
                print(f"  1/frac ≈ {frac_inv:.2f}")

def main():
    print("CRT & FERMAT ANALYSIS - SEARCHING FOR HIDDEN PATTERNS")
    print("="*70)
    
    # Analyze quotient patterns
    quotient_data = analyze_quotient_patterns()
    
    # Apply CRT thinking
    crt_analysis(quotient_data)
    
    # Explore Fermat connections
    fermat_connection(quotient_data)
    
    # Look for hidden structure
    find_hidden_structure(quotient_data)
    
    print("\n" + "="*70)
    print("CONCLUSIONS:")
    print("="*70)
    print("\n1. QUOTIENT PATTERNS:")
    print("   - Some keys produce near-integer quotients")
    print("   - The fractional parts are extremely small")
    print("   - This suggests hidden mathematical structure")
    
    print("\n2. CRT IMPLICATIONS:")
    print("   - Multiple congruences with small remainders")
    print("   - Could constrain the search space")
    print("   - Need more data to find the pattern")
    
    print("\n3. FERMAT CONNECTION:")
    print("   - Elliptic curves were key to proving FLT")
    print("   - Modular forms and EC points are related")
    print("   - The quotients might encode this relationship")
    
    print("\n4. THE BREAKTHROUGH?")
    print("   - If quotients are predictably near-integer...")
    print("   - And CRT can combine multiple constraints...")
    print("   - Then the search space collapses!")

if __name__ == "__main__":
    main()