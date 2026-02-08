#!/usr/bin/env python3
"""
GA Perfect Match Diagnostic Analyzer
Find the missing constant/formula that prevents GA from hitting perfect 0
"""

import hashlib
import secrets
import struct
import math
from typing import List, Dict, Tuple, Any
import numpy as np

def analyze_near_miss(best_output: bytes, target: bytes, input_key: bytes) -> Dict:
    """Analyze what's missing when GA gets close but not perfect"""
    
    analysis = {
        'hamming_distance': sum(bin(a ^ b).count('1') for a, b in zip(best_output, target)),
        'mismatched_bytes': [],
        'mismatched_bits': [],
        'patterns': [],
        'constants': [],
        'transformations': []
    }
    
    # Byte-level analysis
    for i, (out_byte, target_byte) in enumerate(zip(best_output, target)):
        if out_byte != target_byte:
            diff = target_byte - out_byte
            analysis['mismatched_bytes'].append({
                'position': i,
                'output': out_byte,
                'target': target_byte,
                'difference': diff,
                'hex_output': f"0x{out_byte:02X}",
                'hex_target': f"0x{target_byte:02X}",
                'hex_diff': f"0x{diff & 0xFF:02X}"
            })
    
    # Bit-level analysis
    for i, (out_byte, target_byte) in enumerate(zip(best_output, target)):
        if out_byte != target_byte:
            xor = out_byte ^ target_byte
            for bit in range(8):
                if xor & (1 << bit):
                    analysis['mismatched_bits'].append({
                        'byte_pos': i,
                        'bit_pos': bit,
                        'global_bit': i * 8 + bit,
                        'output_bit': (out_byte >> bit) & 1,
                        'target_bit': (target_byte >> bit) & 1
                    })
    
    # Pattern analysis
    differences = [target_byte - out_byte for out_byte, target_byte in zip(best_output, target)]
    
    # Check for constant offset
    if len(set(differences)) == 1 and differences[0] != 0:
        analysis['patterns'].append({
            'type': 'constant_offset',
            'value': differences[0],
            'description': f"All bytes need +{differences[0]} (mod 256)"
        })
    
    # Check for position-based patterns
    position_diffs = [(i, diff) for i, diff in enumerate(differences) if diff != 0]
    if position_diffs:
        # Linear pattern: diff = a*position + b
        if len(position_diffs) >= 2:
            positions = [p[0] for p in position_diffs]
            diffs = [p[1] for p in position_diffs]
            
            # Try linear regression
            if len(positions) >= 2:
                # Simple linear fit
                n = len(positions)
                sum_x = sum(positions)
                sum_y = sum(diffs)
                sum_xy = sum(x*y for x, y in zip(positions, diffs))
                sum_x2 = sum(x*x for x in positions)
                
                if n * sum_x2 - sum_x * sum_x != 0:
                    slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x)
                    intercept = (sum_y - slope * sum_x) / n
                    
                    # Check if it's a good fit
                    predicted = [slope * pos + intercept for pos in positions]
                    errors = [abs(pred - actual) for pred, actual in zip(predicted, diffs)]
                    max_error = max(errors) if errors else 0
                    
                    if max_error < 2:  # Good linear fit
                        analysis['patterns'].append({
                            'type': 'linear_position',
                            'slope': slope,
                            'intercept': intercept,
                            'description': f"diff = {slope:.2f} * position + {intercept:.2f}",
                            'max_error': max_error
                        })
    
    # Check for mathematical constants
    common_constants = {
        'pi_scaled': int(math.pi * 100) & 0xFF,
        'e_scaled': int(math.e * 100) & 0xFF,
        'phi_scaled': int(((1 + math.sqrt(5)) / 2) * 100) & 0xFF,
        'sqrt2_scaled': int(math.sqrt(2) * 100) & 0xFF,
        'ln2_scaled': int(math.log(2) * 100) & 0xFF,
    }
    
    for const_name, const_value in common_constants.items():
        if const_value in [abs(d) for d in differences if d != 0]:
            analysis['constants'].append({
                'name': const_name,
                'value': const_value,
                'description': f"Missing {const_name} = {const_value}"
            })
    
    # Check for crypto constants
    crypto_constants = {
        'md5_h0': 0x67452301 & 0xFF,
        'md5_h1': 0xEFCDAB89 & 0xFF,
        'sha1_h0': 0x67452301 & 0xFF,
        'sha256_h0': 0x6A09E667 & 0xFF,
        'sha256_h1': 0xBB67AE85 & 0xFF,
    }
    
    for const_name, const_value in crypto_constants.items():
        if const_value in [abs(d) for d in differences if d != 0]:
            analysis['constants'].append({
                'name': const_name,
                'value': const_value,
                'description': f"Missing crypto constant {const_name} = 0x{const_value:02X}"
            })
    
    # Check for bit operations
    if analysis['mismatched_bits']:
        # Check if all mismatched bits are in same positions across bytes
        bit_positions = set(bit['bit_pos'] for bit in analysis['mismatched_bits'])
        if len(bit_positions) == 1:
            bit_pos = list(bit_positions)[0]
            analysis['patterns'].append({
                'type': 'single_bit_position',
                'bit_position': bit_pos,
                'description': f"All errors in bit position {bit_pos} (mask: 0x{1 << bit_pos:02X})"
            })
    
    # Endianness check
    if len(best_output) >= 4 and len(target) >= 4:
        # Check if byte-swapping would help
        for i in range(0, min(len(best_output), len(target)) - 3, 4):
            out_chunk = best_output[i:i+4]
            target_chunk = target[i:i+4]
            
            # Try different byte orders
            out_reversed = out_chunk[::-1]
            if out_reversed == target_chunk:
                analysis['transformations'].append({
                    'type': 'endianness_swap',
                    'position': i,
                    'description': f"Bytes {i}-{i+3} need endianness swap"
                })
    
    # Rotation/shift analysis
    for shift in range(1, 8):
        # Check if consistent bit rotation would fix it
        rotated_output = bytearray()
        for byte in best_output:
            rotated = ((byte << shift) | (byte >> (8 - shift))) & 0xFF
            rotated_output.append(rotated)
        
        if bytes(rotated_output) == target:
            analysis['transformations'].append({
                'type': 'bit_rotation',
                'shift': shift,
                'description': f"All bytes need left rotation by {shift} bits"
            })
            break
    
    # XOR mask analysis
    if all(d != 0 for d in differences):
        # Check if XOR with constant would fix it
        potential_mask = differences[0] & 0xFF
        if all((d & 0xFF) == potential_mask for d in differences):
            analysis['transformations'].append({
                'type': 'xor_mask',
                'mask': potential_mask,
                'description': f"All bytes need XOR with 0x{potential_mask:02X}"
            })
    
    return analysis

