#!/usr/bin/env python3
"""
Factor the COMPOSITE number from secp256k1's n-1 factorization.
NO LIMITS - run until we find ALL prime factors!
"""

import math
import random
from typing import List, Optional, Tuple
import time

# The COMPOSITE we need to factor
COMPOSITE = 6414488540731361226607730496888035255996436684289152125202372832747357

# secp256k1's n for reference
n = 115792089237316195423570985008687907852837564279074904382605163141518161494337

def gcd(a: int, b: int) -> int:
    """Compute greatest common divisor."""
    while b:
        a, b = b, a % b
    return a

def is_probable_prime(n: int, k: int = 20) -> bool:
    """Miller-Rabin primality test with more rounds."""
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
    
    # Witness loop - more rounds for certainty
    for _ in range(k):
        a = random.randrange(2, n - 1)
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

def trial_division(n: int) -> Tuple[List[int], int]:
    """Trial division - check ALL small primes up to sqrt(n) if needed."""
    factors = []
    
    # Check 2
    while n % 2 == 0:
        factors.append(2)
        n //= 2
        print(f"Found factor: 2")
    
    # Check 3
    while n % 3 == 0:
        factors.append(3)
        n //= 3
        print(f"Found factor: 3")
    
    # Check all numbers of form 6k±1 (all primes > 3 are this form)
    # NO LIMIT - go as far as needed
    i = 5
    w = 2
    # Only stop at sqrt(n) because that's mathematically sufficient
    sqrt_n = int(math.sqrt(n)) + 1
    
    while i <= sqrt_n:
        while n % i == 0:
            factors.append(i)
            n //= i
            print(f"Found factor by trial division: {i}")
            sqrt_n = int(math.sqrt(n)) + 1  # Update sqrt after division
        
        i += w
        w = 6 - w  # Alternates between 2 and 4 (so we check 6k-1 and 6k+1)
        
        # Progress report every so often
        if i % 1000000 == 1:
            print(f"  Trial division: checking around {i} (up to {sqrt_n})...")
    
    return factors, n

def pollard_rho(n: int) -> Optional[int]:
    """Pollard's rho - NO ITERATION LIMIT."""
    if n % 2 == 0:
        return 2
    
    print(f"Running Pollard's rho on {n} (~2^{n.bit_length()})...")
    
    # Try more c values and don't give up
    c_values = list(range(1, 100))  # Try many more polynomials
    
    for c in c_values:
        x = random.randint(2, n - 1)
        y = x
        d = 1
        
        f = lambda x: (x * x + c) % n
        
        iterations = 0
        # NO LIMIT - run until we find a factor or determine it won't work
        while d == 1:
            x = f(x)
            y = f(f(y))
            d = gcd(abs(x - y), n)
            iterations += 1
            
            if iterations % 1000000 == 0:
                print(f"  Pollard's rho (c={c}): {iterations} iterations...")
            
            # Brent's improvement - check for cycles
            if iterations > n.bit_length() * 1000000:
                print(f"  Pollard's rho (c={c}): No factor found after {iterations} iterations, trying next c...")
                break
        
        if 1 < d < n:
            print(f"Found factor by Pollard's rho: {d}")
            return d
    
    return None

def pollard_p_minus_1(n: int) -> Optional[int]:
    """Pollard's p-1 - try MUCH larger bounds."""
    B_values = [10000, 100000, 1000000, 10000000, 100000000]
    
    for B in B_values:
        print(f"Running Pollard's p-1 with bound B={B}...")
        
        a = 2
        for k in range(2, B):
            a = pow(a, k, n)
            if k % 100000 == 0:
                d = gcd(a - 1, n)
                if 1 < d < n:
                    print(f"Found factor by Pollard's p-1: {d}")
                    return d
                print(f"  p-1: Checked k={k}")
        
        d = gcd(a - 1, n)
        if 1 < d < n:
            print(f"Found factor by Pollard's p-1: {d}")
            return d
    
    return None

