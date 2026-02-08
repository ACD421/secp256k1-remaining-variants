#!/usr/bin/env python3
"""
SCALING TEST: Does guided GA speedup maintain as hash size increases?
Using real secp256k1 + truncated Hash160
"""
import hashlib
import random
import numpy as np
import time
from collections import defaultdict
import coincurve
from Crypto.Hash import RIPEMD160
from concurrent.futures import ThreadPoolExecutor
import os

print("=" * 70)
print("SCALING TEST: Guided GA on variable hash sizes")
print(f"Using {os.cpu_count()} CPU cores")
print("=" * 70)

def real_hash160(private_key_bytes):
    """Real Bitcoin hash160 pipeline"""
    try:
        SECP256K1_ORDER = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
        priv_int = int.from_bytes(private_key_bytes, 'big')
        if priv_int == 0 or priv_int >= SECP256K1_ORDER:
            priv_int = priv_int % (SECP256K1_ORDER - 1) + 1
            private_key_bytes = priv_int.to_bytes(32, 'big')
        
        privkey = coincurve.PrivateKey(private_key_bytes)
        pubkey = privkey.public_key.format(compressed=False)
        sha256_hash = hashlib.sha256(pubkey).digest()
        h = RIPEMD160.new()
        h.update(sha256_hash)
        return h.digest()
    except:
        return None

def truncated_hash(private_key_bytes, bits):
    """Truncate hash160 to specified bits"""
    h = real_hash160(private_key_bytes)
    if h is None:
        return None
    full_int = int.from_bytes(h, 'big')
    return full_int & ((1 << bits) - 1)

def hamming(h1, h2, bits):
    return bin((h1 ^ h2) & ((1 << bits) - 1)).count('1')

class PositionLearner:
    """Position learning - learns which key bits influence hash"""
    def __init__(self):
        self.bit_weights = np.ones(256) * 0.1
        self.successful_patterns = []
        self.bit_correlations = defaultdict(float)
    
    def learn(self, old_key, new_key, improvement):
        if improvement <= 0:
            return
        
        changed_bits = []
        for i in range(256):
            byte_idx = i // 8
            bit_idx = i % 8
            if byte_idx < 32:
                old_bit = (old_key[byte_idx] >> bit_idx) & 1
                new_bit = (new_key[byte_idx] >> bit_idx) & 1
                if old_bit != new_bit:
                    changed_bits.append(i)
        
        if 0 < len(changed_bits) < 15:
            weight = improvement * 0.5
            for bit in changed_bits:
                self.bit_weights[bit] += weight
                self.bit_weights[bit] = min(self.bit_weights[bit], 20.0)
            
            # Track bit pairs
            for i, b1 in enumerate(changed_bits[:5]):
                for b2 in changed_bits[i+1:5]:
                    self.bit_correlations[(b1, b2)] += weight
            
            self.successful_patterns.append(changed_bits)
    
    def get_hot_bits(self, n=15):
        sorted_bits = np.argsort(self.bit_weights)[::-1]
        return sorted_bits[:n].tolist()
    
    def get_correlated_pairs(self, n=5):
        sorted_pairs = sorted(self.bit_correlations.items(), key=lambda x: x[1], reverse=True)
        return [pair for pair, _ in sorted_pairs[:n]]

def guided_mutate(key_bytes, learner):
    """Mutation guided by position learning"""
    key_array = bytearray(key_bytes)
    
    if len(learner.successful_patterns) > 10:
        hot_bits = learner.get_hot_bits(12)
        pairs = learner.get_correlated_pairs(3)
        num_mutations = random.randint(1, 5)
        
        bits_to_flip = []
        
        # Use correlated pairs
        if pairs and random.random() < 0.4:
            pair = random.choice(pairs)
            bits_to_flip.extend(pair)
        
        # Use hot bits
        for _ in range(num_mutations):
            if random.random() < 0.75 and hot_bits:
                bit_pos = random.choice(hot_bits)
            else:
                bit_pos = random.randint(0, 255)
            bits_to_flip.append(bit_pos)
        
        for bit_pos in bits_to_flip:
            byte_idx = bit_pos // 8
            bit_idx = bit_pos % 8
            if byte_idx < 32:
                key_array[byte_idx] ^= (1 << bit_idx)
    else:
        # Random exploration
        num_mutations = random.randint(1, 4)
        for _ in range(num_mutations):
            bit_pos = random.randint(0, 255)
            byte_idx = bit_pos // 8
            bit_idx = bit_pos % 8
            key_array[byte_idx] ^= (1 << bit_idx)
    
    return bytes(key_array)

