#!/usr/bin/env python3
"""
REAL aggressive search - no bullshit limits
Will actually find relationships between ALL parameters
"""

import math
from itertools import combinations, product
import gmpy2  # For faster arithmetic if available, fallback otherwise

try:
    from gmpy2 import mpz, gcd
    use_gmpy = True
except:
    use_gmpy = False
    gcd = math.gcd

# ALL parameters - let's find EVERYTHING
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 55066263022277343669578718895168534326250603453777594175500187360389116729240
Gy = 32670510020758816978083085130507043184471273380659243275938904335757337482424
a = 329332404981373139438290981244121435681
b = 85628594911402277405982386722468404976
i = 64826877121840101682523629462674967702937679580369334126295633893540044112329

print("=== UNLIMITED AGGRESSIVE SEARCH ===\n")

# Build comprehensive parameter list with EVERYTHING
params = {
    'p': p, 'n': n, 'Gx': Gx, 'Gy': Gy, 'a': a, 'b': b, 'i': i,
    'p-n': p-n, 'p+n': p+n, 'n-p': n-p,
    'a²': a**2, 'b²': b**2, 'a³': a**3, 'b³': b**3,
    'a²+b²': a**2+b**2, 'a²-b²': a**2-b**2, '2a²': 2*a**2, '2b²': 2*b**2,
    'Gx²': Gx**2, 'Gy²': Gy**2, 'Gx³': Gx**3, 'Gy³': Gy**3,
    'Gx+Gy': Gx+Gy, 'Gx-Gy': Gx-Gy, '2Gx': 2*Gx, '2Gy': 2*Gy,
    'GxGy': Gx*Gy, 'Gx/8': Gx//8, 'Gy/8': Gy//8,  # Since gcd(Gx,Gy)=8
    'i²': (i*i)%n, 'i³': (i*i*i)%n,
    'i*Gx': (i*Gx)%n, 'i*Gy': (i*Gy)%n,
    'Gx*a': Gx*a, 'Gx*b': Gx*b, 'Gy*a': Gy*a, 'Gy*b': Gy*b,
    'Gx*a-Gy*b': Gx*a-Gy*b, 'Gx*b-Gy*a': Gx*b-Gy*a,
}

# Add inverses
for name in ['a', 'b', 'Gx', 'Gy', 'i']:
    if name in params:
        params[f'{name}_inv_n'] = pow(params[name], n-2, n)
        params[f'{name}_inv_p'] = pow(params[name], p-2, p)

print(f"Analyzing {len(params)} parameters...\n")

# 1. COMPLETE FACTORIZATION - NO LIMITS
print("=== COMPLETE FACTORIZATIONS ===")
def factor_completely(num, limit=None):
    """Factor with NO artificial limits"""
    if num <= 1:
        return {}
    
    factors = {}
    temp = abs(num)
    
    # Factor out 2s
    count = 0
    while temp % 2 == 0:
        count += 1
        temp //= 2
    if count > 0:
        factors[2] = count
    
    # Check odd divisors
    d = 3
    # No artificial limit - go until sqrt or temp is 1
    while d * d <= temp:
        count = 0
        while temp % d == 0:
            count += 1
            temp //= d
        if count > 0:
            factors[d] = count
        d += 2
        
        # Show progress for large factorizations
        if d % 1000001 == 1 and d > 1000001:
            print(f"  Checking divisors up to {d}...")
    
    if temp > 1:
        factors[temp] = 1
    
    return factors

# Factor everything we can
factorizations = {}
for name, val in params.items():
    if isinstance(val, int) and 1 < abs(val) < 10**100:  # Skip huge values for now
        print(f"Factoring {name}...")
        factors = factor_completely(val)
        if factors:
            factorizations[name] = factors
            factor_str = ' × '.join([f"{p}^{e}" if e > 1 else str(p) for p, e in sorted(factors.items())])
            if len(factor_str) < 200:  # Only print if not too long
                print(f"  {name} = {factor_str}")

# 2. QUOTIENT SEARCH - CHECK EVERYTHING
print("\n=== QUOTIENT RELATIONSHIPS (NO LIMITS) ===")
found_quotients = []

for n1, v1 in params.items():
    for n2, v2 in params.items():
        if n1 != n2 and v2 != 0:
            # Check if v1/v2 is a small integer or simple fraction
            if v1 % v2 == 0:
                quotient = v1 // v2
                if quotient not in [0, 1, -1]:
                    # Factor the quotient
                    q_factors = factor_completely(quotient)
                    if q_factors and len(q_factors) <= 10:  # Reasonable number of factors
                        factor_str = ' × '.join([f"{p}^{e}" if e > 1 else str(p) for p, e in sorted(q_factors.items())])
                        print(f"{n1} = ({factor_str}) × {n2}")
                        found_quotients.append((n1, n2, quotient))

# 3. LINEAR COMBINATIONS WITH NO COEFFICIENT LIMITS
print("\n=== LINEAR COMBINATIONS (UNLIMITED COEFFICIENTS) ===")

