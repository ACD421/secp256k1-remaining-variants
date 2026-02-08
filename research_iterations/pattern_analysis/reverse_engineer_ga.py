#!/usr/bin/env python3
"""
Reverse Engineering GA - Find Missing Constants
Use GA to discover what constants/transforms another GA is missing to hit perfect 0
"""

import hashlib
import secrets
import struct
import math
import random
import time
from typing import List, Dict, Tuple, Any, Callable
import numpy as np

class ReverseEngineeringGA:
    """GA that finds missing constants/transforms for another GA's output"""
    
    def __init__(self, original_ga_output: bytes, target: bytes, transform_space_size: int = 16):
        self.original_output = original_ga_output
        self.target = target
        self.transform_size = transform_space_size
        
        # Track what we discover
        self.discovered_transforms = []
        self.best_distance = float('inf')
        
    def hamming_distance(self, a: bytes, b: bytes) -> int:
        """Calculate hamming distance"""
        if len(a) != len(b):
            return max(len(a), len(b)) * 8
        return sum(bin(x ^ y).count('1') for x, y in zip(a, b))
    
    def apply_transform(self, data: bytes, transform_key: bytes) -> bytes:
        """Apply transformation based on transform key"""
        if len(transform_key) < self.transform_size:
            transform_key += b'\x00' * (self.transform_size - len(transform_key))
        
        result = bytearray(data)
        
        # Extract transformation parameters from key
        op_type = transform_key[0] % 16  # 16 different operation types
        param1 = transform_key[1]
        param2 = transform_key[2] 
        param3 = transform_key[3]
        
        # Apply transformation based on op_type
        if op_type == 0:  # Constant addition
            for i in range(len(result)):
                result[i] = (result[i] + param1) & 0xFF
                
        elif op_type == 1:  # Constant subtraction  
            for i in range(len(result)):
                result[i] = (result[i] - param1) & 0xFF
                
        elif op_type == 2:  # XOR with constant
            for i in range(len(result)):
                result[i] = result[i] ^ param1
                
        elif op_type == 3:  # Position-dependent addition
            for i in range(len(result)):
                result[i] = (result[i] + (param1 * i + param2)) & 0xFF
                
        elif op_type == 4:  # Bit rotation left
            shift = param1 & 7  # 0-7 bits
            for i in range(len(result)):
                result[i] = ((result[i] << shift) | (result[i] >> (8 - shift))) & 0xFF
                
        elif op_type == 5:  # Bit rotation right  
            shift = param1 & 7
            for i in range(len(result)):
                result[i] = ((result[i] >> shift) | (result[i] << (8 - shift))) & 0xFF
                
        elif op_type == 6:  # Byte reversal
            result = bytearray(result[::-1])
            
        elif op_type == 7:  # Endianness swap (4-byte chunks)
            for i in range(0, len(result) - 3, 4):
                chunk = result[i:i+4]
                result[i:i+4] = chunk[::-1]
                
        elif op_type == 8:  # Mathematical constants
            constants = [
                int(math.pi * param2) & 0xFF,
                int(math.e * param2) & 0xFF, 
                int(((1 + math.sqrt(5)) / 2) * param2) & 0xFF,
                int(math.sqrt(2) * param2) & 0xFF
            ]
            const = constants[param1 % len(constants)]
            for i in range(len(result)):
                result[i] = (result[i] + const) & 0xFF
                
        elif op_type == 9:  # Crypto constants (MD5, SHA)
            crypto_constants = [
                0x67, 0x45, 0x23, 0x01,  # MD5 h0
                0xEF, 0xCD, 0xAB, 0x89,  # MD5 h1  
                0x6A, 0x09, 0xE6, 0x67,  # SHA256 h0
                0xBB, 0x67, 0xAE, 0x85,  # SHA256 h1
            ]
            const = crypto_constants[param1 % len(crypto_constants)]
            for i in range(len(result)):
                result[i] = (result[i] + const) & 0xFF
                
        elif op_type == 10:  # Fibonacci correction
            if len(result) >= 2:
                # Force Fibonacci starting conditions
                result[0] = param1
                result[1] = param2
                # Continue Fibonacci sequence
                for i in range(2, len(result)):
                    result[i] = (result[i-1] + result[i-2]) & 0xFF
                    
        elif op_type == 11:  # Prime number operations
            primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47]
            prime = primes[param1 % len(primes)]
            for i in range(len(result)):
                result[i] = (result[i] + prime * (i + 1)) & 0xFF
                
        elif op_type == 12:  # Bit mask operations
            mask = param1
            for i in range(len(result)):
                if param2 & 1:  # AND
                    result[i] = result[i] & mask
                else:  # OR
                    result[i] = result[i] | mask
                    
        elif op_type == 13:  # Modular arithmetic
            modulus = max(1, param1)
            offset = param2
            for i in range(len(result)):
                result[i] = ((result[i] + offset) % modulus) & 0xFF
                
        elif op_type == 14:  # Complex pattern (polynomial)
            for i in range(len(result)):
                poly = (param1 * i * i + param2 * i + param3) & 0xFF
                result[i] = (result[i] + poly) & 0xFF
                
        elif op_type == 15:  # Combination transform
            # Apply multiple simple transforms
            for i in range(len(result)):
                result[i] = (result[i] + param1) & 0xFF  # Add
                result[i] = result[i] ^ param2            # XOR
                result[i] = ((result[i] << 1) | (result[i] >> 7)) & 0xFF  # Rotate
        
        return bytes(result)
    
    def fitness_function(self, transform_key: bytes) -> int:
        """Fitness function: how close does this transform get us to target?"""
        
        # Apply transform to original GA output
        transformed = self.apply_transform(self.original_output, transform_key)
        
        # Calculate distance to target
        distance = self.hamming_distance(transformed, self.target)
        
        # Track if this is the best we've found
        if distance < self.best_distance:
            self.best_distance = distance
            
            # Decode what transform this represents
            op_type = transform_key[0] % 16
            param1 = transform_key[1]
            param2 = transform_key[2]
            param3 = transform_key[3]
            
            transform_description = self.decode_transform(op_type, param1, param2, param3)
            
            self.discovered_transforms.append({
                'distance': distance,
                'op_type': op_type,
                'params': [param1, param2, param3],
                'description': transform_description,
                'key': transform_key.hex(),
                'transformed_output': transformed.hex()
            })
        
        return distance
    
    def decode_transform(self, op_type: int, param1: int, param2: int, param3: int) -> str:
        """Decode transform parameters into human-readable description"""
        
        descriptions = {
            0: f"Add constant {param1} to all bytes",
            1: f"Subtract constant {param1} from all bytes", 
            2: f"XOR all bytes with 0x{param1:02X}",
            3: f"Add position-dependent: byte[i] += {param1}*i + {param2}",
            4: f"Rotate all bits left by {param1 & 7} positions",
            5: f"Rotate all bits right by {param1 & 7} positions",
            6: f"Reverse byte order",
            7: f"Swap endianness of 4-byte chunks",
            8: f"Add mathematical constant (type {param1 % 4}, scale {param2})",
            9: f"Add crypto constant (type {param1 % 16})",
            10: f"Force Fibonacci sequence starting with ({param1}, {param2})",
            11: f"Add prime-based pattern (prime index {param1 % 15})",
            12: f"Apply bit mask 0x{param1:02X} ({'AND' if param2 & 1 else 'OR'})",
            13: f"Modular arithmetic: (byte + {param2}) % {max(1, param1)}",
            14: f"Add polynomial: {param1}*i² + {param2}*i + {param3}",
            15: f"Combination: +{param1}, XOR {param2}, rotate"
        }
        
        return descriptions.get(op_type, f"Unknown transform {op_type}")
    
    def run_reverse_engineering(self, iterations: int = 10000) -> Dict:
        """Run GA to find missing transforms"""
        
        print(f"🔍 REVERSE ENGINEERING: Finding missing constants/transforms")
        print(f"   Original distance: {self.hamming_distance(self.original_output, self.target)} bits")
        print(f"   Running {iterations} iterations...")
        
        # Simple GA for transform discovery
        population_size = 200
        population = [secrets.token_bytes(self.transform_size) for _ in range(population_size)]
        
        best_overall = float('inf')
        best_key = None
        
        for iteration in range(iterations):
            # Evaluate population
            scores = [(self.fitness_function(individual), individual) for individual in population]
            scores.sort(key=lambda x: x[0])
            
            current_best = scores[0][0]
            if current_best < best_overall:
                best_overall = current_best
                best_key = scores[0][1]
                
                if iteration % 1000 == 0:
                    print(f"   Iteration {iteration}: Best distance = {current_best} bits")
                
                # Early termination if we hit perfect match
                if current_best == 0:
                    print(f"   🎯 PERFECT MATCH FOUND at iteration {iteration}!")
                    break
            
            # Selection and mutation
            elite_size = population_size // 4
            elite = [ind for score, ind in scores[:elite_size]]
            
            new_population = elite.copy()
            
            # Generate offspring through mutation
            while len(new_population) < population_size:
                parent = random.choice(elite)
                child = bytearray(parent)
                
                # Mutate 1-3 bytes
                for _ in range(random.randint(1, 3)):
                    pos = random.randint(0, len(child) - 1)
                    child[pos] = random.randint(0, 255)
                
                new_population.append(bytes(child))
            
            population = new_population
        
        # Report discoveries
        print(f"\n🔍 REVERSE ENGINEERING COMPLETE")
        print(f"   Final best distance: {best_overall} bits")
        print(f"   Discovered {len(self.discovered_transforms)} useful transforms")
        
        # Show top discoveries
        print(f"\n📊 TOP DISCOVERED TRANSFORMS:")
        
        # Sort by distance and show best ones
        self.discovered_transforms.sort(key=lambda x: x['distance'])
        
        for i, transform in enumerate(self.discovered_transforms[:10]):
            distance = transform['distance']
            description = transform['description']
            print(f"   {i+1:2d}. Distance {distance:3d} bits: {description}")
            
            if distance <= 5:  # Show hex details for very good transforms
                print(f"       Key: {transform['key']}")
                print(f"       Output: {transform['transformed_output'][:40]}...")
        
        return {
            'best_distance': best_overall,
            'best_transform_key': best_key.hex() if best_key else None,
            'all_discoveries': self.discovered_transforms,
            'original_distance': self.hamming_distance(self.original_output, self.target)
        }