def run_ga_attack(hash_bits, max_evals=200000):
    """Run guided GA attack on truncated hash"""
    true_key = random.randbytes(32)
    target = truncated_hash(true_key, hash_bits)
    if target is None:
        return None, 0, False
    
    learner = PositionLearner()
    
    # Initialize
    pop = []
    for _ in range(200):
        k = random.randbytes(32)
        h = truncated_hash(k, hash_bits)
        if h is not None:
            d = hamming(h, target, hash_bits)
            pop.append({'k': k, 'h': h, 'd': d})
    
    pop.sort(key=lambda x: x['d'])
    best = pop[0].copy()
    evals = 200
    
    while evals < max_evals and best['d'] > 0:
        elite = sorted(pop, key=lambda x: x['d'])[:30]
        new_pop = []
        
        for _ in range(200):
            parent = random.choice(elite)
            child_k = guided_mutate(parent['k'], learner)
            child_h = truncated_hash(child_k, hash_bits)
            
            if child_h is not None:
                child_d = hamming(child_h, target, hash_bits)
                evals += 1
                
                if child_d < parent['d']:
                    learner.learn(parent['k'], child_k, parent['d'] - child_d)
                
                new_pop.append({'k': child_k, 'h': child_h, 'd': child_d})
        
        if new_pop:
            pop = new_pop
            current = min(pop, key=lambda x: x['d'])
            if current['d'] < best['d']:
                best = current.copy()
    
    return evals, len(learner.successful_patterns), best['d'] == 0

results = []

for hash_bits in [16, 20, 24, 28, 32, 36, 40]:
    print(f"\n{'='*70}")
    print(f"TESTING {hash_bits}-bit hash")
    print(f"{'='*70}")
    
    brute_force = 2 ** hash_bits
    max_evals = min(500000, brute_force * 2)
    
    print(f"Brute force: 2^{hash_bits} = {brute_force:,}")
    print(f"Max evals: {max_evals:,}")
    
    successes = 0
    eval_counts = []
    
    for run in range(5):
        start = time.time()
        evals, patterns, found = run_ga_attack(hash_bits, max_evals)
        elapsed = time.time() - start
        
        if found:
            successes += 1
            eval_counts.append(evals)
            speedup = brute_force / evals
            print(f"  Run {run+1}: FOUND in {evals:,} evals ({elapsed:.1f}s), patterns={patterns}, speedup={speedup:.1f}x")
        else:
            print(f"  Run {run+1}: FAILED after {evals:,} evals ({elapsed:.1f}s), patterns={patterns}")
    
    if successes > 0:
        avg_evals = sum(eval_counts) / len(eval_counts)
        speedup = brute_force / avg_evals
        results.append({
            'bits': hash_bits,
            'successes': successes,
            'avg_evals': avg_evals,
            'brute_force': brute_force,
            'speedup': speedup
        })
    else:
        results.append({
            'bits': hash_bits,
            'successes': 0,
            'avg_evals': None,
            'brute_force': brute_force,
            'speedup': None
        })

print("\n" + "=" * 70)
print("SCALING RESULTS")
print("=" * 70)
print(f"\n{'Bits':>6} | {'Success':>8} | {'Avg Evals':>14} | {'Brute Force':>16} | {'Speedup':>12}")
print("-" * 75)

for r in results:
    if r['speedup']:
        print(f"{r['bits']:>6} | {r['successes']:>8}/5 | {r['avg_evals']:>14,.0f} | {r['brute_force']:>16,} | {r['speedup']:>12,.1f}x")
    else:
        print(f"{r['bits']:>6} | {r['successes']:>8}/5 | {'FAILED':>14} | {r['brute_force']:>16,} | {'N/A':>12}")

# Analyze scaling
print("\n" + "=" * 70)
print("SCALING ANALYSIS")
print("=" * 70)

successful = [r for r in results if r['speedup']]
if len(successful) >= 2:
    for i in range(1, len(successful)):
        prev = successful[i-1]
        curr = successful[i]
        bits_increase = curr['bits'] - prev['bits']
        speedup_ratio = curr['speedup'] / prev['speedup']
        print(f"{prev['bits']}→{curr['bits']} bits: speedup ratio = {speedup_ratio:.2f}")
    
    first = successful[0]
    last = successful[-1]
    if last['speedup'] >= first['speedup'] * 0.1:
        print("\n✓ SPEEDUP SCALES - Learning maintains advantage!")
        print(f"  From {first['bits']}-bit ({first['speedup']:.1f}x) to {last['bits']}-bit ({last['speedup']:.1f}x)")
    else:
        print("\n⚠ SPEEDUP DEGRADES significantly at larger hash sizes")
