import numpy as np
from collections import Counter
from math import log2
from scipy.stats import entropy as scipy_entropy
from sklearn.decomposition import PCA

def hex_to_binary_array(hex_str):
    scale = 16
    num_of_bits = len(hex_str) * 4
    bin_str = bin(int(hex_str, scale))[2:].zfill(num_of_bits)
    return np.array([int(b) for b in bin_str])

def sliding_window_entropy(bit_array, window_size=8):
    entropies = []
    for i in range(len(bit_array) - window_size + 1):
        window = bit_array[i:i+window_size]
        counts = np.bincount(window, minlength=2)
        probs = counts / window_size
        ent = scipy_entropy(probs, base=2)
        entropies.append(ent)
    return np.array(entropies)

def pca_analysis(bit_array, n_components=5):
    # Reshape bits to matrix of bytes (8 bits per byte)
    length = len(bit_array) - (len(bit_array) % 8)
    matrix = bit_array[:length].reshape(-1, 8)
    pca = PCA(n_components=n_components)
    pca.fit(matrix)
    return pca.explained_variance_ratio_, pca.components_

def generate_nonce_candidates(length, count):
    np.random.seed(42)
    return [np.random.randint(0, 2, length) for _ in range(count)]

def correlation_test(bits, nonce_candidates):
    correlations = []
    for candidate in nonce_candidates:
        min_len = min(len(bits), len(candidate))
        match = np.sum(bits[:min_len] == candidate[:min_len])
        corr = match / min_len
        correlations.append(corr)
    return correlations

def narrow_keyspace(correlations, threshold=0.9):
    return [i for i, corr in enumerate(correlations) if corr >= threshold]

# Usage example:
hash160 = "a0b0d60e5991578ed37cbda2b17d8b2ce23ab295"
bit_array = hex_to_binary_array(hash160)

# 1. Sliding window entropy to find low entropy regions
window_size = 16
entropies = sliding_window_entropy(bit_array, window_size)
print(f"Sliding window entropy (window size={window_size}):")
print(entropies)

# 2. PCA for structural patterns
variance_ratios, components = pca_analysis(bit_array, n_components=3)
print("PCA explained variance ratios:", variance_ratios)

# 3. Generate nonce candidates matching bit length
nonce_length = len(bit_array)
nonce_candidates = generate_nonce_candidates(nonce_length, 10000)

# 4. Correlation test and narrow keyspace
correlations = correlation_test(bit_array, nonce_candidates)
narrowed = narrow_keyspace(correlations, threshold=0.95)
print(f"Number of candidates passing 0.95 correlation threshold: {len(narrowed)}")