def test_what_ga_is_missing(ga_class, fitness_function, target: bytes, ga_config) -> Dict:
    """Test what a specific GA is missing to hit perfect 0"""
    
    print(f"🧪 TESTING WHAT YOUR GA IS MISSING")
    print("="*50)
    
    # Run the original GA
    print(f"🔧 Running original GA...")
    start_time = time.time()
    
    ga = ga_class(target, fitness_function, ga_config)
    ga_result = ga.run()
    
    # Get the GA's best attempt
    best_key = ga.atomics.get_best_key()
    ga_output = fitness_function(best_key)
    original_distance = ga_result['best_score']
    
    print(f"   Original GA finished in {time.time() - start_time:.1f}s")
    print(f"   Best distance achieved: {original_distance} bits")
    print(f"   GA output: {ga_output.hex()[:40]}...")
    print(f"   Target:    {target.hex()[:40]}...")
    
    if original_distance == 0:
        print(f"   🎯 GA already achieved perfect match!")
        return {'perfect_match': True}
    
    # Now reverse engineer what's missing
    print(f"\n🔍 REVERSE ENGINEERING MISSING PIECES...")
    
    reverse_ga = ReverseEngineeringGA(ga_output, target)
    reverse_results = reverse_ga.run_reverse_engineering(iterations=15000)
    
    # Analyze results
    improvement = reverse_results['original_distance'] - reverse_results['best_distance']
    
    print(f"\n📈 ANALYSIS:")
    print(f"   Original distance: {reverse_results['original_distance']} bits")
    print(f"   Best achievable:   {reverse_results['best_distance']} bits")
    print(f"   Potential improvement: {improvement} bits")
    
    if improvement > 0:
        print(f"   🎯 Your GA CAN be improved by {improvement} bits!")
    else:
        print(f"   ⚠️  No simple transforms found to improve GA")
    
    # Provide actionable insights
    best_transforms = [t for t in reverse_results['all_discoveries'] if t['distance'] <= original_distance * 0.8]
    
    if best_transforms:
        print(f"\n💡 ACTIONABLE IMPROVEMENTS FOR YOUR GA:")
        print(f"   Add these mutation strategies:")
        
        for i, transform in enumerate(best_transforms[:5]):
            print(f"   {i+1}. {transform['description']} (saves {original_distance - transform['distance']} bits)")
    
    return {
        'original_result': ga_result,
        'reverse_engineering': reverse_results,
        'improvement_potential': improvement,
        'actionable_transforms': best_transforms
    }

