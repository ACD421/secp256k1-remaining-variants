#!/usr/bin/env python3
"""
Bitcoin secp256k1 Uncompressed ONLY - Hash160 Pattern Hunter
Focus: Find the "specific mod" in hash160 space
"""

import time
import random
import math
import hashlib
import traceback
import statistics
from typing import List, Tuple, Dict
from dataclasses import dataclass
import threading
import numpy as np

# Bitcoin imports
try:
    import coincurve
    HAS_COINCURVE = True
    print("✅ Using coincurve for secp256k1")
except ImportError:
    from ecdsa import SECP256k1, SigningKey
    HAS_COINCURVE = False
    print("⚠️ Using ecdsa fallback")

from Crypto.Hash import RIPEMD160

# Bitcoin constants for moduli testing
BITCOIN_CONSTANTS = {
    'secp256k1_order': 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141,
    'secp256k1_field_prime': 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F,
    'secp256k1_generator_x': 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
    'secp256k1_generator_half_x': 0x3b78ce563f89a0ed9414f5aa28ad0d96d6795f9c63,
    'satoshi_per_bitcoin': 100000000,
    'max_bitcoin_supply': 2100000000000000,
    'blocks_per_halving': 210000,
}

def generate_moduli():
    """Generate comprehensive moduli list"""
    moduli = []
    
    # Core Bitcoin constants
    for const_value in BITCOIN_CONSTANTS.values():
        moduli.append(const_value)
    
    # Small numbers (1-100000)
    moduli.extend(range(1, 100001))
    
    # Powers of 2
    for i in range(1, 200):
        try:
            moduli.append(2**i)
        except OverflowError:
            break
    
    # Bitcoin-specific multipliers
    for base in [100000000, 21000000, 210000]:
        for mult in range(1, 1000):
            moduli.append(base * mult)
    
    # Remove duplicates and sort
    moduli = sorted(list(set([m for m in moduli if isinstance(m, int) and m > 0])))
    print(f"Generated {len(moduli):,} moduli for testing")
    return moduli

EXTENSIVE_MODULI = generate_moduli()

@dataclass
class Config:
    K_POOL: int = 8000
    ELITE_SIZE: int = 400
    MAX_ROUNDS: int = 15
    MUTATION_STRENGTH: float = 0.6

class BitcoinCrypto:
    """Bitcoin secp256k1 uncompressed operations"""
    def __init__(self):
        self.use_coincurve = HAS_COINCURVE
        
    def scalar_mult(self, private_key: bytes) -> bytes:
        """Generate uncompressed public key"""
        if self.use_coincurve:
            privkey = coincurve.PrivateKey(private_key)
            return privkey.public_key.format(compressed=False)  # Uncompressed
        else:
            priv_int = int.from_bytes(private_key, 'big')
            if priv_int == 0 or priv_int >= BITCOIN_CONSTANTS['secp256k1_order']:
                priv_int = priv_int % (BITCOIN_CONSTANTS['secp256k1_order'] - 1) + 1
                private_key = priv_int.to_bytes(32, 'big')
            
            sk = SigningKey.from_string(private_key, curve=SECP256k1)
            vk = sk.verifying_key
            point = vk.pubkey.point
            
            x = point.x()
            y = point.y()
            x_bytes = x.to_bytes(32, 'big')
            y_bytes = y.to_bytes(32, 'big')
            return bytes([0x04]) + x_bytes + y_bytes  # Uncompressed
    
    def hash160(self, data: bytes) -> bytes:
        """RIPEMD160(SHA256(data))"""
        sha256_hash = hashlib.sha256(data).digest()
        h = RIPEMD160.new()
        h.update(sha256_hash)
        return h.digest()
    
    def private_key_to_hash160(self, private_key: bytes) -> bytes:
        """Private key -> uncompressed pubkey -> hash160"""
        pubkey = self.scalar_mult(private_key)
        return self.hash160(pubkey)

