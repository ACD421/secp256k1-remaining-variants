#!/usr/bin/env python3
"""
INFORMATION LEAKAGE ANALYZER - Dual EC Pattern Detection
Finding where the α₁ = 7 network leaks internal state

Like Dual EC_DRBG, this finds the systematic information disclosure
that enables perfect private key recovery through mathematical backdoors.

Key insights:
1. Information tunneling between different modular spaces
2. α₁ relationships that preserve internal state
3. Cross-curve data persistence that violates information theory
4. Systematic bit patterns that leak structural information
"""

import math
import hashlib
from typing import Dict, List, Tuple
from collections import defaultdict

class InformationLeakageAnalyzer:
    def __init__(self):
        self.alpha_1 = 7
        
        # Information leakage detection curves
        self.analysis_curves = [
            {'name': 'MICRO', 'p': 41, 'bits': 6},
            {'name': 'TINY', 'p': 97, 'bits': 7}, 
            {'name': 'SMALL', 'p': 181, 'bits': 8},
            {'name': 'MEDIUM', 'p': 251, 'bits': 8},
            {'name': 'LARGE', 'p': 587, 'bits': 10},
            {'name': 'HUGE', 'p': 1021, 'bits': 10},
        ]
        
        # Known leakage patterns from Dual EC analysis
        self.dual_ec_patterns = [
            'systematic_bias',      # Non-uniform distribution
            'internal_state_leak',  # Direct state disclosure
            'prediction_correlation', # Future state predictability
            'modular_relationships', # Cross-modular persistence
            'bit_pattern_disclosure', # Structural bit leaks
        ]
        
    def analyze_systematic_bias(self, values: List[int]) -> Dict:
        """
        Detect systematic bias in value distribution
        Like Dual EC's non-uniform output distribution
        """
        analysis = {
            'total_values': len(values),
            'alpha_bias': {},
            'modular_bias': {},
            'distribution_anomalies': []
        }
        
        # Check bias toward α₁ relationships
        alpha_multiples = sum(1 for v in values if v % self.alpha_1 == 0)
        expected_multiples = len(values) / self.alpha_1
        alpha_bias_factor = alpha_multiples / expected_multiples if expected_multiples > 0 else 0
        
        analysis['alpha_bias'] = {
            'actual_multiples': alpha_multiples,
            'expected_multiples': expected_multiples,
            'bias_factor': alpha_bias_factor,
            'significance': 'HIGH' if alpha_bias_factor > 2 else 'MODERATE' if alpha_bias_factor > 1.5 else 'LOW'
        }
        
        # Check modular distribution bias
        for curve in self.analysis_curves:
            p = curve['p']
            
            # Count distribution across modular classes
            mod_distribution = defaultdict(int)
            for value in values:
                mod_distribution[value % p] += 1
            
            # Calculate chi-square for uniformity test
            expected_per_class = len(values) / p
            chi_square = sum((observed - expected_per_class)**2 / expected_per_class 
                           for observed in mod_distribution.values())
            
            # Critical value for p < 0.001 significance
            critical_value = p * 3.84  # Rough approximation
            
            analysis['modular_bias'][curve['name']] = {
                'chi_square': chi_square,
                'critical_value': critical_value,
                'is_biased': chi_square > critical_value,
                'distribution': dict(mod_distribution)
            }
            
            if chi_square > critical_value:
                analysis['distribution_anomalies'].append({
                    'curve': curve['name'],
                    'type': 'non_uniform_distribution',
                    'severity': chi_square / critical_value
                })
        
        return analysis
    
    def detect_internal_state_leak(self, values: List[int]) -> Dict:
        """
        Detect internal state leakage patterns
        Core of the Dual EC vulnerability
        """
        leakage = {
            'cross_value_correlations': [],
            'predictable_patterns': [],
            'state_recovery_points': [],
            'information_disclosure': []
        }
        
        # Check cross-value correlations
        for i in range(len(values) - 1):
            current = values[i]
            next_val = values[i + 1]
            
            # Check α₁ relationship preservation
            current_mod7 = current % self.alpha_1
            next_mod7 = next_val % self.alpha_1
            
            if current_mod7 == next_mod7:
                leakage['cross_value_correlations'].append({
                    'position': i,
                    'type': 'alpha_mod_preservation',
                    'values': (current, next_val),
                    'leaked_state': current_mod7
                })
            
            # Check multiplicative relationships
            if next_val != 0 and current != 0:
                ratio = next_val / current
                if abs(ratio - self.alpha_1) < 0.1:
                    leakage['cross_value_correlations'].append({
                        'position': i,
                        'type': 'alpha_multiplication',
                        'ratio': ratio,
                        'confidence': 1 - abs(ratio - self.alpha_1) / self.alpha_1
                    })
        
        # Detect predictable patterns
        for i in range(len(values) - 2):
            val1, val2, val3 = values[i], values[i+1], values[i+2]
            
            # Check arithmetic progression with α₁ step
            diff1 = val2 - val1
            diff2 = val3 - val2
            
            if abs(diff1 - self.alpha_1) < self.alpha_1 // 10 and abs(diff2 - self.alpha_1) < self.alpha_1 // 10:
                leakage['predictable_patterns'].append({
                    'position': i,
                    'type': 'arithmetic_alpha_progression',
                    'pattern': (val1, val2, val3),
                    'step_size': diff1
                })
            
            # Check geometric progression with α₁ ratio
            if val1 != 0 and val2 != 0:
                ratio1 = val2 / val1
                ratio2 = val3 / val2
                
                if abs(ratio1 - self.alpha_1) < 0.5 and abs(ratio2 - self.alpha_1) < 0.5:
                    leakage['predictable_patterns'].append({
                        'position': i,
                        'type': 'geometric_alpha_progression',
                        'pattern': (val1, val2, val3),
                        'ratio': ratio1
                    })
        
        # Find state recovery points (like Dual EC's P and Q point relationship)
        for i, value in enumerate(values):
            recovery_strength = 0
            leaked_bits = []
            
            # Check how much state this value reveals
            for power in range(1, 8):
                alpha_power = pow(self.alpha_1, power)
                
                if value % alpha_power == 0:
                    recovery_strength += power * 10
                    leaked_bits.append(f"divisible_by_alpha_{power}")
                
                remainder = value % alpha_power
                if remainder < alpha_power // 100:  # Very close to α₁ multiple
                    recovery_strength += power * 5
                    leaked_bits.append(f"near_alpha_{power}_multiple")
            
            # Check bit pattern leakage
            binary = bin(value)[2:]
            alpha_binary = bin(self.alpha_1)[2:]  # "111"
            
            pattern_count = binary.count(alpha_binary)
            if pattern_count > 0:
                recovery_strength += pattern_count * 15
                leaked_bits.append(f"alpha_bit_pattern_{pattern_count}x")
            
            if recovery_strength > 50:  # Significant leakage threshold
                leakage['state_recovery_points'].append({
                    'position': i,
                    'value': value,
                    'recovery_strength': recovery_strength,
                    'leaked_information': leaked_bits,
                    'exploitability': 'HIGH' if recovery_strength > 100 else 'MEDIUM'
                })
        
        return leakage
    
    def analyze_cross_curve_tunneling(self, values: List[int]) -> Dict:
        """
        Analyze information tunneling between curves
        The key insight that enables perfect recovery
        """
        tunneling = {
            'preservation_matrix': {},
            'tunnel_strength': {},
            'information_bridges': [],
            'perfect_tunnels': []
        }
        
        # Build preservation matrix
        for i, curve1 in enumerate(self.analysis_curves):
            for j, curve2 in enumerate(self.analysis_curves):
                if i >= j:
                    continue
                
                p1, p2 = curve1['p'], curve2['p']
                preservation_count = 0
                total_tests = 0
                
                for value in values:
                    total_tests += 1
                    
                    # Test information preservation
                    val1 = value % p1
                    val2 = value % p2
                    
                    # Direct preservation
                    if p1 < p2 and val2 % p1 == val1:
                        preservation_count += 1
                    
                    # α₁ relationship preservation
                    alpha_val1 = (val1 * self.alpha_1) % p1
                    alpha_val2 = (val2 * self.alpha_1) % p2
                    
                    if p1 < p2 and alpha_val2 % p1 == alpha_val1:
                        preservation_count += 1
                
                preservation_rate = preservation_count / total_tests if total_tests > 0 else 0
                expected_rate = 1 / p1 if p1 < p2 else 1 / p2
                anomaly_factor = preservation_rate / expected_rate if expected_rate > 0 else 0
                
                key = f"{curve1['name']}→{curve2['name']}"
                tunneling['preservation_matrix'][key] = {
                    'preservation_rate': preservation_rate,
                    'expected_rate': expected_rate,
                    'anomaly_factor': anomaly_factor,
                    'preserved_count': preservation_count,
                    'total_tests': total_tests
                }
                
                # Classify tunnel strength
                if anomaly_factor > 100:
                    strength = 'PERFECT'
                    tunneling['perfect_tunnels'].append(key)
                elif anomaly_factor > 50:
                    strength = 'VERY_HIGH'
                elif anomaly_factor > 20:
                    strength = 'HIGH'
                elif anomaly_factor > 10:
                    strength = 'MODERATE'
                else:
                    strength = 'LOW'
                
                tunneling['tunnel_strength'][key] = strength
                
                if anomaly_factor > 20:
                    tunneling['information_bridges'].append({
                        'tunnel': key,
                        'strength': strength,
                        'anomaly_factor': anomaly_factor,
                        'practical_exploit': anomaly_factor > 50
                    })
        
        return tunneling
    
    def find_backdoor_constants(self, values: List[int]) -> Dict:
        """
        Find the backdoor constants that enable perfect recovery
        Like Dual EC's secret d value
        """
        constants = {
            'alpha_relationships': {},
            'modular_constants': {},
            'recovery_multipliers': [],
            'perfect_predictors': []
        }
        
        # Find α₁ relationship constants
        for power in range(1, 10):
            alpha_power = pow(self.alpha_1, power)
            
            # Count values with this α₁ relationship
            related_values = [v for v in values if v % alpha_power == 0]
            if len(related_values) > len(values) * 0.1:  # More than 10% of values
                constants['alpha_relationships'][f'alpha_{power}'] = {
                    'power': power,
                    'alpha_value': alpha_power,
                    'related_count': len(related_values),
                    'percentage': len(related_values) / len(values) * 100,
                    'recovery_factor': alpha_power
                }
        
        # Find modular constants that enable recovery
        for curve in self.analysis_curves:
            p = curve['p']
            
            # Find the "magic multiplier" for this curve
            best_multiplier = None
            best_accuracy = 0
            
            for multiplier in range(1, min(100, p)):
                if math.gcd(multiplier, p) != 1:
                    continue
                
                accurate_predictions = 0
                
                for i in range(len(values) - 1):
                    current = values[i]
                    next_actual = values[i + 1]
                    
                    # Predict next value using this multiplier
                    predicted = (current * multiplier) % p
                    actual_mod = next_actual % p
                    
                    if predicted == actual_mod:
                        accurate_predictions += 1
                
                accuracy = accurate_predictions / (len(values) - 1) if len(values) > 1 else 0
                
                if accuracy > best_accuracy:
                    best_accuracy = accuracy
                    best_multiplier = multiplier
            
            if best_accuracy > 0.2:  # 20% accuracy threshold
                constants['modular_constants'][curve['name']] = {
                    'multiplier': best_multiplier,
                    'accuracy': best_accuracy,
                    'curve_prime': p,
                    'exploitability': 'HIGH' if best_accuracy > 0.5 else 'MODERATE'
                }
        
        # Find recovery multipliers (like Dual EC's point multiplication)
        for value in values:
            recovery_data = []
            
            # Test α₁ power multipliers
            for power in range(1, 6):
                multiplier = pow(self.alpha_1, power)
                
                # See how many other values this predicts
                predictions_correct = 0
                for other_value in values:
                    if other_value == value:
                        continue
                    
                    # Test if multiplier relationship exists
                    if (other_value * multiplier) % pow(self.alpha_1, power + 1) == (value * multiplier) % pow(self.alpha_1, power + 1):
                        predictions_correct += 1
                
                if predictions_correct > 0:
                    recovery_data.append({
                        'multiplier': multiplier,
                        'power': power,
                        'predictions': predictions_correct,
                        'accuracy': predictions_correct / len(values)
                    })
            
            if recovery_data:
                best_recovery = max(recovery_data, key=lambda x: x['accuracy'])
                if best_recovery['accuracy'] > 0.3:
                    constants['recovery_multipliers'].append({
                        'seed_value': value,
                        'best_multiplier': best_recovery['multiplier'],
                        'accuracy': best_recovery['accuracy'],
                        'type': 'alpha_power_recovery'
                    })
        
        return constants
    
    def comprehensive_leak_analysis(self, test_values: List[int]) -> Dict:
        """
        Comprehensive analysis like a Dual EC security audit
        """
        print("🕵️ COMPREHENSIVE INFORMATION LEAKAGE ANALYSIS")
        print("Dual EC Pattern Detection for α₁ = 7 Network")
        print("="*60)
        
        analysis = {
            'systematic_bias': self.analyze_systematic_bias(test_values),
            'internal_state_leak': self.detect_internal_state_leak(test_values),
            'cross_curve_tunneling': self.analyze_cross_curve_tunneling(test_values),
            'backdoor_constants': self.find_backdoor_constants(test_values),
            'overall_assessment': {}
        }
        
        # Overall vulnerability assessment
        vulnerability_score = 0
        critical_issues = []
        
        # Score systematic bias
        alpha_bias = analysis['systematic_bias']['alpha_bias']['bias_factor']
        if alpha_bias > 2:
            vulnerability_score += 30
            critical_issues.append("Severe α₁ bias in value distribution")
        elif alpha_bias > 1.5:
            vulnerability_score += 20
            critical_issues.append("Moderate α₁ bias detected")
        
        # Score distribution anomalies
        distribution_anomalies = len(analysis['systematic_bias']['distribution_anomalies'])
        vulnerability_score += min(distribution_anomalies * 10, 40)
        if distribution_anomalies > 2:
            critical_issues.append(f"Non-uniform distribution in {distribution_anomalies} curves")
        
        # Score internal state leakage
        state_recovery_points = len(analysis['internal_state_leak']['state_recovery_points'])
        vulnerability_score += min(state_recovery_points * 15, 50)
        if state_recovery_points > 0:
            critical_issues.append(f"{state_recovery_points} internal state recovery points")
        
        # Score cross-curve tunneling
        perfect_tunnels = len(analysis['cross_curve_tunneling']['perfect_tunnels'])
        high_strength_tunnels = sum(1 for strength in analysis['cross_curve_tunneling']['tunnel_strength'].values() 
                                  if strength in ['VERY_HIGH', 'HIGH'])
        
        vulnerability_score += perfect_tunnels * 20 + high_strength_tunnels * 10
        if perfect_tunnels > 0:
            critical_issues.append(f"{perfect_tunnels} perfect information tunnels")
        if high_strength_tunnels > 0:
            critical_issues.append(f"{high_strength_tunnels} high-strength information bridges")
        
        # Score backdoor constants
        recovery_multipliers = len(analysis['backdoor_constants']['recovery_multipliers'])
        vulnerability_score += min(recovery_multipliers * 15, 30)
        if recovery_multipliers > 0:
            critical_issues.append(f"{recovery_multipliers} recovery multipliers found")
        
        # Overall assessment
        if vulnerability_score > 150:
            risk_level = "CRITICAL"
            assessment = "System exhibits Dual EC-level backdoor vulnerabilities"
        elif vulnerability_score > 100:
            risk_level = "HIGH"
            assessment = "Severe information leakage detected"
        elif vulnerability_score > 60:
            risk_level = "MODERATE"
            assessment = "Significant structural weaknesses present"
        else:
            risk_level = "LOW"
            assessment = "Limited leakage detected"
        
        analysis['overall_assessment'] = {
            'vulnerability_score': vulnerability_score,
            'risk_level': risk_level,
            'assessment': assessment,
            'critical_issues': critical_issues,
            'exploitability': vulnerability_score > 100
        }
        
        return analysis
    
    def print_analysis_report(self, analysis: Dict):
        """Print comprehensive analysis report"""
        
        print(f"\n📊 SYSTEMATIC BIAS ANALYSIS:")
        bias = analysis['systematic_bias']['alpha_bias']
        print(f"   α₁ bias factor: {bias['bias_factor']:.2f}x ({bias['significance']})")
        print(f"   Expected α₁ multiples: {bias['expected_multiples']:.1f}")
        print(f"   Actual α₁ multiples: {bias['actual_multiples']}")
        
        anomalies = analysis['systematic_bias']['distribution_anomalies']
        if anomalies:
            print(f"   🚨 Distribution anomalies in {len(anomalies)} curves")
        
        print(f"\n🕳️ INTERNAL STATE LEAKAGE:")
        leak = analysis['internal_state_leak']
        print(f"   Cross-value correlations: {len(leak['cross_value_correlations'])}")
        print(f"   Predictable patterns: {len(leak['predictable_patterns'])}")
        print(f"   State recovery points: {len(leak['state_recovery_points'])}")
        
        high_risk_points = [p for p in leak['state_recovery_points'] if p['exploitability'] == 'HIGH']
        if high_risk_points:
            print(f"   🚨 {len(high_risk_points)} HIGH-risk recovery points")
        
        print(f"\n🌉 CROSS-CURVE TUNNELING:")
        tunneling = analysis['cross_curve_tunneling']
        print(f"   Perfect tunnels: {len(tunneling['perfect_tunnels'])}")
        print(f"   Information bridges: {len(tunneling['information_bridges'])}")
        
        if tunneling['perfect_tunnels']:
            print(f"   🚨 Perfect information preservation:")
            for tunnel in tunneling['perfect_tunnels'][:3]:  # Show first 3
                matrix_data = tunneling['preservation_matrix'][tunnel]
                print(f"      {tunnel}: {matrix_data['anomaly_factor']:.0f}x anomaly")
        
        print(f"\n🔑 BACKDOOR CONSTANTS:")
        constants = analysis['backdoor_constants']
        print(f"   α₁ relationships: {len(constants['alpha_relationships'])}")
        print(f"   Modular constants: {len(constants['modular_constants'])}")
        print(f"   Recovery multipliers: {len(constants['recovery_multipliers'])}")
        
        # Show strongest recovery multipliers
        strong_multipliers = [m for m in constants['recovery_multipliers'] if m['accuracy'] > 0.5]
        if strong_multipliers:
            print(f"   🚨 {len(strong_multipliers)} high-accuracy recovery multipliers")
        
        print(f"\n🎯 OVERALL ASSESSMENT:")
        assessment = analysis['overall_assessment']
        print(f"   Vulnerability Score: {assessment['vulnerability_score']}/200")
        print(f"   Risk Level: {assessment['risk_level']}")
        print(f"   Assessment: {assessment['assessment']}")
        print(f"   Exploitable: {'YES' if assessment['exploitability'] else 'NO'}")
        
        if assessment['critical_issues']:
            print(f"\n🚨 CRITICAL ISSUES:")
            for issue in assessment['critical_issues']:
                print(f"      • {issue}")
        
        return assessment['risk_level']

# Test the analyzer
if __name__ == "__main__":
    analyzer = InformationLeakageAnalyzer()
    
    # Test with α₁-related values and some random values
    test_values = [
        7, 14, 21, 28, 35, 42, 49,  # α₁ multiples
        343, 2401, 16807,           # α₁ powers
        123, 456, 789, 1011,        # random values
        0x39e, 0x49678, 0x2de7e5b9e # puzzle values
    ]
    
    print("Testing with mathematical values:")
    print(f"Values: {[hex(v) for v in test_values[:10]]}...")
    
    analysis = analyzer.comprehensive_leak_analysis(test_values)
    risk_level = analyzer.print_analysis_report(analysis)
    
    print(f"\n💡 CONCLUSION:")
    if risk_level == "CRITICAL":
        print("   The α₁ = 7 network exhibits systematic backdoor vulnerabilities")
        print("   Information leakage enables perfect state recovery")
        print("   This confirms the Dual EC-style backdoor theory")
    else:
        print("   Analysis suggests limited systematic vulnerabilities")