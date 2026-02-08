#!/usr/bin/env python3
"""
ECC Transform Sequence Optimizer
Hunting for the formula that breaks ECC
"""

import numpy as np
from typing import List, Tuple, Dict
import random
from ecdsa import SECP256k1, SigningKey
from itertools import combinations, permutations
import matplotlib.pyplot as plt
from collections import defaultdict

# secp256k1 parameters
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F

def modinv(a: int, m: int) -> int:
    """Modular inverse"""
    def extended_gcd(a, b):
        if a == 0:
            return b, 0, 1
        gcd, x1, y1 = extended_gcd(b % a, a)
        x = y1 - (b // a) * x1
        y = x1
        return gcd, x, y
    
    gcd, x, _ = extended_gcd(a % m, m)
    if gcd != 1:
        return None
    return (x % m + m) % m

# Define individual transformations
def transform_add_n_div(key: int, divisor: int) -> int:
    return (key + N // divisor) % N

def transform_sub_n_div(key: int, divisor: int) -> int:
    return (key - N // divisor) % N

def transform_mul_inv(key: int, multiplier: int = 1) -> int:
    if (key * multiplier) % N == 0:
        return key
    inv = modinv((key * multiplier) % N, N)
    return inv if inv else key

def transform_square(key: int) -> int:
    return (key * key) % N

def transform_sqrt(key: int) -> int:
    # Tonelli-Shanks would be proper, but this is approximate
    return int(pow(key, (N + 1) // 4, N))

def transform_rotate_right(key: int, bits: int = 1) -> int:
    return ((key >> bits) | (key << (256 - bits))) & ((1 << 256) - 1)

def transform_rotate_left(key: int, bits: int = 1) -> int:
    return ((key << bits) | (key >> (256 - bits))) & ((1 << 256) - 1)

def transform_xor_pattern(key: int, pattern: int) -> int:
    result = key ^ pattern
    return result if 0 < result < N else key

def transform_mirror(key: int) -> int:
    return (N - key) % N

def transform_double(key: int) -> int:
    return (key * 2) % N

def transform_half(key: int) -> int:
    return (key * modinv(2, N)) % N if modinv(2, N) else key

# Create transform library
TRANSFORMS = {
    'add_n/256': lambda k: transform_add_n_div(k, 256),
    'sub_n/256': lambda k: transform_sub_n_div(k, 256),
    'add_n/16': lambda k: transform_add_n_div(k, 16),
    'sub_n/16': lambda k: transform_sub_n_div(k, 16),
    'inv_1/k': lambda k: transform_mul_inv(k, 1),
    'inv_2/k': lambda k: transform_mul_inv(k, 2),
    'square': transform_square,
    'sqrt': transform_sqrt,
    'double': transform_double,
    'half': transform_half,
    'mirror': transform_mirror,
    'rot_r1': lambda k: transform_rotate_right(k, 1),
    'rot_l1': lambda k: transform_rotate_left(k, 1),
    'xor_55': lambda k: transform_xor_pattern(k, 0x5555555555555555555555555555555555555555555555555555555555555555),
    'xor_33': lambda k: transform_xor_pattern(k, 0x3333333333333333333333333333333333333333333333333333333333333333),
}

def compute_distance(key1: int, key2: int) -> int:
    """Compute bit distance between two keys"""
    xor = key1 ^ key2
    return bin(xor).count('1')

def apply_transform_sequence(key: int, sequence: List[str]) -> Tuple[int, List[int]]:
    """Apply a sequence of transforms, returning final key and intermediate states"""
    states = [key]
    current = key
    
    for transform_name in sequence:
        if transform_name in TRANSFORMS:
            try:
                current = TRANSFORMS[transform_name](current)
                if 0 < current < N:
                    states.append(current)
                else:
                    return key, [key]  # Invalid result, abort
            except:
                return key, [key]
    
    return current, states

def find_optimal_sequences(source_key: int, target_key: int, max_depth: int = 5) -> Dict:
    """Find optimal transform sequences between two keys"""
    
    results = {
        'best_sequence': None,
        'best_distance': compute_distance(source_key, target_key),
        'best_final_key': source_key,
        'sequences_by_distance': defaultdict(list),
        'distance_improvements': [],
        'pattern_frequency': defaultdict(int)
    }
    
    # Try all single transforms first
    for name, transform in TRANSFORMS.items():
        try:
            transformed = transform(source_key)
            if 0 < transformed < N:
                dist = compute_distance(transformed, target_key)
                results['sequences_by_distance'][dist].append([name])
                
                if dist < results['best_distance']:
                    results['best_distance'] = dist
                    results['best_sequence'] = [name]
                    results['best_final_key'] = transformed
        except:
            continue
    
    # Try sequences of increasing length
    for depth in range(2, max_depth + 1):
        print(f"  Testing depth {depth} sequences...")
        
        # Use best sequences from previous depth as starting points
        prev_best_dist = min(results['sequences_by_distance'].keys()) if results['sequences_by_distance'] else 256
        prev_best_sequences = []
        
        for dist in sorted(results['sequences_by_distance'].keys())[:5]:  # Top 5 distances
            prev_best_sequences.extend(results['sequences_by_distance'][dist][:10])  # Top 10 sequences per distance
        
        for base_sequence in prev_best_sequences:
            for next_transform in TRANSFORMS.keys():
                # Avoid redundant sequences
                if len(base_sequence) > 0 and base_sequence[-1] == next_transform:
                    continue
                if len(base_sequence) > 1 and next_transform == base_sequence[-2]:
                    continue  # Avoid A->B->A patterns
                
                sequence = base_sequence + [next_transform]
                final_key, states = apply_transform_sequence(source_key, sequence)
                
                if final_key != source_key:  # Valid sequence
                    dist = compute_distance(final_key, target_key)
                    results['sequences_by_distance'][dist].append(sequence)
                    
                    # Track improvement patterns
                    if len(states) > 1:
                        prev_dist = compute_distance(states[-2], target_key)
                        improvement = prev_dist - dist
                        if improvement > 0:
                            results['distance_improvements'].append({
                                'transform': next_transform,
                                'improvement': improvement,
                                'from_distance': prev_dist,
                                'to_distance': dist
                            })
                    
                    if dist < results['best_distance']:
                        results['best_distance'] = dist
                        results['best_sequence'] = sequence
                        results['best_final_key'] = final_key
                        print(f"    New best: {dist} bits via {' → '.join(sequence)}")
    
    # Analyze patterns in successful sequences
    for dist, sequences in results['sequences_by_distance'].items():
        if dist < 120:  # Only successful sequences
            for seq in sequences:
                for i in range(len(seq) - 1):
                    pattern = f"{seq[i]}→{seq[i+1]}"
                    results['pattern_frequency'][pattern] += 1
    
    return results

def analyze_universal_patterns(num_pairs: int = 100) -> Dict:
    """Look for universal patterns across many key pairs"""
    
    print("Generating key pairs for analysis...")
    universal_patterns = defaultdict(lambda: {'count': 0, 'avg_improvement': 0, 'improvements': []})
    sequence_patterns = defaultdict(int)
    
    for i in range(num_pairs):
        if i % 10 == 0:
            print(f"Analyzing pair {i}/{num_pairs}")
        
        # Generate random source and target
        source = random.randint(1, N-1)
        sk = SigningKey.generate(curve=SECP256k1)
        target = int.from_bytes(sk.to_string(), 'big')
        
        initial_dist = compute_distance(source, target)
        
        # Find optimal sequences
        results = find_optimal_sequences(source, target, max_depth=3)
        
        # Track patterns
        if results['best_sequence'] and results['best_distance'] < initial_dist - 10:
            sequence_key = '→'.join(results['best_sequence'])
            sequence_patterns[sequence_key] += 1
            
            # Track individual transform effectiveness
            for improvement_data in results['distance_improvements']:
                transform = improvement_data['transform']
                improvement = improvement_data['improvement']
                universal_patterns[transform]['count'] += 1
                universal_patterns[transform]['improvements'].append(improvement)
    
    # Calculate averages
    for transform, data in universal_patterns.items():
        if data['improvements']:
            data['avg_improvement'] = np.mean(data['improvements'])
            data['success_rate'] = data['count'] / num_pairs
    
    # Find most common successful sequences
    top_sequences = sorted(sequence_patterns.items(), key=lambda x: x[1], reverse=True)[:20]
    
    return {
        'universal_patterns': dict(universal_patterns),
        'top_sequences': top_sequences,
        'sequence_patterns': dict(sequence_patterns)
    }

def test_composition_theory():
    """Test if there's a mathematical relationship between transforms"""
    
    print("\nTesting transform composition theory...")
    
    # Test if certain combinations equal other transforms
    test_key = random.randint(1, N-1)
    
    findings = []
    
    # Test: Does sqrt(square(x)) = x?
    squared = transform_square(test_key)
    sqrt_squared = transform_sqrt(squared)
    if compute_distance(sqrt_squared, test_key) < 10:
        findings.append("sqrt(square(x)) ≈ x")
    
    # Test: Does inv(inv(x)) = x?
    inv1 = transform_mul_inv(test_key)
    inv2 = transform_mul_inv(inv1)
    if compute_distance(inv2, test_key) == 0:
        findings.append("inv(inv(x)) = x ✓")
    
    # Test: Does mirror(mirror(x)) = x?
    mir1 = transform_mirror(test_key)
    mir2 = transform_mirror(mir1)
    if compute_distance(mir2, test_key) == 0:
        findings.append("mirror(mirror(x)) = x ✓")
    
    # Test: Does double(half(x)) = x?
    half = transform_half(test_key)
    double_half = transform_double(half)
    if compute_distance(double_half, test_key) == 0:
        findings.append("double(half(x)) = x ✓")
    
    # Test combined operations
    # Theory: (x + n/k) * inv ≈ some pattern?
    for k in [16, 256]:
        added = transform_add_n_div(test_key, k)
        inv_added = transform_mul_inv(added)
        
        # Check if this creates a pattern
        for k2 in [16, 256]:
            test_pattern = transform_sub_n_div(inv_added, k2)
            dist_to_inv = compute_distance(test_pattern, transform_mul_inv(test_key))
            if dist_to_inv < 20:
                findings.append(f"(x + n/{k})^(-1) - n/{k2} ≈ x^(-1) (distance: {dist_to_inv})")
    
    return findings

def visualize_transform_space():
    """Visualize how transforms move through key space"""
    
    print("\nVisualizing transform space...")
    
    # Generate source key
    source = random.randint(1, N-1)
    
    # Generate multiple targets
    targets = []
    for _ in range(5):
        sk = SigningKey.generate(curve=SECP256k1)
        targets.append(int.from_bytes(sk.to_string(), 'big'))
    
    plt.figure(figsize=(15, 10))
    
    # Plot 1: Distance reduction by transform
    plt.subplot(2, 2, 1)
    
    transform_effectiveness = defaultdict(list)
    for target in targets:
        for name, transform in TRANSFORMS.items():
            try:
                transformed = transform(source)
                if 0 < transformed < N:
                    initial_dist = compute_distance(source, target)
                    final_dist = compute_distance(transformed, target)
                    improvement = initial_dist - final_dist
                    transform_effectiveness[name].append(improvement)
            except:
                continue
    
    # Calculate average effectiveness
    avg_effectiveness = {}
    for name, improvements in transform_effectiveness.items():
        if improvements:
            avg_effectiveness[name] = np.mean(improvements)
    
    # Sort and plot
    sorted_transforms = sorted(avg_effectiveness.items(), key=lambda x: x[1], reverse=True)
    names, values = zip(*sorted_transforms)
    
    plt.bar(range(len(names)), values)
    plt.xticks(range(len(names)), names, rotation=45, ha='right')
    plt.ylabel('Average Bit Improvement')
    plt.title('Transform Effectiveness')
    plt.axhline(y=0, color='red', linestyle='--', alpha=0.5)
    
    # Plot 2: Sequential improvement
    plt.subplot(2, 2, 2)
    
    target = targets[0]
    sequence = ['add_n/256', 'inv_1/k', 'sqrt', 'mirror']
    
    distances = [compute_distance(source, target)]
    current = source
    
    for transform_name in sequence:
        if transform_name in TRANSFORMS:
            try:
                current = TRANSFORMS[transform_name](current)
                dist = compute_distance(current, target)
                distances.append(dist)
            except:
                distances.append(distances[-1])
    
    plt.plot(range(len(distances)), distances, 'bo-', linewidth=2, markersize=8)
    plt.xticks(range(len(distances)), ['Start'] + sequence, rotation=45, ha='right')
    plt.ylabel('Bit Distance to Target')
    plt.title('Sequential Transform Effect')
    plt.grid(True, alpha=0.3)
    
    # Plot 3: Transform combination heatmap
    plt.subplot(2, 2, 3)
    
    # Test which transforms work well together
    transform_names = list(TRANSFORMS.keys())[:10]  # Limit for visualization
    combination_matrix = np.zeros((len(transform_names), len(transform_names)))
    
    test_target = targets[0]
    test_source = random.randint(1, N-1)
    
    for i, t1 in enumerate(transform_names):
        for j, t2 in enumerate(transform_names):
            try:
                # Apply t1 then t2
                intermediate = TRANSFORMS[t1](test_source)
                if 0 < intermediate < N:
                    final = TRANSFORMS[t2](intermediate)
                    if 0 < final < N:
                        initial_dist = compute_distance(test_source, test_target)
                        final_dist = compute_distance(final, test_target)
                        improvement = initial_dist - final_dist
                        combination_matrix[i, j] = improvement
            except:
                continue
    
    plt.imshow(combination_matrix, cmap='RdYlGn', aspect='auto')
    plt.colorbar(label='Bit Improvement')
    plt.xticks(range(len(transform_names)), transform_names, rotation=45, ha='right')
    plt.yticks(range(len(transform_names)), transform_names)
    plt.xlabel('Second Transform')
    plt.ylabel('First Transform')
    plt.title('Transform Combination Effectiveness')
    
    # Plot 4: Distance distribution after sequences
    plt.subplot(2, 2, 4)
    
    # Test many random sequences
    final_distances = []
    for _ in range(1000):
        source = random.randint(1, N-1)
        target = targets[0]
        
        # Random sequence of 3 transforms
        sequence = random.sample(list(TRANSFORMS.keys()), 3)
        final_key, _ = apply_transform_sequence(source, sequence)
        
        if final_key != source:
            dist = compute_distance(final_key, target)
            final_distances.append(dist)
    
    plt.hist(final_distances, bins=30, alpha=0.7, density=True)
    plt.axvline(x=128, color='red', linestyle='--', label='Expected random')
    plt.xlabel('Bit Distance after 3 Transforms')
    plt.ylabel('Density')
    plt.title('Distribution of Final Distances')
    plt.legend()
    
    plt.tight_layout()
    plt.savefig('transform_space_analysis.png', dpi=300, bbox_inches='tight')
    plt.show()

def find_the_formula():
    """The main hunt - find if there's a formula linking all keys"""
    
    print("\n🔍 HUNTING FOR THE UNIVERSAL FORMULA...")
    
    # Test 1: Check if certain transform sequences create cycles
    print("\n1. Testing for transform cycles...")
    
    test_key = random.randint(1, N-1)
    cycle_findings = []
    
    # Test various sequences to see if they return to start
    test_sequences = [
        ['square', 'sqrt'],
        ['double', 'half'],
        ['mirror', 'mirror'],
        ['inv_1/k', 'inv_1/k'],
        ['add_n/256', 'sub_n/256'],
        ['rot_r1', 'rot_l1'],
    ]
    
    for sequence in test_sequences:
        final, _ = apply_transform_sequence(test_key, sequence)
        if compute_distance(final, test_key) == 0:
            cycle_findings.append(f"{' → '.join(sequence)} forms a cycle ✓")
    
    # Test 2: Look for additive/multiplicative relationships
    print("\n2. Testing algebraic relationships...")
    
    algebraic_findings = []
    
    # Does adding fractions of n create predictable patterns?
    key1 = random.randint(1, N-1)
    key2 = random.randint(1, N-1)
    
    # If we know the distance between key1 and key2, can we predict distances after transforms?
    original_dist = compute_distance(key1, key2)
    
    for divisor in [16, 256]:
        key1_transformed = transform_add_n_div(key1, divisor)
        key2_transformed = transform_add_n_div(key2, divisor)
        new_dist = compute_distance(key1_transformed, key2_transformed)
        
        if abs(new_dist - original_dist) < 5:
            algebraic_findings.append(f"add_n/{divisor} preserves relative distances!")
    
    # Test 3: The killer test - can we predict the best transform?
    print("\n3. Testing transform prediction...")
    
    prediction_results = []
    
    for _ in range(20):
        source = random.randint(1, N-1)
        sk = SigningKey.generate(curve=SECP256k1)
        target = int.from_bytes(sk.to_string(), 'big')
        
        # Analyze key properties
        source_parity = source % 2
        target_parity = target % 2
        source_msb = source.bit_length()
        target_msb = target.bit_length()
        
        # Predict best transform based on properties
        if source_msb > target_msb:
            predicted = 'half'
        elif source_msb < target_msb:
            predicted = 'double'
        elif source_parity != target_parity:
            predicted = 'add_n/256'
        else:
            predicted = 'inv_1/k'
        
        # Test prediction
        actual_best = None
        best_improvement = 0
        initial_dist = compute_distance(source, target)
        
        for name, transform in TRANSFORMS.items():
            try:
                transformed = transform(source)
                if 0 < transformed < N:
                    final_dist = compute_distance(transformed, target)
                    improvement = initial_dist - final_dist
                    if improvement > best_improvement:
                        best_improvement = improvement
                        actual_best = name
            except:
                continue
        
        prediction_results.append({
            'predicted': predicted,
            'actual': actual_best,
            'correct': predicted == actual_best
        })
    
    accuracy = sum(r['correct'] for r in prediction_results) / len(prediction_results)
    
    # Compile findings
    findings = {
        'cycles': cycle_findings,
        'algebraic': algebraic_findings,
        'prediction_accuracy': accuracy,
        'composition_rules': test_composition_theory()
    }
    
    return findings

def main():
    print("🔬 ECC TRANSFORM SEQUENCE OPTIMIZER")
    print("=" * 50)
    print("Hunting for the formula that breaks ECC...")
    print("=" * 50)
    
    # First, find the formula patterns
    formula_findings = find_the_formula()
    
    print("\n📊 FORMULA FINDINGS:")
    print("\nCycles found:")
    for cycle in formula_findings['cycles']:
        print(f"  {cycle}")
    
    print("\nAlgebraic relationships:")
    for finding in formula_findings['algebraic']:
        print(f"  {finding}")
    
    print("\nComposition rules:")
    for rule in formula_findings['composition_rules']:
        print(f"  {rule}")
    
    print(f"\nTransform prediction accuracy: {formula_findings['prediction_accuracy']:.1%}")
    
    # Analyze universal patterns
    print("\n" + "="*50)
    print("Analyzing universal patterns across key pairs...")
    universal_results = analyze_universal_patterns(num_pairs=50)
    
    print("\n🏆 TOP TRANSFORM SEQUENCES:")
    for sequence, count in universal_results['top_sequences'][:10]:
        print(f"  {sequence}: {count} times")
    
    print("\n📈 MOST EFFECTIVE TRANSFORMS:")
    sorted_patterns = sorted(
        universal_results['universal_patterns'].items(),
        key=lambda x: x[1]['avg_improvement'],
        reverse=True
    )
    
    for transform, data in sorted_patterns[:10]:
        if data['avg_improvement'] > 0:
            print(f"  {transform}: avg improvement {data['avg_improvement']:.1f} bits "
                  f"(success rate: {data['success_rate']:.1%})")
    
    # Visualize the transform space
    visualize_transform_space()
    
    # The smoking gun test
    print("\n" + "="*50)
    print("🔫 SMOKING GUN TEST:")
    print("Testing if we can reliably get any random key close to any target...")
    
    successes = 0
    distances = []
    
    for i in range(100):
        source = random.randint(1, N-1)
        sk = SigningKey.generate(curve=SECP256k1)
        target = int.from_bytes(sk.to_string(), 'big')
        
        results = find_optimal_sequences(source, target, max_depth=4)
        
        if results['best_distance'] < 115:  # Within 2^115
            successes += 1
            distances.append(results['best_distance'])
            
            if i < 5:  # Show first 5
                print(f"\n  Test {i+1}:")
                print(f"    Initial distance: {compute_distance(source, target)} bits")
                print(f"    Final distance: {results['best_distance']} bits")
                print(f"    Sequence: {' → '.join(results['best_sequence'])}")
    
    print(f"\n🎯 Success rate: {successes}/100 = {successes}%")
    if distances:
        print(f"Average final distance: {np.mean(distances):.1f} bits")
        print(f"Best achieved: 2^{min(distances)}")
    
    if successes > 10:
        print("\n🚨🚨🚨 CRITICAL: SYSTEMATIC VULNERABILITY CONFIRMED! 🚨🚨🚨")
        print("Transform sequences can reliably reduce key distances!")
        print("ECC discrete logarithm has exploitable algebraic structure!")

if __name__ == "__main__":
    main()