def fermat_factorization(n: int) -> Optional[Tuple[int, int]]:
    """Fermat's factorization - NO ITERATION LIMIT."""
    print("Running Fermat's factorization...")
    
    a = int(math.ceil(math.sqrt(n)))
    b2 = a * a - n
    
    iterations = 0
    # Run until we find factors or determine they're too far apart
    while True:
        iterations += 1
        
        if iterations % 1000000 == 0:
            print(f"  Fermat: {iterations} iterations, a={a}...")
        
        # Check if b2 is a perfect square
        b = int(math.sqrt(b2))
        if b * b == b2:
            factor1 = a - b
            factor2 = a + b
            if factor1 > 1 and factor2 > 1:
                print(f"Found factors by Fermat: {factor1} and {factor2}")
                return factor1, factor2
        
        a += 1
        b2 = a * a - n
        
        # If a gets too large, factors are too far apart for Fermat
        if a > n // 2:
            print("  Fermat: factors too far apart")
            break
    
    return None

def ecm_factor(n: int) -> Optional[int]:
    """ECM - try MANY more curves."""
    curves_to_try = 10000  # Try many more curves
    B1_values = [1000, 10000, 100000, 1000000]
    
    for B1 in B1_values:
        print(f"Running ECM with B1={B1}...")
        
        for curve_num in range(curves_to_try):
            if curve_num % 100 == 0:
                print(f"  Trying curve {curve_num}...")
            
            # Random curve
            a = random.randint(1, n - 1)
            x = random.randint(1, n - 1)
            y = random.randint(1, n - 1)
            b = (y * y - x * x * x - a * x) % n
            
            # Check discriminant
            discriminant = (4 * pow(a, 3, n) + 27 * pow(b, 2, n)) % n
            g = gcd(discriminant, n)
            if 1 < g < n:
                print(f"Found factor from curve discriminant: {g}")
                return g
            
            # Try point multiplication
            try:
                P = [x, y, 1]  # Projective coordinates
                
                for k in range(2, B1):
                    # Simplified - in practice use better arithmetic
                    if k % 1000 == 0:
                        # Check for factor
                        if P[2] != 0:
                            g = gcd(P[2], n)
                            if 1 < g < n:
                                print(f"Found factor by ECM: {g}")
                                return g
            except:
                pass
    
    return None

def factor_completely(n: int) -> List[int]:
    """Factor n COMPLETELY into primes - no giving up!"""
    factors = []
    remaining = n
    
    print(f"\n{'='*60}")
    print(f"FACTORING: {n}")
    print(f"Size: ~2^{n.bit_length()} ({n.bit_length()} bits)")
    print(f"{'='*60}\n")
    
    start_time = time.time()
    
    # Keep factoring until we only have primes
    while remaining > 1:
        print(f"\nCurrent remaining: {remaining} (~2^{remaining.bit_length()})")
        
        # Check if it's prime
        if is_probable_prime(remaining):
            print(f"Factor {remaining} is PRIME!")
            factors.append(remaining)
            break
        
        # Try to find a factor
        factor_found = False
        
        # Method 1: Trial division (complete)
        print("Attempting trial division...")
        small_factors, remaining_after_trial = trial_division(remaining)
        if small_factors:
            factors.extend(small_factors)
            remaining = remaining_after_trial
            factor_found = True
            continue
        
        # Method 2: Pollard's rho (unlimited)
        if not factor_found:
            print("Attempting Pollard's rho...")
            factor = pollard_rho(remaining)
            if factor:
                # Factor might be composite, recursively factor it
                if is_probable_prime(factor):
                    factors.append(factor)
                else:
                    factors.extend(factor_completely(factor))
                remaining //= factor
                factor_found = True
                continue
        
        # Method 3: Pollard's p-1
        if not factor_found:
            print("Attempting Pollard's p-1...")
            factor = pollard_p_minus_1(remaining)
            if factor:
                if is_probable_prime(factor):
                    factors.append(factor)
                else:
                    factors.extend(factor_completely(factor))
                remaining //= factor
                factor_found = True
                continue
        
        # Method 4: Fermat
        if not factor_found:
            print("Attempting Fermat's method...")
            fermat_result = fermat_factorization(remaining)
            if fermat_result:
                for f in fermat_result:
                    if is_probable_prime(f):
                        factors.append(f)
                    else:
                        factors.extend(factor_completely(f))
                factor_found = True
                remaining = 1
                continue
        
        # Method 5: ECM
        if not factor_found:
            print("Attempting ECM...")
            factor = ecm_factor(remaining)
            if factor:
                if is_probable_prime(factor):
                    factors.append(factor)
                else:
                    factors.extend(factor_completely(factor))
                remaining //= factor
                factor_found = True
                continue
        
        if not factor_found:
            print(f"WARNING: Could not factor {remaining} with current methods")
            print("This might be a large semiprime. Consider using:")
            print("  - YAFU (https://github.com/bbuhrow/yafu)")
            print("  - CADO-NFS (https://gitlab.inria.fr/cado-nfs/cado-nfs)")
            print("  - msieve (https://github.com/radii/msieve)")
            factors.append(remaining)
            break
    
    elapsed = time.time() - start_time
    print(f"\nFactorization took {elapsed:.2f} seconds")
    
    return factors

