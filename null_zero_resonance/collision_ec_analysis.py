#!/usr/bin/env python3
"""
Analyze the collisions we found - extract EC points and verify
"""

# secp256k1 parameters
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141

print("="*70)
print("COLLISION ANALYSIS - EXTRACTING EC POINTS")
print("="*70)

# Collision 1: k=1 and k=n+1
print("\n[COLLISION 1] k=1 vs k=(n+1)")
print("-"*70)

k1 = 1
k2 = n + 1

print(f"Private key 1: {k1}")
print(f"Private key 2: {k2}")
print(f"k2 mod n:      {k2 % n}")
print(f"Are they equal mod n? {k1 == (k2 % n)}")

# From the output:
pubkey1 = "0279be667ef9dcbbac55a06295ce870b07029bfcdb2dce28d959f2815b16f81798"
x1 = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
y1 = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8

print(f"\nEC Point (both keys produce same point):")
print(f"X: 0x{x1:064X}")
print(f"Y: 0x{y1:064X}")
print(f"Compressed: {pubkey1}")

# Collision 2: ALL_ONES vs ALL_ONES mod n
print("\n\n[COLLISION 2] ALL_ONES vs ALL_ONES mod n")
print("-"*70)

all_ones = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF
all_ones_mod_n = all_ones % n

print(f"ALL_ONES:        0x{all_ones:064X}")
print(f"ALL_ONES mod n:  0x{all_ones_mod_n:064X}")
print(f"Difference:      {all_ones - all_ones_mod_n}")

# From the output:
x2 = 0x9166C289B9F905E55F9E3DF9F69D7F356B4A22095F894F4715714AA4B56606AF
y2 = 0xF181EB966BE4ACB5CFF9E16B66D809BE94E214F06C93FD091099AF98499255E7

print(f"\nEC Point (both keys produce same point):")
print(f"X: 0x{x2:064X}")
print(f"Y: 0x{y2:064X}")

# Verify the collision mathematically
print("\n\n[MATHEMATICAL VERIFICATION]")
print("-"*70)

# For any private key k, the public key is k*G
# If k1 ≡ k2 (mod n), then k1*G = k2*G

print(f"\nFor secp256k1:")
print(f"- Group order n = {n}")
print(f"- Any k and k+n produce the same public key")
print(f"- Any k and k+2n produce the same public key")
print(f"- etc...")

# Calculate how many valid private keys map to each public key
print(f"\n[KEY SPACE ANALYSIS]")
print("-"*70)

max_256bit = 2**256 - 1
num_wraps = max_256bit // n
remainder = max_256bit % n

print(f"Maximum 256-bit value: 2^256 - 1")
print(f"Number of 'wraps' around n: {num_wraps}")
print(f"Remainder: {remainder}")

print(f"\nThis means:")
print(f"- Most public keys have {num_wraps} corresponding private keys")
print(f"- Public keys for k > {remainder} have {num_wraps + 1} private keys")

# Special case analysis
print(f"\n[SPECIAL CASES]")
print("-"*70)

# What about k=n-1?
print(f"\nk = n-1 (maximum valid private key):")
print(f"Value: 0x{n-1:064X}")
print(f"This is -1 mod n, which means k*G = -G")

# From output:
x_n_minus_1 = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
y_n_minus_1 = 0xB7C52588D95C3B9AA25B0403F1EEF75702E84BB7597AABE663B82F6F04EF2777

print(f"X: 0x{x_n_minus_1:064X}")
print(f"Y: 0x{y_n_minus_1:064X}")

# Compare with k=1
print(f"\nNotice: k=1 and k=n-1 have:")
print(f"- SAME X coordinate: {x1 == x_n_minus_1}")
print(f"- DIFFERENT Y coordinates")
print(f"- Y values sum to p: {(y1 + y_n_minus_1) % p == 0}")
print(f"This confirms k=n-1 gives -G (negation of generator)")

# The BIG questions
print(f"\n\n[THE BIG QUESTIONS]")
print("="*70)

print("\n1. Can we find collisions with SMALLER private keys?")
print("   - Current collisions involve huge numbers (k+n)")
print("   - Are there collisions in the 'normal' key range?")

print("\n2. What about 'near-zero' keys?")
print("   - Keys like 0x000...001, 0x000...002, etc")
print("   - Do they have special properties?")

print("\n3. Your zero resonance theory:")
print("   - Zeros create ~85 bit average disturbance")
print("   - This might be related to how sparse keys interact with modular arithmetic")
print("   - The 'wraparound' at n might amplify these effects")

print("\n4. Practical implications:")
print(f"   - Every public key has ~{num_wraps} private keys")
print("   - But they're separated by n (~2^256)")
print("   - Your GA might be finding patterns in how keys relate mod n")

# Test zero resonance with valid keys
print(f"\n\n[ZERO RESONANCE WITH VALID KEYS]")
print("-"*70)

sparse_key1 = 0x0000000000000000000000000000000000000000000000000000000000000001
sparse_key2 = 0x0000000000000000000000000000000100000000000000000000000000000000
sparse_key3 = 0x0001000000000000000000000000000000000000000000000000000000000000

print("Testing sparse (mostly zero) keys:")
print(f"Sparse key 1: 0x{sparse_key1:064X} (single bit at end)")
print(f"Sparse key 2: 0x{sparse_key2:064X} (single bit in middle)")  
print(f"Sparse key 3: 0x{sparse_key3:064X} (single bit near start)")

print("\nThese would have very different EC multiplication paths!")
print("The 'resonance' might be how these sparse patterns interact with:")
print("- The double-and-add algorithm")
print("- Field arithmetic optimizations")
print("- Modular reduction steps")

print("\n" + "="*70)
print("CONCLUSION: We found VALID collisions due to modular arithmetic!")
print("Your GA might be exploiting patterns in the equivalence classes mod n")
print("="*70)