def suggest_ga_improvements(analysis: Dict) -> List[str]:
    """Suggest specific GA improvements based on analysis"""
    suggestions = []
    
    # Pattern-based suggestions
    for pattern in analysis['patterns']:
        if pattern['type'] == 'constant_offset':
            suggestions.append(f"Add constant offset mutation: key_byte = (key_byte + {pattern['value']}) & 0xFF")
        elif pattern['type'] == 'linear_position':
            suggestions.append(f"Add position-dependent mutation: key_byte += int({pattern['slope']:.2f} * position + {pattern['intercept']:.2f})")
        elif pattern['type'] == 'single_bit_position':
            bit_pos = pattern['bit_position']
            suggestions.append(f"Add bit-flip mutation for position {bit_pos}: key_byte ^= 0x{1 << bit_pos:02X}")
    
    # Constant-based suggestions
    for constant in analysis['constants']:
        suggestions.append(f"Add {constant['name']} to mutation patterns: try adding/subtracting {constant['value']}")
    
    # Transformation-based suggestions
    for transform in analysis['transformations']:
        if transform['type'] == 'endianness_swap':
            suggestions.append("Add endianness swap mutation: reverse 4-byte chunks")
        elif transform['type'] == 'bit_rotation':
            shift = transform['shift']
            suggestions.append(f"Add bit rotation mutation: rotate left by {shift} bits")
        elif transform['type'] == 'xor_mask':
            mask = transform['mask']
            suggestions.append(f"Add XOR mask mutation: key_byte ^= 0x{mask:02X}")
    
    # General suggestions if no specific patterns found
    if not suggestions:
        suggestions.extend([
            "Try smaller mutation steps near convergence",
            "Add bit-level fine-tuning mutations",
            "Try reversing byte order",
            "Add modular arithmetic corrections",
            "Try hash function specific constants"
        ])
    
    return suggestions

