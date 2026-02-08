import hashlib
from Crypto.Hash import RIPEMD160
from coincurve import PrivateKey
from itertools import combinations

best_key_hex = "d4088ccccfc5df59dccc7e5cc05cfed9578b9dcb26f2cfaf4fb800d5f6d127da"
target_hash160_hex = "b3ba7657ffdb25674a17dc2d6e05ebb0a326b139"

def hash160(pubkey_bytes):
    sha = hashlib.sha256(pubkey_bytes).digest()
    rip = RIPEMD160.new(sha).digest()
    return rip

def hamming_distance(b1, b2):
    return sum(bin(a ^ b).count('1') for a, b in zip(b1, b2))

def flip_bits(key_bytes, bit_indices):
    b = bytearray(key_bytes)
    for i in bit_indices:
        b[i // 8] ^= (1 << (7 - (i % 8)))
    return bytes(b)

def enumerate_flips(key_bytes, target_hash160, orig_hamming, max_bits=3):
    improved = 0
    for n_bits in range(1, max_bits+1):
        print(f"\nTrying all {n_bits}-bit flips:")
        for bits in combinations(range(256), n_bits):
            flipped = flip_bits(key_bytes, bits)
            try:
                pub = PrivateKey(flipped).public_key.format(compressed=False)
                h160 = hash160(pub)
                hd = hamming_distance(h160, target_hash160)
                if hd < orig_hamming:
                    improved += 1
                    print(f"  Flip bits {bits}: HAMMING {hd} (improved by {orig_hamming-hd})")
                    print(f"    New priv: {flipped.hex()}")
                    print(f"    New pub hash160: {h160.hex()}")
            except Exception as e:
                continue
        print(f"  -> {improved} improvements for {n_bits}-bit flips so far.")

def main():
    key_bytes = bytes.fromhex(best_key_hex)
    target_hash = bytes.fromhex(target_hash160_hex)
    pubkey = PrivateKey(key_bytes).public_key.format(compressed=False)
    hash_result = hash160(pubkey)
    orig_hamming = hamming_distance(hash_result, target_hash)
    print(f"Original privkey: {best_key_hex}")
    print(f"Original pubkey (uncompressed): {pubkey.hex()}")
    print(f"Original hash160: {hash_result.hex()}")
    print(f"Target hash160:   {target_hash.hex()}")
    print(f"Original Hamming: {orig_hamming}")

    enumerate_flips(key_bytes, target_hash, orig_hamming, max_bits=3)

if __name__ == "__main__":
    main()