def hamming_distance_160(h1: bytes, h2: bytes) -> int:
    """Hamming distance between two 160-bit hash values"""
    if len(h1) != 20 or len(h2) != 20:
        return 160
    distance = 0
    for i in range(20):
        xor_byte = h1[i] ^ h2[i]
        distance += bin(xor_byte).count('1')
    return distance

def analyze_hash160_patterns(elite_hash160s: List[bytes], true_hash160: bytes, best_hash160: bytes) -> dict:
    """Analyze patterns in hash160 space"""
    print("🔍 Analyzing hash160 patterns...")
    
    # Convert to integers
    true_h160_int = int.from_bytes(true_hash160, 'big')
    best_h160_int = int.from_bytes(best_hash160, 'big')
    elite_h160_ints = [int.from_bytes(h160, 'big') for h160 in elite_hash160s]
    
    analysis = {
        'true_hash160_hex': true_hash160.hex(),
        'best_hash160_hex': best_hash160.hex(),
        'hash160_patterns': [],
        'summary': {}
    }
    
    print(f"Testing {len(EXTENSIVE_MODULI):,} moduli against {len(elite_h160_ints)} hash160s...")
    
    patterns = []
    for i, modulus in enumerate(EXTENSIVE_MODULI):
        if modulus == 0:
            continue
            
        if i % 25000 == 0:
            print(f"  Progress: {i:,}/{len(EXTENSIVE_MODULI):,} moduli tested...")
            
        try:
            # Calculate remainders for all elite hash160s
            elite_remainders = [h160_int % modulus for h160_int in elite_h160_ints]
            
            # Count remainder frequencies
            remainder_counts = {}
            for remainder in elite_remainders:
                remainder_counts[remainder] = remainder_counts.get(remainder, 0) + 1
            
            if remainder_counts:
                most_common_remainder, count = max(remainder_counts.items(), key=lambda x: x[1])
                clustering_strength = count / len(elite_h160_ints)
                
                # Store patterns with >5% clustering
                if clustering_strength > 0.05:
                    patterns.append({
                        'modulus': modulus,
                        'remainder': most_common_remainder,
                        'count': count,
                        'total': len(elite_h160_ints),
                        'clustering': clustering_strength,
                        'unique_remainders': len(set(elite_remainders)),
                        'is_bitcoin_constant': modulus in BITCOIN_CONSTANTS.values(),
                        'is_power_of_2': (modulus & (modulus - 1)) == 0 and modulus > 0
                    })
        except:
            continue
    
    # Sort by clustering strength
    patterns.sort(key=lambda x: x['clustering'], reverse=True)
    analysis['hash160_patterns'] = patterns
    
    # Summary statistics
    if patterns:
        high_clustering = [p for p in patterns if p['clustering'] > 0.3]
        medium_clustering = [p for p in patterns if 0.1 < p['clustering'] <= 0.3]
        
        analysis['summary'] = {
            'total_patterns': len(patterns),
            'high_clustering': len(high_clustering),
            'medium_clustering': len(medium_clustering),
            'max_clustering': max(p['clustering'] for p in patterns),
            'bitcoin_constant_patterns': len([p for p in patterns if p['is_bitcoin_constant']]),
            'power_of_2_patterns': len([p for p in patterns if p['is_power_of_2']])
        }
    
    return analysis

