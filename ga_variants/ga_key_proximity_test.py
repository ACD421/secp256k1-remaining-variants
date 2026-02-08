#!/usr/bin/env python3
"""
Test if GA-found keys are actually close to the TRUE private key
Theory: Hash160 proximity correlates with private key proximity
"""

import hashlib
import random
from typing import List, Tuple

try:
    import coincurve
    HAS_COINCURVE = True
except ImportError:
    HAS_COINCURVE = False
    from ecdsa import SECP256k1, SigningKey

from Crypto.Hash import RIPEMD160

def get_public_key(private_key: bytes) -> bytes:
    """Get compressed public key"""
    try:
        if HAS_COINCURVE:
            privkey = coincurve.PrivateKey(private_key)
            return privkey.public_key.format(compressed=True)
        else:
            sk = SigningKey.from_string(private_key, curve=SECP256k1)
            vk = sk.verifying_key
            point = vk.pubkey.point
            x = point.x()
            y = point.y()
            prefix = 0x02 if (y % 2 == 0) else 0x03
            return bytes([prefix]) + x.to_bytes(32, 'big')
    except:
        return get_public_key(b'\x00' * 31 + b'\x01')

def hash160(pubkey: bytes) -> bytes:
    """SHA256 + RIPEMD160"""
    sha256_hash = hashlib.sha256(pubkey).digest()
    h = RIPEMD160.new()
    h.update(sha256_hash)
    return h.digest()

def hamming_distance(b1: bytes, b2: bytes) -> int:
    """Hamming distance in bits"""
    return sum(bin(a ^ b).count('1') for a, b in zip(b1, b2))

def test_proximity():
    """Test if close hash160 means close private key"""
    
    print("🎯 TESTING PRIVATE KEY PROXIMITY")
    print("="*50)
    
    # Create test private keys of different sizes
    test_keys = [
        (b'\x00' * 31 + b'\x01', "Minimal (1)"),
        (b'\x00' * 31 + b'\xff', "Small (255)"),
        (b'\x00' * 30 + b'\x12\x34', "Small (0x1234)"),
        (b'\x00' * 28 + b'\x12\x34\x56\x78', "Medium (0x12345678)"),
        (hashlib.sha256(b"test1").digest(), "Large random"),
    ]
    
    for true_key, name in test_keys:
        print(f"\n📊 True key: {name}")
        print(f"   Key: {true_key.hex()[:16]}...")
        
        # Get target hash160
        true_pubkey = get_public_key(true_key)
        target_hash = hash160(true_pubkey)
        print(f"   Target hash160: {target_hash.hex()}")
        
        # Find keys close to this hash160
        close_keys = []
        
        # Test small keys (what GA tends to find)
        for i in range(1, 10000):
            test_key = i.to_bytes(32, 'big')
            test_pubkey = get_public_key(test_key)
            test_hash = hash160(test_pubkey)
            
            hash_dist = hamming_distance(test_hash, target_hash)
            if hash_dist < 70:  # Close in hash space
                key_dist = hamming_distance(test_key, true_key)
                close_keys.append({
                    'key': test_key,
                    'hash_dist': hash_dist,
                    'key_dist': key_dist,
                    'value': i
                })
        
        if close_keys:
            # Sort by hash distance
            close_keys.sort(key=lambda x: x['hash_dist'])
            
            print(f"\n   Found {len(close_keys)} keys with hash distance < 70:")
            print(f"   {'Value':<10} {'Hash Dist':<10} {'Key Dist':<10} {'Key Dist/Hash Dist':<20}")
            print(f"   {'-'*60}")
            
            for entry in close_keys[:10]:  # Show top 10
                ratio = entry['key_dist'] / entry['hash_dist'] if entry['hash_dist'] > 0 else 0
                print(f"   {entry['value']:<10} {entry['hash_dist']:<10} {entry['key_dist']:<10} {ratio:<20.2f}")
            
            # Check correlation
            if len(close_keys) >= 5:
                avg_key_dist = sum(k['key_dist'] for k in close_keys[:5]) / 5
                true_key_int = int.from_bytes(true_key, 'big')
                
                print(f"\n   Analysis:")
                print(f"   - Average key distance for top 5: {avg_key_dist:.0f} bits")
                print(f"   - True key value: {true_key_int}")
                print(f"   - Best found value: {close_keys[0]['value']}")
                
                if avg_key_dist < 200:  # Less than 200 bits away
                    print(f"   ⚠️  PROXIMITY DETECTED! Close hash = close key!")
                else:
                    print(f"   ❌ No key proximity despite hash proximity")
        else:
            print(f"   No keys found with hash distance < 70")

if __name__ == "__main__":
    test_proximity()