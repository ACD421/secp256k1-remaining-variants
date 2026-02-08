import numpy as np
from collections import Counter
from math import log2
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
from hashlib import sha256
from ecdsa import SigningKey, SECP256k1, VerifyingKey

# --- Utility Functions ---

def hex_to_binary_array(hex_str):
    scale = 16
    num_bits = len(hex_str) * 4
    bin_str = bin(int(hex_str, scale))[2:].zfill(num_bits)
    return np.array([int(b) for b in bin_str])

def extract_bits_at_interval(bit_array, interval):
    return bit_array[::interval]

def entropy(bits):
    count = Counter(bits)
    total = len(bits)
    ent = 0
    for c in count.values():
        p = c / total
        ent -= p * log2(p) if p > 0 else 0
    return ent

def generate_nonce_candidates(length, count):
    np.random.seed(42)
    return [np.random.randint(0, 2, length) for _ in range(count)]

def extract_features(bit_array, window_size=8):
    features = []
    for i in range(len(bit_array) - window_size + 1):
        window = bit_array[i:i+window_size]
        features.append([
            entropy(window),
            np.mean(window),
            np.std(window),
            np.sum(window)/window_size
        ])
    return np.array(features).flatten()

def ml_anomaly_filter(candidates):
    X = np.array([extract_features(c) for c in candidates])
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    clf = IsolationForest(contamination=0.01, random_state=42)
    clf.fit(X_scaled)
    preds = clf.predict(X_scaled)
    filtered = [c for c, p in zip(candidates, preds) if p == 1]
    print(f"ML filter removed {len(candidates) - len(filtered)} candidates")
    return filtered

def julia_evil_twin_op(x, c, max_iter=500):
    z = complex(x, 0)
    c = complex(*c)
    for i in range(max_iter):
        z = z*z + c
        if abs(z) > 2:
            break
    return i / max_iter

def apply_julia_filter(candidates, c_param, threshold=0.1):
    filtered = []
    for candidate in candidates:
        val = 0
        for bit in candidate:
            val = (val << 1) | bit
        scaled = val / (2**len(candidate))
        score = julia_evil_twin_op(scaled, c_param)
        if score < threshold:
            filtered.append(candidate)
    print(f"Julia filter c={c_param} removed {len(candidates) - len(filtered)} candidates")
    return filtered

def correlation_test(bits, nonce_candidates):
    correlations = []
    for candidate in nonce_candidates:
        min_len = min(len(bits), len(candidate))
        match = np.sum(bits[:min_len] == candidate[:min_len])
        corr = match / min_len
        correlations.append(corr)
    return correlations

def narrow_keyspace(correlations, threshold=0.95):
    narrowed = [i for i, corr in enumerate(correlations) if corr >= threshold]
    print(f"Narrowed to {len(narrowed)} candidates with correlation >= {threshold}")
    return narrowed

def visualize_candidates(candidates, title="Candidate Bit Patterns"):
    data = np.array(candidates)
    df = pd.DataFrame(data)
    plt.figure(figsize=(12, 8))
    sns.heatmap(df, cmap="viridis", cbar=True)
    plt.title(title)
    plt.xlabel("Bit Position")
    plt.ylabel("Candidate Index")
    plt.show()

def analyze_entropy(candidates):
    entropies = []
    for c in candidates:
        entropies.append(entropy(c))
    return entropies

# --- Cryptographic Verification Functions ---

def bits_to_privkey(bits):
    val = 0
    for bit in bits:
        val = (val << 1) | bit
    order = SECP256k1.order
    val_mod = val % order
    return val_mod

def privkey_to_pubkey(privkey_int):
    sk = SigningKey.from_secret_exponent(privkey_int, curve=SECP256k1)
    vk = sk.verifying_key
    return vk.to_string("compressed").hex()

def verify_address(privkey_bits, target_hash160_hex):
    privkey_int = bits_to_privkey(privkey_bits)
    pubkey_hex = privkey_to_pubkey(privkey_int)
    pubkey_bytes = bytes.fromhex(pubkey_hex)
    sha = sha256(pubkey_bytes).digest()
    ripemd = hashlib.new('ripemd160', sha).digest()
    return ripemd.hex() == target_hash160_hex

# --- Main Execution ---

import hashlib

hash160 = "a0b0d60e5991578ed37cbda2b17d8b2ce23ab295"
bit_array = hex_to_binary_array(hash160)
interval = 15
extracted_bits = bit_array[::interval]

print(f"Extracted {len(extracted_bits)} bits with interval {interval}")

print("Generating nonce candidates...")
nonce_candidates = generate_nonce_candidates(len(extracted_bits), 100000)

print("Applying ML anomaly detection filter...")
nonce_candidates = ml_anomaly_filter(nonce_candidates)

c_params = [(0.355, 0.355), (-0.4, 0.6), (0.285, -0.01)]
for c_param in c_params:
    nonce_candidates = apply_julia_filter(nonce_candidates, c_param, threshold=0.1)
    if not nonce_candidates:
        print("All candidates filtered out by Julia set; stopping.")
        break

if nonce_candidates:
    print("Running correlation tests...")
    correlations = correlation_test(extracted_bits, nonce_candidates)
    narrowed_indices = narrow_keyspace(correlations, 0.95)
    final_candidates = [nonce_candidates[i] for i in narrowed_indices]

    print(f"Visualizing {len(final_candidates)} final candidates...")
    visualize_candidates(final_candidates, title="Final Candidate Bit Patterns")

    ents = analyze_entropy(final_candidates)
    print(f"Entropy range of final candidates: min={min(ents):.4f}, max={max(ents):.4f}, avg={np.mean(ents):.4f}")

    # Sample candidate cryptographic info
    if final_candidates:
        candidate = final_candidates[0]
        privkey_int = bits_to_privkey(candidate)
        print(f"Sample candidate private key int: {privkey_int}")
        pubkey_hex = privkey_to_pubkey(privkey_int)
        print(f"Corresponding compressed pubkey hex: {pubkey_hex}")

        pubkey_bytes = bytes.fromhex(pubkey_hex)
        sha = sha256(pubkey_bytes).digest()
        ripemd = hashlib.new('ripemd160', sha).digest()
        print(f"Derived hash160: {ripemd.hex()}")
        print(f"Target hash160: {hash160}")
else:
    print("No candidates remain after filtering.")
