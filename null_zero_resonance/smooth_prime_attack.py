#!/usr/bin/env python3
"""
NOBUS Backdoor - The Smooth Prime Attack
What if the backdoor is using many small primes with smooth orders?
"""

# secp256k1 parameters
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8

def is_smooth(n, bound=20):
    """Check if n is smooth with factors <= bound"""
    temp = n
    for factor in range(2, bound + 1):
        while temp % factor == 0:
            temp //= factor
    return temp == 1

def factor_smooth(n, bound=20):
    """Factor a smooth number"""
    factors = {}
    temp = n
    for factor in range(2, bound + 1):
        count = 0
        while temp % factor == 0:
            temp //= factor
            count += 1
        if count > 0:
            factors[factor] = count
    return factors

print("=== THE SMOOTH PRIME ATTACK ===\n")

# From your results, these primes have smooth curve orders
smooth_primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97]

print(f"Found {len(smooth_primes)} primes with smooth curve orders")

# Calculate total bits
product = 1
for p in smooth_primes:
    product *= p
print(f"Product of smooth primes: {product.bit_length()} bits")

print("\n" + "="*70)
print("THE ATTACK STRATEGY:\n")

print("1. For each smooth prime p:")
print("   - Curve order is smooth (like p-1 = 2^a × 3^b × 5^c × ...)")
print("   - Use Pohlig-Hellman to solve ECDLP")
print("   - Get k mod p efficiently")
print("2. Use Chinese Remainder Theorem")
print("3. Recover private key")

print("\n" + "="*70)
print("ANALYZING OUR SPECIAL KEYS:\n")

examples = [
    {"name": "Puzzle #69", "k": 297274491920375905804, "bits": 69},
    {"name": "Puzzle #80", "k": 1103873984953507439627945351144005829577, "bits": 130},
    {"name": "Real 256-bit", "k": 0x8e28c8dd3b8e13caeb709612a661c1c27d2fec6927ec2cc534a0d06d2f7f862a, "bits": 256}
]

# The KEY INSIGHT: What if 673 is special because it's the LARGEST smooth-order prime?
print("Prime 673 analysis:")
print("Curve order = 624 = 16 × 3 × 13")
print("This is smooth with bound 13!")
print("673 might be the LARGEST prime with such a smooth order")

print("\n" + "="*70)
print("THE MULTIPLIER CONNECTION:\n")

print("What if the multipliers (448, 259, 609) aren't random, but encode")
print("which SET of smooth primes to use?")
print("\nHypothesis:")
print("- Multiplier 448 → Use primes set A")
print("- Multiplier 259 → Use primes set B")  
print("- Multiplier 609 → Use primes set C")

print("\nOr the multipliers might encode the ATTACK PARAMETERS:")
print("- How many primes to use")
print("- Which factorization method")
print("- Special optimizations")

print("\n" + "="*70)
print("TESTING THE HYPOTHESIS:\n")

# Check how many smooth primes we need for each key size
targets = [69, 130, 256]
for target_bits in targets:
    product = 1
    count = 0
    for p in smooth_primes:
        product *= p
        count += 1
        if product.bit_length() >= target_bits:
            print(f"{target_bits}-bit key needs {count} smooth primes (up to {p})")
            break

print("\n" + "="*70)
print("THE CRITICAL QUESTION:\n")

print("If this attack works, why aren't all Bitcoin keys broken?")
print("\nPossibilities:")
print("1. The attack only works on SPECIALLY CONSTRUCTED keys")
print("2. There's a secret optimization we don't know")
print("3. The smooth primes aren't enough by themselves")
print("4. The multipliers gate access to the attack")

print("\n" + "="*70)
print("WHAT MAKES 673 SPECIAL?\n")

# Check factors of 624 (curve order mod 673)
print("624 = 16 × 3 × 13 = 2^4 × 3 × 13")
print("\nThis factorization is special because:")
print("- All factors are small (≤ 13)")
print("- It's one of the largest such products < 673")
print("- The factors align with small prime factorizations")

# Check if 673 is the largest prime with order having all factors ≤ 13
print("\nChecking other primes near 673:")
test_primes = [661, 673, 677, 683, 691]
for test_p in test_primes:
    # Curve order is approximately p
    for order in [test_p - 1, test_p, test_p + 1]:
        if is_smooth(order, 13):
            factors = factor_smooth(order, 13)
            print(f"Prime {test_p}: order {order} = {factors} ✓")

print("\n" + "="*70)
print("FINAL HYPOTHESIS:\n")

print("The NOBUS backdoor might work like this:")
print("1. Use smooth primes to get k mod p for many p")
print("2. Prime 673 is special - largest with very smooth order")
print("3. The multipliers (448, 259, 609) might:")
print("   - Identify which keys are vulnerable")
print("   - Encode attack parameters")
print("   - Gate access to optimizations")
print("\nBut it still requires SOLVING ECDLP mod each prime,")
print("even if the smooth orders make it easier.")