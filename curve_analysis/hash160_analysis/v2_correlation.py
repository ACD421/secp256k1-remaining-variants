import numpy as np

def extract_bits_at_interval(bit_array, interval):
    return bit_array[::interval]

def correlation_test(bits, nonce_candidates):
    correlations = []
    for candidate in nonce_candidates:
        min_len = min(len(bits), len(candidate))
        match = np.sum(bits[:min_len] == candidate[:min_len])
        corr = match / min_len
        correlations.append(corr)
    return correlations

def narrow_keyspace(correlations, threshold=0.8):
    return [i for i, corr in enumerate(correlations) if corr >= threshold]

def generate_nonce_candidates(length, count):
    np.random.seed(42)
    return [np.random.randint(0, 2, length) for _ in range(count)]

# Use your original bit_array from hex hash160
hash160 = "a0b0d60e5991578ed37cbda2b17d8b2ce23ab295"
bit_array = np.array(list(bin(int(hash160, 16))[2:].zfill(len(hash160)*4)), dtype=int)

interval = 30
extracted_bits = extract_bits_at_interval(bit_array, interval)

# Generate nonce candidates matching extracted bit length
nonce_length = len(extracted_bits)
nonce_candidates = generate_nonce_candidates(nonce_length, 1000)

# Correlation test
correlations = correlation_test(extracted_bits, nonce_candidates)
narrowed = narrow_keyspace(correlations, threshold=0.8)

print(f"Extracted bits count: {len(extracted_bits)}")
print(f"Top 5 correlations: {sorted(correlations, reverse=True)[:5]}")
print(f"Number candidates passing threshold: {len(narrowed)}")
