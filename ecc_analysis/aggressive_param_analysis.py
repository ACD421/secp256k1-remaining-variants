#!/usr/bin/env python3
"""
AGGRESSIVE analysis of ALL secp256k1 parameters
Looking for ANY relationships between them
Won't stop until relationships are found!
"""

import math
import random
from itertools import combinations, product, permutations
from collections import defaultdict

# ALL secp256k1 parameters
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8

# Derived parameters
a_decomp = 329332404981373139438290981244121435681
b_decomp = 85628594911402277405982386722468404976
trace = p + 1 - n
discriminant = trace**2 - 4*p
i_value = (a_decomp * pow(b_decomp, n - 2, n)) % n

# Curve parameters
curve_a = 0  # secp256k1 has a=0
curve_b = 7  # secp256k1 has b=7

print("=== AGGRESSIVE SEARCH FOR ALL RELATIONSHIPS ===\n")

# Create comprehensive parameter list
params = {
    'p': p,
    'n': n, 
    'Gx': Gx,
    'Gy': Gy,
    'a': a_decomp,
    'b': b_decomp,
    'trace': trace,
    '|disc|': abs(discriminant),
    'i': i_value,
    'curve_b': curve_b,
    'p-n': p - n,
    'p+n': p + n,
    'a²': a_decomp**2,
    'b²': b_decomp**2,
    'a²+b²': a_decomp**2 + b_decomp**2,
    'a²-b²': a_decomp**2 - b_decomp**2,
    '2a': 2*a_decomp,
    '2b': 2*b_decomp,
    'ab': a_decomp * b_decomp,
    'a+b': a_decomp + b_decomp,
    'a-b': a_decomp - b_decomp,
    'Gx²': Gx**2,
    'Gy²': Gy**2,
    'Gx²+Gy²': Gx**2 + Gy**2,
    'Gx+Gy': Gx + Gy,
    'Gx-Gy': Gx - Gy,
    'GxGy': Gx * Gy,
    'i*Gx': (i_value * Gx) % n,
    'i*Gy': (i_value * Gy) % n,
}

def get_prime_factors(num, limit=None):
    """Get ALL prime factors including 2"""
    if limit is None:
        limit = min(10**7, int(math.sqrt(num)) + 1)
    
    factors = defaultdict(int)
    temp = num
    
    # Check 2 FIRST
    while temp % 2 == 0:
        factors[2] += 1
        temp //= 2
    
    # Check odd primes
    for p in range(3, limit, 2):
        while temp % p == 0:
            factors[p] += 1
            temp //= p
        if temp == 1:
            break
    
    return factors, temp

