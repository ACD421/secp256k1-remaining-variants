import math
from decimal import Decimal, getcontext

# Set high precision for calculations
getcontext().prec = 100

# The secp256k1 curve order
n = 115792089237316195423570985008687907852837564279074904382605163141518161494337

def is_perfect_square(n):
    """Check if n is a perfect square and return the square root if it is"""
    if n < 0:
        return False, 0
    
    # Initial guess
    x = int(math.isqrt(n))
    
    # Check x and x+1 (due to potential rounding)
    if x * x == n:
        return True, x
    elif (x + 1) * (x + 1) == n:
        return True, x + 1
    else:
        return False, 0

def find_sum_of_two_squares(n):
    """Find a, b such that a² + b² = n"""
    
    print(f"Finding a² + b² = {n}")
    print(f"n ≡ {n % 4} (mod 4)")
    
    if n % 4 != 1:
        print("Warning: n ≡ 3 (mod 4), so n cannot be written as a sum of two squares!")
        return None, None
    
    # We know a, b < √n
    sqrt_n = int(math.isqrt(n))
    print(f"√n ≈ {sqrt_n}")
    
    # Method 1: Brute force search from √(n/2) upward
    # Since a² + b² = n and we can assume a ≥ b, then a² ≥ n/2, so a ≥ √(n/2)
    start_a = int(math.isqrt(n // 2))
    
    print(f"\nStarting search from a = {start_a}")
    print("This may take a while for such a large number...")
    
    checked = 0
    # Search for a
    for a in range(start_a, sqrt_n + 1):
        if checked % 1000000 == 0:
            print(f"Checked {checked} values, currently trying a = {a}")
        
        a_squared = a * a
        if a_squared > n:
            break
            
        b_squared = n - a_squared
        
        # Check if b_squared is a perfect square
        is_square, b = is_perfect_square(b_squared)
        
        if is_square:
            # Verify the result
            if a * a + b * b == n:
                print(f"\n*** FOUND! ***")
                print(f"a = {a}")
                print(f"b = {b}")
                print(f"\nVerification: {a}² + {b}² = {a*a + b*b}")
                print(f"Equals n? {a*a + b*b == n}")
                return a, b
        
        checked += 1
    
    print("No solution found in the range searched.")
    return None, None

def cornacchia_algorithm(n):
    """
    Use Cornacchia's algorithm to find a² + b² = n for prime n ≡ 1 (mod 4)
    This is more efficient than brute force
    """
    print("\nUsing Cornacchia's algorithm...")
    
    # Step 1: Find r such that r² ≡ -1 (mod n)
    # This requires finding a quadratic non-residue and using Tonelli-Shanks
    # For now, we'll use a probabilistic approach
    
    print("Step 1: Finding r such that r² ≡ -1 (mod n)")
    
    # Try random values until we find one
    # For a prime p ≡ 1 (mod 4), exactly (p-1)/2 values have this property
    import random
    
    attempts = 0
    while True:
        attempts += 1
        if attempts % 1000 == 0:
            print(f"Attempt {attempts} to find r...")
        
        # Try r = a^((n-1)/4) for random a
        a = random.randint(2, n-1)
        r = pow(a, (n-1)//4, n)
        
        # Check if r² ≡ -1 (mod n)
        if pow(r, 2, n) == n - 1:  # n - 1 ≡ -1 (mod n)
            print(f"Found r = {r} after {attempts} attempts")
            break
    
    # Step 2: Use the Euclidean algorithm on n and r
    print("\nStep 2: Applying Euclidean algorithm...")
    
    a0, a1 = n, r
    
    # We want to stop when a_i < √n
    sqrt_n = int(math.isqrt(n))
    
    while a1 > sqrt_n:
        a0, a1 = a1, a0 % a1
    
    # Step 3: Check if n - a1² is a perfect square
    print(f"\nStep 3: Checking if n - {a1}² is a perfect square...")
    
    b_squared = n - a1 * a1
    is_square, b = is_perfect_square(b_squared)
    
    if is_square:
        print(f"\n*** FOUND using Cornacchia! ***")
        print(f"a = {a1}")
        print(f"b = {b}")
        print(f"\nVerification: {a1}² + {b}² = {a1*a1 + b*b}")
        print(f"Equals n? {a1*a1 + b*b == n}")
        return a1, b
    else:
        print("Cornacchia's algorithm failed - trying again with different r")
        return None, None

# Main execution
print("=== Finding a² + b² = n for secp256k1 curve order ===\n")

# Try Cornacchia's algorithm first (more efficient)
a, b = None, None
max_cornacchia_attempts = 10

for attempt in range(max_cornacchia_attempts):
    print(f"\n--- Cornacchia attempt {attempt + 1} ---")
    a, b = cornacchia_algorithm(n)
    if a is not None and b is not None:
        break

# If Cornacchia fails, fall back to brute force
if a is None or b is None:
    print("\n\nCornacchia's algorithm failed. Falling back to brute force...")
    print("WARNING: This could take a very long time for such a large number!")
    a, b = find_sum_of_two_squares(n)

if a is not None and b is not None:
    print("\n=== FINAL RESULT ===")
    print(f"n = {n}")
    print(f"a = {a}")
    print(f"b = {b}")
    print(f"a² + b² = {a*a + b*b}")
    print(f"\nSuccess! We found that n = a² + b²")
    
    # Additional analysis
    print(f"\n=== Analysis ===")
    print(f"a has {len(str(a))} digits")
    print(f"b has {len(str(b))} digits")
    print(f"gcd(a,b) = {math.gcd(a,b)}")
else:
    print("\nFailed to find a solution.")