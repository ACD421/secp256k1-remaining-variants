"""
NONLINEAR HASH160 ANALYSIS - JULIA SETS & HARMONICS
Testing ChatGPT's specific claims using proper nonlinear methods
"""

import numpy as np
import hashlib
import secrets
from scipy import stats, signal
from scipy.fft import fft, fftfreq
from scipy.signal import hilbert
from sklearn.feature_selection import mutual_info_regression
from sklearn.preprocessing import StandardScaler
import matplotlib.pyplot as plt
from collections import Counter
import time

try:
    from ecdsa import SigningKey, SECP256k1
    HAS_ECDSA = True
except ImportError:
    HAS_ECDSA = False
    print("⚠ Install ecdsa: pip install ecdsa")

class NonlinearAnalyzer:
    def __init__(self):
        self.ecdsa_available = HAS_ECDSA
    
    def generate_hash160_samples(self, num_samples):
        """Generate Hash160 samples with real ECDSA"""
        print(f"🔄 Generating {num_samples:,} Hash160 samples...")
        samples = []
        
        for i in range(num_samples):
            if i % 5000 == 0:
                print(f"  Progress: {i:,}/{num_samples:,}")
            
            # Generate private key
            private_key = secrets.randbits(256).to_bytes(32, 'big')
            
            if self.ecdsa_available:
                # Real ECDSA
                signing_key = SigningKey.from_string(private_key, curve=SECP256k1)
                verifying_key = signing_key.verifying_key
                public_key_uncompressed = verifying_key.to_string()
                x = int.from_bytes(public_key_uncompressed[:32], 'big')
                y = int.from_bytes(public_key_uncompressed[32:], 'big')
                prefix = 0x02 if y % 2 == 0 else 0x03
                public_key = bytes([prefix]) + x.to_bytes(32, 'big')
            else:
                # Fallback
                public_key = hashlib.sha256(private_key + b'pubkey').digest()[:33]
            
            # Hash160
            sha256_hash = hashlib.sha256(public_key).digest()
            ripemd160 = hashlib.new('ripemd160')
            ripemd160.update(sha256_hash)
            hash160 = ripemd160.digest()
            samples.append(hash160)
        
        print(f"✓ Generated {num_samples:,} samples")
        return samples
    
    def julia_set_analysis(self, samples, c_values):
        """Test Julia set convergence patterns in hash data"""
        print("\n🌀 JULIA SET CONVERGENCE ANALYSIS")
        print("="*50)
        
        results = {}
        
        for c_real, c_imag in c_values:
            c = complex(c_real, c_imag)
            print(f"\nTesting Julia set c = {c}")
            
            convergence_patterns = []
            escape_times = []
            
            for sample in samples:  # Test all samples
                # Convert hash160 to complex number
                hash_int = int.from_bytes(sample, 'big')
                # Normalize to [-2, 2] range
                z_real = (hash_int % (2**80)) / (2**79) - 1
                z_imag = ((hash_int >> 80) % (2**80)) / (2**79) - 1
                z = complex(z_real, z_imag)
                
                # Julia set iteration
                escape_time = 0
                max_iter = 100
                
                for i in range(max_iter):
                    if abs(z) > 2:
                        escape_time = i
                        break
                    z = z*z + c
                
                escape_times.append(escape_time)
                convergence_patterns.append(1 if escape_time < max_iter else 0)
            
            # Statistical analysis
            escape_array = np.array(escape_times)
            pattern_array = np.array(convergence_patterns)
            
            # Test for non-uniform distribution
            chi2_stat, p_value = stats.chisquare(np.bincount(escape_array))
            
            # Fractal dimension estimation
            fractal_dim = self.estimate_fractal_dimension(escape_array)
            
            results[c] = {
                'escape_times': escape_array,
                'convergence_rate': np.mean(pattern_array),
                'chi2_stat': chi2_stat,
                'p_value': p_value,
                'fractal_dimension': fractal_dim,
                'entropy': stats.entropy(np.bincount(escape_array) + 1e-10)
            }
            
            print(f"  Convergence rate: {np.mean(pattern_array):.4f}")
            print(f"  Mean escape time: {np.mean(escape_array):.2f}")
            print(f"  Fractal dimension: {fractal_dim:.4f}")
            print(f"  Distribution p-value: {p_value:.6f}")
            
            if p_value < 0.05:
                print(f"  ⚠ NON-UNIFORM pattern detected!")
            else:
                print(f"  ✓ Uniform distribution")
        
        return results
    
    def estimate_fractal_dimension(self, data):
        """Estimate fractal dimension using box-counting"""
        # Simple 1D fractal dimension estimation
        data_norm = (data - np.min(data)) / (np.max(data) - np.min(data) + 1e-10)
        
        scales = np.logspace(0.01, 1, 20)
        counts = []
        
        for scale in scales:
            bins = np.arange(0, 1 + scale, scale)
            hist, _ = np.histogram(data_norm, bins=bins)
            counts.append(np.sum(hist > 0))
        
        # Linear fit in log-log space
        log_scales = np.log(scales)
        log_counts = np.log(np.array(counts) + 1)
        
        slope, _, _, _, _ = stats.linregress(log_scales, log_counts)
        return -slope
    
    def harmonic_resonance_analysis(self, samples):
        """Advanced harmonic analysis beyond simple FFT"""
        print("\n🎵 HARMONIC RESONANCE ANALYSIS")
        print("="*40)
        
        # Convert samples to bit arrays
        bit_arrays = []
        for sample in samples:  # Use all samples
            bits = ''.join(format(byte, '08b') for byte in sample)
            bit_array = np.array([1 if b == '1' else -1 for b in bits])
            bit_arrays.append(bit_array)
        
        bit_matrix = np.array(bit_arrays)
        
        results = {}
        
        # 1. Cross-correlation analysis
        print("\n📊 Cross-correlation patterns:")
        cross_corrs = []
        for i in range(min(100, len(bit_arrays))):
            for j in range(i+1, min(100, len(bit_arrays))):
                corr = np.corrcoef(bit_arrays[i], bit_arrays[j])[0,1]
                cross_corrs.append(corr)
        
        cross_corr_array = np.array(cross_corrs)
        results['cross_correlation'] = {
            'mean': np.mean(cross_corr_array),
            'std': np.std(cross_corr_array),
            'max_corr': np.max(np.abs(cross_corr_array)),
            'significant_corrs': np.sum(np.abs(cross_corr_array) > 0.1)
        }
        
        print(f"  Mean cross-correlation: {np.mean(cross_corr_array):.6f}")
        print(f"  Max correlation: {np.max(np.abs(cross_corr_array)):.6f}")
        print(f"  Significant correlations (>0.1): {np.sum(np.abs(cross_corr_array) > 0.1)}")
        
        # 2. Phase analysis using Hilbert transform
        print("\n🌊 Phase coherence analysis:")
        phase_coherences = []
        
        for bit_pos in range(0, 160, 10):  # Sample every 10th bit
            bit_sequence = bit_matrix[:, bit_pos]
            
            # Hilbert transform for instantaneous phase
            analytic_signal = hilbert(bit_sequence)
            instantaneous_phase = np.angle(analytic_signal)
            
            # Phase coherence measure
            phase_coherence = np.abs(np.mean(np.exp(1j * instantaneous_phase)))
            phase_coherences.append(phase_coherence)
        
        results['phase_coherence'] = {
            'coherences': phase_coherences,
            'mean_coherence': np.mean(phase_coherences),
            'max_coherence': np.max(phase_coherences),
            'coherent_positions': np.sum(np.array(phase_coherences) > 0.1)
        }
        
        print(f"  Mean phase coherence: {np.mean(phase_coherences):.6f}")
        print(f"  Max phase coherence: {np.max(phase_coherences):.6f}")
        print(f"  Coherent positions: {np.sum(np.array(phase_coherences) > 0.1)}")
        
        # 3. Mutual information analysis
        print("\n🔗 Mutual information analysis:")
        mutual_infos = []
        
        for i in range(0, 160, 20):  # Sample positions
            for j in range(i+20, min(160, i+60), 20):
                mi = mutual_info_regression(
                    bit_matrix[:, i].reshape(-1, 1), 
                    bit_matrix[:, j]
                )[0]
                mutual_infos.append(mi)
        
        results['mutual_information'] = {
            'values': mutual_infos,
            'mean': np.mean(mutual_infos),
            'max': np.max(mutual_infos),
            'significant': np.sum(np.array(mutual_infos) > 0.1)
        }
        
        print(f"  Mean mutual information: {np.mean(mutual_infos):.6f}")
        print(f"  Max mutual information: {np.max(mutual_infos):.6f}")
        print(f"  Significant MI values (>0.1): {np.sum(np.array(mutual_infos) > 0.1)}")
        
        # 4. Harmonic frequency clustering
        print("\n🎼 Harmonic frequency clustering:")
        
        # FFT of each bit position across samples
        harmonic_clusters = []
        for bit_pos in range(160):
            bit_sequence = bit_matrix[:, bit_pos]
            fft_result = fft(bit_sequence)
            freqs = fftfreq(len(bit_sequence))
            
            # Find dominant frequencies
            power_spectrum = np.abs(fft_result)**2
            peak_indices = signal.find_peaks(power_spectrum, height=np.mean(power_spectrum)*2)[0]
            
            for peak_idx in peak_indices:
                harmonic_clusters.append({
                    'bit_position': bit_pos,
                    'frequency': freqs[peak_idx],
                    'power': power_spectrum[peak_idx],
                    'harmonic_ratio': freqs[peak_idx] * bit_pos if bit_pos > 0 else 0
                })
        
        # Cluster analysis
        if harmonic_clusters:
            frequencies = [h['frequency'] for h in harmonic_clusters]
            harmonic_ratios = [h['harmonic_ratio'] for h in harmonic_clusters]
            
            # Test for harmonic relationships (integer ratios)
            harmonic_relationships = 0
            for i, freq1 in enumerate(frequencies):
                for freq2 in frequencies[i+1:]:
                    if freq1 > 0 and freq2 > 0:
                        ratio = max(freq1, freq2) / min(freq1, freq2)
                        if abs(ratio - round(ratio)) < 0.1:  # Close to integer ratio
                            harmonic_relationships += 1
        else:
            harmonic_relationships = 0
        
        results['harmonic_clustering'] = {
            'total_clusters': len(harmonic_clusters),
            'harmonic_relationships': harmonic_relationships,
            'cluster_density': len(harmonic_clusters) / 160
        }
        
        print(f"  Total harmonic clusters: {len(harmonic_clusters)}")
        print(f"  Harmonic relationships: {harmonic_relationships}")
        print(f"  Cluster density: {len(harmonic_clusters) / 160:.4f}")
        
        return results
    
    def nonlinear_entropy_analysis(self, samples):
        """Nonlinear entropy measures"""
        print("\n🔢 NONLINEAR ENTROPY ANALYSIS")
        print("="*35)
        
        # Convert to bit matrix
        bit_arrays = []
        for sample in samples:  # Use all samples
            bits = ''.join(format(byte, '08b') for byte in sample)
            bit_array = np.array([int(b) for b in bits])
            bit_arrays.append(bit_array)
        
        bit_matrix = np.array(bit_arrays)
        
        # 1. Approximate entropy
        def approximate_entropy(data, m=2, r=0.1):
            N = len(data)
            
            def maxdist(xi, xj, m):
                return max([abs(ua - va) for ua, va in zip(xi, xj)])
            
            def phi(m):
                patterns = np.array([data[i:i+m] for i in range(N-m+1)])
                C = np.zeros(N-m+1)
                
                for i in range(N-m+1):
                    template = patterns[i]
                    matches = [j for j in range(N-m+1) 
                              if maxdist(template, patterns[j], m) <= r]
                    C[i] = len(matches) / (N-m+1.0)
                
                phi_val = np.mean(np.log(C))
                return phi_val
            
            return phi(m) - phi(m+1)
        
        # Calculate ApEn for each bit position
        apen_values = []
        for bit_pos in range(0, 160, 10):
            bit_sequence = bit_matrix[:, bit_pos]
            apen = approximate_entropy(bit_sequence)
            apen_values.append(apen)
        
        # 2. Sample entropy (improved version of ApEn)
        def sample_entropy(data, m=2, r=0.1):
            N = len(data)
            
            def chebyshev_distance(xi, xj):
                return max(abs(ua - va) for ua, va in zip(xi, xj))
            
            templates_m = [data[i:i+m] for i in range(N-m+1)]
            templates_m1 = [data[i:i+m+1] for i in range(N-m)]
            
            matches_m = 0
            matches_m1 = 0
            
            for i in range(len(templates_m)):
                for j in range(i+1, len(templates_m)):
                    if chebyshev_distance(templates_m[i], templates_m[j]) <= r:
                        matches_m += 1
                        if i < len(templates_m1) and j < len(templates_m1):
                            if chebyshev_distance(templates_m1[i], templates_m1[j]) <= r:
                                matches_m1 += 1
            
            if matches_m1 == 0:
                return float('inf')
            
            return -np.log(matches_m1 / matches_m)
        
        sampen_values = []
        for bit_pos in range(0, 160, 10):
            bit_sequence = bit_matrix[:, bit_pos]
            sampen = sample_entropy(bit_sequence)
            if not np.isinf(sampen):
                sampen_values.append(sampen)
        
        results = {
            'approximate_entropy': {
                'values': apen_values,
                'mean': np.mean(apen_values),
                'std': np.std(apen_values)
            },
            'sample_entropy': {
                'values': sampen_values,
                'mean': np.mean(sampen_values) if sampen_values else 0,
                'std': np.std(sampen_values) if sampen_values else 0
            }
        }
        
        print(f"Approximate entropy - mean: {np.mean(apen_values):.6f}, std: {np.std(apen_values):.6f}")
        print(f"Sample entropy - mean: {np.mean(sampen_values) if sampen_values else 0:.6f}")
        
        return results
    
    def comprehensive_nonlinear_analysis(self, num_samples=10000):
        """Run complete nonlinear analysis"""
        print("🔬 COMPREHENSIVE NONLINEAR HASH160 ANALYSIS")
        print("="*60)
        print("Testing Julia sets, harmonics, and nonlinear patterns")
        print("="*60)
        
        # Generate samples
        samples = self.generate_hash160_samples(num_samples)
        
        # Julia set analysis with multiple c values
        julia_c_values = [
            (0.355, 0.355),    # ChatGPT's first parameter
            (-0.4, 0.6),       # ChatGPT's second parameter  
            (0.285, -0.01),    # ChatGPT's third parameter
            (-0.75, 0.1),      # Additional test values
            (0.0, 1.0)
        ]
        
        julia_results = self.julia_set_analysis(samples, julia_c_values)
        harmonic_results = self.harmonic_resonance_analysis(samples)
        entropy_results = self.nonlinear_entropy_analysis(samples)
        
        # Summary analysis
        print("\n" + "="*60)
        print("📋 NONLINEAR ANALYSIS SUMMARY")
        print("="*60)
        
        # Check Julia set patterns
        julia_anomalies = 0
        for c, result in julia_results.items():
            if result['p_value'] < 0.05:
                julia_anomalies += 1
                print(f"⚠ Julia set anomaly detected for c={c}")
        
        if julia_anomalies > 0:
            print(f"\n🚨 JULIA SET PATTERNS DETECTED: {julia_anomalies}/{len(julia_c_values)} parameters show non-random behavior")
        else:
            print("\n✓ No significant Julia set patterns detected")
        
        # Check harmonic patterns
        harmonic_anomalies = []
        if harmonic_results['cross_correlation']['significant_corrs'] > 10:
            harmonic_anomalies.append("Cross-correlations")
        if harmonic_results['phase_coherence']['coherent_positions'] > 3:
            harmonic_anomalies.append("Phase coherence")
        if harmonic_results['mutual_information']['significant'] > 5:
            harmonic_anomalies.append("Mutual information")
        if harmonic_results['harmonic_clustering']['harmonic_relationships'] > 20:
            harmonic_anomalies.append("Harmonic relationships")
        
        if harmonic_anomalies:
            print(f"\n🚨 HARMONIC PATTERNS DETECTED: {', '.join(harmonic_anomalies)}")
        else:
            print("\n✓ No significant harmonic patterns detected")
        
        # Overall conclusion
        total_anomalies = julia_anomalies + len(harmonic_anomalies)
        if total_anomalies > 0:
            print(f"\n🎯 CONCLUSION: ChatGPT's claims VALIDATED")
            print(f"   {total_anomalies} types of nonlinear patterns detected")
            print(f"   Hash160 shows non-random structure in nonlinear analysis")
        else:
            print(f"\n❌ CONCLUSION: ChatGPT's claims not supported")
            print(f"   No significant nonlinear patterns detected")
            print(f"   Hash160 appears random under nonlinear analysis")
        
        return {
            'julia_results': julia_results,
            'harmonic_results': harmonic_results,
            'entropy_results': entropy_results,
            'anomaly_count': total_anomalies
        }

# Main execution
if __name__ == "__main__":
    analyzer = NonlinearAnalyzer()
    results = analyzer.comprehensive_nonlinear_analysis(num_samples=50000)