#!/usr/bin/env python3
"""
Fixed analysis of 4 Bitcoin keypairs - no bullshit, just raw analysis
"""

import hashlib

# secp256k1 parameters
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8

def modinv(a, m):
    def egcd(a, b):
        if a == 0: return b, 0, 1
        gcd, x1, y1 = egcd(b % a, a)
        return gcd, y1 - (b // a) * x1, x1
    _, x, _ = egcd(a % m, m)
    return (x % m + m) % m

def ec_double(x, y):
    s = (3 * x * x * modinv(2 * y, p)) % p
    x3 = (s * s - 2 * x) % p
    y3 = (s * (x - x3) - y) % p
    return x3, y3

def ec_add(x1, y1, x2, y2):
    if x1 == x2 and y1 == y2: return ec_double(x1, y1)
    s = ((y2 - y1) * modinv((x2 - x1) % p, p)) % p
    x3 = (s * s - x1 - x2) % p
    y3 = (s * (x1 - x3) - y1) % p
    return x3, y3

def ec_multiply(k, x, y):
    if k == 0: return None, None
    rx, ry = None, None
    ax, ay = x, y
    while k:
        if k & 1:
            rx, ry = ec_add(rx, ry, ax, ay) if rx else (ax, ay)
        ax, ay = ec_double(ax, ay)
        k >>= 1
    return rx, ry

def get_hash160(k):
    if k <= 0 or k >= n: return None
    pub_x, pub_y = ec_multiply(k, Gx, Gy)
    if pub_x is None: return None
    pubkey = b'\x04' + pub_x.to_bytes(32, 'big') + pub_y.to_bytes(32, 'big')
    return int.from_bytes(hashlib.new('ripemd160', hashlib.sha256(pubkey).digest()).digest(), 'big')

# Generate 4 specific keys with interesting relationships
keys = [
    12345678901234567890,                    # Key 1: Random starting point
    12345678901234567890 + (1 << 20),       # Key 2: Key1 + 2^20 
    12345678901234567890 * 7,               # Key 3: Key1 * 7
    (1 << 100) + 12345                      # Key 4: Large power of 2 + offset
]

# Make sure all keys are valid
keys = [k % n if k >= n else k for k in keys]

print("="*80)
print("4 BITCOIN KEYPAIRS FOR DEEP ANALYSIS")
print("="*80)

hashes = []
for i, k in enumerate(keys):
    h = get_hash160(k)
    if h is None:
        print(f"Error: Invalid key {k}")
        continue
    hashes.append(h)
    
    print(f"\nKEY {i+1}:")
    print(f"  Private: {k}")
    print(f"  Priv hex: 0x{k:064x}")
    print(f"  Hash160: {h}")
    print(f"  Hash hex: 0x{h:040x}")
    print(f"  Priv binary: {bin(k)[2:].zfill(256)[:60]}...")
    print(f"  Hash binary: {bin(h)[2:].zfill(160)[:60]}...")

# Now analyze ALL modular relationships
print("\n" + "="*80)
print("COMPREHENSIVE MODULAR ANALYSIS")
print("="*80)

# Test moduli - comprehensive set
moduli = []
# Powers of 2
for i in range(1, 33):
    moduli.append(1 << i)
# Primes
moduli.extend([3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97])
# Special values
moduli.extend([160, 256, 255, 257, 65535, 65537])
# Fibonacci
fib = [1, 1]
while fib[-1] < 1000000:
    fib.append(fib[-1] + fib[-2])
moduli.extend(fib[2:])
moduli = sorted(list(set(moduli)))

print("\nTesting", len(moduli), "different moduli...")

# Find all relationships
direct_matches = {}  # k mod m = h mod m
multiplicative = {}  # h ≡ k^a (mod m)
linear = {}         # h ≡ a*k + b (mod m)
differences = {}    # Δh ≡ f(Δk) (mod m)

for m in moduli:
    # Direct matches
    for i, (k, h) in enumerate(zip(keys, hashes)):
        if k % m == h % m:
            if m not in direct_matches:
                direct_matches[m] = []
            direct_matches[m].append(i+1)
    
    # Multiplicative relationships
    for i, (k, h) in enumerate(zip(keys, hashes)):
        for a in [2, 3, 5, 7, 11]:
            if pow(k, a, m) == h % m:
                if m not in multiplicative:
                    multiplicative[m] = []
                multiplicative[m].append((i+1, a))
    
    # Differences between keys
    for i in range(len(keys)):
        for j in range(i+1, len(keys)):
            dk = keys[j] - keys[i]
            dh = hashes[j] - hashes[i]
            
            if dk % m == dh % m:
                if m not in differences:
                    differences[m] = []
                differences[m].append((i+1, j+1, 'direct'))
            
            if m > 2 and dh % m == (dk * 2) % m:
                if m not in differences:
                    differences[m] = []
                differences[m].append((i+1, j+1, '2x'))
            
            if m > 2 and dh % m == pow(dk, 2, m):
                if m not in differences:
                    differences[m] = []
                differences[m].append((i+1, j+1, 'square'))

# Print results organized by type
print("\n=== DIRECT MATCHES (k ≡ h mod m) ===")
for m in sorted(direct_matches.keys()):
    if len(direct_matches[m]) >= 2:
        print(f"mod {m}: Keys {direct_matches[m]} all match")

print("\n=== MULTIPLICATIVE RELATIONS (h ≡ k^a mod m) ===")
for m in sorted(multiplicative.keys()):
    print(f"mod {m}:")
    for key, exp in multiplicative[m]:
        print(f"  Key{key}: h ≡ k^{exp}")

print("\n=== DIFFERENTIAL RELATIONS ===")
for m in sorted(differences.keys()):
    if len(differences[m]) >= 2:  # Multiple relationships
        print(f"mod {m}:")
        for i, j, rel in differences[m]:
            if rel == 'direct':
                print(f"  Key{j}-Key{i}: Δh ≡ Δk")
            elif rel == '2x':
                print(f"  Key{j}-Key{i}: Δh ≡ 2·Δk")
            elif rel == 'square':
                print(f"  Key{j}-Key{i}: Δh ≡ (Δk)²")

# Bit analysis
print("\n=== BIT-LEVEL CORRELATIONS ===")
bit_matches = {}
for pos in range(160):
    matches = 0
    for k, h in zip(keys, hashes):
        k_bit = (k >> pos) & 1
        h_bit = (h >> pos) & 1
        if k_bit == h_bit:
            matches += 1
    
    if matches >= 3:  # At least 3/4 keys match
        bit_matches[pos] = matches

print(f"Found {len(bit_matches)} bit positions where ≥3 keys have k[i]=h[i]")
print("Positions:", sorted(bit_matches.keys())[:20], "...")

# Chunk analysis for various sizes
print("\n=== CHUNK ANALYSIS ===")
for chunk_size in [4, 8, 16, 20, 32]:
    if 160 % chunk_size != 0:
        continue
    
    num_chunks = 160 // chunk_size
    chunk_matches = []
    
    for chunk_idx in range(num_chunks):
        # Check if any keys have k_chunk = h_chunk
        for i, (k, h) in enumerate(zip(keys, hashes)):
            k_chunk = (k >> (chunk_idx * chunk_size)) & ((1 << chunk_size) - 1)
            h_chunk = (h >> (chunk_idx * chunk_size)) & ((1 << chunk_size) - 1)
            
            if k_chunk == h_chunk:
                chunk_matches.append((chunk_size, chunk_idx, i+1, k_chunk))
    
    if chunk_matches:
        print(f"\n{chunk_size}-bit chunks:")
        for _, idx, key, val in chunk_matches:
            print(f"  Chunk[{idx}]: Key{key} has k_chunk = h_chunk = {val}")

# Check for preserved congruences
print("\n=== CONGRUENCE PRESERVATION ===")
print("Testing if k1 ≡ k2 (mod m) implies h1 ≡ h2 (mod m)")

preserved = {}
for m in moduli:
    # Group keys by their residue mod m
    residue_classes = {}
    for i, k in enumerate(keys):
        r = k % m
        if r not in residue_classes:
            residue_classes[r] = []
        residue_classes[r].append(i)
    
    # Check if keys in same residue class have same hash mod m
    for r, indices in residue_classes.items():
        if len(indices) >= 2:
            h_mods = [hashes[i] % m for i in indices]
            if len(set(h_mods)) == 1:  # All same
                preserved[m] = indices
                print(f"mod {m}: Keys {[i+1 for i in indices]} all have k≡{r} and h≡{h_mods[0]}")

# Summary statistics
print("\n" + "="*80)
print("SUMMARY STATISTICS")
print("="*80)
print(f"Direct matches found for {len(direct_matches)} moduli")
print(f"Multiplicative relations found for {len(multiplicative)} moduli") 
print(f"Differential relations found for {len(differences)} moduli")
print(f"Congruence preservation found for {len(preserved)} moduli")
print(f"Bit correlations at {len(bit_matches)} positions")

# Most significant findings
print("\n=== MOST SIGNIFICANT FINDINGS ===")
# Find moduli with most direct matches
most_matches = sorted([(len(keys), m) for m, keys in direct_matches.items()], reverse=True)[:5]
print("\nTop moduli by direct matches:")
for count, m in most_matches:
    print(f"  mod {m}: {count} keys match")

# Find moduli preserving congruences
if preserved:
    print("\nModuli that preserve congruences:")
    for m in sorted(preserved.keys())[:10]:
        print(f"  mod {m}")