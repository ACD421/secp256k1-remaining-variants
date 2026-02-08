import numpy as np
from coincurve import PrivateKey, PublicKey

def usc(n):
    return 3.12 * np.log(n) - 1.92

def random_search_best_hamming(n, N):
    return n/2 - np.sqrt(2 * n * np.log(N)) / 2

def hamming(a, b):
    return sum(x != y for x, y in zip(a, b))

def ecc_endomorphism_mapping(priv_bytes):
    # Use ECC scalar multiply: P = priv * G, compress public key (as bytes)
    try:
        pk = PrivateKey(priv_bytes)
        pub = pk.public_key.format(compressed=True)
        # Use SHA256 to "simulate" isogeny output randomness
        return hashlib.sha256(pub).digest()[:20]  # First 20 bytes = 160 bits
    except Exception:
        # Sometimes random bytes not valid: retry with a legal scalar
        scalar = int.from_bytes(priv_bytes, "big") % PrivateKey.curve.order
        pk = PrivateKey(scalar.to_bytes(32, "big"))
        pub = pk.public_key.format(compressed=True)
        return hashlib.sha256(pub).digest()[:20]

def run_ga_on_mapping(mapping_fn, target_bytes, n_bits, pool_size=8000, rounds=20):
    N = pool_size * rounds
    population = [np.random.bytes(n_bits // 8) for _ in range(pool_size)]
    best_hamming = n_bits
    for r in range(rounds):
        scored = []
        for candidate in population:
            out = mapping_fn(candidate)
            score = hamming(out, target_bytes)
            scored.append((score, candidate))
            if score < best_hamming:
                best_hamming = score
        scored.sort()
        elites = [x[1] for x in scored[:pool_size // 4]]
        new_population = []
        while len(new_population) < pool_size:
            parent = elites[np.random.randint(len(elites))]
            mutated = bytearray(parent)
            for i in range(len(mutated)):
                if np.random.rand() < 0.01:
                    mutated[i] ^= (1 << np.random.randint(8))
            new_population.append(bytes(mutated))
        population = new_population
    return best_hamming, N

import hashlib

# Test parameters
n_bits = 160
target = np.random.bytes(n_bits // 8)

# Test GA on ECC endomorphism (secp256k1 scalar multiply)
best_hamming, N = run_ga_on_mapping(ecc_endomorphism_mapping, target, n_bits)

usc_val = usc(n_bits)
rand_best = random_search_best_hamming(n_bits, N)
ga_pred = rand_best - usc_val

print(f"=== ECC Endomorphism (secp256k1 scalar multiply) ===")
print(f"GA Best Hamming: {best_hamming}")
print(f"Random Search Best Hamming (theory): {rand_best:.2f}")
print(f"GA Best Hamming (theory, with USC): {ga_pred:.2f}")
print(f"USC(n): {usc_val:.2f} bits")

# --- ISOGENY simulation: just replace mapping with random permutation! ---
def simulated_isogeny_mapping(x):
    # Simulate a strong isogeny: permute, hash to 160 bits
    return hashlib.sha256(x).digest()[:20]

best_hamming_iso, N = run_ga_on_mapping(simulated_isogeny_mapping, target, n_bits)
print(f"\n=== Simulated Isogeny Mapping ===")
print(f"GA Best Hamming: {best_hamming_iso}")
print(f"Random Search Best Hamming (theory): {rand_best:.2f}")
print(f"GA Best Hamming (theory, with USC): {ga_pred:.2f}")
print(f"USC(n): {usc_val:.2f} bits")
