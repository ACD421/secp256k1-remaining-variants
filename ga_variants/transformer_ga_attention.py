#!/usr/bin/env python3
"""
Bitcoin Transformer GA - Learn bit-to-bit attention between private key and hash160
Track how each of 256 private key bits affects each of 160 hash bits

Bit indexing convention:
- Private key bits: 0-255 where 0 is MSB (most significant bit)
- Hash160 bits: 0-159 where 0 is MSB
- Actual bit position for operations: 255 - bit_index
"""

import time
import hashlib
import numpy as np
import random
from typing import List, Tuple, Dict, Optional
from dataclasses import dataclass
import struct

try:
    from ecdsa import SECP256k1, SigningKey
    from Crypto.Hash import RIPEMD160
except ImportError:
    print("Installing required packages...")
    import subprocess
    import sys
    subprocess.check_call([sys.executable, "-m", "pip", "install", "numpy", "ecdsa", "pycryptodome"])
    from ecdsa import SECP256k1, SigningKey
    from Crypto.Hash import RIPEMD160

@dataclass
class TransformerGAConfig:
    """Configuration for transformer-like GA"""
    POPULATION_SIZE: int = 5000
    ELITE_SIZE: int = 100
    MAX_ROUNDS: int = 100
    
    # Attention learning
    ATTENTION_LEARNING_RATE: float = 0.01
    ATTENTION_DECAY: float = 0.999
    ATTENTION_TEMPERATURE: float = 0.1
    
    # Bit mutation strategy
    MAX_FLIP_BITS: int = 8  # Max bits to flip at once
    GUIDED_MUTATION_RATE: float = 0.8  # 80% use attention, 20% explore
    
    # Evolution parameters
    ROUNDS_BETWEEN_DECAY: int = 5  # Apply attention decay every N rounds


class BitAttentionMatrix:
    """Transformer-like attention matrix: private_key_bits -> hash160_bits"""
    
    def __init__(self, learning_rate: float = 0.01, decay: float = 0.999, temperature: float = 0.1):
        # 256 private key bits -> 160 hash bits
        self.attention = np.zeros((256, 160), dtype=np.float32)
        self.impact_counts = np.zeros((256, 160), dtype=np.int32)
        self.generation = 0
        
        # Learning parameters
        self.ATTENTION_LEARNING_RATE = learning_rate
        self.ATTENTION_DECAY = decay
        self.ATTENTION_TEMPERATURE = temperature
        
        # Track bit importance
        self.privkey_bit_importance = np.zeros(256, dtype=np.float32)
        self.hash_bit_difficulty = np.ones(160, dtype=np.float32)  # Some hash bits harder to match
        
        # Memory of successful patterns
        self.successful_flips = []  # List of (privkey_bits_flipped, hash_bits_improved)
        
    def update_attention(self, privkey_before: bytes, privkey_after: bytes, 
                        hash_before: bytes, hash_after: bytes, target_hash: bytes):
        """Update attention based on which privkey bits affected which hash bits"""
        # Find which bits changed
        privkey_diff = int.from_bytes(privkey_before, 'big') ^ int.from_bytes(privkey_after, 'big')
        privkey_bits_changed = []
        for i in range(256):
            bit_position = 255 - i
            if privkey_diff & (1 << bit_position):
                privkey_bits_changed.append(i)
        
        if not privkey_bits_changed:
            return
        
        # Find which hash bits improved (got closer to target)
        hash_bits_improved = []
        hash_bits_worsened = []
        
        for i in range(160):
            byte_idx = i // 8
            bit_idx = 7 - (i % 8)
            
            before_matches = ((hash_before[byte_idx] >> bit_idx) & 1) == ((target_hash[byte_idx] >> bit_idx) & 1)
            after_matches = ((hash_after[byte_idx] >> bit_idx) & 1) == ((target_hash[byte_idx] >> bit_idx) & 1)
            
            if not before_matches and after_matches:
                hash_bits_improved.append(i)
            elif before_matches and not after_matches:
                hash_bits_worsened.append(i)
        
        # Update attention weights
        improvement_factor = len(hash_bits_improved) - len(hash_bits_worsened)
        
        if improvement_factor > 0:
            # Positive attention for improvements
            for pk_bit in privkey_bits_changed:
                for h_bit in hash_bits_improved:
                    self.attention[pk_bit, h_bit] += self.ATTENTION_LEARNING_RATE * improvement_factor
                    self.impact_counts[pk_bit, h_bit] += 1
                
                # Update private key bit importance
                self.privkey_bit_importance[pk_bit] += 0.1 * improvement_factor
            
            # Remember successful pattern
            self.successful_flips.append((privkey_bits_changed, hash_bits_improved))
            if len(self.successful_flips) > 1000:
                self.successful_flips.pop(0)
        
        elif improvement_factor < 0:
            # Negative attention for making things worse
            for pk_bit in privkey_bits_changed:
                for h_bit in hash_bits_worsened:
                    self.attention[pk_bit, h_bit] -= self.ATTENTION_LEARNING_RATE * abs(improvement_factor)
        
        # Update hash bit difficulty (bits that rarely improve are harder)
        for h_bit in range(160):
            if h_bit in hash_bits_improved:
                self.hash_bit_difficulty[h_bit] *= 0.95  # Easier
            else:
                self.hash_bit_difficulty[h_bit] *= 1.001  # Slightly harder
        
        self.generation += 1
    
    def get_attention_weights(self, target_hash_bits_needed: List[int]) -> np.ndarray:
        """Get which private key bits most likely affect the hash bits we need to fix"""
        weights = np.zeros(256)
        
        for hash_bit in target_hash_bits_needed:
            # Add attention weights for this hash bit
            weights += self.attention[:, hash_bit] * self.hash_bit_difficulty[hash_bit]
        
        # Softmax with temperature
        weights = weights - np.max(weights)  # Numerical stability
        weights = np.exp(weights / self.ATTENTION_TEMPERATURE)
        if np.sum(weights) > 0:
            weights = weights / np.sum(weights)
        else:
            # Uniform distribution if all weights are 0
            weights = np.ones(256) / 256
        
        return weights
    
    def get_top_impactful_bits(self, n: int = 20) -> List[int]:
        """Get the most impactful private key bits overall"""
        total_impact = np.sum(np.abs(self.attention), axis=1) + self.privkey_bit_importance
        return np.argsort(total_impact)[-n:].tolist()
    
    def decay_attention(self):
        """Apply decay to prevent overfitting"""
        self.attention *= self.ATTENTION_DECAY
        self.privkey_bit_importance *= self.ATTENTION_DECAY