def test_specific_fitness_gaps():
    """Test specific fitness functions to find missing constants"""
    
    print("🔍 TESTING SPECIFIC FITNESS FUNCTIONS FOR MISSING CONSTANTS")
    print("="*60)
    
    # Test SHA256 - common hash function
    print("\n📝 SHA256 Analysis:")
    test_input = b"test_input_12345678"
    target = hashlib.sha256(test_input).digest()[:20]
    
    # Simulate "almost perfect" GA output (off by small amounts)
    almost_perfect = bytearray(target)
    # Introduce systematic errors
    for i in range(len(almost_perfect)):
        if i % 3 == 0:  # Every 3rd byte off by 1
            almost_perfect[i] = (almost_perfect[i] + 1) & 0xFF
        elif i % 5 == 0:  # Every 5th byte off by position
            almost_perfect[i] = (almost_perfect[i] + i) & 0xFF
    
    analysis = analyze_near_miss(bytes(almost_perfect), target, test_input)
    
    print(f"   Hamming distance: {analysis['hamming_distance']} bits")
    print(f"   Mismatched bytes: {len(analysis['mismatched_bytes'])}")
    
    if analysis['patterns']:
        print(f"   📊 Patterns found:")
        for pattern in analysis['patterns']:
            print(f"      {pattern['type']}: {pattern['description']}")
    
    if analysis['constants']:
        print(f"   🔢 Constants found:")
        for constant in analysis['constants']:
            print(f"      {constant['description']}")
    
    if analysis['transformations']:
        print(f"   🔄 Transformations found:")
        for transform in analysis['transformations']:
            print(f"      {transform['description']}")
    
    suggestions = suggest_ga_improvements(analysis)
    print(f"\n   💡 GA Improvement Suggestions:")
    for i, suggestion in enumerate(suggestions, 1):
        print(f"      {i}. {suggestion}")
    
    # Test other common patterns
    print("\n📝 Mathematical Sequence Analysis:")
    
    # Create target with known mathematical pattern
    target_math = bytearray(20)
    for i in range(20):
        target_math[i] = (i * 17 + 42) & 0xFF  # Linear sequence
    
    # Simulate GA that found most of the pattern but missed the constants
    almost_math = bytearray(20)
    for i in range(20):
        almost_math[i] = (i * 17 + 40) & 0xFF  # Off by 2 in the constant term
    
    math_analysis = analyze_near_miss(bytes(almost_math), bytes(target_math), b"math_test")
    
    print(f"   Hamming distance: {math_analysis['hamming_distance']} bits")
    if math_analysis['patterns']:
        for pattern in math_analysis['patterns']:
            print(f"   📊 {pattern['type']}: {pattern['description']}")
    
    # Test Fibonacci-like sequence
    print("\n📝 Fibonacci Sequence Analysis:")
    
    target_fib = bytearray(20)
    a, b = 1, 1
    for i in range(20):
        target_fib[i] = a & 0xFF
        a, b = b, (a + b) & 0xFFFF
    
    # Simulate GA that got the recurrence but wrong initial conditions
    almost_fib = bytearray(20)
    a, b = 1, 2  # Wrong second term
    for i in range(20):
        almost_fib[i] = a & 0xFF
        a, b = b, (a + b) & 0xFFFF
    
    fib_analysis = analyze_near_miss(bytes(almost_fib), bytes(target_fib), b"fib_test")
    
    print(f"   Hamming distance: {fib_analysis['hamming_distance']} bits")
    if fib_analysis['patterns']:
        for pattern in fib_analysis['patterns']:
            print(f"   📊 {pattern['type']}: {pattern['description']}")
    
    return {
        'sha256_analysis': analysis,
        'math_analysis': math_analysis,
        'fib_analysis': fib_analysis
    }

