#!/usr/bin/env python3
"""
CORRECT ATTACK: Test all moduli 1-256 with small offsets
"""

import hashlib
import secrets
from typing import Optional

try:
    import coincurve
    HAS_COINCURVE = True
except ImportError:
    from ecdsa import SECP256k1, SigningKey
    HAS_COINCURVE = False

from Crypto.Hash import RIPEMD160

class BitcoinCrypto:
    def __init__(self):
        self.use_coincurve = HAS_COINCURVE
        
    def private_key_to_public_key(self, private_key_bytes: bytes) -> bytes:
        if self.use_coincurve:
            privkey = coincurve.PrivateKey(private_key_bytes)
            return privkey.public_key.format(compressed=False)
        else:
            priv_int = int.from_bytes(private_key_bytes, 'big')
            if priv_int == 0 or priv_int >= 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141:
                raise ValueError("Invalid private key")
            sk = SigningKey.from_string(private_key_bytes, curve=SECP256k1)
            vk = sk.verifying_key
            point = vk.pubkey.point
            x = point.x()
            y = point.y()
            x_bytes = x.to_bytes(32, 'big')
            y_bytes = y.to_bytes(32, 'big')
            return bytes([0x04]) + x_bytes + y_bytes
    
    def hash160(self, data: bytes) -> bytes:
        sha256_hash = hashlib.sha256(data).digest()
        h = RIPEMD160.new()
        h.update(sha256_hash)
        return h.digest()
    
    def private_key_to_hash160(self, private_key_bytes: bytes) -> bytes:
        pubkey = self.private_key_to_public_key(private_key_bytes)
        return self.hash160(pubkey)

def crack_private_key_brute_force(target_hash160_hex: str, crypto: BitcoinCrypto) -> Optional[bytes]:
    """
    BRUTE FORCE ATTACK: Test all moduli 1-256 with offsets ±10
    """
    target_hash160 = bytes.fromhex(target_hash160_hex)
    hash_int = int.from_bytes(target_hash160, 'big')
    
    print(f"🎯 TARGET: {target_hash160_hex}")
    print(f"Testing all moduli 1-256 with offsets ±10...")
    
    total_candidates_tested = 0
    secp256k1_max = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
    
    # Test each modulus from 1 to 256
    for mod in range(1, 257):
        if mod % 50 == 0:
            print(f"   Testing mod {mod}... (total candidates tested: {total_candidates_tested:,})")
        
        hash_remainder = hash_int % mod
        
        # Test offsets from -10 to +10
        for offset in range(-10, 11):
            target_remainder = (hash_remainder + offset) % mod
            
            # Generate private key candidates with this remainder
            # Start from target_remainder and add multiples of mod
            multiplier = 0
            while True:
                candidate_int = target_remainder + (multiplier * mod)
                
                # Skip if too small or too large
                if candidate_int <= 0:
                    multiplier += 1
                    continue
                if candidate_int >= secp256k1_max:
                    break
                
                total_candidates_tested += 1
                
                try:
                    candidate_key = candidate_int.to_bytes(32, 'big')
                    computed_hash160 = crypto.private_key_to_hash160(candidate_key)
                    
                    if computed_hash160 == target_hash160:
                        actual_diff = abs((candidate_int % mod) - hash_remainder)
                        print(f"\n💀 BITCOIN CRACKED! 💀")
                        print(f"Private key found using mod {mod} with offset {offset}")
                        print(f"Private key: {candidate_key.hex()}")
                        print(f"Private key int: {candidate_int}")
                        print(f"Modular relationship: hash%{mod}={hash_remainder}, priv%{mod}={candidate_int%mod}, diff={actual_diff}")
                        print(f"Total candidates tested: {total_candidates_tested:,}")
                        return candidate_key
                        
                except Exception:
                    pass
                
                multiplier += 1
                
                # Limit multipliers to keep it reasonable
                if multiplier > 1000:
                    break
    
    print(f"\n❌ Attack failed after testing {total_candidates_tested:,} candidates")
    print("No exploitable modular patterns found")
    return None

def run_attack_test():
    """Test the brute force attack"""
    print("🔥 BRUTE FORCE MODULAR ATTACK TEST")
    print("="*60)
    
    crypto = BitcoinCrypto()
    
    # Generate random target
    true_privkey = secrets.randbits(255).to_bytes(32, 'big')
    target_hash160 = crypto.private_key_to_hash160(true_privkey)
    
    print(f"🎲 GENERATED RANDOM TARGET:")
    print(f"True private key: {true_privkey.hex()}")
    print(f"Target hash160: {target_hash160.hex()}")
    
    # Show modular relationships for verification
    true_int = int.from_bytes(true_privkey, 'big')
    hash_int = int.from_bytes(target_hash160, 'big')
    print(f"\n📊 SAMPLE MODULAR RELATIONSHIPS:")
    small_diffs = []
    for mod in range(2, 21):  # Show first 20 for verification
        priv_mod = true_int % mod
        hash_mod = hash_int % mod
        diff = abs(priv_mod - hash_mod)
        print(f"mod {mod:2d}: priv={priv_mod:2d}, hash={hash_mod:2d}, diff={diff:2d}")
        if diff <= 5:
            small_diffs.append((mod, diff))
    
    if small_diffs:
        print(f"\nSmall differences found: {small_diffs}")
    
    print(f"\n" + "-"*60)
    
    # Run the attack
    recovered_key = crack_private_key_brute_force(target_hash160.hex(), crypto)
    
    if recovered_key:
        success = (recovered_key == true_privkey)
        print(f"\n🎯 ATTACK RESULT: {'SUCCESS' if success else 'WRONG KEY'}")
        if success:
            print("💀 BITCOIN IS COMPLETELY BROKEN 💀")
        return success
    else:
        print(f"\n✅ ATTACK FAILED - Bitcoin cryptography appears secure")
        return False

if __name__ == "__main__":
    success = run_attack_test()