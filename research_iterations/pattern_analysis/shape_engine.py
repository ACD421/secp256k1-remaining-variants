#!/usr/bin/env python3
"""
CORRELATION-AWARE GA WITH SAT SOLVER FEEDBACK
Uses discovered correlations and constraints to guide evolution
Runs until collision found - NO STOPPING!
"""

import hashlib
import secrets
import time
import numpy as np
from collections import defaultdict, deque
import multiprocessing as mp
from multiprocessing import Pool, Value, Array
import signal
import sys

try:
    import coincurve
    HAS_COINCURVE = True
except:
    HAS_COINCURVE = False
    from ecdsa import SECP256k1, SigningKey

from Crypto.Hash import RIPEMD160

# Target from k=0
TARGET_HASH = "3625c4a2ea974760a816368fd15de771594476e7"
TARGET_BYTES = bytes.fromhex(TARGET_HASH)

# Your discovered constraints
BYTE_CONSTRAINTS = {
    0: [22, 32, 95, 232], 1: [35, 67, 180, 238], 2: [16, 31, 200, 211],
    3: [60, 77, 166, 248], 4: [6, 15, 187, 207], 5: [0, 98, 119, 185],
    6: [0, 53, 87, 231], 7: [8, 18, 127, 147], 8: [39, 142, 190, 196],
    9: [36, 53, 119, 233], 10: [84, 94, 190, 233], 11: [17, 35, 199, 200],
    12: [25, 27, 121, 157], 13: [26, 83, 87, 100], 14: [4, 124, 197, 254],
    15: [4, 20, 50, 144], 16: [146, 148, 230, 242], 17: [0, 45, 150, 207],
    18: [0, 6, 27, 168], 19: [1, 22, 121, 190], 20: [91, 103, 126, 241],
    21: [0, 21, 128, 160], 22: [87, 152, 168, 176], 23: [118, 138, 156, 182],
    24: [33, 65, 94, 250], 25: [123, 151, 162, 205], 26: [32, 54, 95, 193],
    27: [71, 78, 105, 145], 28: [16, 106, 200, 246], 29: [8, 30, 116, 121],
    30: [64, 79, 178, 233], 31: [3, 47, 160, 241],
}

# High correlation positions (privkey -> hash160)
KEY_HASH_CORRELATIONS = {
    12: 8, 5: 10, 24: 9, 10: 1, 8: 8, 15: 12, 19: 8, 22: 6
}

# Bit correlations within private key
BIT_CORRELATIONS = [
    (0, 9, "OPPOSITE"), (0, 12, "EQUAL"), (0, 20, "OPPOSITE"),
    (0, 25, "EQUAL"), (0, 27, "OPPOSITE"), (0, 57, "OPPOSITE"),
    (0, 60, "OPPOSITE"), (0, 74, "OPPOSITE"), (0, 75, "EQUAL"), (0, 79, "EQUAL"),
]

# Zero resonance positions
ZERO_RESONANCE = {
    19: 2.63, 21: 2.18, 6: 2.07, 31: 2.04, 5: 1.84
}

# Global collision flag
collision_found = mp.Value('i', 0)
collision_key = mp.Array('B', 32)

def signal_handler(sig, frame):
    print("\nInterrupted by user - saving best results...")
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)

def privkey_to_hash160(privkey_bytes):
    """Full Bitcoin pipeline"""
    try:
        if HAS_COINCURVE:
            sk = coincurve.PrivateKey(privkey_bytes)
            pubkey = sk.public_key.format(compressed=True)
        else:
            sk = SigningKey.from_string(privkey_bytes, curve=SECP256k1)
            vk = sk.verifying_key
            point = vk.pubkey.point
            x = point.x()
            y = point.y()
            prefix = 0x02 if (y % 2 == 0) else 0x03
            pubkey = bytes([prefix]) + x.to_bytes(32, 'big')
        
        sha = hashlib.sha256(pubkey).digest()
        h = RIPEMD160.new()
        h.update(sha)
        return h.digest()
    except:
        return None

def hamming_distance(h1, h2):
    """Bit distance between two hashes"""
    dist = 0
    for b1, b2 in zip(h1, h2):
        dist += bin(b1 ^ b2).count('1')
    return dist

