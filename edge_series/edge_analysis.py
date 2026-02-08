#!/usr/bin/env python3
"""
Verify the Bitcoin pipeline handling of edge cases
Test if all 0s and all Fs really produce the same hash160
"""

import hashlib

# secp256k1 parameters
SECP256K1_ORDER = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
SECP256K1_FIELD = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F

# Try coincurve first
try:
    import coincurve
    HAS_COINCURVE = True
    print("Using coincurve for secp256k1")
except:
    import subprocess
    import sys
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "coincurve", "pycryptodome"])
        import coincurve
        HAS_COINCURVE = True
    except:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "ecdsa", "pycryptodome"])
        from ecdsa import SECP256k1, SigningKey
        HAS_COINCURVE = False

from Crypto.Hash import RIPEMD160

def test_edge_cases():
    """Test various edge cases through the Bitcoin pipeline"""
    print("="*70)
    print("BITCOIN PIPELINE EDGE CASE VERIFICATION")
    print("="*70)
    
    # Test cases
    test_cases = [
        ("All zeros (0x000...)", b'\x00' * 32),
        ("All ones (0xFFF...)", b'\xFF' * 32),
        ("Valid key = 1", b'\x00' * 31 + b'\x01'),
        ("Valid key = 2", b'\x00' * 31 + b'\x02'),
        ("Max valid key (n-1)", (SECP256K1_ORDER - 1).to_bytes(32, 'big')),
        ("Invalid key = n", SECP256K1_ORDER.to_bytes(32, 'big')),
        ("Invalid key = n+1", (SECP256K1_ORDER + 1).to_bytes(32, 'big')),
    ]
    
    print(f"\nsecp256k1 order (n): 0x{SECP256K1_ORDER:064x}")
    print(f"All ones value:      0x{'FF' * 32}")
    print(f"Comparison: All ones {'>' if int.from_bytes(b'\xFF' * 32, 'big') > SECP256K1_ORDER else '<='} n")
    
    results = {}
    
    for name, privkey in test_cases:
        privkey_int = int.from_bytes(privkey, 'big')
        print(f"\n{name}:")
        print(f"  Private key: 0x{privkey_int:064x}")
        
        # Check validity
        is_valid = 0 < privkey_int < SECP256K1_ORDER
        print(f"  Valid range: {is_valid}")
        
        if not is_valid:
            print(f"  Key mod n:   0x{privkey_int % SECP256K1_ORDER:064x}")
        
        try:
            # Try to get public key
            if HAS_COINCURVE:
                # coincurve might handle invalid keys differently
                try:
                    sk = coincurve.PrivateKey(privkey)
                    pubkey = sk.public_key.format(compressed=True)
                    print(f"  Public key:  {pubkey.hex()}")
                except Exception as e:
                    print(f"  Public key:  ERROR - {e}")
                    # What does it actually return on error?
                    pubkey = b'\x02' + b'\x00' * 32  # Dummy
            else:
                # ecdsa approach
                from ecdsa import SECP256k1, SigningKey
                try:
                    # ecdsa requires valid keys
                    if not is_valid:
                        # Try to make it valid by reducing mod n
                        valid_int = privkey_int % SECP256K1_ORDER
                        if valid_int == 0:
                            valid_int = 1  # Can't be zero
                        privkey_valid = valid_int.to_bytes(32, 'big')
                        print(f"  Adjusted to: 0x{valid_int:064x}")
                        sk = SigningKey.from_string(privkey_valid, curve=SECP256k1)
                    else:
                        sk = SigningKey.from_string(privkey, curve=SECP256k1)
                    
                    vk = sk.verifying_key
                    point = vk.pubkey.point
                    x = point.x()
                    y = point.y()
                    prefix = 0x02 if (y % 2 == 0) else 0x03
                    pubkey = bytes([prefix]) + x.to_bytes(32, 'big')
                    print(f"  Public key:  {pubkey.hex()}")
                except Exception as e:
                    print(f"  Public key:  ERROR - {e}")
                    pubkey = b'\x02' + b'\x00' * 32  # Dummy
            
            # Hash160
            sha256_hash = hashlib.sha256(pubkey).digest()
            h = RIPEMD160.new()
            h.update(sha256_hash)
            hash160 = h.digest()
            
            print(f"  SHA256:      {sha256_hash.hex()}")
            print(f"  Hash160:     {hash160.hex()}")
            
            results[name] = {
                'privkey': privkey,
                'pubkey': pubkey,
                'hash160': hash160,
                'is_valid': is_valid
            }
            
        except Exception as e:
            print(f"  ERROR: {e}")
    
    # Check for collisions
    print("\n" + "="*70)
    print("COLLISION ANALYSIS:")
    print("="*70)
    
    hash_to_keys = {}
    for name, data in results.items():
        if 'hash160' in data:
            h = data['hash']

            if h not in hash_to_keys:
                hash_to_keys[h] = []
            hash_to_keys[h].append(name)
    
    collisions_found = False
    for hash160, keys in hash_to_keys.items():
        if len(keys) > 1:
            collisions_found = True
            print(f"\nCOLLISION DETECTED!")
            print(f"Hash160: {hash160}")
            print(f"Keys: {keys}")
    
    if not collisions_found:
        print("\nNo collisions found in test cases.")
    
    # Additional analysis
    print("\n" + "="*70)
    print("MATHEMATICAL ANALYSIS:")
    print("="*70)
    
    # Check what happens with modular reduction
    all_zeros = 0
    all_ones = int.from_bytes(b'\xFF' * 32, 'big')
    
    print(f"\nAll zeros mod n: {all_zeros % SECP256K1_ORDER}")
    print(f"All ones mod n:  {all_ones % SECP256K1_ORDER:064x}")
    
    # Check if they're related
    ones_mod_n = all_ones % SECP256K1_ORDER
    print(f"\nIs (all_ones mod n) == 0? {ones_mod_n == 0}")
    print(f"Is (all_ones mod n) == 1? {ones_mod_n == 1}")
    print(f"Is (all_ones mod n) == -1 mod n? {ones_mod_n == SECP256K1_ORDER - 1}")
    
    # Check the actual difference
    diff = all_ones - SECP256K1_ORDER
    print(f"\nall_ones - n = 0x{diff:x}")
    print(f"This is approximately 2^{diff.bit_length()} - a very small value!")

if __name__ == "__main__":
    test_edge_cases()