def demonstrate_reverse_engineering():
    """Demonstrate the reverse engineering process"""
    
    # Create a test scenario
    print("🧪 DEMONSTRATION: Finding missing constants")
    print("="*60)
    
    # Target: SHA256 hash
    target = hashlib.sha256(b"test_input").digest()[:20]
    
    # Simulate a GA that got "close" but missed some constants
    simulated_ga_output = bytearray(target)
    
    # Introduce systematic errors that a GA might make
    # 1. Off by constant amount
    for i in range(0, len(simulated_ga_output), 3):
        simulated_ga_output[i] = (simulated_ga_output[i] + 17) & 0xFF  # Missing -17
    
    # 2. Wrong endianness in some chunks  
    for i in range(4, min(12, len(simulated_ga_output)), 4):
        chunk = simulated_ga_output[i:i+4]
        simulated_ga_output[i:i+4] = chunk[::-1]
    
    # 3. Missing bit rotation
    for i in range(12, len(simulated_ga_output)):
        byte_val = simulated_ga_output[i]
        simulated_ga_output[i] = ((byte_val << 2) | (byte_val >> 6)) & 0xFF  # Missing rotate right 2
    
    simulated_output = bytes(simulated_ga_output)
    original_distance = sum(bin(a ^ b).count('1') for a, b in zip(simulated_output, target))
    
    print(f"📊 Simulated GA output distance: {original_distance} bits")
    print(f"   Simulated output: {simulated_output.hex()[:40]}...")
    print(f"   Target:           {target.hex()[:40]}...")
    
    # Run reverse engineering
    reverse_ga = ReverseEngineeringGA(simulated_output, target)
    results = reverse_ga.run_reverse_engineering(iterations=8000)
    
    print(f"\n🎯 REVERSE ENGINEERING FOUND:")
    for transform in results['all_discoveries'][:3]:
        print(f"   {transform['description']} -> {transform['distance']} bits")
    
    if results['best_distance'] == 0:
        print(f"   ✅ PERFECT SOLUTION DISCOVERED!")
    elif results['best_distance'] < original_distance:
        print(f"   ✅ IMPROVEMENT FOUND: {original_distance - results['best_distance']} bits better")
    else:
        print(f"   ❌ No improvement found with simple transforms")

if __name__ == "__main__":
    # Run demonstration
    demonstrate_reverse_engineering()
    
    print(f"\n" + "="*60)
    print(f"🔧 TO USE WITH YOUR ACTUAL GA:")
    print(f"="*60)
    print(f"""
# Import your GA class and config
from your_ga_module import YourGAClass, your_fitness_function, your_config

# Test what your GA is missing
target = hashlib.sha256(b"your_test").digest()[:20]
results = test_what_ga_is_missing(
    YourGAClass, 
    your_fitness_function, 
    target, 
    your_config
)

# The results will tell you exactly what constants/transforms to add!
""")