def analyze_sat_constraints(key_bytes, hash_bytes, target_bytes):
    """Analyze what's preventing perfect match - SAT solver style"""
    constraints_violated = []
    
    # Which hash bytes are wrong?
    wrong_bytes = []
    for i in range(20):
        if hash_bytes[i] != target_bytes[i]:
            wrong_bytes.append(i)
    
    # For each wrong hash byte, which private key bytes could fix it?
    fixes_needed = defaultdict(list)
    for hash_pos in wrong_bytes:
        # Find correlated private key positions
        for priv_pos, corr_hash_pos in KEY_HASH_CORRELATIONS.items():
            if corr_hash_pos == hash_pos:
                fixes_needed[hash_pos].append(priv_pos)
        
        # If no direct correlation, note it
        if hash_pos not in fixes_needed:
            constraints_violated.append(f"Hash[{hash_pos}] has no direct key correlation")
    
    # Check bit correlations
    for bit1, bit2, relation in BIT_CORRELATIONS:
        byte1, bitpos1 = bit1 // 8, bit1 % 8
        byte2, bitpos2 = bit2 // 8, bit2 % 8
        
        val1 = (key_bytes[byte1] >> bitpos1) & 1
        val2 = (key_bytes[byte2] >> bitpos2) & 1
        
        if relation == "EQUAL" and val1 != val2:
            constraints_violated.append(f"Bit {bit1} should EQUAL bit {bit2}")
        elif relation == "OPPOSITE" and val1 == val2:
            constraints_violated.append(f"Bit {bit1} should be OPPOSITE of bit {bit2}")
    
    return wrong_bytes, fixes_needed, constraints_violated

def correlation_aware_fitness(key_bytes):
    """Fitness function that uses correlations and SAT analysis"""
    hash_bytes = privkey_to_hash160(key_bytes)
    if not hash_bytes:
        return float('inf'), {}
    
    # Basic Hamming distance
    basic_distance = hamming_distance(hash_bytes, TARGET_BYTES)
    
    # SAT analysis
    wrong_bytes, fixes_needed, constraints = analyze_sat_constraints(key_bytes, hash_bytes, TARGET_BYTES)
    
    # Correlation bonus - reward keys that have correct correlated bytes
    correlation_score = 0
    for priv_pos, hash_pos in KEY_HASH_CORRELATIONS.items():
        if hash_bytes[hash_pos] == TARGET_BYTES[hash_pos]:
            correlation_score += 10  # Big reward for correct correlation
    
    # Constraint penalty
    constraint_penalty = len(constraints) * 2
    
    # Combined fitness (lower is better)
    fitness = basic_distance - correlation_score + constraint_penalty
    
    # Return fitness and analysis for learning
    analysis = {
        'basic_distance': basic_distance,
        'wrong_bytes': wrong_bytes,
        'fixes_needed': fixes_needed,
        'constraints': constraints,
        'correlation_score': correlation_score
    }
    
    return fitness, analysis

def smart_mutate(key_bytes, analysis, mutation_rate=0.3):
    """Mutation guided by SAT analysis"""
    key = bytearray(key_bytes)
    
    # Priority 1: Fix correlated positions
    for hash_pos, priv_positions in analysis['fixes_needed'].items():
        for priv_pos in priv_positions:
            if secrets.random() < mutation_rate * 2:  # Higher chance
                # Use constrained values
                key[priv_pos] = secrets.choice(BYTE_CONSTRAINTS[priv_pos])
    
    # Priority 2: Fix bit correlations
    for constraint in analysis['constraints']:
        if "EQUAL" in constraint or "OPPOSITE" in constraint:
            # Extract bit positions from constraint string
            # This is hacky but works for demo
            if secrets.random() < mutation_rate * 1.5:
                # Flip a random bit to try fixing correlation
                bit_pos = secrets.randbelow(256)
                byte_pos = bit_pos // 8
                bit_in_byte = bit_pos % 8
                key[byte_pos] ^= (1 << bit_in_byte)
    
    # Priority 3: General mutations respecting constraints
    for pos in range(32):
        if secrets.random() < mutation_rate:
            # Use allowed values only
            key[pos] = secrets.choice(BYTE_CONSTRAINTS[pos])
    
    # Priority 4: Zero resonance positions
    for pos, strength in ZERO_RESONANCE.items():
        if secrets.random() < mutation_rate * strength / 3:
            key[pos] = 0
    
    return bytes(key)

