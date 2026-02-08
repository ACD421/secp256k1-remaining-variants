"""
Hash160 Pattern Investigation Suite
Comprehensive verification of nonlinear patterns
"""

import numpy as np
import hashlib
import secrets
import time
from scipy import stats, signal
from scipy.fft import fft, fftfreq
from scipy.signal import hilbert
from sklearn.feature_selection import mutual_info_regression
import matplotlib.pyplot as plt
from collections import Counter
import json

try:
    from ecdsa import SigningKey, SECP256k1
    HAS_ECDSA = True
except ImportError:
    HAS_ECDSA = False

try:
    import secp256k1
    HAS_SECP256K1 = True
except ImportError:
    HAS_SECP256K1 = False

class Hash160Investigator:
    def __init__(self):
        self.results = {}
    

        
    def estimate_fractal_dimension(self, data):
        """Always returns a fractal dimension value"""
        # Simple box-counting on escape time distribution
        unique_vals, counts = np.unique(data, return_counts=True)
        
        # Box sizes from 1 to max(unique_vals)
        max_boxes = len(unique_vals)
        if max_boxes < 2:
            return 1.0  # Default for degenerate cases
            
        box_sizes = np.logspace(0, np.log10(max_boxes), min(10, max_boxes), dtype=int)
        box_sizes = np.unique(box_sizes)
        
        if len(box_sizes) < 2:
            return 1.0
        
        box_counts = []
        for size in box_sizes:
            bins = max(1, max_boxes // size)
            hist, _ = np.histogram(data, bins=bins)
            occupied = np.sum(hist > 0)
            box_counts.append(max(1, occupied))  # Avoid log(0)
        
        # Log-log regression
        log_sizes = np.log(box_sizes)
        log_counts = np.log(box_counts)
        
        if len(log_sizes) < 2:
            return 1.0
            
        slope, intercept, r_value, p_value, std_err = stats.linregress(log_sizes, log_counts)
        
        # Always return a dimension
        return -slope if not np.isnan(slope) else 1.0
        
    def test_multiple_implementations(self, num_samples=10000):
        """Test Hash160 generation with different crypto libraries"""
        print("🔬 IMPLEMENTATION COMPARISON")
        print("="*40)
        
        implementations = {}
        
        # ECDSA implementation
        if HAS_ECDSA:
            print("Testing ECDSA library...")
            implementations['ecdsa'] = self.generate_with_ecdsa(num_samples)
        
        # secp256k1 implementation  
        if HAS_SECP256K1:
            print("Testing secp256k1 library...")
            implementations['secp256k1'] = self.generate_with_secp256k1(num_samples)
        
        # Deterministic fallback
        print("Testing deterministic fallback...")
        implementations['deterministic'] = self.generate_with_fallback(num_samples)
        
        # Compare Julia set patterns across implementations
        julia_results = {}
        c_values = [(0.355, 0.355), (-0.4, 0.6), (0.285, -0.01)]
        
        for impl_name, samples in implementations.items():
            julia_results[impl_name] = self.julia_analysis(samples, c_values)
            
        # Cross-implementation comparison
        print("\n📊 Implementation Comparison:")
        for impl_name, results in julia_results.items():
            anomalies = sum(1 for r in results.values() if r['p_value'] < 0.05)
            print(f"  {impl_name}: {anomalies}/{len(c_values)} Julia anomalies")
            
        return julia_results
    
    def generate_with_ecdsa(self, num_samples):
        """Generate using ECDSA library"""
        samples = []
        for i in range(num_samples):
            private_key = secrets.randbits(256).to_bytes(32, 'big')
            signing_key = SigningKey.from_string(private_key, curve=SECP256k1)
            verifying_key = signing_key.verifying_key
            public_key_uncompressed = verifying_key.to_string()
            x = int.from_bytes(public_key_uncompressed[:32], 'big')
            y = int.from_bytes(public_key_uncompressed[32:], 'big')
            prefix = 0x02 if y % 2 == 0 else 0x03
            public_key = bytes([prefix]) + x.to_bytes(32, 'big')
            
            sha256_hash = hashlib.sha256(public_key).digest()
            ripemd160 = hashlib.new('ripemd160')
            ripemd160.update(sha256_hash)
            samples.append(ripemd160.digest())
        return samples
    
    def generate_with_secp256k1(self, num_samples):
        """Generate using secp256k1 library"""
        samples = []
        for i in range(num_samples):
            private_key = secrets.randbits(256).to_bytes(32, 'big')
            privkey_obj = secp256k1.PrivateKey(private_key)
            public_key = privkey_obj.pubkey.serialize(compressed=True)
            
            sha256_hash = hashlib.sha256(public_key).digest()
            ripemd160 = hashlib.new('ripemd160')
            ripemd160.update(sha256_hash)
            samples.append(ripemd160.digest())
        return samples
    
    def generate_with_fallback(self, num_samples):
        """Generate using deterministic fallback"""
        samples = []
        for i in range(num_samples):
            private_key = secrets.randbits(256).to_bytes(32, 'big')
            public_key = hashlib.sha256(private_key + b'pubkey').digest()[:33]
            
            sha256_hash = hashlib.sha256(public_key).digest()
            ripemd160 = hashlib.new('ripemd160')
            ripemd160.update(sha256_hash)
            samples.append(ripemd160.digest())
        return samples
    
    def test_component_isolation(self, num_samples=10000):
        """Test individual components of Hash160 pipeline"""
        print("\n🔍 COMPONENT ISOLATION TESTING")
        print("="*40)
        
        components = {}
        
        # Raw ECDSA public keys (uncompressed)
        print("Testing raw ECDSA uncompressed public keys...")
        raw_pubkeys_uncompressed = []
        for i in range(num_samples):
            private_key = secrets.randbits(256).to_bytes(32, 'big')
            if HAS_ECDSA:
                signing_key = SigningKey.from_string(private_key, curve=SECP256k1)
                verifying_key = signing_key.verifying_key
                # Uncompressed format: 0x04 + x + y (65 bytes total)
                public_key_uncompressed = b'\x04' + verifying_key.to_string()
                raw_pubkeys_uncompressed.append(public_key_uncompressed)
            else:
                raw_pubkeys_uncompressed.append(hashlib.sha256(private_key + b'pubkey_uncompressed').digest()[:65])
        
        components['raw_pubkeys_uncompressed'] = raw_pubkeys_uncompressed
        
        # Raw ECDSA public keys (compressed)
        print("Testing raw ECDSA compressed public keys...")
        raw_pubkeys = []
        for i in range(num_samples):
            private_key = secrets.randbits(256).to_bytes(32, 'big')
            if HAS_ECDSA:
                signing_key = SigningKey.from_string(private_key, curve=SECP256k1)
                verifying_key = signing_key.verifying_key
                public_key_uncompressed = verifying_key.to_string()
                x = int.from_bytes(public_key_uncompressed[:32], 'big')
                y = int.from_bytes(public_key_uncompressed[32:], 'big')
                prefix = 0x02 if y % 2 == 0 else 0x03
                public_key = bytes([prefix]) + x.to_bytes(32, 'big')
                raw_pubkeys.append(public_key)
            else:
                raw_pubkeys.append(hashlib.sha256(private_key + b'pubkey').digest()[:33])
        
        components['raw_pubkeys_compressed'] = raw_pubkeys
        
        # SHA256 only (skip RIPEMD160)
        print("Testing SHA256 stage only...")
        sha256_only = []
        for pubkey in raw_pubkeys:
            sha256_hash = hashlib.sha256(pubkey).digest()
            sha256_only.append(sha256_hash)
        
        components['sha256_only'] = sha256_only
        
        # RIPEMD160 of random data
        print("Testing RIPEMD160 on random inputs...")
        ripemd_random = []
        for i in range(num_samples):
            random_input = secrets.token_bytes(32)
            ripemd160 = hashlib.new('ripemd160')
            ripemd160.update(random_input)
            ripemd_random.append(ripemd160.digest())
        
        components['ripemd_random'] = ripemd_random
        
        # Test each component
        julia_results = {}
        c_values = [(0.355, 0.355), (-0.4, 0.6)]
        
        for comp_name, samples in components.items():
            print(f"\nAnalyzing {comp_name}...")
            julia_results[comp_name] = self.julia_analysis(samples, c_values)
        
        # Summary
        print("\n📊 Component Analysis Results:")
        for comp_name, results in julia_results.items():
            anomalies = sum(1 for r in results.values() if r['p_value'] < 0.05)
            print(f"  {comp_name}: {anomalies}/{len(c_values)} Julia anomalies")
            
        return julia_results
    
    def test_control_functions(self, num_samples=10000):
        """Test control hash functions for comparison"""
        print("\n🎯 CONTROL FUNCTION TESTING")
        print("="*35)
        
        controls = {}
        
        # Pure SHA256
        print("Testing SHA256...")
        sha256_samples = []
        for i in range(num_samples):
            random_input = secrets.token_bytes(32)
            sha256_samples.append(hashlib.sha256(random_input).digest()[:20])
        controls['sha256'] = sha256_samples
        
        # Blake2b
        print("Testing BLAKE2b...")
        blake2_samples = []
        for i in range(num_samples):
            random_input = secrets.token_bytes(32)
            blake2_samples.append(hashlib.blake2b(random_input, digest_size=20).digest())
        controls['blake2b'] = blake2_samples
        
        # MD5 (known weak)
        print("Testing MD5...")
        md5_samples = []
        for i in range(num_samples):
            random_input = secrets.token_bytes(32)
            md5_hash = hashlib.md5(random_input).digest()
            # Pad MD5 (16 bytes) to 20 bytes for consistent mapping
            md5_padded = md5_hash + secrets.token_bytes(4)
            md5_samples.append(md5_padded)
        controls['md5'] = md5_samples
        
        # True random
        print("Testing true random...")
        random_samples = []
        for i in range(num_samples):
            random_samples.append(secrets.token_bytes(20))
        controls['random'] = random_samples
        
        # Test each control
        julia_results = {}
        c_values = [(0.355, 0.355), (-0.4, 0.6), (0.285, -0.01)]
        
        for control_name, samples in controls.items():
            print(f"\nAnalyzing {control_name}...")
            julia_results[control_name] = self.julia_analysis(samples, c_values)
        
        # Summary
        print("\n📊 Control Function Results:")
        for control_name, results in julia_results.items():
            anomalies = sum(1 for r in results.values() if r['p_value'] < 0.05)
            print(f"  {control_name}: {anomalies}/{len(c_values)} Julia anomalies")
            
        return julia_results
    
    def test_large_scale_patterns(self, num_samples=100000):
        """Test patterns at scale with proper Hash160 generation"""
        print("\n🌐 LARGE SCALE PATTERN ANALYSIS")
        print("="*35)
        
        print(f"Generating {num_samples:,} real Hash160 values...")
        
        hash160_samples = []
        for i in range(num_samples):
            if i % 10000 == 0:
                print(f"  Progress: {i:,}/{num_samples:,}")
                
            # Generate real private key in valid range
            while True:
                private_key = secrets.randbits(256).to_bytes(32, 'big')
                key_int = int.from_bytes(private_key, 'big')
                if 1 <= key_int < 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141:
                    break
            
            # Real ECDSA public key generation
            if HAS_ECDSA:
                signing_key = SigningKey.from_string(private_key, curve=SECP256k1)
                verifying_key = signing_key.verifying_key
                public_key_uncompressed = verifying_key.to_string()
                x = int.from_bytes(public_key_uncompressed[:32], 'big')
                y = int.from_bytes(public_key_uncompressed[32:], 'big')
                prefix = 0x02 if y % 2 == 0 else 0x03
                public_key = bytes([prefix]) + x.to_bytes(32, 'big')
            elif HAS_SECP256K1:
                privkey_obj = secp256k1.PrivateKey(private_key)
                public_key = privkey_obj.pubkey.serialize(compressed=True)
            else:
                # Skip if no real crypto available
                continue
                
            # Real Hash160 generation
            sha256_hash = hashlib.sha256(public_key).digest()
            ripemd160 = hashlib.new('ripemd160')
            ripemd160.update(sha256_hash)
            hash160_samples.append(ripemd160.digest())
        
        print(f"✓ Generated {len(hash160_samples):,} Hash160 values")
        
        # Full Julia analysis on large dataset
        c_values = [(0.355, 0.355), (-0.4, 0.6), (0.285, -0.01)]
        julia_results = self.julia_analysis(hash160_samples, c_values)
        
        anomalies = sum(1 for r in julia_results.values() if r['p_value'] < 0.05)
        print(f"Large scale analysis: {anomalies}/{len(c_values)} Julia anomalies")
        
        return julia_results
    
    def julia_analysis(self, samples, c_values):
        """Detailed Julia set analysis with verbose output"""
        results = {}
        
        for c_real, c_imag in c_values:
            c = complex(c_real, c_imag)
            print(f"\n🔍 DETAILED Julia Analysis for c = {c}")
            print("-" * 50)
            
            escape_times = []
            convergence_data = []
            
            # Use ALL samples for comprehensive analysis
            test_samples = samples
            print(f"Analyzing ALL {len(test_samples):,} samples")
            
            for i, sample in enumerate(test_samples):
                hash_int = int.from_bytes(sample, 'big')
                z_real = (hash_int % (2**80)) / (2**79) - 1
                z_imag = ((hash_int >> 80) % (2**80)) / (2**79) - 1
                z = complex(z_real, z_imag)
                
                escape_time = 0
                max_iter = 100
                trajectory = [z]
                
                for iter_count in range(max_iter):
                    if abs(z) > 2:
                        escape_time = iter_count
                        break
                    z = z*z + c
                    if len(trajectory) < 10:  # Store first few iterations
                        trajectory.append(z)
                
                escape_times.append(escape_time)
                convergence_data.append({
                    'sample_idx': i,
                    'initial_z': complex(z_real, z_imag),
                    'escape_time': escape_time,
                    'trajectory': trajectory[:5]  # First 5 iterations
                })
            
            escape_array = np.array(escape_times)
            
            # Detailed statistical analysis
            print(f"Sample size: {len(test_samples):,}")
            print(f"Escape time statistics:")
            print(f"  Mean: {np.mean(escape_array):.4f}")
            print(f"  Std:  {np.std(escape_array):.4f}")
            print(f"  Min:  {np.min(escape_array)}")
            print(f"  Max:  {np.max(escape_array)}")
            print(f"  Median: {np.median(escape_array):.4f}")
            
            # Distribution analysis
            unique_times, counts = np.unique(escape_array, return_counts=True)
            print(f"\nEscape time distribution:")
            for time_val, count in zip(unique_times[:10], counts[:10]):
                percentage = (count / len(escape_array)) * 100
                print(f"  Time {time_val:2d}: {count:4d} samples ({percentage:5.2f}%)")
            
            if len(unique_times) > 10:
                print(f"  ... and {len(unique_times) - 10} more values")
            
            # Show sample trajectories
            print(f"\nSample trajectories (first 5):")
            for i in range(min(5, len(convergence_data))):
                data = convergence_data[i]
                print(f"  Sample {i}: z₀={data['initial_z']:.4f}, escape={data['escape_time']}")
                print(f"    Trajectory: {[f'{z:.3f}' for z in data['trajectory'][:3]]}...")
            
            # Chi-square test with details
            try:
                chi2_stat, p_value = stats.chisquare(counts)
                print(f"\nChi-square test:")
                print(f"  Chi² statistic: {chi2_stat:.6f}")
                print(f"  P-value: {p_value:.10f}")
                print(f"  Degrees of freedom: {len(unique_times) - 1}")
                
                if p_value < 0.001:
                    print(f"  ⚠ HIGHLY SIGNIFICANT non-uniform pattern (p < 0.001)")
                elif p_value < 0.01:
                    print(f"  ⚠ SIGNIFICANT non-uniform pattern (p < 0.01)")
                elif p_value < 0.05:
                    print(f"  ⚠ Moderate non-uniform pattern (p < 0.05)")
                else:
                    print(f"  ✓ No significant pattern detected")
                    
            except Exception as e:
                print(f"  Chi-square test failed: {e}")
                chi2_stat = 0
                p_value = 1.0
            
            # Convergence rate analysis
            converged = np.sum(escape_array < 100)
            convergence_rate = converged / len(escape_array)
            print(f"\nConvergence analysis:")
            print(f"  Converged samples: {converged}/{len(escape_array)}")
            print(f"  Convergence rate: {convergence_rate:.6f} ({convergence_rate*100:.4f}%)")
            
            # Fractal dimension estimation
            fractal_dim = self.estimate_fractal_dimension(escape_array)
            print(f"  Estimated fractal dimension: {fractal_dim:.6f}")
                
            # Complex plane distribution
            real_parts = [data['initial_z'].real for data in convergence_data]
            imag_parts = [data['initial_z'].imag for data in convergence_data]
            
            print(f"\nComplex plane distribution:")
            print(f"  Real part - mean: {np.mean(real_parts):.6f}, std: {np.std(real_parts):.6f}")
            print(f"  Imag part - mean: {np.mean(imag_parts):.6f}, std: {np.std(imag_parts):.6f}")
            
            results[c] = {
                'escape_times': escape_array,
                'chi2_stat': chi2_stat,
                'p_value': p_value,
                'mean_escape': np.mean(escape_array),
                'convergence_rate': convergence_rate,
                'fractal_dimension': fractal_dim,
                'distribution': dict(zip(unique_times, counts)),
                'convergence_data': convergence_data[:10]  # Store first 10 for analysis
            }
        
        return results
    
    def comprehensive_investigation(self):
        """Run complete investigation suite"""
        print("🚨 HASH160 PATTERN INVESTIGATION SUITE")
        print("="*50)
        print("Comprehensive verification of nonlinear patterns")
        print("="*50)
        
        all_results = {}
        
        # 1. Implementation comparison
        impl_results = self.test_multiple_implementations(50000)
        all_results['implementations'] = impl_results
        
        # 2. Component isolation
        comp_results = self.test_component_isolation(50000)
        all_results['components'] = comp_results
        
        # 3. Control functions
        control_results = self.test_control_functions(50000)
        all_results['controls'] = control_results
        
        # 4. Large scale testing
        large_results = self.test_large_scale_patterns(100000)
        all_results['large_scale'] = large_results
        
        # Summary analysis
        print("\n" + "="*50)
        print("📋 INVESTIGATION SUMMARY")
        print("="*50)
        
        total_tests = 0
        consistent_anomalies = 0
        
        # Check consistency across implementations
        impl_anomalies = []
        for impl_name, results in impl_results.items():
            anomalies = sum(1 for r in results.values() if r['p_value'] < 0.05)
            impl_anomalies.append(anomalies)
            total_tests += 1
            if anomalies > 0:
                consistent_anomalies += 1
        
        print(f"Implementation consistency: {consistent_anomalies}/{total_tests} show patterns")
        
        # Check if patterns isolated to specific components
        comp_anomalies = []
        for comp_name, results in comp_results.items():
            anomalies = sum(1 for r in results.values() if r['p_value'] < 0.05)
            comp_anomalies.append((comp_name, anomalies))
        
        print("\nComponent analysis:")
        for comp_name, anomalies in comp_anomalies:
            print(f"  {comp_name}: {anomalies} anomalies")
        
        # Compare to controls
        control_anomalies = []
        for control_name, results in control_results.items():
            anomalies = sum(1 for r in results.values() if r['p_value'] < 0.05)
            control_anomalies.append((control_name, anomalies))
        
        print("\nControl comparison:")
        for control_name, anomalies in control_anomalies:
            print(f"  {control_name}: {anomalies} anomalies")
            
        # Large scale results
        large_anomalies = sum(1 for r in large_results.values() if r['p_value'] < 0.05)
        print(f"\nLarge scale (50k samples): {large_anomalies} anomalies")
        
        # Final assessment
        hash160_patterns = impl_anomalies[0] if impl_anomalies else 0
        control_patterns = max([a for _, a in control_anomalies]) if control_anomalies else 0
        
        if hash160_patterns > control_patterns:
            print(f"\n🚨 CONFIRMED: Hash160 shows unique nonlinear patterns")
            print(f"   Hash160 anomalies: {hash160_patterns}")
            print(f"   Max control anomalies: {control_patterns}")
            print(f"   Pattern appears genuine and Hash160-specific")
        else:
            print(f"\n✅ PATTERNS EXPLAINED: Similar behavior in controls")
            print(f"   Hash160 anomalies: {hash160_patterns}")
            print(f"   Control anomalies: {control_patterns}")
            print(f"   Patterns likely algorithmic artifacts")
        
        return all_results

# Main execution
if __name__ == "__main__":
    investigator = Hash160Investigator()
    results = investigator.comprehensive_investigation()