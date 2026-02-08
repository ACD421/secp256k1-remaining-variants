#!/usr/bin/env python3
"""
Deep dive into the trace factor 673 and cross products
"""

import math

# Parameters
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 55066263022277343669578718895168534326250603453777594175500187360389116729240
Gy = 32670510020758816978083085130507043184471273380659243275938904335757337482424
a = 329332404981373139438290981244121435681
b = 85628594911402277405982386722468404976

# From the search results
trace = p + 1 - n
trace_factor1 = 673
trace_factor2 = trace // 673

print("=== TRACE ANALYSIS ===\n")
print(f"trace = p + 1 - n = {trace}")
print(f"trace = {trace_factor1} × {trace_factor2}")
print(f"\nVerification: {trace_factor1 * trace_factor2 == trace}")

# The discriminant
D = trace**2 - 4*p
print(f"\nDiscriminant D = t² - 4p = {D}")
print(f"D mod 673 = {D % 673}")

# Check if 673 relates to a, b
print(f"\n=== CHECKING 673 RELATIONSHIPS ===")
print(f"a mod 673 = {a % 673}")
print(f"b mod 673 = {b % 673}")
print(f"a² mod 673 = {(a*a) % 673}")
print(f"b² mod 673 = {(b*b) % 673}")
print(f"a² + b² mod 673 = {(a*a + b*b) % 673}")
print(f"n mod 673 = {n % 673}")

# Cross products
cross1 = Gx * b - Gy * a
cross2 = Gx * a - Gy * b

print(f"\n=== CROSS PRODUCT ANALYSIS ===")
print(f"cross1 = Gx*b - Gy*a = {cross1}")
print(f"cross2 = Gx*a - Gy*b = {cross2}")

# Check modulo 673
print(f"\ncross1 mod 673 = {cross1 % 673}")
print(f"cross2 mod 673 = {cross2 % 673}")

# GCD of cross products
gcd_cross = math.gcd(abs(cross1), abs(cross2))
print(f"\ngcd(|cross1|, |cross2|) = {gcd_cross}")

# Factor the GCD
def factor_number(n):
    factors = []
    d = 2
    temp = n
    while d * d <= temp and d < 10**6:
        while temp % d == 0:
            factors.append(d)
            temp //= d
        d += 1
    if temp > 1:
        factors.append(temp)
    return factors

if gcd_cross > 1:
    gcd_factors = factor_number(gcd_cross)
    print(f"GCD factors: {gcd_factors}")

# Check relationship with 673
print(f"\n=== THE 673 CONNECTION ===")

# Is 673 special in field arithmetic?
print(f"p mod 673 = {p % 673}")
print(f"p-1 mod 673 = {(p-1) % 673}")
print(f"p+1 mod 673 = {(p+1) % 673}")

# Check powers of 673
print(f"\n673² = {673**2}")
print(f"673³ = {673**3}")

# Check if Gx, Gy have special properties mod 673
print(f"\nGx mod 673 = {Gx % 673}")
print(f"Gy mod 673 = {Gy % 673}")
print(f"Gx² + Gy² mod 673 = {(Gx**2 + Gy**2) % 673}")

# The endomorphism value
i = (a * pow(b, n - 2, n)) % n
print(f"\ni mod 673 = {i % 673}")

# Check curve equation mod 673
print(f"\n=== CURVE EQUATION MOD 673 ===")
# y² = x³ + 7
y2_mod = (Gy * Gy) % 673
x3_plus_7_mod = (Gx * Gx * Gx + 7) % 673
print(f"Gy² mod 673 = {y2_mod}")
print(f"Gx³ + 7 mod 673 = {x3_plus_7_mod}")
print(f"Equal? {y2_mod == x3_plus_7_mod}")

# Could 673 be related to complex multiplication?
print(f"\n=== COMPLEX MULTIPLICATION CHECK ===")

# For CM curves, small primes in the trace often relate to the CM field
# Check if 673 = 1 mod 4 (could be sum of squares)
print(f"673 mod 4 = {673 % 4}")
print(f"673 is prime? {all(673 % i != 0 for i in range(2, int(673**0.5) + 1))}")

# Can 673 be written as sum of squares?
for x in range(1, int(673**0.5) + 1):
    y_sq = 673 - x*x
    if y_sq > 0:
        y = int(y_sq**0.5)
        if x*x + y*y == 673:
            print(f"673 = {x}² + {y}²")
            break

# Final check - is there a pattern with other Koblitz-like curves?
print(f"\n=== FINAL ANALYSIS ===")

# The fact that trace = 673 × (large prime) is suspicious
# In curve design, traces are usually not chosen to have small factors

print(f"\nSuspicious finding:")
print(f"1. The trace has a small prime factor 673")
print(f"2. This is unusual for 'random' curves")
print(f"3. Could indicate special structure or design choice")

# Check if 673 appears in binary representation
print(f"\n673 in binary: {bin(673)}")
print(f"673 = 512 + 128 + 32 + 1 = 2⁹ + 2⁷ + 2⁵ + 2⁰")

# Is this related to the field prime structure?
# p = 2²⁵⁶ - 2³² - 2⁹ - 2⁸ - 2⁷ - 2⁶ - 2⁴ - 1
print(f"\nNote: 673 has binary weight 4, similar to p's special form")

print(f"\n=== CONCLUSION ===")
print("The appearance of 673 as a factor of the trace is noteworthy.")
print("This could be:")
print("1. A coincidence from the curve generation process")
print("2. A deliberate choice for efficiency reasons")
print("3. Related to complex multiplication structure")
print("\nFurther investigation recommended!")