class BitcoinTransformerGA:
    """GA with transformer-like bit attention for Bitcoin keys"""
    
    def __init__(self, config: TransformerGAConfig):
        self.config = config
        self.attention_matrix = BitAttentionMatrix(
            learning_rate=config.ATTENTION_LEARNING_RATE,
            decay=config.ATTENTION_DECAY,
            temperature=config.ATTENTION_TEMPERATURE
        )
        
        # Bitcoin specific
        self.curve = SECP256k1
        self.curve_order = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
        
        # Verify curve order is valid
        if self.curve_order <= 0:
            raise ValueError("Invalid curve order")
        
        # Population tracking
        self.population = []
        self.scores = []
        self.hash160s = []
        self.seen_keys = set()
        
        # Best tracking
        self.best_key = None
        self.best_score = 160
        self.best_hash = None
        
        # Stats
        self.evaluations = 0
        self.improvements = 0
        
        print("🧠 Bitcoin Transformer GA initialized")
        print("   Learning bit attention: 256 privkey bits -> 160 hash bits")
    
    def privkey_to_hash160(self, privkey: bytes) -> bytes:
        """Convert private key to hash160"""
        # Get public key
        privkey_int = int.from_bytes(privkey, 'big')
        if privkey_int == 0 or privkey_int >= self.curve_order:
            privkey_int = (privkey_int % (self.curve_order - 1)) + 1
            privkey = privkey_int.to_bytes(32, 'big')
        
        sk = SigningKey.from_string(privkey, curve=self.curve)
        vk = sk.verifying_key
        
        # Get compressed public key
        point = vk.pubkey.point
        x = point.x()
        y = point.y()
        prefix = 0x02 if (y % 2 == 0) else 0x03
        pubkey = bytes([prefix]) + x.to_bytes(32, 'big')
        
        # Hash160
        sha256_hash = hashlib.sha256(pubkey).digest()
        h = RIPEMD160.new()
        h.update(sha256_hash)
        return h.digest()
    
    def hamming_distance(self, h1: bytes, h2: bytes) -> int:
        """Bit-level Hamming distance"""
        return sum(bin(a ^ b).count('1') for a, b in zip(h1, h2))
    
    def get_mismatched_bits(self, hash160: bytes, target: bytes) -> List[int]:
        """Get which hash bits don't match target"""
        mismatched = []
        for i in range(160):
            byte_idx = i // 8
            bit_idx = 7 - (i % 8)
            
            hash_bit = (hash160[byte_idx] >> bit_idx) & 1
            target_bit = (target[byte_idx] >> bit_idx) & 1
            
            if hash_bit != target_bit:
                mismatched.append(i)
        
        return mismatched
    
    def flip_bits_safe(self, value: int, bit_indices: List[int]) -> int:
        """Safely flip bits in a large integer"""
        for bit_idx in bit_indices:
            # bit_idx is 0-255 where 0 is MSB
            bit_position = 255 - int(bit_idx)
            value ^= (1 << bit_position)
        return value
    
    def attention_guided_mutation(self, privkey: bytes, target_hash: bytes) -> bytes:
        """Use attention matrix to guide mutations"""
        hash160 = self.privkey_to_hash160(privkey)
        mismatched_bits = self.get_mismatched_bits(hash160, target_hash)
        
        if not mismatched_bits:
            return privkey  # Already perfect
        
        # Get attention weights for bits we need to fix
        attention_weights = self.attention_matrix.get_attention_weights(mismatched_bits[:20])  # Focus on worst 20
        
        # Choose bits to flip based on attention
        num_flips = min(self.config.MAX_FLIP_BITS, max(1, len(mismatched_bits) // 20))
        
        # Sample bits weighted by attention
        try:
            bit_indices = np.random.choice(256, size=num_flips, replace=False, p=attention_weights)
        except ValueError:
            # Fallback to uniform sampling if weights are invalid
            bit_indices = np.random.choice(256, size=num_flips, replace=False)
        
        # Flip the bits using safe method
        privkey_int = int.from_bytes(privkey, 'big')
        privkey_int = self.flip_bits_safe(privkey_int, bit_indices)
        
        # Ensure within valid range
        if privkey_int <= 0 or privkey_int >= self.curve_order:
            privkey_int = (privkey_int % (self.curve_order - 1)) + 1
        
        return privkey_int.to_bytes(32, 'big')
    
    def exploratory_mutation(self, privkey: bytes) -> bytes:
        """Random exploration"""
        privkey_int = int.from_bytes(privkey, 'big')
        
        # Flip random bits
        num_flips = random.randint(1, self.config.MAX_FLIP_BITS)
        bit_positions = np.random.choice(256, size=num_flips, replace=False)
        
        # Use safe bit flipping
        privkey_int = self.flip_bits_safe(privkey_int, bit_positions)
        
        # Ensure within valid range
        if privkey_int <= 0 or privkey_int >= self.curve_order:
            privkey_int = (privkey_int % (self.curve_order - 1)) + 1
        
        return privkey_int.to_bytes(32, 'big')
    
    def pattern_based_mutation(self, privkey: bytes) -> bytes:
        """Use successful patterns from memory"""
        if not self.attention_matrix.successful_flips:
            return self.exploratory_mutation(privkey)
        
        # Pick a recent successful pattern
        pattern_idx = -min(10, len(self.attention_matrix.successful_flips))
        privkey_bits, _ = self.attention_matrix.successful_flips[pattern_idx]
        
        # Apply similar bit flips
        privkey_int = int.from_bytes(privkey, 'big')
        bits_to_flip = []
        for bit_idx in privkey_bits[:self.config.MAX_FLIP_BITS]:
            if random.random() < 0.8:  # 80% chance to use each bit
                bits_to_flip.append(bit_idx)
        
        if bits_to_flip:
            privkey_int = self.flip_bits_safe(privkey_int, bits_to_flip)
        
        # Ensure within valid range
        if privkey_int <= 0 or privkey_int >= self.curve_order:
            privkey_int = (privkey_int % (self.curve_order - 1)) + 1
        
        return privkey_int.to_bytes(32, 'big')
    
    def evaluate_and_learn(self, privkey: bytes, target_hash: bytes) -> Tuple[int, bytes]:
        """Evaluate key and update attention if improved"""
        self.evaluations += 1
        
        # Compute hash160
        hash160 = self.privkey_to_hash160(privkey)
        score = self.hamming_distance(hash160, target_hash)
        
        # Update best
        if score < self.best_score:
            # Learn from improvement
            if self.best_key is not None:
                self.attention_matrix.update_attention(
                    self.best_key, privkey,
                    self.best_hash, hash160,
                    target_hash
                )
            
            self.best_score = score
            self.best_key = privkey
            self.best_hash = hash160
            self.improvements += 1
            
            print(f"⭐ New best: {score} bits (improvement #{self.improvements})")
        
        return score, hash160
    
    def initialize_population(self, target_hash: bytes):
        """Initialize with diverse keys"""
        print("Initializing population...")
        
        while len(self.population) < self.config.POPULATION_SIZE:
            # Generate random key (using Python's random for large integers)
            privkey_int = random.randint(1, self.curve_order - 1)
            privkey = privkey_int.to_bytes(32, 'big')
            
            if privkey not in self.seen_keys:
                score, hash160 = self.evaluate_and_learn(privkey, target_hash)
                self.population.append(privkey)
                self.scores.append(score)
                self.hash160s.append(hash160)
                self.seen_keys.add(privkey)
        
        print(f"Initial best: {self.best_score} bits")
    
    def evolve_population(self, target_hash: bytes):
        """Evolve using attention-guided mutations"""
        new_population = []
        new_scores = []
        new_hash160s = []
        
        # Sort by score
        sorted_indices = np.argsort(self.scores)
        
        # Keep elite
        for i in sorted_indices[:self.config.ELITE_SIZE]:
            new_population.append(self.population[i])
            new_scores.append(self.scores[i])
            new_hash160s.append(self.hash160s[i])
        
        # Generate new individuals
        while len(new_population) < self.config.POPULATION_SIZE:
            # Pick parent from top half
            if len(sorted_indices) > 0:
                parent_idx = sorted_indices[random.randint(0, max(0, len(sorted_indices) // 2 - 1))]
            else:
                parent_idx = 0
            parent = self.population[parent_idx]
            parent_hash = self.hash160s[parent_idx]
            parent_hash = self.hash160s[parent_idx]
            
            # Mutate
            if random.random() < self.config.GUIDED_MUTATION_RATE:
                # Attention-guided mutation
                child = self.attention_guided_mutation(parent, target_hash)
            elif random.random() < 0.5:
                # Pattern-based mutation
                child = self.pattern_based_mutation(parent)
            else:
                # Random exploration
                child = self.exploratory_mutation(parent)
            
            if child not in self.seen_keys:
                # Learn from mutation
                child_score, child_hash = self.evaluate_and_learn(child, target_hash)
                
                # Update attention based on parent->child transition
                if child_score < self.scores[parent_idx]:
                    self.attention_matrix.update_attention(
                        parent, child,
                        parent_hash, child_hash,
                        target_hash
                    )
                
                new_population.append(child)
                new_scores.append(child_score)
                new_hash160s.append(child_hash)
                self.seen_keys.add(child)
        
        self.population = new_population
        self.scores = new_scores
        self.hash160s = new_hash160s
    
    def get_attention_report(self) -> Dict:
        """Get attention matrix insights"""
        attention = self.attention_matrix.attention
        
        # Find strongest connections
        top_connections = []
        flat_indices = np.argsort(np.abs(attention).ravel())[-20:]
        for idx in flat_indices:
            pk_bit = idx // 160
            h_bit = idx % 160
            strength = attention[pk_bit, h_bit]
            if abs(strength) > 0.001:
                top_connections.append({
                    'privkey_bit': int(pk_bit),
                    'hash_bit': int(h_bit),
                    'strength': float(strength),
                    'impact_count': int(self.attention_matrix.impact_counts[pk_bit, h_bit])
                })
        
        return {
            'top_connections': sorted(top_connections, key=lambda x: abs(x['strength']), reverse=True),
            'most_impactful_privkey_bits': self.attention_matrix.get_top_impactful_bits(10),
            'hardest_hash_bits': np.argsort(self.attention_matrix.hash_bit_difficulty)[-10:].tolist(),
            'successful_patterns': len(self.attention_matrix.successful_flips),
            'total_attention_updates': int(self.attention_matrix.generation)
        }
    
    def run(self, target_hash_hex: str) -> Dict:
        """Run the transformer GA"""
        start_time = time.time()
        
        # Parse target
        target_hash = bytes.fromhex(target_hash_hex.replace('0x', ''))
        if len(target_hash) != 20:
            raise ValueError("Target must be 20 bytes (hash160)")
        
        # Initialize
        self.initialize_population(target_hash)
        
        # Evolution loop
        for round_num in range(self.config.MAX_ROUNDS):
            # Evolve
            self.evolve_population(target_hash)
            
            # Decay attention to prevent overfitting
            if round_num % self.config.ROUNDS_BETWEEN_DECAY == 0:
                self.attention_matrix.decay_attention()
            
            # Progress report
            if round_num % 10 == 0:
                elapsed = time.time() - start_time
                mean_score = np.mean(self.scores)
                print(f"Round {round_num}: Best={self.best_score}, Mean={mean_score:.1f}, "
                      f"Evals={self.evaluations}, Speed={self.evaluations/elapsed:.0f}/s")
                
                # Show attention insights
                if round_num % 20 == 0 and round_num > 0:
                    report = self.get_attention_report()
                    print(f"  Top privkey bits: {report['most_impactful_privkey_bits'][:5]}")
                    print(f"  Successful patterns learned: {report['successful_patterns']}")
            
            # Early termination
            if self.best_score == 0:
                print("🎯 EXACT MATCH FOUND!")
                break
        
        # Final results
        elapsed_time = time.time() - start_time
        attention_report = self.get_attention_report()
        
        return {
            'target_hash': target_hash_hex,
            'best_score': self.best_score,
            'best_key_hex': self.best_key.hex() if self.best_key else None,
            'best_key_int': int.from_bytes(self.best_key, 'big') if self.best_key else None,
            'total_evaluations': self.evaluations,
            'improvements': self.improvements,
            'total_time': elapsed_time,
            'evaluations_per_second': self.evaluations / elapsed_time,
            'attention_insights': attention_report,
            'final_mean_score': np.mean(self.scores)
        }


def test_transformer_ga():
    """Test the transformer GA on Bitcoin"""
    print("🧠 BITCOIN TRANSFORMER GA TEST")
    print("="*70)
    print("Learning bit-to-bit attention: privkey[256] -> hash160[160]")
    print("="*70)
    
    # Generate test target
    max_order = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364140
    target_privkey = random.randint(1, max_order)
    target_privkey_bytes = target_privkey.to_bytes(32, 'big')
    
    # Get target hash
    ga = BitcoinTransformerGA(TransformerGAConfig())
    target_hash = ga.privkey_to_hash160(target_privkey_bytes)
    
    print(f"Target hash160: {target_hash.hex()}")
    print(f"True privkey: 0x{target_privkey:064x}")
    print()
    
    # Run GA
    results = ga.run(target_hash.hex())
    
    print(f"\n{'='*70}")
    print("RESULTS:")
    print(f"  Best score: {results['best_score']} bits")
    print(f"  Best key: 0x{results['best_key_int']:064x}")
    print(f"  Evaluations: {results['total_evaluations']:,}")
    print(f"  Time: {results['total_time']:.1f}s")
    print(f"  Speed: {results['evaluations_per_second']:,.0f} evals/s")
    
    print(f"\n🧠 ATTENTION INSIGHTS:")
    insights = results['attention_insights']
    print(f"  Most impactful privkey bits: {insights['most_impactful_privkey_bits']}")
    print(f"  Hardest hash bits to match: {insights['hardest_hash_bits']}")
    print(f"  Successful patterns learned: {insights['successful_patterns']}")
    
    if insights['top_connections']:
        print(f"\n  Top bit connections (privkey->hash):")
        for conn in insights['top_connections'][:5]:
            print(f"    Bit {conn['privkey_bit']} -> Bit {conn['hash_bit']}: "
                  f"strength={conn['strength']:.3f}, seen {conn['impact_count']} times")
    
    # Check how close we got
    if results['best_key_hex']:
        best_key_bytes = bytes.fromhex(results['best_key_hex'])
        best_key_int = int.from_bytes(best_key_bytes, 'big')
        key_xor = best_key_int ^ target_privkey
        key_distance = 0
        while key_xor:
            key_distance += 1
            key_xor &= key_xor - 1  # Brian Kernighan's algorithm
        print(f"\n📏 Distance to true key: {key_distance} bits (need 2^{key_distance} to find)")
    
    return results


if __name__ == "__main__":
    results = test_transformer_ga()
    print("\n🧠 TRANSFORMER GA COMPLETE!")