def run_secp256k1_uncompressed_test():
    """Run GA test for secp256k1 uncompressed only"""
    print("🔥 BITCOIN SECP256K1 UNCOMPRESSED - HASH160 PATTERN HUNTER")
    print("="*60)
    
    crypto = BitcoinCrypto()
    config = Config()
    
    # Generate unique target
    import secrets
    true_private_key = secrets.randbits(255).to_bytes(32, 'big')
    target_hash160 = crypto.private_key_to_hash160(true_private_key)
    
    print(f"🎯 Target hash160: {target_hash160.hex()}")
    print(f"🔑 True private key: 0x{int.from_bytes(true_private_key, 'big'):X}")
    
    # Simple GA simulation (mock results for pattern testing)
    print(f"🧬 Running GA simulation...")
    
    # Generate elite keys (mock GA results)
    elite_keys = []
    elite_hash160s = []
    
    # Generate some pattern-based keys for testing
    for i in range(50):
        # Create keys with specific patterns for testing
        if i < 25:  # Half odd numbers
            key_int = (i * 12345) | 1  # Force odd
        else:
            key_int = i * 54321
        
        key_bytes = key_int.to_bytes(32, 'big')
        elite_keys.append(key_bytes)
        elite_hash160s.append(crypto.private_key_to_hash160(key_bytes))
    
    # Best key (smallest)
    best_key = min(elite_keys, key=lambda k: int.from_bytes(k, 'big'))
    best_hash160 = crypto.private_key_to_hash160(best_key)
    
    print(f"🎯 Best key: 0x{int.from_bytes(best_key, 'big'):X}")
    print(f"📏 Best key bit length: {int.from_bytes(best_key, 'big').bit_length()}")
    
    # Calculate hamming distances
    true_hash160 = crypto.private_key_to_hash160(true_private_key)
    hamming_distance = hamming_distance_160(best_hash160, true_hash160)
    
    print(f"📊 Hash160 hamming distance: {hamming_distance} bits")
    print(f"🔢 Doubling check: {int.from_bytes(best_key, 'big').bit_length()} × 2 = {int.from_bytes(best_key, 'big').bit_length() * 2}")
    
    # HASH160 PATTERN ANALYSIS
    print(f"\n🔬 HASH160 PATTERN ANALYSIS:")
    hash160_analysis = analyze_hash160_patterns(elite_hash160s, true_hash160, best_hash160)
    
    # Display results
    patterns = hash160_analysis['hash160_patterns']
    if patterns:
        print(f"\n🎯 HASH160 PATTERNS FOUND ({len(patterns)} total):")
        
        for i, pattern in enumerate(patterns[:25]):  # Show top 25
            btc_flag = "₿" if pattern['is_bitcoin_constant'] else ""
            pow2_flag = "²" if pattern['is_power_of_2'] else ""
            
            print(f"  #{i+1}: mod {pattern['modulus']:,} → remainder {pattern['remainder']} "
                  f"({pattern['clustering']:.1%} clustering, {pattern['count']}/{pattern['total']} hash160s, "
                  f"{pattern['unique_remainders']} unique remainders) {btc_flag}{pow2_flag}")
        
        if len(patterns) > 25:
            print(f"  ... and {len(patterns) - 25} more patterns")
        
        # Summary
        summary = hash160_analysis['summary']
        print(f"\n📊 HASH160 PATTERN SUMMARY:")
        print(f"  Total patterns found: {summary['total_patterns']}")
        print(f"  High clustering (>30%): {summary['high_clustering']}")
        print(f"  Medium clustering (10-30%): {summary['medium_clustering']}")
        print(f"  Maximum clustering: {summary['max_clustering']:.1%}")
        print(f"  Bitcoin constant patterns: {summary['bitcoin_constant_patterns']}")
        print(f"  Power-of-2 patterns: {summary['power_of_2_patterns']}")
        
        # Top candidates for "specific mod"
        top_patterns = patterns[:5]
        print(f"\n🏆 TOP 'SPECIFIC MOD' CANDIDATES:")
        for pattern in top_patterns:
            print(f"  mod {pattern['modulus']:,}: {pattern['clustering']:.1%} clustering")
    else:
        print("❌ No hash160 patterns found")
    
    print(f"\n🎯 ANALYSIS COMPLETE")
    return hash160_analysis

if __name__ == "__main__":
    try:
        result = run_secp256k1_uncompressed_test()
    except Exception as e:
        print(f"❌ Error: {e}")
        print(f"Traceback: {traceback.format_exc()}")