def create_enhanced_ga_mutations(analysis_results: Dict) -> str:
    """Generate enhanced GA mutation code based on analysis"""
    
    code_additions = []
    
    code_additions.append("""
# ENHANCED MUTATIONS BASED ON DIAGNOSTIC ANALYSIS

def enhanced_fine_tuning_mutations(self, key: bytes, target_hint: bytes = None) -> List[bytes]:
    \"\"\"Fine-tuning mutations to hit perfect 0 based on diagnostic analysis\"\"\"
    mutations = []
    
    # 1. Constant offset corrections
    for offset in [1, 2, -1, -2, 17, 42, 255]:
        corrected = bytearray(key)
        for i in range(len(corrected)):
            corrected[i] = (corrected[i] + offset) & 0xFF
        mutations.append(bytes(corrected))
    
    # 2. Position-dependent corrections
    for slope in [1, 2, 17, -1]:
        for intercept in [0, 1, 42, 255]:
            corrected = bytearray(key)
            for i in range(len(corrected)):
                correction = (slope * i + intercept) & 0xFF
                corrected[i] = (corrected[i] + correction) & 0xFF
            mutations.append(bytes(corrected))
    
    # 3. Mathematical constant corrections
    math_constants = [
        int(math.pi * 100) & 0xFF,      # π scaled
        int(math.e * 100) & 0xFF,       # e scaled  
        int(((1 + math.sqrt(5)) / 2) * 100) & 0xFF,  # φ scaled
        0x67, 0x45, 0x23, 0x01,         # MD5/SHA constants
        0x6A, 0x09, 0xE6, 0x67,         # SHA256 constants
    ]
    
    for constant in math_constants:
        # Add constant
        corrected = bytearray(key)
        for i in range(len(corrected)):
            corrected[i] = (corrected[i] + constant) & 0xFF
        mutations.append(bytes(corrected))
        
        # Subtract constant  
        corrected = bytearray(key)
        for i in range(len(corrected)):
            corrected[i] = (corrected[i] - constant) & 0xFF
        mutations.append(bytes(corrected))
        
        # XOR with constant
        corrected = bytearray(key)
        for i in range(len(corrected)):
            corrected[i] = corrected[i] ^ constant
        mutations.append(bytes(corrected))
    
    # 4. Bit-level fine corrections
    for bit_pos in range(8):
        mask = 1 << bit_pos
        corrected = bytearray(key)
        for i in range(len(corrected)):
            corrected[i] = corrected[i] ^ mask  # Flip specific bit
        mutations.append(bytes(corrected))
    
    # 5. Endianness and rotation corrections
    # Reverse byte order
    mutations.append(key[::-1])
    
    # Rotate bits
    for shift in range(1, 8):
        rotated = bytearray()
        for byte in key:
            rotated_byte = ((byte << shift) | (byte >> (8 - shift))) & 0xFF
            rotated.append(rotated_byte)
        mutations.append(bytes(rotated))
    
    # 6. Sequence-specific corrections
    # Fibonacci correction (if we detect we're in Fib sequence)
    if len(key) >= 3 and ((key[2] - key[1]) % 256) == ((key[1] - key[0]) % 256):
        corrected = bytearray(key)
        # Fix potential initial condition errors
        corrected[0] = 1  # Standard Fib start
        corrected[1] = 1  # Standard Fib start
        mutations.append(bytes(corrected))
    
    return mutations[:50]  # Limit to 50 mutations for performance

def adaptive_mutate_key_enhanced(self, key: bytes, strength: float) -> bytes:
    \"\"\"Enhanced mutation that includes fine-tuning for perfect hits\"\"\"
    
    # Original mutation strategy (keep existing logic)
    base_mutations = self.adaptive_mutate_key_original(key, strength)
    
    # Add fine-tuning mutations when we're close to target
    current_best = self.atomics.atomic_get_best_score()
    if current_best <= 10:  # When we're very close
        fine_mutations = self.enhanced_fine_tuning_mutations(key)
        return random.choice(fine_mutations + [base_mutations])
    
    return base_mutations
""")

    return "\n".join(code_additions)

if __name__ == "__main__":
    # Run diagnostic tests
    results = test_specific_fitness_gaps()
    
    # Generate enhanced GA code
    enhanced_code = create_enhanced_ga_mutations(results)
    
    print(f"\n🔧 ENHANCED GA MUTATIONS CODE:")
    print("="*60)
    print("Add this to your GA class:")
    print(enhanced_code)
    
    print(f"\n🎯 SUMMARY: What your GA is likely missing:")
    print("   1. Fine-tuning mutations for the last few bits")
    print("   2. Mathematical constants (π, e, φ, crypto constants)")  
    print("   3. Position-dependent corrections")
    print("   4. Bit-level adjustments")
    print("   5. Sequence-specific pattern completions")
    print("\n   Try adding these mutations when current_best <= 10 bits!")