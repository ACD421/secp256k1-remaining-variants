#!/usr/bin/env python3
"""
Test if all 0s and all Fs produce the same hash160 through Bitcoin pipeline
This would be a catastrophic vulnerability if true
"""

import hashlib

# Bitcoin secp256k1 order
SECP256K1_ORDER = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141

print("="*70)
print("BITCOIN EDGE CASE TEST - CRITICAL VULNERABILITY CHECK")
print("="*70)

try:
    # Try coincurve (fast)
    import coincurve
    from Crypto.Hash import RIPEMD160
    USE_COINCURVE = True
    print("Using coincurve library")
except:
    # Fallback to ecdsa
    try:
        from ecdsa import SECP256k1, SigningKey, curves
        from Crypto.Hash import RIPEMD160
        USE_COINCURVE = False
        print("Using ecdsa library")
    except:
        print("Installing required libraries...")
        import subprocess
        import sys
        subprocess.check_call([sys.executable, "-m", "pip", "install", "ecdsa", "pycryptodome", "coincurve"])
        
        try:
            import coincurve
            from Crypto.Hash import RIPEMD160
            USE_COINCURVE = True
            print("Using coincurve library")
        except:
            from ecdsa import SECP256k1, SigningKey, curves
            from Crypto.Hash import RIPEMD160
            USE_COINCURVE = False
            print("Using ecdsa library")

def hash160(data):
    """SHA256 followed by RIPEMD160"""
    sha256_hash = hashlib.sha256(data).digest()
    h = RIPEMD160.new()
    h.update(sha256_hash)
    return h.digest()

def test_privkey_to_hash160(privkey_bytes, name):
    """Test a private key through the full Bitcoin pipeline"""
    print(f"\n{name}:")
    print(f"  Private key: {privkey_bytes.hex()}")
    
    privkey_int = int.from_bytes(privkey_bytes, 'big')
    print(f"  As integer:  {privkey_int}")
    
    # Check if valid
    is_valid = 0 < privkey_int < SECP256K1_ORDER
    print(f"  Valid range: {is_valid}")
    
    try:
        if USE_COINCURVE:
            # Coincurve approach
            if privkey_int == 0 or privkey_int >= SECP256K1_ORDER:
                # Invalid key - coincurve will reject
                print(f"  Status: INVALID KEY (rejected by coincurve)")
                # Try to force it
                try:
                    sk = coincurve.PrivateKey(privkey_bytes)
                    pubkey = sk.public_key.format(compressed=True)
                except Exception as e:
                    print(f"  Error: {e}")
                    # Return what coincurve would return for this invalid key
                    return None, None, str(e)
            else:
                sk = coincurve.PrivateKey(privkey_bytes)
                pubkey = sk.public_key.format(compressed=True)
        else:
            # ecdsa approach
            if privkey_int == 0:
                print(f"  Status: INVALID KEY (zero)")
                return None, None, "Zero private key"
            elif privkey_int >= SECP256K1_ORDER:
                # Reduce modulo order
                reduced = privkey_int % SECP256K1_ORDER
                if reduced == 0:
                    reduced = 1  # Can't be zero
                print(f"  Reduced mod n: {reduced}")
                privkey_bytes = reduced.to_bytes(32, 'big')
                
            sk = SigningKey.from_string(privkey_bytes, curve=SECP256k1)
            vk = sk.verifying_key
            point = vk.pubkey.point
            
            # Get x, y coordinates
            x = point.x()
            y = point.y()
            
            # Compressed format
            prefix = 0x02 if (y % 2 == 0) else 0x03
            pubkey = bytes([prefix]) + x.to_bytes(32, 'big')
        
        print(f"  Public key:  {pubkey.hex()}")
        
        # Hash160
        h160 = hash160(pubkey)
        print(f"  Hash160:     {h160.hex()}")
        
        return pubkey, h160, None
        
    except Exception as e:
        print(f"  ERROR: {e}")
        return None, None, str(e)

# Test the critical edge cases
print("\n" + "="*70)
print("TESTING EDGE CASES")
print("="*70)

# All zeros - definitely invalid
zeros_privkey = bytes(32)  # 0x000...000
zeros_pubkey, zeros_hash, zeros_error = test_privkey_to_hash160(zeros_privkey, "ALL ZEROS")

# All ones - exceeds order
ones_privkey = bytes([0xFF] * 32)  # 0xFFF...FFF
ones_pubkey, ones_hash, ones_error = test_privkey_to_hash160(ones_privkey, "ALL ONES")

# Valid test keys for comparison
one_privkey = bytes(31) + bytes([1])  # 0x000...001
one_pubkey, one_hash, one_error = test_privkey_to_hash160(one_privkey, "VALID KEY = 1")

two_privkey = bytes(31) + bytes([2])  # 0x000...002
two_pubkey, two_hash, two_error = test_privkey_to_hash160(two_privkey, "VALID KEY = 2")

# Analysis
print("\n" + "="*70)
print("CRITICAL ANALYSIS")
print("="*70)

if zeros_hash and ones_hash:
    if zeros_hash == ones_hash:
        print("🚨 CRITICAL: ALL ZEROS AND ALL ONES PRODUCE SAME HASH160!")
        print(f"   Hash: {zeros_hash.hex()}")
        print("   This would be a catastrophic vulnerability in Bitcoin!")
    else:
        print("✓ Different hashes for all zeros and all ones")
        print(f"   Zeros hash:  {zeros_hash.hex() if zeros_hash else 'N/A'}")
        print(f"   Ones hash:   {ones_hash.hex() if ones_hash else 'N/A'}")
else:
    print("✓ At least one edge case properly rejected")
    if zeros_error:
        print(f"   Zeros error: {zeros_error}")
    if ones_error:
        print(f"   Ones error:  {ones_error}")

# Check what all ones becomes when reduced mod n
print("\n" + "="*70)
print("MATHEMATICAL ANALYSIS")
print("="*70)

all_ones_int = int.from_bytes(ones_privkey, 'big')
n = SECP256K1_ORDER

print(f"secp256k1 order n:")
print(f"  {n}")
print(f"  = 0x{n:064X}")

print(f"\nAll ones value:")
print(f"  {all_ones_int}")
print(f"  = 0x{all_ones_int:064X}")

print(f"\nAll ones mod n:")
ones_mod_n = all_ones_int % n
print(f"  {ones_mod_n}")
print(f"  = 0x{ones_mod_n:064X}")

print(f"\nDifference (all_ones - n):")
diff = all_ones_int - n
print(f"  {diff}")
print(f"  = 0x{diff:X}")
print(f"  ≈ 2^{diff.bit_length()}")

# Test if the reduced value produces same hash as something else
if ones_mod_n > 0 and ones_mod_n < n:
    reduced_privkey = ones_mod_n.to_bytes(32, 'big')
    reduced_pubkey, reduced_hash, _ = test_privkey_to_hash160(reduced_privkey, f"ALL ONES MOD N (= {ones_mod_n})")
    
    # Check if this collides with any other test case
    if reduced_hash:
        if reduced_hash == one_hash:
            print(f"\n🚨 COLLISION: All ones mod n produces same hash as key=1!")
        elif reduced_hash == two_hash:
            print(f"\n🚨 COLLISION: All ones mod n produces same hash as key=2!")
        else:
            print(f"\n✓ All ones mod n produces unique hash")

print("\n" + "="*70)
print("CONCLUSION")
print("="*70)
print("If any collisions were found above, Bitcoin's ECDSA implementation")
print("has a serious vulnerability. Otherwise, the edge cases are properly handled.")