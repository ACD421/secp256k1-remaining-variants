#!/usr/bin/env python3
"""
Correct Private Key Recovery Test
Takes hash160, uses modular constraints to find private key candidates
"""

import hashlib
import secrets
from typing import List, Optional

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

def extended_gcd(a, b):
    if a == 0:
        return b, 0, 1
    gcd, x1, y1 = extended_gcd(b % a, a)
    x = y1 - (b // a) * x1
    y = x1
    return gcd, x, y

def chinese_remainder_theorem(remainders: List[int], moduli: List[int]) -> Optional[int]:
    """Solve system of modular equations"""
    if not remainders or not moduli or len(remainders) != len(moduli):
        return None
    
    total = 1
    for m in moduli:
        total *= m
    
    result = 0
    for r, m in zip(remainders, moduli):
        Mi = total // m
        gcd, x, y = extended_gcd(Mi, m)
        if gcd != 1:
            return None  # Not coprime
        yi = x % m
        result += r * Mi * yi
    
    return result % total

def crack_private_key_from_hash160(target_hash160_hex: str, crypto: BitcoinCrypto) -> Optional[bytes]:
    """
    FOCUSED ATTACK: Test the specific moduli that showed small differences
    """
    target_hash160 = bytes.fromhex(target_hash160_hex)
    hash_int = int.from_bytes(target_hash160, 'big')
    
    print(f"🎯 TARGET: {target_hash160_hex}")
    
    # Focus on moduli that showed small differences (≤5) from the actual data
    promising_moduli = [
        2, 3, 5, 6, 7, 8, 12, 15, 25, 33, 34, 46, 50, 51, 61, 63, 66, 77, 92, 99, 
        102, 113, 119, 125, 126, 139, 153, 154, 184, 187, 198, 226, 231, 238, 250
    ]
    
    print(f"Testing {len(promising_moduli)} moduli with known small differences...")
    
    for mod in promising_moduli:
        hash_remainder = hash_int % mod
        print(f"\n🔍 Testing mod {mod}: hash160 % {mod} = {hash_remainder}")
        
        # Test small offsets based on observed pattern
        for offset in range(-5, 6):  # ±5 covers all observed differences
            target_remainder = (hash_remainder + offset) % mod
            
            # Generate candidates with this remainder
            candidates_tested = 0
            for mult in range(1, min(10000, (10**50) // mod)):
                candidate_int = target_remainder + (mult * mod)
                
                if candidate_int < 1000:
                    continue
                if candidate_int >= 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141:
                    break
                
                candidates_tested += 1
                if candidates_tested % 1000 == 0:
                    print(f"   Tested {candidates_tested} candidates for mod {mod}...")
                
                try:
                    candidate_key = candidate_int.to_bytes(32, 'big')
                    computed_hash160 = crypto.private_key_to_hash160(candidate_key)
                    
                    if computed_hash160 == target_hash160:
                        actual_diff = abs((candidate_int % mod) - hash_remainder)
                        print(f"\n💀 BITCOIN CRACKED WITH MOD {mod}! 💀")
                        print(f"Private key: {candidate_key.hex()}")
                        print(f"Modular collision: hash%{mod}={hash_remainder}, priv%{mod}={candidate_int%mod}, diff={actual_diff}")
                        return candidate_key
                        
                except Exception:
                    continue
        
        print(f"   No match found for mod {mod}")
    
    print(f"\nFailed to crack using known small-difference moduli")
    return None

def run_attack_test():
    """Test the attack on a random key"""
    print("🔥 TESTING PRIVATE KEY RECOVERY ATTACK")
    print("="*60)
    
    crypto = BitcoinCrypto()
    
    # Generate random target
    true_privkey = secrets.randbits(255).to_bytes(32, 'big')
    target_hash160 = crypto.private_key_to_hash160(true_privkey)
    
    print(f"🎲 GENERATED RANDOM TARGET:")
    print(f"True private key: {true_privkey.hex()}")
    print(f"Target hash160: {target_hash160.hex()}")
    
    # Show actual modular relationships for ALL moduli 2-256
    true_int = int.from_bytes(true_privkey, 'big')
    hash_int = int.from_bytes(target_hash160, 'big')
    print(f"\n📊 COMPLETE MODULAR RELATIONSHIPS (mod 2-256):")
    
    small_diffs = []
    for mod in range(2, 257):
        priv_mod = true_int % mod
        hash_mod = hash_int % mod
        diff = abs(priv_mod - hash_mod)
        print(f"mod {mod:3d}: priv={priv_mod:3d}, hash={hash_mod:3d}, diff={diff:3d}")
        
        if diff <= 5:  # Track potentially exploitable small differences
            small_diffs.append((mod, diff))
    
    if small_diffs:
        print(f"\n⚠️ SMALL DIFFERENCES (≤5) FOUND:")
        for mod, diff in small_diffs:
            print(f"   mod {mod}: diff={diff}")
    else:
        print(f"\n✅ No small differences found - looks random")
    
    print(f"\n" + "-"*60)
    
    # Attempt the attack
    recovered_key = crack_private_key_from_hash160(target_hash160.hex(), crypto)
    
    if recovered_key:
        success = (recovered_key == true_privkey)
        print(f"\n🎯 ATTACK RESULT: {'SUCCESS' if success else 'WRONG KEY'}")
        if success:
            print("💀 BITCOIN WOULD BE COMPLETELY BROKEN 💀")
        return success
    else:
        print(f"\n✅ ATTACK FAILED - Bitcoin appears secure")
        return False

if __name__ == "__main__":
    success = run_attack_test()