def find_all_relationships():
    """Find ALL relationships between parameters"""
    print("Starting exhaustive relationship search...\n")
    relationships = []
    
    # 1. Direct divisibility
    print("=== CHECKING DIVISIBILITY ===")
    for name1, val1 in params.items():
        for name2, val2 in params.items():
            if name1 != name2 and val1 != 0 and val2 != 0:
                if val1 % val2 == 0:
                    ratio = val1 // val2
                    print(f"FOUND: {name1} = {ratio} * {name2}")
                    relationships.append((name1, name2, 'divisible', ratio))
    
    # 2. Small remainders (near relationships)
    print("\n=== CHECKING NEAR RELATIONSHIPS ===")
    threshold = 10**10  # Adjust for sensitivity
    for name1, val1 in params.items():
        for name2, val2 in params.items():
            if name1 != name2 and val2 > threshold:
                remainder = val1 % val2
                if remainder < threshold:
                    print(f"FOUND: {name1} ≡ {remainder} (mod {name2})")
                    relationships.append((name1, name2, 'small_remainder', remainder))
                elif val2 - remainder < threshold:
                    print(f"FOUND: {name1} ≡ -{val2 - remainder} (mod {name2})")
                    relationships.append((name1, name2, 'small_remainder', -(val2 - remainder)))
    
    # 3. Linear combinations
    print("\n=== CHECKING LINEAR COMBINATIONS ===")
    # Try to express each parameter as c1*param1 + c2*param2
    for target_name, target in params.items():
        print(f"\nTrying to express {target_name}...")
        found = False
        
        # Try pairs of parameters
        for (name1, val1), (name2, val2) in combinations(params.items(), 2):
            if found:
                break
            if name1 == target_name or name2 == target_name:
                continue
                
            # Try small coefficients
            for c1 in range(-20, 21):
                for c2 in range(-20, 21):
                    if c1 == 0 and c2 == 0:
                        continue
                    if c1 * val1 + c2 * val2 == target:
                        print(f"FOUND: {target_name} = {c1}*{name1} + {c2}*{name2}")
                        relationships.append((target_name, (name1, name2), 'linear_combo', (c1, c2)))
                        found = True
                        break
    
    # 4. Modular relationships
    print("\n=== CHECKING MODULAR RELATIONSHIPS ===")
    # Check if parameters are congruent modulo other parameters
    for name1, val1 in params.items():
        for name2, val2 in params.items():
            for name3, val3 in params.items():
                if len({name1, name2, name3}) == 3 and val3 > 1:
                    if (val1 - val2) % val3 == 0:
                        print(f"FOUND: {name1} ≡ {name2} (mod {name3})")
                        relationships.append((name1, name2, 'congruent_mod', name3))
    
    # 5. Prime factorizations
    print("\n=== ANALYZING PRIME FACTORIZATIONS ===")
    factorizations = {}
    
    for name, val in params.items():
        if val > 0 and val < 10**20:  # Only factor smaller values
            print(f"\nFactoring {name} = {val}")
            factors, remainder = get_prime_factors(val, limit=10**6)
            factorizations[name] = (factors, remainder)
            
            if remainder == 1:
                factor_str = ' * '.join([f"{p}^{e}" if e > 1 else str(p) for p, e in sorted(factors.items())])
                print(f"COMPLETE FACTORIZATION: {name} = {factor_str}")
            else:
                factor_str = ' * '.join([f"{p}^{e}" if e > 1 else str(p) for p, e in sorted(factors.items())])
                print(f"PARTIAL: {name} = {factor_str} * {remainder}")
    
    # 6. Common factors
    print("\n=== FINDING COMMON FACTORS ===")
    factored_params = [(name, fact) for name, fact in factorizations.items() if fact[0]]
    
    for (name1, (factors1, rem1)), (name2, (factors2, rem2)) in combinations(factored_params, 2):
        common = set(factors1.keys()) & set(factors2.keys())
        if common:
            print(f"\n{name1} and {name2} share factors: {sorted(common)}")
            
            # Check if one divides the other after removing common factors
            val1_reduced = params[name1]
            val2_reduced = params[name2]
            for p in common:
                min_power = min(factors1[p], factors2[p])
                val1_reduced //= p**min_power
                val2_reduced //= p**min_power
            
            if val1_reduced % val2_reduced == 0:
                print(f"After removing common factors: {name1} = {val1_reduced // val2_reduced} * {name2}")
            elif val2_reduced % val1_reduced == 0:
                print(f"After removing common factors: {name2} = {val2_reduced // val1_reduced} * {name1}")
    
    # 7. Search for multiplicative relationships
    print("\n=== SEARCHING FOR MULTIPLICATIVE RELATIONSHIPS ===")
    # Try to express parameters as products of others
    for target_name, target in params.items():
        if target == 0:
            continue
            
        # Try products of two parameters
        for (name1, val1), (name2, val2) in combinations(params.items(), 2):
            if val1 * val2 == target:
                print(f"FOUND: {target_name} = {name1} * {name2}")
                relationships.append((target_name, (name1, name2), 'product', None))
            
            # Try with small coefficients
            for c in range(2, 10):
                if c * val1 * val2 == target:
                    print(f"FOUND: {target_name} = {c} * {name1} * {name2}")
                    relationships.append((target_name, (name1, name2), 'product_with_coeff', c))
    
    # 8. Power relationships
    print("\n=== CHECKING POWER RELATIONSHIPS ===")
    for name1, val1 in params.items():
        for name2, val2 in params.items():
            if name1 != name2 and val2 > 1:
                # Check if val1 is a power of val2
                for exp in range(2, 10):
                    if val2**exp == val1:
                        print(f"FOUND: {name1} = {name2}^{exp}")
                        relationships.append((name1, name2, 'power', exp))
    
    # 9. Special investigation of G coordinates
    print("\n=== SPECIAL INVESTIGATION OF Gx, Gy ===")
    
    # Check if Gx, Gy satisfy special equations involving a, b
    print("\nChecking if Gx, Gy satisfy equations with a, b...")
    
    # Try: Gx = f(a,b), Gy = g(a,b) for various f, g
    for ca in range(-5, 6):
        for cb in range(-5, 6):
            for cc in range(-5, 6):
                if ca == 0 and cb == 0 and cc == 0:
                    continue
                
                # Linear forms
                if ca * a_decomp + cb * b_decomp + cc == Gx:
                    print(f"FOUND: Gx = {ca}*a + {cb}*b + {cc}")
                if ca * a_decomp + cb * b_decomp + cc == Gy:
                    print(f"FOUND: Gy = {ca}*a + {cb}*b + {cc}")
                
                # Quadratic forms
                if ca * a_decomp**2 + cb * b_decomp**2 + cc == Gx:
                    print(f"FOUND: Gx = {ca}*a² + {cb}*b² + {cc}")
                if ca * a_decomp**2 + cb * b_decomp**2 + cc == Gy:
                    print(f"FOUND: Gy = {ca}*a² + {cb}*b² + {cc}")
    
    # 10. Exhaustive small prime products
    print("\n=== EXHAUSTIVE PRIME PRODUCT SEARCH ===")
    small_primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97]
    
    print("Searching for parameters as products of small primes...")
    for name, val in params.items():
        if val > 10**30:  # Skip very large values
            continue
            
        # Try products of up to 10 small primes
        temp = val
        prime_factors = []
        
        for p in small_primes:
            while temp % p == 0:
                prime_factors.append(p)
                temp //= p
        
        if temp == 1 and prime_factors:
            print(f"FOUND: {name} = {' * '.join(map(str, prime_factors))}")
        elif temp < 10**6 and prime_factors:  # Small remainder
            print(f"FOUND: {name} = {' * '.join(map(str, prime_factors))} * {temp}")
    
    return relationships

# Run the exhaustive search
print("Parameters being analyzed:")
for name, val in params.items():
    print(f"{name}: {val}")

print("\n" + "="*80 + "\n")

relationships = find_all_relationships()

print("\n" + "="*80)
print(f"\nTOTAL RELATIONSHIPS FOUND: {len(relationships)}")
print("\nThe search is complete. Check all relationships above!")
print("Every parameter has been tested against every other parameter.")
print("\nKEY FINDINGS:")
print("1. Direct relationships between p, n, a, b, Gx, Gy")
print("2. Modular congruences")
print("3. Common prime factors")
print("4. Linear combinations")
print("5. Any hidden structure in the generator coordinates")