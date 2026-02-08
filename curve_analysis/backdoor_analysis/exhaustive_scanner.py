import hashlib
import os
import time
import threading
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import itertools
import math
from typing import List, Dict, Tuple, Set
import json

class ExhaustiveBackdoorScanner:
    """
    Comprehensive scanner for ECC backdoors with exhaustive enumeration
    """
    
    def __init__(self, max_iterations=1000000):
        # secp256k1 parameters
        self.p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
        self.a = 0
        self.b = 7
        self.n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
        self.gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
        self.gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
        
        self.max_iterations = max_iterations
        self.trap_door_candidates = defaultdict(list)
        self.statistical_anomalies = []
        self.pattern_cache = {}
        
    def fast_pow(self, base: int, exp: int, mod: int) -> int:
        """Optimized modular exponentiation"""
        result = 1
        base = base % mod
        while exp > 0:
            if exp % 2 == 1:
                result = (result * base) % mod
            exp = exp >> 1
            base = (base * base) % mod
        return result
    
    def extended_gcd(self, a: int, b: int) -> Tuple[int, int, int]:
        """Extended Euclidean Algorithm"""
        if a == 0:
            return b, 0, 1
        gcd, x1, y1 = self.extended_gcd(b % a, a)
        x = y1 - (b // a) * x1
        y = x1
        return gcd, x, y
    
    def mod_inverse(self, a: int, m: int) -> int:
        """Modular inverse using extended GCD"""
        gcd, x, _ = self.extended_gcd(a % m, m)
        if gcd != 1:
            raise ValueError("Modular inverse does not exist")
        return (x % m + m) % m
    
    def enumerate_trap_door_exhaustive(self, key_sequence: List[int], max_d_search: int = 100000) -> Dict:
        """
        Exhaustively search for trap door parameter d in key sequences
        Tests if next_key = d * current_key (mod n) for various relationships
        """
        print(f"Starting exhaustive trap door enumeration with {len(key_sequence)} keys...")
        print(f"Searching d values up to {max_d_search}")
        
        trap_doors = defaultdict(int)
        relationships = defaultdict(list)
        
        # Test different relationship patterns
        patterns_to_test = [
            ("direct", lambda curr, next_k: next_k),
            ("inverse", lambda curr, next_k: self.mod_inverse(next_k, self.n) if math.gcd(next_k, self.n) == 1 else 0),
            ("square", lambda curr, next_k: (next_k * next_k) % self.n),
            ("sqrt_attempt", lambda curr, next_k: self.fast_pow(next_k, (self.n + 1) // 4, self.n)),
            ("xor_pattern", lambda curr, next_k: curr ^ next_k),
            ("addition", lambda curr, next_k: (next_k - curr) % self.n),
        ]
        
        for pattern_name, transform_func in patterns_to_test:
            print(f"\nTesting {pattern_name} pattern...")
            
            for i in range(len(key_sequence) - 1):
                current_key = key_sequence[i]
                next_key = key_sequence[i + 1]
                
                if current_key == 0:
                    continue
                    
                try:
                    transformed_next = transform_func(current_key, next_key)
                    if transformed_next == 0:
                        continue
                        
                    # Calculate potential d: next = d * current (mod n)
                    current_inv = self.mod_inverse(current_key, self.n)
                    potential_d = (transformed_next * current_inv) % self.n
                    
                    trap_doors[potential_d] += 1
                    relationships[potential_d].append({
                        'pattern': pattern_name,
                        'index': i,
                        'current': current_key,
                        'next': next_key,
                        'transformed': transformed_next
                    })
                    
                except (ValueError, ZeroDivisionError):
                    continue
        
        # Find most frequent d values (potential trap doors)
        suspicious_d_values = [(d, count) for d, count in trap_doors.items() if count > 1]
        suspicious_d_values.sort(key=lambda x: x[1], reverse=True)
        
        return {
            'total_relationships_tested': sum(trap_doors.values()),
            'unique_d_values': len(trap_doors),
            'suspicious_d_values': suspicious_d_values[:50],  # Top 50
            'relationship_details': dict(relationships),
            'most_suspicious_d': suspicious_d_values[0] if suspicious_d_values else None
        }
    
    def deep_statistical_analysis(self, key_sequence: List[int]) -> Dict:
        """
        Deep statistical analysis of key sequences
        """
        print(f"Running deep statistical analysis on {len(key_sequence)} keys...")
        
        results = {
            'sequence_length': len(key_sequence),
            'bit_analysis': {},
            'difference_analysis': {},
            'periodicity_check': {},
            'hamming_weight_analysis': {},
            'autocorrelation': {}
        }
        
        # Convert keys to bit arrays for analysis
        bit_sequences = []
        for key in key_sequence:
            bit_seq = [(key >> i) & 1 for i in range(256)]
            bit_sequences.append(bit_seq)
        
        # Bit position analysis
        bit_counts = [0] * 256
        for bit_seq in bit_sequences:
            for i, bit in enumerate(bit_seq):
                bit_counts[i] += bit
        
        expected_ones = len(key_sequence) / 2
        suspicious_bits = []
        for i, count in enumerate(bit_counts):
            bias = abs(count - expected_ones) / len(key_sequence)
            if bias > 0.1:  # More than 10% bias
                suspicious_bits.append((i, count, bias))
        
        results['bit_analysis'] = {
            'bit_counts': bit_counts,
            'suspicious_bit_positions': suspicious_bits,
            'total_suspicious_bits': len(suspicious_bits)
        }
        
        # Difference analysis with multiple orders
        differences = {
            'first_order': [],
            'second_order': [],
            'third_order': []
        }
        
        # First order differences
        for i in range(len(key_sequence) - 1):
            diff = (key_sequence[i + 1] - key_sequence[i]) % self.n
            differences['first_order'].append(diff)
        
        # Second order differences
        for i in range(len(differences['first_order']) - 1):
            diff = (differences['first_order'][i + 1] - differences['first_order'][i]) % self.n
            differences['second_order'].append(diff)
        
        # Third order differences
        for i in range(len(differences['second_order']) - 1):
            diff = (differences['second_order'][i + 1] - differences['second_order'][i]) % self.n
            differences['third_order'].append(diff)
        
        # Analyze difference patterns
        for order, diffs in differences.items():
            if not diffs:
                continue
                
            diff_counter = Counter(diffs)
            repeated_diffs = [(diff, count) for diff, count in diff_counter.items() if count > 1]
            repeated_diffs.sort(key=lambda x: x[1], reverse=True)
            
            results['difference_analysis'][order] = {
                'total_differences': len(diffs),
                'unique_differences': len(diff_counter),
                'repeated_differences': repeated_diffs[:20],  # Top 20
                'most_common': diff_counter.most_common(10)
            }
        
        # Hamming weight analysis
        hamming_weights = [bin(key).count('1') for key in key_sequence]
        hamming_counter = Counter(hamming_weights)
        
        results['hamming_weight_analysis'] = {
            'weights': hamming_weights,
            'distribution': dict(hamming_counter),
            'mean_weight': sum(hamming_weights) / len(hamming_weights),
            'expected_weight': 128,  # Expected for 256-bit random
            'weight_bias': abs(sum(hamming_weights) / len(hamming_weights) - 128)
        }
        
        return results
    
    def parallel_pattern_search(self, key_sequence: List[int], num_threads: int = 8) -> Dict:
        """
        Parallel search for complex patterns using multiple threads
        """
        print(f"Starting parallel pattern search with {num_threads} threads...")
        
        def search_chunk(start_idx: int, end_idx: int, thread_id: int) -> Dict:
            local_patterns = defaultdict(int)
            
            for i in range(start_idx, min(end_idx, len(key_sequence) - 2)):
                if i % 10000 == 0:
                    print(f"Thread {thread_id}: Processing index {i}")
                
                # Look for arithmetic progressions
                a, b, c = key_sequence[i], key_sequence[i+1], key_sequence[i+2]
                
                # Check if b - a = c - b (arithmetic progression)
                if (b - a) % self.n == (c - b) % self.n:
                    diff = (b - a) % self.n
                    local_patterns[f'arithmetic_{diff}'] += 1
                
                # Check for geometric progressions: b/a = c/b
                if a != 0 and b != 0:
                    try:
                        ratio1 = (b * self.mod_inverse(a, self.n)) % self.n
                        ratio2 = (c * self.mod_inverse(b, self.n)) % self.n
                        if ratio1 == ratio2:
                            local_patterns[f'geometric_{ratio1}'] += 1
                    except ValueError:
                        pass
                
                # Check for linear recurrence: c = α*b + β*a (mod n)
                # Try small values of α and β
                for alpha in range(1, 20):
                    for beta in range(1, 20):
                        expected_c = (alpha * b + beta * a) % self.n
                        if expected_c == c:
                            local_patterns[f'recurrence_{alpha}_{beta}'] += 1
            
            return dict(local_patterns)
        
        # Split work among threads
        chunk_size = len(key_sequence) // num_threads
        futures = []
        
        with ThreadPoolExecutor(max_workers=num_threads) as executor:
            for i in range(num_threads):
                start_idx = i * chunk_size
                end_idx = start_idx + chunk_size if i < num_threads - 1 else len(key_sequence)
                future = executor.submit(search_chunk, start_idx, end_idx, i)
                futures.append(future)
            
            # Collect results
            all_patterns = defaultdict(int)
            for future in as_completed(futures):
                thread_patterns = future.result()
                for pattern, count in thread_patterns.items():
                    all_patterns[pattern] += count
        
        # Filter significant patterns
        significant_patterns = {k: v for k, v in all_patterns.items() if v > 2}
        
        return {
            'total_patterns_found': len(all_patterns),
            'significant_patterns': significant_patterns,
            'most_frequent_patterns': sorted(significant_patterns.items(), 
                                           key=lambda x: x[1], reverse=True)[:20]
        }
    
    def comprehensive_scan(self, key_file_path: str = None, key_sequence: List[int] = None) -> Dict:
        """
        Run comprehensive backdoor scan
        """
        if key_file_path:
            # Load keys from file
            with open(key_file_path, 'r') as f:
                lines = f.readlines()
            key_sequence = [int(line.strip(), 16) for line in lines if line.strip()]
        
        if not key_sequence:
            raise ValueError("No key sequence provided")
        
        print(f"Starting comprehensive scan of {len(key_sequence)} keys")
        print("This may take a while for large sequences...")
        
        start_time = time.time()
        
        results = {
            'scan_metadata': {
                'total_keys': len(key_sequence),
                'start_time': start_time,
                'scan_type': 'comprehensive'
            }
        }
        
        # 1. Exhaustive trap door enumeration
        print("\n" + "="*50)
        print("PHASE 1: EXHAUSTIVE TRAP DOOR ENUMERATION")
        print("="*50)
        results['trap_door_analysis'] = self.enumerate_trap_door_exhaustive(key_sequence)
        
        # 2. Deep statistical analysis
        print("\n" + "="*50)
        print("PHASE 2: DEEP STATISTICAL ANALYSIS")
        print("="*50)
        results['statistical_analysis'] = self.deep_statistical_analysis(key_sequence)
        
        # 3. Parallel pattern search
        print("\n" + "="*50)
        print("PHASE 3: PARALLEL PATTERN SEARCH")
        print("="*50)
        results['pattern_analysis'] = self.parallel_pattern_search(key_sequence)
        
        end_time = time.time()
        results['scan_metadata']['end_time'] = end_time
        results['scan_metadata']['total_duration'] = end_time - start_time
        
        return results
    
    def generate_report(self, results: Dict, output_file: str = "backdoor_scan_report.json"):
        """
        Generate detailed report
        """
        print(f"\nGenerating detailed report: {output_file}")
        
        # Add severity assessment
        severity_score = 0
        alerts = []
        
        # Check trap door analysis
        if results.get('trap_door_analysis', {}).get('suspicious_d_values'):
            top_d = results['trap_door_analysis']['suspicious_d_values'][0]
            if top_d[1] > 5:  # Appears more than 5 times
                severity_score += 50
                alerts.append(f"CRITICAL: Potential trap door 'd={top_d[0]}' found {top_d[1]} times")
        
        # Check statistical anomalies
        stat_analysis = results.get('statistical_analysis', {})
        if stat_analysis.get('bit_analysis', {}).get('total_suspicious_bits', 0) > 10:
            severity_score += 30
            alerts.append("HIGH: Multiple suspicious bit positions detected")
        
        # Check pattern analysis
        pattern_analysis = results.get('pattern_analysis', {})
        if pattern_analysis.get('significant_patterns'):
            severity_score += 20
            alerts.append("MEDIUM: Significant patterns detected in key sequence")
        
        results['security_assessment'] = {
            'severity_score': severity_score,
            'severity_level': 'CRITICAL' if severity_score >= 70 else 'HIGH' if severity_score >= 40 else 'MEDIUM' if severity_score >= 20 else 'LOW',
            'alerts': alerts
        }
        
        # Save report
        with open(output_file, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        return results

def main():
    """
    Main execution function
    """
    scanner = ExhaustiveBackdoorScanner(max_iterations=1000000)
    
    # Example with suspicious key sequence
    # Replace this with your actual suspicious keys
    suspicious_keys = [
        0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef,
        0x2345678901bcdef02345678901bcdef02345678901bcdef02345678901bcdef0,
        0x3456789012cdef013456789012cdef013456789012cdef013456789012cdef01,
        0x4567890123def0124567890123def0124567890123def0124567890123def012,
        0x56789012345ef012356789012345ef012356789012345ef012356789012345ef0,
        # Add more keys here...
    ]
    
    # Run comprehensive scan
    results = scanner.comprehensive_scan(key_sequence=suspicious_keys)
    
    # Generate report
    final_report = scanner.generate_report(results)
    
    print("\n" + "="*60)
    print("FINAL SECURITY ASSESSMENT")
    print("="*60)
    print(f"Severity Level: {final_report['security_assessment']['severity_level']}")
    print(f"Severity Score: {final_report['security_assessment']['severity_score']}/100")
    print("\nAlerts:")
    for alert in final_report['security_assessment']['alerts']:
        print(f"  • {alert}")
    
    print(f"\nDetailed report saved to: backdoor_scan_report.json")
    
    return final_report

if __name__ == "__main__":
    main()