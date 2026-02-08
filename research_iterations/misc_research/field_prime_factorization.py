import math
import random
from functools import reduce

# secp256k1 field prime
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
print(f"p = {p}")
print(f"p in hex: {hex(p)}")
print(f"p bit length: {p.bit_length()}")
print(f"p = 2^256 - 2^32 - 977")
print("="*80)

def pollard_rho(n, max_iterations=1000000):
    """Pollard's rho algorithm for factorization"""
    if n % 2 == 0:
        return 2
    
    x = random.randint(2, n - 2)
    y = x
    d = 1
    
    f = lambda x: (x * x + 1) % n
    
    count = 0
    while d == 1 and count < max_iterations:
        x = f(x)
        y = f(f(y))
        d = math.gcd(abs(x - y), n)
        count += 1
    
    return d if d != n else None

def trial_division(n, limit=1000000):
    """Trial division up to limit"""
    factors = []
    
    # Check 2
    while n % 2 == 0:
        factors.append(2)
        n //= 2
    
    # Check odd numbers
    for i in range(3, min(int(math.sqrt(n)) + 1, limit), 2):
        while n % i == 0:
            factors.append(i)
            n //= i
    
    if n > 1:
        factors.append(n)
    
    return factors

def fermat_factorization(n, max_iterations=1000000):
    """Fermat's factorization method"""
    if n % 2 == 0:
        return 2, n // 2
    
    a = int(math.ceil(math.sqrt(n)))
    b2 = a * a - n
    
    for _ in range(max_iterations):
        b = int(math.sqrt(b2))
        if b * b == b2:
            return a - b, a + b
        a += 1
        b2 = a * a - n
    
    return None, None

def is_prime_miller_rabin(n, k=20):
    """Miller-Rabin primality test"""
    if n < 2:
        return False
    if n == 2 or n == 3:
        return True
    if n % 2 == 0:
        return False
    
    # Write n-1 as 2^r * d
    r, d = 0, n - 1
    while d % 2 == 0:
        r += 1
        d //= 2
    
    # Test with k random witnesses
    for _ in range(k):
        a = random.randint(2, n - 2)
        x = pow(a, d, n)
        
        if x == 1 or x == n - 1:
            continue
        
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    
    return True

def ecm_factorization_attempt(n):
    """Simplified ECM factorization attempt"""
    # This is a very basic version
    print("Attempting ECM factorization (simplified)...")
    
    # Try a few random curves
    for _ in range(10):
        a = random.randint(1, n-1)
        x, y = 2, 3
        
        for k in range(2, 100):
            try:
                # Simplified elliptic curve operations
                for _ in range(k):
                    # This is not full ECM, just checking
                    g = math.gcd(x - 2, n)
                    if 1 < g < n:
                        return g
                    x = (x * x - 2) % n
            except:
                pass
    
    return None

# Main factorization attempts
print("\n1. TRIAL DIVISION (up to 1,000,000):")
print("-" * 40)
small_factors = trial_division(p, limit=1000000)
if len(small_factors) == 1 and small_factors[0] == p:
    print("No small factors found. Number appears prime.")
else:
    print(f"Factors found: {small_factors}")

print("\n2. POLLARD'S RHO ALGORITHM:")
print("-" * 40)
print("Running Pollard's rho...")
factor = pollard_rho(p, max_iterations=100000)
if factor and factor != p:
    print(f"Factor found: {factor}")
    print(f"Other factor: {p // factor}")
else:
    print("No factors found with Pollard's rho.")

print("\n3. FERMAT'S FACTORIZATION:")
print("-" * 40)
print("Attempting Fermat's factorization...")
f1, f2 = fermat_factorization(p, max_iterations=10000)
if f1:
    print(f"Factors found: {f1} × {f2}")
else:
    print("No factors found with Fermat's method.")

print("\n4. MILLER-RABIN PRIMALITY TEST:")
print("-" * 40)
is_prime = is_prime_miller_rabin(p, k=50)
print(f"Is p prime? {is_prime}")

print("\n5. CHECKING SPECIFIC FACTORIZATIONS:")
print("-" * 40)

# If p were product of 4 primes of roughly equal size
# Each would be about 64 bits (256/4 = 64)
approx_factor_size = 2**64

print(f"If p = p1 × p2 × p3 × p4, each prime ≈ 2^64 ≈ {approx_factor_size}")

# Check if p could be a perfect power
print("\n6. PERFECT POWER CHECK:")
print("-" * 40)
for k in range(2, 10):
    root = int(p ** (1/k))
    if root ** k == p:
        print(f"p = {root}^{k}")
        break
else:
    print("p is not a perfect power")

print("\n7. SPECIAL FORM ANALYSIS:")
print("-" * 40)
# Check if p has special form that might help factorization
p_plus_1 = p + 1
p_minus_1 = p - 1

print(f"p + 1 = {p_plus_1}")
print(f"p - 1 = {p_minus_1}")

# Factor p-1 to see its structure
print("\nFactoring p-1 (small factors only):")
p_minus_1_factors = []
temp = p_minus_1
for i in [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31]:
    while temp % i == 0:
        p_minus_1_factors.append(i)
        temp //= i

if p_minus_1_factors:
    print(f"p-1 has small factors: {p_minus_1_factors}")
    print(f"Remaining cofactor: {temp}")

print("\n" + "="*80)
print("CONCLUSION:")
print("="*80)

if is_prime:
    print("p is PRIME - not composite!")
    print("It cannot be factored into 4 primes or any other factorization.")
    print("\nThis is why Bitcoin is secure:")
    print("- The discrete logarithm problem on secp256k1 is hard")
    print("- Private keys cannot be recovered from public keys")
else:
    print("If p were composite, the factors would be shown above.")

print("\nTo verify yourself:")
print("1. Run more advanced factorization algorithms")
print("2. Use specialized tools like YAFU, Msieve, or CADO-NFS")
print("3. But know that thousands of cryptographers have verified p is prime")

# If you have specific factors in mind, add them here:
print("\n" + "="*80)
print("CUSTOM FACTOR CHECK:")
print("="*80)
print("If you believe p = factor1 × factor2 × factor3 × factor4,")
print("modify the code below with your proposed factors:")

# Example (these are NOT actual factors, just showing how to check):
proposed_factors = [
    # Add your 4 proposed prime factors here
    # factor1,
    # factor2, 
    # factor3,
    # factor4
]

if proposed_factors and len(proposed_factors) == 4:
    product = reduce(lambda x, y: x * y, proposed_factors)
    print(f"\nProduct of proposed factors: {product}")
    print(f"Equals p? {product == p}")
    
    if product == p:
        print("ALERT: You've factored p! Bitcoin is broken!")
        for i, factor in enumerate(proposed_factors, 1):
            print(f"Factor {i}: {factor}")
            print(f"Is prime? {is_prime_miller_rabin(factor)}")
else:
    print("\nAdd your proposed factors to the 'proposed_factors' list to check them.")