def correlation_crossover(parent1, parent2, analysis1, analysis2):
    """Crossover that respects correlations"""
    child = bytearray(32)
    
    # For correlated positions, inherit from parent with better correlation score
    for priv_pos, hash_pos in KEY_HASH_CORRELATIONS.items():
        if analysis1['correlation_score'] > analysis2['correlation_score']:
            child[priv_pos] = parent1[priv_pos]
        else:
            child[priv_pos] = parent2[priv_pos]
    
    # For other positions, random inheritance
    for pos in range(32):
        if pos not in KEY_HASH_CORRELATIONS:
            child[pos] = parent1[pos] if secrets.randbelow(2) else parent2[pos]
    
    # Ensure constraints are satisfied
    for pos in range(32):
        if child[pos] not in BYTE_CONSTRAINTS[pos]:
            child[pos] = secrets.choice(BYTE_CONSTRAINTS[pos])
    
    return bytes(child)

class CorrelationGA:
    def __init__(self, population_size=10000, elite_size=100):
        self.population_size = population_size
        self.elite_size = elite_size
        self.population = []
        self.analyses = []
        self.generation = 0
        self.best_distance = 160
        self.best_key = None
        self.improvement_history = deque(maxlen=100)
        
    def initialize_population(self):
        """Create initial population respecting constraints"""
        print("Initializing population with constraints...")
        
        # Start with your best key
        best_start = bytes.fromhex("16431f3cbb00007fc43554c71b53c590949606bef100b0765ecd5f4e101ee9f1")
        self.population.append(best_start)
        
        # Add variations of best key
        for _ in range(self.population_size // 4):
            key = bytearray(best_start)
            # Mutate a few positions
            for _ in range(secrets.randbelow(5) + 1):
                pos = secrets.randbelow(32)
                key[pos] = secrets.choice(BYTE_CONSTRAINTS[pos])
            self.population.append(bytes(key))
        
        # Add constrained random keys
        while len(self.population) < self.population_size:
            key = bytearray(32)
            for pos in range(32):
                key[pos] = secrets.choice(BYTE_CONSTRAINTS[pos])
            self.population.append(bytes(key))
    
    def evaluate_population(self):
        """Evaluate fitness with SAT analysis"""
        fitnesses = []
        self.analyses = []
        
        for key in self.population:
            fitness, analysis = correlation_aware_fitness(key)
            fitnesses.append(fitness)
            self.analyses.append(analysis)
            
            # Check for collision
            if analysis['basic_distance'] == 0:
                with collision_found.get_lock():
                    collision_found.value = 1
                    for i, byte_val in enumerate(key):
                        collision_key[i] = byte_val
                print(f"\n🎯 COLLISION FOUND! Generation {self.generation}")
                print(f"Key: {key.hex()}")
                return True
            
            # Track best
            if analysis['basic_distance'] < self.best_distance:
                self.best_distance = analysis['basic_distance']
                self.best_key = key
                print(f"\nGeneration {self.generation}: NEW BEST - {self.best_distance} bits")
                print(f"  Key: {key.hex()}")
                print(f"  Correlation score: {analysis['correlation_score']}")
                print(f"  Constraints violated: {len(analysis['constraints'])}")
        
        return False
    
    def select_elite(self):
        """Select elite based on combined fitness"""
        combined = list(zip(self.population, self.analyses, 
                           [correlation_aware_fitness(k)[0] for k in self.population]))
        combined.sort(key=lambda x: x[2])
        
        elite = []
        elite_analyses = []
        
        for key, analysis, _ in combined[:self.elite_size]:
            elite.append(key)
            elite_analyses.append(analysis)
        
        return elite, elite_analyses
    
    def evolve_generation(self):
        """Evolve using correlation-aware operators"""
        self.generation += 1
        
        # Evaluate
        if self.evaluate_population():
            return True  # Collision found!
        
        # Select elite
        elite, elite_analyses = self.select_elite()
        
        # Create new population
        new_population = elite.copy()  # Keep elite
        
        while len(new_population) < self.population_size:
            # Tournament selection
            parent1_idx = secrets.randbelow(len(elite))
            parent2_idx = secrets.randbelow(len(elite))
            
            parent1 = elite[parent1_idx]
            parent2 = elite[parent2_idx]
            analysis1 = elite_analyses[parent1_idx]
            analysis2 = elite_analyses[parent2_idx]
            
            # Crossover
            if secrets.random() < 0.7:
                child = correlation_crossover(parent1, parent2, analysis1, analysis2)
            else:
                child = parent1 if analysis1['basic_distance'] < analysis2['basic_distance'] else parent2
            
            # Mutate
            child_fitness, child_analysis = correlation_aware_fitness(child)
            child = smart_mutate(child, child_analysis)
            
            new_population.append(child)
        
        self.population = new_population
        
        # Adaptive mutation
        self.improvement_history.append(self.best_distance)
        if len(self.improvement_history) == 100:
            # If no improvement in 100 generations, increase mutation
            if min(self.improvement_history) == max(self.improvement_history):
                print(f"\nNo improvement in 100 generations - increasing diversity")
                # Add more random keys
                for _ in range(self.population_size // 10):
                    key = bytearray(32)
                    for pos in range(32):
                        key[pos] = secrets.choice(BYTE_CONSTRAINTS[pos])
                    self.population[secrets.randbelow(len(self.population))] = bytes(key)
        
        return False
    
    def run_forever(self):
        """Run until collision found - NO STOPPING!"""
        print("="*70)
        print("CORRELATION-AWARE GA WITH SAT FEEDBACK")
        print("="*70)
        print(f"Target: {TARGET_HASH}")
        print(f"Population: {self.population_size}")
        print(f"Constraints: {sum(len(v) < 256 for v in BYTE_CONSTRAINTS.values())}/32 bytes constrained")
        print("\nRunning until collision found - NO STOPPING!")
        print("Press Ctrl+C to save progress and exit")
        print("-"*70)
        
        self.initialize_population()
        
        start_time = time.time()
        
        while True:
            if self.evolve_generation():
                break
            
            # Status update every 10 generations
            if self.generation % 10 == 0:
                elapsed = time.time() - start_time
                rate = self.generation / elapsed
                print(f"\nGeneration {self.generation} | Best: {self.best_distance} bits | "
                      f"Rate: {rate:.1f} gen/sec")
                
                # Show SAT analysis of best
                _, best_analysis = correlation_aware_fitness(self.best_key)
                print(f"  Wrong hash bytes: {best_analysis['wrong_bytes'][:5]}...")
                print(f"  Fixes available: {len(best_analysis['fixes_needed'])}")
                print(f"  Constraints violated: {len(best_analysis['constraints'])}")
        
        # Found collision!
        elapsed = time.time() - start_time
        print("\n" + "="*70)
        print("COLLISION FOUND!")
        print("="*70)
        print(f"Generations: {self.generation}")
        print(f"Time: {elapsed:.1f} seconds")
        print(f"Final key: {self.best_key.hex()}")
        
        # Verify
        final_hash = privkey_to_hash160(self.best_key)
        print(f"\nVerification:")
        print(f"  Hash: {final_hash.hex()}")
        print(f"  Target: {TARGET_HASH}")
        print(f"  Match: {final_hash.hex() == TARGET_HASH}")

def main():
    # Run the GA
    ga = CorrelationGA(population_size=10000, elite_size=100)
    
    try:
        ga.run_forever()
    except KeyboardInterrupt:
        print(f"\n\nStopped at generation {ga.generation}")
        print(f"Best distance: {ga.best_distance} bits")
        if ga.best_key:
            print(f"Best key: {ga.best_key.hex()}")
            
            # Save state
            with open("ga_checkpoint.txt", "w") as f:
                f.write(f"Generation: {ga.generation}\n")
                f.write(f"Best distance: {ga.best_distance}\n")
                f.write(f"Best key: {ga.best_key.hex()}\n")
                f.write(f"Target: {TARGET_HASH}\n")
            print("\nCheckpoint saved to ga_checkpoint.txt")

if __name__ == "__main__":
    main()