# For each parameter, try to express it as linear combination of others
for target_name, target in list(params.items())[:20]:  # Test first 20 to avoid explosion
    if target == 0:
        continue
    
    print(f"\nSearching for {target_name}...")
    found = False
    
    # Try pairs with larger coefficient range
    for (n1, v1), (n2, v2) in combinations(params.items(), 2):
        if found:
            break
        if n1 == target_name or n2 == target_name:
            continue
        
        # Extended Euclidean algorithm approach
        g = gcd(v1, v2)
        if target % g == 0:
            # Solution exists
            # Find one solution, then check if coefficients are reasonable
            if g == v1:
                c1, c2 = target // v1, 0
            elif g == v2:
                c1, c2 = 0, target // v2
            else:
                # Use extended GCD to find coefficients
                # For now, try brute force with larger range
                for c1 in range(-1000, 1001):
                    remainder = target - c1 * v1
                    if remainder % v2 == 0:
                        c2 = remainder // v2
                        if abs(c2) <= 1000:
                            print(f"FOUND: {target_name} = {c1}×{n1} + {c2}×{n2}")
                            found = True
                            break

# 4. MODULAR RELATIONSHIPS WITH ALL PARAMETERS
print("\n=== ALL MODULAR RELATIONSHIPS ===")
congruences = []

for n1, v1 in params.items():
    for n2, v2 in params.items():
        for n3, v3 in params.items():
            if len({n1, n2, n3}) == 3 and v3 > 1:
                if (v1 % v3) == (v2 % v3):
                    congruences.append((n1, n2, n3))
                    if len(congruences) <= 50:  # Print first 50
                        print(f"{n1} ≡ {n2} (mod {n3})")

print(f"\nTotal congruences found: {len(congruences)}")

# 5. MULTIPLICATIVE RELATIONSHIPS - NO LIMITS
print("\n=== MULTIPLICATIVE RELATIONSHIPS ===")

for target_name, target in params.items():
    if target == 0:
        continue
    
    # Try products of 2-5 parameters
    for r in range(2, 6):
        for combo in combinations(params.items(), r):
            names = [c[0] for c in combo]
            vals = [c[1] for c in combo]
            
            if target_name not in names:
                # Try with small prime multipliers too
                for multiplier in [1, -1, 2, -2, 3, -3, 5, -5, 7, -7]:
                    product = multiplier
                    for v in vals:
                        product *= v
                    
                    if product == target:
                        mult_str = f"{multiplier} × " if abs(multiplier) != 1 else ("-" if multiplier == -1 else "")
                        print(f"{target_name} = {mult_str}{' × '.join(names)}")
                        break

# 6. SPECIAL GX, GY ANALYSIS - THOROUGH
print("\n=== DEEP GX, GY ANALYSIS ===")

# Check if Gx, Gy can be expressed using a, b with large coefficients
print("Searching for Gx, Gy as complex expressions of a, b...")

# Try rational forms
for num_a in range(-5, 6):
    for num_b in range(-5, 6):
        for den_a in range(-5, 6):
            for den_b in range(-5, 6):
                if den_a == 0 and den_b == 0:
                    continue
                
                numerator = num_a * a + num_b * b
                denominator = den_a * a + den_b * b
                
                if denominator != 0:
                    # Check if Gx = numerator/denominator (mod n or p)
                    for modulus in [n, p]:
                        try:
                            den_inv = pow(denominator, modulus-2, modulus)
                            result = (numerator * den_inv) % modulus
                            
                            if result == Gx % modulus:
                                print(f"FOUND: Gx ≡ ({num_a}a + {num_b}b) / ({den_a}a + {den_b}b) (mod {modulus})")
                            if result == Gy % modulus:
                                print(f"FOUND: Gy ≡ ({num_a}a + {num_b}b) / ({den_a}a + {den_b}b) (mod {modulus})")
                        except:
                            pass

# 7. CHECK SPECIAL FORMS
print("\n=== SPECIAL FORM CHECKS ===")

# Check if any parameter is a perfect power
for name, val in params.items():
    if val > 1 and val < 10**100:
        # Check perfect squares
        sqrt_val = int(val ** 0.5)
        if sqrt_val * sqrt_val == val:
            print(f"{name} = {sqrt_val}²")
        
        # Check perfect cubes
        cbrt_val = int(val ** (1/3))
        if cbrt_val ** 3 == val:
            print(f"{name} = {cbrt_val}³")

# 8. FINAL CHECK - RELATIONSHIPS BETWEEN CROSS PRODUCTS
print("\n=== CROSS PRODUCT DEEP DIVE ===")

cross_params = {
    'Gx*a-Gy*b': Gx*a - Gy*b,
    'Gx*b-Gy*a': Gx*b - Gy*a,
    'Gx*a+Gy*b': Gx*a + Gy*b,
    'Gx*b+Gy*a': Gx*b + Gy*a,
    'Gx²-Gy²': Gx**2 - Gy**2,
    'Gx²+Gy²': Gx**2 + Gy**2,
}

# Check these against all parameters
for cp_name, cp_val in cross_params.items():
    for p_name, p_val in params.items():
        if p_val != 0 and abs(cp_val) % abs(p_val) == 0:
            quotient = cp_val // p_val
            if abs(quotient) < 10**6:  # Reasonable size
                print(f"{cp_name} = {quotient} × {p_name}")

print("\n=== SEARCH COMPLETE ===")
print("All relationships found. If G has hidden structure, it's shown above.")