#!/usr/bin/env python3
"""
Bitcoin secp256k1 Uncompressed ONLY - Private Key & Hash160 Pattern Correlation Hunter
Focus: Find relationships between private key patterns and hash160 patterns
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

def analyze_patterns(data_ints: List[int], data_name: str) -> List[dict]:
    """Analyze modular patterns in integer data"""
    print(f"🔍 Analyzing {data_name} patterns...")
    
    patterns = []
    for i, modulus in enumerate(EXTENSIVE_MODULI):
        if modulus == 0:
            continue
            
        if i % 25000 == 0:
            print(f"  Progress: {i:,}/{len(EXTENSIVE_MODULI):,} moduli tested for {data_name}...")
            
        try:
            # Calculate remainders for all data
            remainders = [data_int % modulus for data_int in data_ints]
            
            # Count remainder frequencies
            remainder_counts = {}
            for remainder in remainders:
                remainder_counts[remainder] = remainder_counts.get(remainder, 0) + 1
            
            if remainder_counts:
                most_common_remainder, count = max(remainder_counts.items(), key=lambda x: x[1])
                clustering_strength = count / len(data_ints)
                
                # Store patterns with >5% clustering
                if clustering_strength > 0.05:
                    patterns.append({
                        'modulus': modulus,
                        'remainder': most_common_remainder,
                        'count': count,
                        'total': len(data_ints),
                        'clustering': clustering_strength,
                        'unique_remainders': len(set(remainders)),
                        'is_bitcoin_constant': modulus in BITCOIN_CONSTANTS.values(),
                        'is_power_of_2': (modulus & (modulus - 1)) == 0 and modulus > 0
                    })
        except:
            continue
    
    # Sort by clustering strength
    patterns.sort(key=lambda x: x['clustering'], reverse=True)
    return patterns

def compare_pattern_correlations(privkey_patterns: List[dict], hash160_patterns: List[dict]) -> dict:
    """Compare patterns between private keys and hash160s to find correlations"""
    print("🔗 Analyzing correlations between private key and hash160 patterns...")
    
    correlations = []
    
    # Create lookup dictionaries for faster comparison
    privkey_mod_map = {p['modulus']: p for p in privkey_patterns}
    hash160_mod_map = {p['modulus']: p for p in hash160_patterns}
    
    # Find moduli that appear in both pattern sets
    common_moduli = set(privkey_mod_map.keys()) & set(hash160_mod_map.keys())
    
    for modulus in common_moduli:
        privkey_pattern = privkey_mod_map[modulus]
        hash160_pattern = hash160_mod_map[modulus]
        
        # Calculate correlation metrics
        clustering_diff = abs(privkey_pattern['clustering'] - hash160_pattern['clustering'])
        remainder_diff = abs(privkey_pattern['remainder'] - hash160_pattern['remainder'])
        
        correlations.append({
            'modulus': modulus,
            'privkey_clustering': privkey_pattern['clustering'],
            'hash160_clustering': hash160_pattern['clustering'],
            'clustering_diff': clustering_diff,
            'privkey_remainder': privkey_pattern['remainder'],
            'hash160_remainder': hash160_pattern['remainder'],
            'remainder_diff': remainder_diff,
            'is_bitcoin_constant': modulus in BITCOIN_CONSTANTS.values(),
            'is_power_of_2': (modulus & (modulus - 1)) == 0 and modulus > 0,
            'correlation_strength': 1.0 - (clustering_diff + (remainder_diff / max(modulus, 1)) * 0.1)
        })
    
    # Sort by correlation strength
    correlations.sort(key=lambda x: x['correlation_strength'], reverse=True)
    
    return {
        'correlations': correlations,
        'total_correlations': len(correlations),
        'strong_correlations': len([c for c in correlations if c['correlation_strength'] > 0.8]),
        'common_moduli_count': len(common_moduli)
    }

def run_secp256k1_correlation_test():
    """Run comprehensive pattern correlation test"""
    print("🔥 BITCOIN SECP256K1 - PRIVATE KEY & HASH160 CORRELATION HUNTER")
    print("="*70)
    
    crypto = BitcoinCrypto()
    config = Config()
    
    # Generate unique target
    import secrets
    true_private_key = secrets.randbits(255).to_bytes(32, 'big')
    target_hash160 = crypto.private_key_to_hash160(true_private_key)
    
    print(f"🎯 Target hash160: {target_hash160.hex()}")
    print(f"🔑 True private key: 0x{int.from_bytes(true_private_key, 'big'):X}")
    
    # Generate elite keys (simulating GA results)
    print(f"🧬 Generating GA elite population...")
    
    elite_keys = []
    elite_hash160s = []
    
    # Generate pattern-based keys for testing
    for i in range(50):
        if i < 25:  # Half odd numbers
            key_int = (i * 12345) | 1  # Force odd
        else:
            key_int = i * 54321
        
        key_bytes = key_int.to_bytes(32, 'big')
        elite_keys.append(key_bytes)
        elite_hash160s.append(crypto.private_key_to_hash160(key_bytes))
    
    # Convert to integers for analysis
    elite_privkey_ints = [int.from_bytes(key, 'big') for key in elite_keys]
    elite_hash160_ints = [int.from_bytes(h160, 'big') for h160 in elite_hash160s]
    
    print(f"📊 Analyzing {len(elite_keys)} elite keys and their hash160s...")
    
    # Analyze patterns separately
    privkey_patterns = analyze_patterns(elite_privkey_ints, "Private Keys")
    hash160_patterns = analyze_patterns(elite_hash160_ints, "Hash160s")
    
    # Analyze correlations
    correlation_analysis = compare_pattern_correlations(privkey_patterns, hash160_patterns)
    
    # Display results
    print(f"\n🔑 PRIVATE KEY PATTERNS ({len(privkey_patterns)} total):")
    for i, pattern in enumerate(privkey_patterns):
        btc_flag = "₿" if pattern['is_bitcoin_constant'] else ""
        pow2_flag = "²" if pattern['is_power_of_2'] else ""
        
        print(f"  #{i+1}: mod {pattern['modulus']:,} → remainder {pattern['remainder']} "
              f"({pattern['clustering']:.1%} clustering, {pattern['count']}/{pattern['total']} keys, "
              f"{pattern['unique_remainders']} unique remainders) {btc_flag}{pow2_flag}")
    
    print(f"\n📧 HASH160 PATTERNS ({len(hash160_patterns)} total):")
    for i, pattern in enumerate(hash160_patterns):
        btc_flag = "₿" if pattern['is_bitcoin_constant'] else ""
        pow2_flag = "²" if pattern['is_power_of_2'] else ""
        
        print(f"  #{i+1}: mod {pattern['modulus']:,} → remainder {pattern['remainder']} "
              f"({pattern['clustering']:.1%} clustering, {pattern['count']}/{pattern['total']} hash160s, "
              f"{pattern['unique_remainders']} unique remainders) {btc_flag}{pow2_flag}")
    
    # Display correlations
    correlations = correlation_analysis['correlations']
    print(f"\n🔗 PATTERN CORRELATIONS ({len(correlations)} total):")
    for i, corr in enumerate(correlations):
        btc_flag = "₿" if corr['is_bitcoin_constant'] else ""
        pow2_flag = "²" if corr['is_power_of_2'] else ""
        
        print(f"  #{i+1}: mod {corr['modulus']:,} - Correlation: {corr['correlation_strength']:.3f}")
        print(f"       PrivKey: {corr['privkey_clustering']:.1%} clustering, remainder {corr['privkey_remainder']}")
        print(f"       Hash160: {corr['hash160_clustering']:.1%} clustering, remainder {corr['hash160_remainder']}")
        print(f"       Diffs: clustering {corr['clustering_diff']:.3f}, remainder {corr['remainder_diff']} {btc_flag}{pow2_flag}")
        print()
    
    # Summary
    print(f"📊 CORRELATION SUMMARY:")
    print(f"  Total moduli with patterns in both: {correlation_analysis['common_moduli_count']}")
    print(f"  Strong correlations (>0.8): {correlation_analysis['strong_correlations']}")
    print(f"  Private key patterns: {len(privkey_patterns)}")
    print(f"  Hash160 patterns: {len(hash160_patterns)}")
    
    # Top correlated patterns
    if correlations:
        top_correlations = correlations[:10]
        print(f"\n🏆 TOP CORRELATED PATTERNS:")
        for corr in top_correlations:
            print(f"  mod {corr['modulus']:,}: correlation {corr['correlation_strength']:.3f}")
    
    print(f"\n🎯 CORRELATION ANALYSIS COMPLETE")
    return {
        'privkey_patterns': privkey_patterns,
        'hash160_patterns': hash160_patterns,
        'correlations': correlation_analysis
    }

if __name__ == "__main__":
    try:
        result = run_secp256k1_correlation_test()
    except Exception as e:
        print(f"❌ Error: {e}")
        print(f"Traceback: {traceback.format_exc()}")