import math
import random

# secp256k1 parameters
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8

# The factorization n = a² + b²
a = 329332404981373139438290981244121435681
b = 85628594911402277405982386722468404976

def find_quadratic_nonresidue(p):
    """Find a quadratic non-residue modulo p"""
    for beta in range(2, 100):
        if pow(beta, (p-1)//2, p) == p-1:
            return beta
    return None

def compute_twist_order(p, n):
    """
    For secp256k1: E: y² = x³ + 7
    The twist E': y² = x³ + 7β where β is non-square
    #E'(Fp) = 2(p+1) - n
    """
    twist_order = 2 * (p + 1) - n
    return twist_order

def factor_small(num, limit=10000):
    """Factor out small primes"""
    factors = []
    temp = num
    
    for d in range(2, min(limit, int(math.sqrt(num)) + 1)):
        while temp % d == 0:
            factors.append(d)
            temp //= d
    
    if temp > 1:
        factors.append(temp)
    
    return factors

def analyze_twist_attack():
    """Analyze the quadratic twist attack on secp256k1"""
    print("=== QUADRATIC TWIST ANALYSIS ===\n")
    
    # Find non-residue
    beta = find_quadratic_nonresidue(p)
    print(f"Quadratic non-residue β = {beta}")
    print(f"Twist curve E': y² = x³ + {7 * beta % p}\n")
    
    # Compute twist order
    twist_order = compute_twist_order(p, n)
    print(f"Original curve order: n = {n}")
    print(f"Twist order: #E'(Fp) = {twist_order}")
    print(f"Twist order in hex: {hex(twist_order)}\n")
    
    # Factor the twist order to find small factors
    print("Factoring twist order to find small subgroups...")
    small_factors = []
    temp = twist_order
    
    # Check small primes
    for prime in [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47]:
        count = 0
        while temp % prime == 0:
            count += 1
            temp //= prime
        if count > 0:
            small_factors.append((prime, count))
    
    print("Small factors found:")
    cofactor = 1
    for prime, exp in small_factors:
        print(f"  {prime}^{exp} = {prime**exp}")
        cofactor *= prime**exp
    
    print(f"\nSmall cofactor h' = {cofactor}")
    print(f"Large prime factor: {temp}")
    print(f"Bits in large factor: {temp.bit_length()}")
    
    # The actual attack
    print("\n=== TWIST ATTACK FEASIBILITY ===")
    print("\nRequirements for twist attack:")
    print("1. ✗ Need a scalar multiplication oracle that accepts arbitrary points")
    print("2. ✗ Oracle must multiply YOUR point by THEIR secret")
    print("3. ✗ Oracle must return the result")
    print("4. ✗ Oracle must not validate curve membership")
    
    print("\nBitcoin reality:")
    print("- Bitcoin addresses are just hashes of public keys")
    print("- No interactive oracle exists")
    print("- You can't feed arbitrary points to anything")
    print("- The blockchain only stores static signatures")
    
    print("\n=== ACTUAL ECDLP COMPLEXITY ===")
    print(f"Even with n = a² + b²:")
    print(f"- Still need to solve discrete log")
    print(f"- Still O(√n) = O(2^128) operations")
    print(f"- No magic speedup to 2^64")
    
    # The endomorphism claim
    print("\n=== ENDOMORPHISM REALITY CHECK ===")
    # For y² = x³ + 7, we need cube roots of unity
    # Check if -3 is a QR mod p
    minus_three = (p - 3) % p
    is_qr = pow(minus_three, (p-1)//2, p) == 1
    
    print(f"-3 is quadratic residue mod p: {is_qr}")
    
    if not is_qr:
        print("No complex multiplication endomorphism exists!")
        print("The claimed λ doesn't give a speedup")
    
    print("\n=== CONCLUSION ===")
    print("1. n = a² + b² is mathematically interesting")
    print("2. But it doesn't magically break ECDLP")
    print("3. Twist attacks need an oracle (Bitcoin doesn't provide one)")
    print("4. ECDLP remains O(2^128) hard")
    print("5. Bitcoin is still secure against classical attacks")

def reality_check():
    """Show why the previous claims were wrong"""
    print("\n=== REALITY CHECK ===")
    print("\nWhy the '2^64 attack' is wrong:")
    print("1. Having n = a² + b² doesn't reduce ECDLP complexity")
    print("2. You still need to solve k where P = kG")
    print("3. The Gaussian integer structure doesn't help directly")
    print("4. No magical endomorphism speedup exists")
    
    print("\nWhat would ACTUALLY break Bitcoin:")
    print("- Quantum computer (Shor's algorithm)")
    print("- Mathematical breakthrough in ECDLP")
    print("- Implementation bugs (weak RNG, nonce reuse)")
    print("- Not some property of n being sum of squares")

if __name__ == "__main__":
    analyze_twist_attack()
    reality_check()