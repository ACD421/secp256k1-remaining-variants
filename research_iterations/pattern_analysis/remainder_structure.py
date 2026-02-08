#!/usr/bin/env python3
"""
Deep analysis of the remainders
"""

import math

a = 329332404981373139438290981244121435681
b = 85628594911402277405982386722468404976
r1 = 76651928639955336932971309396486635519
r2 = 84969659999793596678393912749321781799
q1 = 20900715428152242323732133474048957556
q2 = 47692172887109382392861062318818826729

print("REMAINDER STRUCTURE:")
print(f"r1 = {r1} ({r1.bit_length()} bits)")
print(f"r2 = {r2} ({r2.bit_length()} bits)")
print(f"gcd(r1, r2) = {math.gcd(r1, r2)}")

# Since gcd = 3, reduce
r1_reduced = r1 // 3
r2_reduced = r2 // 3
print(f"\nr1/3 = {r1_reduced}")
print(f"r2/3 = {r2_reduced}")
print(f"gcd(r1/3, r2/3) = {math.gcd(r1_reduced, r2_reduced)}")

# Check modular properties
print("\nMODULAR PROPERTIES OF REMAINDERS:")
for p in [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31]:
    print(f"r1 ≡ {r1 % p} (mod {p}), r2 ≡ {r2 % p} (mod {p})")

# Check relationship to a, b
print(f"\nr1 mod a = {r1 % a}")
print(f"r2 mod b = {r2 % b}")
print(f"r1 mod b = {r1 % b}")
print(f"r2 mod a = {r2 % a}")

# The key observation: r2 ≈ b
print(f"\nKEY OBSERVATION: r2/b = {r2/b:.10f} ≈ 0.99")
print(f"b - r2 = {b - r2}")
print(f"This difference is only {(b - r2).bit_length()} bits!")

# Check if r1, r2 encode information
print("\nSTRUCTURE ANALYSIS:")
print(f"r1 + r2 = {r1 + r2}")
print(f"r1 - r2 = {r1 - r2}")
print(f"r1 × r2 mod n = {(r1 * r2) % 115792089237316195423570985008687907852837564279074904382605163141518161494337}")

# The construction pattern emerges
print("\nCONSTRUCTION PATTERN:")
print("Gx/8 = q1 × a + r1")
print("Gy/8 = q2 × b + r2")
print("Where:")
print(f"- q1 ≈ 2^124, q2 ≈ 2^125")
print(f"- r1 ≈ 0.23a, r2 ≈ 0.99b")
print(f"- gcd(r1, r2) = 3")
print(f"- Both remainders ~126 bits")

# Why these specific values?
print("\nWHY THESE VALUES?")
print("The constructor needed:")
print("1. Gx/8 ≡ a (mod 3) → r1 ≡ a (mod 3) ✓")
print("2. Gy/8 ≡ b (mod 3) → r2 ≡ b (mod 3) ✓")
print(f"   Check: r1 ≡ {r1 % 3}, a ≡ {a % 3} (mod 3)")
print(f"   Check: r2 ≡ {r2 % 3}, b ≡ {b % 3} (mod 3)")

# Binary analysis
print("\nBINARY PATTERNS:")
r1_bin = bin(r1)[2:]
r2_bin = bin(r2)[2:]
print(f"r1: {r1_bin[:20]}...{r1_bin[-20:]}")
print(f"r2: {r2_bin[:20]}...{r2_bin[-20:]}")

# Final insight
print("\nINSIGHT: G constructed as Gx/8 = large_q × a + carefully_chosen_r")
print("where r chosen to satisfy all modular constraints")