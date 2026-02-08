"""
Julia Set Private Key Matching Test
Test if Julia analysis can match Hash160s to their corresponding private keys
"""

import numpy as np
import hashlib
import secrets
from scipy import stats
from sklearn.metrics import accuracy_score
import random
import time
import warnings

# Suppress numpy correlation warnings
warnings.filterwarnings('ignore', category=RuntimeWarning)

try:
    from ecdsa import SigningKey, SECP256k1
    HAS_ECDSA = True
except ImportError:
    HAS_ECDSA = False
    print("⚠ Install ecdsa: pip install ecdsa")

class JuliaMatchingTest:
    def __init__(self):
        self.julia_params = [(0.355, 0.355), (-0.4, 0.6), (0.285, -0.01)]
        
    def generate_keypair_dataset(self, num_pairs):
        """Generate private keys and their corresponding Hash160s"""
        print(f"🔑 Generating {num_pairs:,} keypairs...")
        
        private_keys = []
        hash160s = []
        
        for i in range(num_pairs):
            if i % 100 == 0:
                print(f"  Progress: {i:,}/{num_pairs:,}")
            
            # Generate valid private key
            while True:
                private_key = secrets.randbits(256).to_bytes(32, 'big')
                key_int = int.from_bytes(private_key, 'big')
                if 1 <= key_int < 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141:
                    break
            
            # Generate corresponding Hash160
            if HAS_ECDSA:
                signing_key = SigningKey.from_string(private_key, curve=SECP256k1)
                verifying_key = signing_key.verifying_key
                public_key_uncompressed = verifying_key.to_string()
                x = int.from_bytes(public_key_uncompressed[:32], 'big')
                y = int.from_bytes(public_key_uncompressed[32:], 'big')
                prefix = 0x02 if y % 2 == 0 else 0x03
                public_key = bytes([prefix]) + x.to_bytes(32, 'big')
            else:
                public_key = hashlib.sha256(private_key + b'pubkey').digest()[:33]
            
            sha256_hash = hashlib.sha256(public_key).digest()
            ripemd160 = hashlib.new('ripemd160')
            ripemd160.update(sha256_hash)
            hash160 = ripemd160.digest()
            
            private_keys.append(private_key)
            hash160s.append(hash160)
        
        print(f"✓ Generated {len(private_keys):,} keypairs")
        return private_keys, hash160s
    
    def fractal_dimension_signature(self, data_bytes, use_private_key=False):
        """Calculate fractal dimension signature from data"""
        if use_private_key:
            data_int = int.from_bytes(data_bytes, 'big')
        else:
            data_int = int.from_bytes(data_bytes, 'big')
        
        # Map to complex plane
        z_real = (data_int % (2**80)) / (2**79) - 1
        z_imag = ((data_int >> 80) % (2**80)) / (2**79) - 1
        z = complex(z_real, z_imag)
        
        # Collect escape times for all Julia parameters
        escape_times = []
        
        for c_real, c_imag in self.julia_params:
            c = complex(c_real, c_imag)
            current_z = z
            
            for i in range(100):
                if abs(current_z) > 2:
                    escape_times.append(i)
                    break
                current_z = current_z*current_z + c
            else:
                escape_times.append(99)
        
        # Calculate fractal dimension using box-counting
        if len(escape_times) < 2:
            return 1.0
            
        escape_times = np.array(escape_times)
        unique_vals, counts = np.unique(escape_times, return_counts=True)
        
        max_boxes = len(unique_vals)
        if max_boxes < 2:
            return 1.0
            
        box_sizes = np.logspace(0, np.log10(max_boxes), min(10, max_boxes), dtype=int)
        box_sizes = np.unique(box_sizes)
        
        if len(box_sizes) < 2:
            return 1.0
        
        box_counts = []
        for size in box_sizes:
            bins = max(1, max_boxes // size)
            hist, _ = np.histogram(escape_times, bins=bins)
            occupied = np.sum(hist > 0)
            box_counts.append(max(1, occupied))
        
        # Log-log regression
        log_sizes = np.log(box_sizes)
        log_counts = np.log(box_counts)
        
        if len(log_sizes) < 2:
            return 1.0
            
        slope, intercept, r_value, p_value, std_err = stats.linregress(log_sizes, log_counts)
        
        return -slope if not np.isnan(slope) else 1.0
    
    def julia_signature(self, data_bytes, use_private_key=False):
        """Extract comprehensive Julia set signature from data"""
        if use_private_key:
            data_int = int.from_bytes(data_bytes, 'big')
        else:
            data_int = int.from_bytes(data_bytes, 'big')
        
        # Map to complex plane
        z_real = (data_int % (2**80)) / (2**79) - 1
        z_imag = ((data_int >> 80) % (2**80)) / (2**79) - 1
        z = complex(z_real, z_imag)
        
        signature = []
        escape_times_all = []
        
        for c_real, c_imag in self.julia_params:
            c = complex(c_real, c_imag)
            
            # Julia set iteration
            escape_time = 0
            max_iter = 100
            current_z = z
            
            for i in range(max_iter):
                if abs(current_z) > 2:
                    escape_time = i
                    break
                current_z = current_z*current_z + c
            
            signature.append(escape_time)
            escape_times_all.append(escape_time)
        
        # Add fractal dimension as signature component
        fractal_dim = self.fractal_dimension_signature(data_bytes, use_private_key)
        signature.append(fractal_dim)
        
        return signature
    
    def julia_correlation_matrix(self, private_keys, hash160s):
        """Calculate Julia signature correlations between private keys and Hash160s"""
        print(f"\n🔍 Computing Julia signatures...")
        
        # Get Julia signatures for private keys
        privkey_signatures = []
        for i, privkey in enumerate(private_keys):
            if i % 100 == 0:
                print(f"  Private key signatures: {i:,}/{len(private_keys):,}")
            sig = self.julia_signature(privkey, use_private_key=True)
            privkey_signatures.append(sig)
        
        # Get Julia signatures for Hash160s
        hash160_signatures = []
        for i, h160 in enumerate(hash160s):
            if i % 100 == 0:
                print(f"  Hash160 signatures: {i:,}/{len(hash160s):,}")
            sig = self.julia_signature(h160, use_private_key=False)
            hash160_signatures.append(sig)
        
        print(f"\n📊 Computing correlation matrix...")
        
        # Compute correlation matrix
        correlation_matrix = np.zeros((len(private_keys), len(hash160s)))
        
        for i in range(len(private_keys)):
            if i % 50 == 0:
                print(f"  Correlations: {i:,}/{len(private_keys):,}")
            for j in range(len(hash160s)):
                # Compute correlation between signatures
                privkey_sig = np.array(privkey_signatures[i])
                hash160_sig = np.array(hash160_signatures[j])
                
                # Multiple correlation measures
                euclidean_dist = np.linalg.norm(privkey_sig - hash160_sig)
                
                # Robust correlation calculation
                if np.std(privkey_sig) == 0 or np.std(hash160_sig) == 0:
                    correlation = 1.0 if np.array_equal(privkey_sig, hash160_sig) else 0.0
                else:
                    corr_matrix = np.corrcoef(privkey_sig, hash160_sig)
                    correlation = corr_matrix[0, 1] if not np.isnan(corr_matrix[0, 1]) else 0.0
                
                # Focus on fractal dimension matching (last element of signature)
                fractal_dim_diff = abs(privkey_sig[-1] - hash160_sig[-1])
                
                # Combine into correlation score (higher = better match)
                correlation_matrix[i][j] = correlation - euclidean_dist * 0.001 - fractal_dim_diff * 10
        
        return correlation_matrix, privkey_signatures, hash160_signatures
    
    def match_using_julia(self, correlation_matrix):
        """Attempt to match private keys to Hash160s using Julia correlations"""
        print(f"\n🎯 Matching using Julia analysis...")
        
        num_keys = correlation_matrix.shape[0]
        
        # Find best matches using Julia correlations
        julia_matches = []
        used_hash160s = set()
        
        for i in range(num_keys):
            # Find Hash160 with highest correlation to this private key
            best_match = -1
            best_score = -float('inf')
            
            for j in range(num_keys):
                if j not in used_hash160s and correlation_matrix[i][j] > best_score:
                    best_score = correlation_matrix[i][j]
                    best_match = j
            
            julia_matches.append(best_match)
            if best_match != -1:
                used_hash160s.add(best_match)
        
        return julia_matches
    
    def blinded_matching_test(self, num_pairs=5000):
        """Main blinded test - can Julia analysis match keys to Hash160s?"""
        print("🚨 JULIA SET PRIVATE KEY MATCHING TEST")
        print("="*60)
        print("Testing if Julia analysis can match Hash160s to private keys")
        print("="*60)
        
        # Generate original keypairs
        original_privkeys, original_hash160s = self.generate_keypair_dataset(num_pairs)
        
        # Create shuffled/blinded copies
        print(f"\n🔀 Creating blinded test...")
        shuffled_hash160s = original_hash160s.copy()
        random.shuffle(shuffled_hash160s)
        
        # Show that they're shuffled
        matches_before = sum(1 for i in range(len(original_hash160s)) 
                           if original_hash160s[i] == shuffled_hash160s[i])
        print(f"Random matches after shuffle: {matches_before}/{num_pairs} ({matches_before/num_pairs*100:.2f}%)")
        
        # Attempt Julia-based matching
        correlation_matrix, privkey_sigs, hash160_sigs = self.julia_correlation_matrix(
            original_privkeys, shuffled_hash160s)
        
        julia_matches = self.match_using_julia(correlation_matrix)
        
        # Calculate true matches (need to find where shuffled Hash160s came from)
        print(f"\n📈 Evaluating Julia matching performance...")
        
        # Create mapping of shuffled Hash160s back to original positions
        original_to_shuffled = {}
        for i, orig_h160 in enumerate(original_hash160s):
            for j, shuf_h160 in enumerate(shuffled_hash160s):
                if orig_h160 == shuf_h160:
                    original_to_shuffled[i] = j
                    break
        
        # Count correct Julia matches
        correct_matches = 0
        for i in range(num_pairs):
            if julia_matches[i] == original_to_shuffled[i]:
                correct_matches += 1
        
        # Results
        julia_accuracy = correct_matches / num_pairs
        random_expected = 1.0 / num_pairs  # Expected random accuracy
        
        print(f"\n" + "="*60)
        print(f"📋 JULIA MATCHING RESULTS")
        print(f"="*60)
        print(f"Total keypairs tested: {num_pairs:,}")
        print(f"Julia correct matches: {correct_matches:,}")
        print(f"Julia accuracy: {julia_accuracy:.6f} ({julia_accuracy*100:.4f}%)")
        print(f"Random expected: {random_expected:.6f} ({random_expected*100:.4f}%)")
        print(f"Improvement over random: {julia_accuracy/random_expected:.2f}x")
        
        # Statistical significance
        if julia_accuracy > random_expected * 1.5:
            print(f"🚨 SIGNIFICANT IMPROVEMENT: Julia analysis shows exploitable patterns!")
            print(f"   This suggests Hash160 generation has detectable structure")
        elif julia_accuracy > random_expected * 1.1:
            print(f"⚠ MARGINAL IMPROVEMENT: Weak but detectable patterns")
        else:
            print(f"✅ NO SIGNIFICANT IMPROVEMENT: Patterns appear to be artifacts")
            print(f"   Julia analysis cannot meaningfully reverse Hash160s")
        
        # Show some example correlations
        print(f"\n🔍 Sample correlation analysis:")
        for i in range(min(5, num_pairs)):
            true_match = original_to_shuffled[i]
            julia_match = julia_matches[i]
            true_score = correlation_matrix[i][true_match]
            julia_score = correlation_matrix[i][julia_match] if julia_match != -1 else -999
            
            print(f"  Key {i}: True match score={true_score:.4f}, Julia match score={julia_score:.4f}")
        
        return {
            'total_pairs': num_pairs,
            'correct_matches': correct_matches,
            'julia_accuracy': julia_accuracy,
            'random_expected': random_expected,
            'improvement_factor': julia_accuracy / random_expected,
            'correlation_matrix': correlation_matrix
        }

# Main execution
if __name__ == "__main__":
    tester = JuliaMatchingTest()
    
    # Run the blinded matching test
    results = tester.blinded_matching_test(num_pairs=5000)  # Test with 5000 keypairs
    
    print(f"\n💡 To test with more keypairs:")
    print(f"   results = tester.blinded_matching_test(num_pairs=10000)")