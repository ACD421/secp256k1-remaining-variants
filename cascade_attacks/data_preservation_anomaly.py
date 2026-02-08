#!/usr/bin/env python3
"""
Deep dive into the data preservation anomaly
Testing if small curves really shouldn't preserve data to large curves
"""

import random
import math

class PreservationAnomalyAnalyzer:
    def __init__(self):
        self.alpha_1 = 7
        
        # Test specific preservation between your suspicious curve pairs
        self.suspicious_pairs = [
            # These showed strong relationships in your analysis
            {'c1': {'name': 'TINY', 'p': 97, 'a': 1, 'b': 2},
             'c2': {'name': 'SMALL1', 'p': 251, 'a': -3, 'b': 7}},
            
            {'c1': {'name': 'SMALL1', 'p': 251, 'a': -3, 'b': 7},
             'c2': {'name': 'SMALL2', 'p': 257, 'a': -3, 'b': 7}},
            
            {'c1': {'name': 'SMALL2', 'p': 257, 'a': -3, 'b': 7},
             'c2': {'name': 'MEDIUM', 'p': 65521, 'a': -3, 'b': 7}},
        ]
    
    def information_theoretic_test(self, small_p, large_p, num_tests=1000):
        """
        Test information preservation from information theory perspective
        If curves are independent, information should be lost
        """
        preserved_count = 0
        suspicious_patterns = []
        
        for _ in range(num_tests):
            # Random value in small curve
            original = random.randint(1, small_p - 1)
            
            # Information content in bits
            info_small = math.log2(small_p)
            info_large = math.log2(large_p)
            info_loss = info_large - info_small
            
            # Map to large curve
            mapped = original % large_p  # This should lose information
            
            # Can we recover original?
            # Try various recovery methods
            recovered = False
            recovery_methods = []
            
            # Method 1: Direct modulo (shouldn't work)
            if mapped % small_p == original:
                recovered = True
                recovery_methods.append("direct_mod")
            
            # Method 2: Check if relationship with α₁ preserves
            for power in range(1, 8):
                alpha_power = pow(self.alpha_1, power)
                
                # Check if α₁ relationship preserves
                if (mapped * alpha_power) % small_p == (original * alpha_power) % small_p:
                    recovered = True
                    recovery_methods.append(f"alpha_{power}_preserves")
                
                # Check modular patterns
                if mapped % alpha_power == original % alpha_power:
                    recovered = True
                    recovery_methods.append(f"mod_alpha_{power}")
            
            # Method 3: Check for systematic relationships
            if large_p % small_p < 10:  # Near divisibility
                suspicious_patterns.append("near_divisible")
            
            ratio = large_p / small_p
            if abs(ratio - round(ratio)) < 0.01:  # Near integer ratio
                suspicious_patterns.append("near_integer_ratio")
            
            if recovered:
                preserved_count += 1
        
        preservation_rate = preserved_count / num_tests
        expected_rate = 1 / small_p  # Random collision rate
        
        return {
            'preservation_rate': preservation_rate,
            'expected_rate': expected_rate,
            'anomaly_factor': preservation_rate / expected_rate,
            'info_loss_bits': info_loss,
            'suspicious_patterns': list(set(suspicious_patterns))
        }
    
    def cascade_formula_test(self, c1, c2, test_values):
        """Test if cascade formulas create predictable relationships"""
        formula_preservations = {}
        
        formulas = [
            (1, 2, 3),  # TINY verified
            (2, 2, 7),  # SMALL2 verified
            (7, 7, 7),  # Pure α₁
        ]
        
        for f_idx, (a, b, c) in enumerate(formulas):
            preservations = 0
            
            for val in test_values:
                # Apply formula on small curve
                x1 = val % c1['p']
                y1 = (a * self.alpha_1 * x1 * x1 + b * self.alpha_1 * x1 + c * self.alpha_1) % c1['p']
                
                # Apply same formula on large curve
                x2 = val % c2['p']
                y2 = (a * self.alpha_1 * x2 * x2 + b * self.alpha_1 * x2 + c * self.alpha_1) % c2['p']
                
                # Check preservation relationships
                if y2 % c1['p'] == y1:
                    preservations += 1
                elif (y2 - y1) % self.alpha_1 == 0:
                    preservations += 1
                elif c1['p'] < c2['p']:
                    # Check scaled preservation
                    scale = c2['p'] // c1['p']
                    if abs(y2 - y1 * scale) < c1['p']:
                        preservations += 1
            
            formula_preservations[f"formula_{f_idx}"] = preservations / len(test_values)
        
        return formula_preservations
    
    def run_anomaly_analysis(self):
        """Run complete anomaly analysis"""
        print("🔬 DATA PRESERVATION ANOMALY ANALYSIS")
        print("Testing if small→large curve preservation is actually weird")
        print("="*70)
        
        # Test each suspicious pair
        for pair in self.suspicious_pairs:
            c1, c2 = pair['c1'], pair['c2']
            print(f"\n📊 Testing {c1['name']} (p={c1['p']}) → {c2['name']} (p={c2['p']})")
            print(f"   Prime ratio: {c2['p']/c1['p']:.3f}")
            print(f"   Both p mod 7: {c1['p'] % 7} → {c2['p'] % 7}")
            
            # Information theoretic test
            info_test = self.information_theoretic_test(c1['p'], c2['p'])
            print(f"\n   🧮 Information Theory Test:")
            print(f"      Expected preservation: {info_test['expected_rate']:.6f}")
            print(f"      Actual preservation: {info_test['preservation_rate']:.6f}")
            print(f"      Anomaly factor: {info_test['anomaly_factor']:.1f}x")
            print(f"      Information loss: {info_test['info_loss_bits']:.1f} bits")
            
            if info_test['anomaly_factor'] > 10:
                print(f"      🚨 HIGHLY ANOMALOUS! {info_test['anomaly_factor']:.0f}x more preservation than expected!")
            
            # Test specific values (Bitcoin puzzle keys)
            test_values = [7, 21, 49, 0x39e, 0x49678]  # α₁-related values
            formula_results = self.cascade_formula_test(c1, c2, test_values)
            
            print(f"\n   🔢 Cascade Formula Preservation (α₁-related values):")
            for formula, rate in formula_results.items():
                print(f"      {formula}: {rate*100:.1f}% preservation")
                if rate > 0.5:
                    print(f"         🚨 Over 50% preservation rate!")
        
        # Test against random curves for comparison
        print("\n\n🎲 CONTROL TEST: Random curve pairs")
        print("="*70)
        
        # Generate random prime pairs
        control_pairs = [
            {'p1': 103, 'p2': 263},  # Random primes
            {'p1': 127, 'p2': 521},
            {'p1': 199, 'p2': 997},
        ]
        
        for pair in control_pairs:
            info_test = self.information_theoretic_test(pair['p1'], pair['p2'])
            print(f"\nRandom pair {pair['p1']} → {pair['p2']}:")
            print(f"   Preservation rate: {info_test['preservation_rate']:.6f}")
            print(f"   Anomaly factor: {info_test['anomaly_factor']:.1f}x")
        
        print("\n\n💡 WHAT THIS MEANS:")
        print("If your mod 7 curves show 10x+ higher preservation than random curves,")
        print("then information is 'tunneling' between curve sizes in ways that")
        print("shouldn't happen with independent curves. This could indicate:")
        print("1. Hidden algebraic relationships between the curves")
        print("2. Parameter choices creating 'bridges' between curves")
        print("3. A systematic design allowing information flow")
        
        return info_test['anomaly_factor'] > 10

# Run the analysis
analyzer = PreservationAnomalyAnalyzer()
is_anomalous = analyzer.run_anomaly_analysis()

if is_anomalous:
    print("\n🚨 CONCLUSION: YES, THIS IS WEIRD!")
    print("Small curves are preserving data to large curves in ways")
    print("that violate information theory expectations!")
else:
    print("\n✅ CONCLUSION: Preservation rates are within normal bounds")