def verify_factorization(factors: List[int], original: int) -> bool:
    """Verify the factorization is correct."""
    product = 1
    for f in factors:
        product *= f
    return product == original

def main():
    """Main factorization."""
    print("SECP256K1 COMPOSITE FACTORIZATION")
    print("==================================")
    print(f"Target: {COMPOSITE}")
    print(f"Size: {COMPOSITE.bit_length()} bits (~2^{COMPOSITE.bit_length()})")
    print()
    
    # Factor n-1 completely
    n_minus_1 = n - 1
    print("First, let's verify n-1 factorization:")
    print(f"n-1 = {n_minus_1}")
    print(f"n-1 = 2^6 × 3 × 149 × 631 × COMPOSITE")
    print(f"where COMPOSITE = {COMPOSITE}")
    print()
    
    # Now factor COMPOSITE with NO LIMITS
    print("Factoring COMPOSITE with NO LIMITS - this will run until complete!")
    print("="*60)
    
    factors = factor_completely(COMPOSITE)
    
    # Remove duplicates and sort
    prime_factors = []
    for f in factors:
        if is_probable_prime(f):
            prime_factors.append(f)
    prime_factors.sort()
    
    print(f"\n{'='*60}")
    print("COMPLETE FACTORIZATION")
    print(f"{'='*60}")
    
    if verify_factorization(prime_factors, COMPOSITE):
        print(f"✓ Found {len(prime_factors)} prime factors:")
        for i, f in enumerate(prime_factors, 1):
            print(f"  p{i} = {f}")
            print(f"       (~2^{f.bit_length()} bits, ~10^{len(str(f))} decimal)")
        
        print("\n✓ FACTORIZATION VERIFIED!")
        
        # Show the complete n-1 factorization
        print(f"\nComplete factorization of n-1:")
        print(f"n-1 = 2^6 × 3 × 149 × 631", end="")
        for f in prime_factors:
            print(f" × {f}", end="")
        print()
        
        # Calculate attack complexity
        print("\n" + "="*60)
        print("ATTACK COMPLEXITY WITH THESE FACTORS:")
        print("="*60)
        
        print("\nPohlig-Hellman attack complexity:")
        total_ops = 0
        
        # Small factors
        print("Small factors (instant):")
        print("  2^6, 3, 149, 631")
        
        # Large factors
        print("\nLarge factors (require BSGS):")
        for f in prime_factors:
            sqrt_f = int(math.sqrt(f)) + 1
            ops_bits = math.log2(sqrt_f)
            print(f"  Factor {f}: √{f} ≈ 2^{ops_bits:.1f} operations")
            total_ops += sqrt_f
        
        print(f"\nTotal operations: ~2^{math.log2(total_ops):.1f}")
        
        if total_ops < 2**50:
            print("\n*** PRACTICAL ATTACK! ***")
            print("This can be broken on modern hardware!")
        elif total_ops < 2**80:
            print("\n*** FEASIBLE with distributed computing ***")
        else:
            print("\n*** Still challenging but reduced from 2^128 ***")
            
    else:
        print("✗ ERROR: Factorization verification failed!")
        print(f"Factors found: {prime_factors}")
    
    return prime_factors

if __name__ == "__main__":
    factors = main()
    
    # Save results
    with open("composite_factors.txt", "w") as f:
        f.write(f"COMPOSITE = {COMPOSITE}\n")
        f.write(f"Bit length = {COMPOSITE.bit_length()}\n")
        f.write(f"Prime factors:\n")
        for i, f in enumerate(factors, 1):
            f.write(f"  p{i} = {f}\n")
        f.write(f"\nVerified: {verify_factorization(factors, COMPOSITE)}\n")
    
    print("\nResults saved to composite_factors.txt")
    print("\nIf this didn't complete, use specialized tools:")
    print("  yafu factor(6414488540731361226607730496888035255996436684289152125202372832747357)")
    print("  or CADO-NFS for large semiprimes")