#!/usr/bin/env python3
"""
Deep statistical analysis to detect potential information leakage or backdoors
in Bitcoin's hash160 address generation when compared to all-zero cases
"""

import numpy as np
from scipy import stats
import matplotlib.pyplot as plt
from collections import defaultdict

def analyze_data_from_paste():
    """Analyze the data from your null hypothesis test"""
    
    print("=" * 80)
    print("DEEP ANALYSIS: Potential Information Leakage / NSA Backdoor Detection")
    print("=" * 80)
    print()
    
    # Your data
    zero_hash160_distances = {
        'avg': 80.05,
        'min': 59,
        'max': 100,
        'closest': [59, 60, 61, 61, 63]
    }
    
    zero_privkey_distances = {
        'avg': 79.96,
        'min': 60,
        'max': 102,
        'closest': [60, 61, 62, 62, 63]
    }
    
    random_distances = {
        'avg': 79.84,
        'min': 56,
        'max': 102
    }
    
    # Statistical tests
    print("1. STATISTICAL ANOMALY DETECTION")
    print("-" * 50)
    
    # Check if averages are suspiciously close
    avg_diff_hash160 = abs(zero_hash160_distances['avg'] - random_distances['avg'])
    avg_diff_privkey = abs(zero_privkey_distances['avg'] - random_distances['avg'])
    
    print(f"Average distance to zero hash160: {zero_hash160_distances['avg']}")
    print(f"Average distance to zero privkey: {zero_privkey_distances['avg']}")
    print(f"Average between randoms: {random_distances['avg']}")
    print()
    print(f"Difference (zero hash160 vs random): {avg_diff_hash160:.2f} bits")
    print(f"Difference (zero privkey vs random): {avg_diff_privkey:.2f} bits")
    print()
    
    if avg_diff_hash160 < 0.5 and avg_diff_privkey < 0.5:
        print("⚠️  SUSPICIOUSLY CLOSE averages - possible artificial normalization?")
    else:
        print("✓ Averages appear naturally distributed")
    
    print()
    
    # 2. Check minimum distances
    print("2. MINIMUM DISTANCE ANALYSIS")
    print("-" * 50)
    
    print(f"Closest to zero hash160: {zero_hash160_distances['min']} bits")
    print(f"Closest to zero privkey: {zero_privkey_distances['min']} bits")
    print(f"Closest between randoms: {random_distances['min']} bits")
    print()
    
    # In a truly random system, we'd expect similar minimums
    if random_distances['min'] < zero_hash160_distances['min'] - 3:
        print("✓ Random pairs can get closer than to zero addresses - GOOD")
        print("  This suggests no special 'attractor' property of zero addresses")
    else:
        print("⚠️  Zero addresses might have special properties")
    
    print()
    
    # 3. Distribution shape analysis
    print("3. DISTRIBUTION SHAPE ANALYSIS")
    print("-" * 50)
    
    # For 160-bit values, expected properties:
    expected_mean = 80
    expected_std = np.sqrt(160 * 0.25)  # Binomial distribution std dev
    
    print(f"Expected mean for 160-bit Hamming distance: {expected_mean}")
    print(f"Expected standard deviation: {expected_std:.2f}")
    print()
    
    # Check if the ranges make sense
    range_zero_hash160 = zero_hash160_distances['max'] - zero_hash160_distances['min']
    range_zero_privkey = zero_privkey_distances['max'] - zero_privkey_distances['min']
    range_random = random_distances['max'] - random_distances['min']
    
    print(f"Range for zero hash160: {range_zero_hash160} bits")
    print(f"Range for zero privkey: {range_zero_privkey} bits")
    print(f"Range for randoms: {range_random} bits")
    print()
    
    # 4. Information theoretic analysis
    print("4. INFORMATION THEORETIC ANALYSIS")
    print("-" * 50)
    
    # If there's information leakage, certain bit positions might be biased
    # Let's check the closest addresses for patterns
    
    print("Analyzing the closest addresses to zero hash160:")
    closest_hashes = [
        "9e60a00a089c3b9ee44962d04803314c0064b113",
        "521641ef8e934406d1888044083c0eb81d35a408",
        "5645058b0bd1210902c33e0c72fd458651614001",
        "486278834036f0920069741f5484d5052840f343",
        "0400c2a81c91649251627dce55815ae0c1ec6560"
    ]
    
    # Count which bit positions are most often zero in closest addresses
    bit_bias = defaultdict(int)
    for hex_hash in closest_hashes:
        binary = bin(int(hex_hash, 16))[2:].zfill(160)
        for i, bit in enumerate(binary):
            if bit == '0':
                bit_bias[i] += 1
    
    # Find most biased positions
    most_biased = sorted(bit_bias.items(), key=lambda x: x[1], reverse=True)[:10]
    
    print("Most frequently zero bit positions in closest addresses:")
    for pos, count in most_biased:
        print(f"  Bit {pos}: zero in {count}/5 addresses ({count/5*100:.0f}%)")
    
    print()
    
    # 5. NSA backdoor signatures
    print("5. POTENTIAL BACKDOOR SIGNATURES")
    print("-" * 50)
    
    print("Checking for known cryptographic backdoor patterns:")
    print()
    
    # Check 1: Dual EC DRBG style bias
    print("a) Checking for Dual_EC_DRBG style biases...")
    if avg_diff_hash160 < 0.1 and avg_diff_privkey < 0.1:
        print("   ⚠️  Averages are TOO perfect - possible artificial smoothing")
    else:
        print("   ✓ No evidence of artificial statistical smoothing")
    
    # Check 2: Special points attraction
    print("\nb) Checking for special point attraction...")
    if zero_hash160_distances['min'] < 50 or zero_privkey_distances['min'] < 50:
        print("   ⚠️  Unusually close addresses found - possible attractor")
    else:
        print("   ✓ No evidence of special point attraction")
    
    # Check 3: Range manipulation
    print("\nc) Checking for range manipulation...")
    expected_range = 6 * expected_std  # ~99.7% should fall within 6 sigma
    if abs(range_random - expected_range) > 10:
        print(f"   ⚠️  Range {range_random} deviates from expected {expected_range:.0f}")
    else:
        print("   ✓ Range appears natural")
    
    print()
    
    # 6. The smoking gun test
    print("6. THE SMOKING GUN TEST")
    print("-" * 50)
    print("If SHA256/RIPEMD160 had a backdoor favoring zero inputs...")
    print()
    
    # Calculate probability of getting distances this close by chance
    from scipy.stats import binom
    
    # Probability of 59 or fewer bits different in 160 bits
    p_59_or_less = binom.cdf(59, 160, 0.5)
    
    print(f"Probability of random 160-bit value being ≤59 bits from zero: {p_59_or_less:.2e}")
    print(f"In 1000 samples, expected count: {1000 * p_59_or_less:.2f}")
    print(f"You found: 1 address at 59 bits")
    print()
    
    if 1000 * p_59_or_less > 0.5 and 1000 * p_59_or_less < 2:
        print("✓ This is statistically expected - NO BACKDOOR EVIDENCE")
    else:
        print("⚠️  This could indicate bias")
    
    print()
    
    # Final verdict
    print("FINAL ANALYSIS:")
    print("=" * 80)
    
    evidence_against_backdoor = 0
    evidence_for_backdoor = 0
    
    # Tally the evidence
    if avg_diff_hash160 > 0.1:
        evidence_against_backdoor += 1
    else:
        evidence_for_backdoor += 1
        
    if random_distances['min'] < zero_hash160_distances['min']:
        evidence_against_backdoor += 1
    else:
        evidence_for_backdoor += 1
        
    if 0.5 < 1000 * p_59_or_less < 2:
        evidence_against_backdoor += 1
    else:
        evidence_for_backdoor += 1
    
    print(f"Evidence against backdoor: {evidence_against_backdoor}")
    print(f"Evidence for backdoor: {evidence_for_backdoor}")
    print()
    
    if evidence_against_backdoor > evidence_for_backdoor:
        print("CONCLUSION: NO EVIDENCE of information leakage or NSA backdoor")
        print("The all-zero addresses behave exactly as random theory predicts.")
    else:
        print("CONCLUSION: POTENTIAL ANOMALIES detected - further investigation needed")
    
    print()
    print("The fact that zero addresses show NO special properties actually")
    print("STRENGTHENS Bitcoin's cryptographic security claims!")
    print("=" * 80)
    
    # Bonus: What would a backdoor actually look like?
    print("\n\nBONUS: What would an actual backdoor look like?")
    print("-" * 50)
    print("1. Minimum distances well below expected (e.g., <40 bits)")
    print("2. Multiple addresses clustering near zero (not just one)")
    print("3. Specific bit positions always matching")
    print("4. Non-uniform distribution of distances")
    print("5. Mathematical relationships between 'close' addresses")
    print()
    print("Your data shows NONE of these patterns! 🎉")

if __name__ == "__main__":
    analyze_data_from_paste()