#!/usr/bin/env python3
"""
Buffer Underflow Analysis - Investigating how absent bytes create structure leaks
Theory: The absence of data (zero bytes) in private keys creates exploitable 
mathematical patterns through EC operations and hashing.
"""

import hashlib
import struct
import numpy as np
from typing import List, Tuple, Dict
import statistics
from collections import defaultdict

# Try to use fast libraries if available
try:
    import coincurve
    HAS_COINCURVE = True
    print("✅ Using coincurve for fast secp256k1")
except ImportError:
    HAS_COINCURVE = False
    print("⚠️ coincurve not found, using ecdsa")
    from ecdsa import SECP256k1, SigningKey

from Crypto.Hash import RIPEMD160

class BufferUnderflowAnalyzer:
    """Analyze how absent bytes (zeros) create exploitable patterns"""
    
    def __init__(self):
        self.use_coincurve = HAS_COINCURVE
        
    def scalar_mult_secp256k1(self, private_key: bytes) -> bytes:
        """Get compressed public key from private key"""
        try:
            if self.use_coincurve:
                privkey = coincurve.PrivateKey(private_key)
                return privkey.public_key.format(compressed=True)
            else:
                sk = SigningKey.from_string(private_key, curve=SECP256k1)
                vk = sk.verifying_key
                point = vk.pubkey.point
                x = point.x()
                y = point.y()
                prefix = 0x02 if (y % 2 == 0) else 0x03
                return bytes([prefix]) + x.to_bytes(32, 'big')
        except:
            return b'\x02' + b'\x00' * 32
    
    def hash160(self, data: bytes) -> bytes:
        """SHA256 + RIPEMD160"""
        sha256_hash = hashlib.sha256(data).digest()
        h = RIPEMD160.new()
        h.update(sha256_hash)
        return h.digest()
    
    def analyze_zero_patterns(self, num_samples: int = 1000):
        """Analyze how different zero patterns affect hash160 output"""
        print("\n🔬 ANALYZING ZERO PATTERN EFFECTS ON HASH160")
        print("="*60)
        
        results = {
            'sparse_keys': [],      # Keys with many zeros
            'dense_keys': [],       # Keys with few zeros
            'patterns': defaultdict(list)
        }
        
        # Test different zero patterns
        patterns_to_test = [
            ('all_zeros_except_last', lambda i: b'\x00' * 31 + bytes([i % 256])),
            ('all_zeros_except_first', lambda i: bytes([i % 256]) + b'\x00' * 31),
            ('sparse_scattered', lambda i: bytes([(i % 256 if j % 8 == 0 else 0) for j in range(32)])),
            ('single_byte_only', lambda i: b'\x00' * 15 + bytes([i % 256]) + b'\x00' * 16),
            ('two_bytes_only', lambda i: b'\x00' * 15 + bytes([i % 256, (i//256) % 256]) + b'\x00' * 15),
            ('small_value', lambda i: (i % 0x10000).to_bytes(32, 'big')),
            ('large_value', lambda i: (0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364140 - i).to_bytes(32, 'big')),
            ('incremental', lambda i: (i % (2**256)).to_bytes(32, 'big'))
        ]
        
        for pattern_name, pattern_func in patterns_to_test:
            print(f"\n📊 Testing pattern: {pattern_name}")
            pattern_hashes = []
            
            for i in range(num_samples):
                private_key = pattern_func(i)
                public_key = self.scalar_mult_secp256k1(private_key)
                hash160 = self.hash160(public_key)
                
                # Count zero bytes in private key
                zero_bytes = sum(1 for b in private_key if b == 0)
                
                pattern_hashes.append({
                    'private_key': private_key,
                    'public_key': public_key,
                    'hash160': hash160,
                    'zero_bytes': zero_bytes,
                    'pattern': pattern_name
                })
                
                if zero_bytes >= 28:  # Mostly zeros
                    results['sparse_keys'].append(hash160)
                elif zero_bytes <= 4:  # Mostly non-zero
                    results['dense_keys'].append(hash160)
                
                results['patterns'][pattern_name].append(hash160)
            
            # Analyze hash distribution for this pattern
            self._analyze_hash_distribution(pattern_hashes, pattern_name)
        
        # Compare sparse vs dense key hash distributions
        print("\n🔍 SPARSE vs DENSE KEY COMPARISON")
        print("="*60)
        self._compare_distributions(results['sparse_keys'], results['dense_keys'])
        
        return results
    
    def _analyze_hash_distribution(self, hashes: List[dict], pattern_name: str):
        """Analyze statistical properties of hash160 outputs"""
        # Bit frequency analysis
        bit_frequencies = [0] * 160
        byte_frequencies = defaultdict(int)
        
        for entry in hashes:
            hash160 = entry['hash160']
            
            # Analyze bit frequencies
            for byte_idx, byte_val in enumerate(hash160):
                for bit_idx in range(8):
                    if byte_val & (1 << bit_idx):
                        bit_frequencies[byte_idx * 8 + bit_idx] += 1
            
            # Track byte value frequencies
            for byte_val in hash160:
                byte_frequencies[byte_val] += 1
        
        # Calculate statistics
        total_hashes = len(hashes)
        bit_biases = []
        for bit_idx, count in enumerate(bit_frequencies):
            bias = abs(count / total_hashes - 0.5)
            if bias > 0.1:  # Significant bias
                bit_biases.append((bit_idx, count / total_hashes))
        
        if bit_biases:
            print(f"   ⚠️  Biased bits found:")
            for bit_idx, freq in sorted(bit_biases, key=lambda x: abs(x[1] - 0.5), reverse=True)[:5]:
                print(f"      Bit {bit_idx}: {freq:.1%} (expected 50%)")
        
        # Check for common byte values
        common_bytes = [(val, count) for val, count in byte_frequencies.items() 
                       if count > total_hashes * 20 / 256 * 1.5]  # 50% more than expected
        
        if common_bytes:
            print(f"   ⚠️  Common byte values:")
            for val, count in sorted(common_bytes, key=lambda x: x[1], reverse=True)[:5]:
                print(f"      0x{val:02x}: {count} times ({count/total_hashes/20*100:.1f}% vs expected 0.39%)")
    
    def _compare_distributions(self, sparse_hashes: List[bytes], dense_hashes: List[bytes]):
        """Compare hash distributions between sparse and dense keys"""
        if not sparse_hashes or not dense_hashes:
            print("   Insufficient data for comparison")
            return
        
        print(f"   Sparse keys (mostly zeros): {len(sparse_hashes)} samples")
        print(f"   Dense keys (few zeros): {len(dense_hashes)} samples")
        
        # Compare bit frequencies
        sparse_bits = self._calculate_bit_frequencies(sparse_hashes)
        dense_bits = self._calculate_bit_frequencies(dense_hashes)
        
        max_deviation = 0
        max_deviation_bit = 0
        
        for i in range(160):
            deviation = abs(sparse_bits[i] - dense_bits[i])
            if deviation > max_deviation:
                max_deviation = deviation
                max_deviation_bit = i
        
        print(f"\n   Maximum bit frequency deviation: {max_deviation:.1%} at bit {max_deviation_bit}")
        
        # Find bits that differ significantly
        significant_differences = []
        for i in range(160):
            if abs(sparse_bits[i] - dense_bits[i]) > 0.1:
                significant_differences.append({
                    'bit': i,
                    'sparse_freq': sparse_bits[i],
                    'dense_freq': dense_bits[i],
                    'difference': sparse_bits[i] - dense_bits[i]
                })
        
        if significant_differences:
            print(f"\n   ⚠️  SIGNIFICANT BIT DIFFERENCES FOUND!")
            print(f"   {len(significant_differences)} bits show >10% frequency difference")
            for diff in sorted(significant_differences, key=lambda x: abs(x['difference']), reverse=True)[:10]:
                print(f"      Bit {diff['bit']}: sparse={diff['sparse_freq']:.1%}, "
                      f"dense={diff['dense_freq']:.1%}, diff={diff['difference']:+.1%}")
    
    def _calculate_bit_frequencies(self, hashes: List[bytes]) -> List[float]:
        """Calculate bit frequencies for a set of hashes"""
        bit_counts = [0] * 160
        
        for hash_bytes in hashes:
            for byte_idx, byte_val in enumerate(hash_bytes):
                for bit_idx in range(8):
                    if byte_val & (1 << bit_idx):
                        bit_counts[byte_idx * 8 + bit_idx] += 1
        
        return [count / len(hashes) for count in bit_counts]
    
    def analyze_sha256_behavior(self):
        """Analyze how SHA256 behaves with sparse inputs"""
        print("\n🔬 SHA256 BEHAVIOR WITH SPARSE INPUTS")
        print("="*60)
        
        # Test how zeros propagate through SHA256
        test_cases = [
            (b'\x02' + b'\x00' * 32, "All zeros x-coordinate"),
            (b'\x02' + b'\x00' * 31 + b'\x01', "Single bit set at end"),
            (b'\x02' + b'\x01' + b'\x00' * 31, "Single bit set at start"),
            (b'\x02' + b'\xff' * 32, "All ones x-coordinate"),
            (b'\x02' + bytes(range(33)), "Sequential bytes"),
        ]
        
        for input_data, description in test_cases:
            sha256_output = hashlib.sha256(input_data).digest()
            print(f"\n   {description}:")
            print(f"   Input:  {input_data.hex()[:40]}...")
            print(f"   SHA256: {sha256_output.hex()[:40]}...")
            
            # Analyze bit diffusion
            set_bits_input = sum(bin(b).count('1') for b in input_data)
            set_bits_output = sum(bin(b).count('1') for b in sha256_output)
            print(f"   Input bits set: {set_bits_input}/264 ({set_bits_input/264*100:.1f}%)")
            print(f"   Output bits set: {set_bits_output}/256 ({set_bits_output/256*100:.1f}%)")
    
    def analyze_ec_point_patterns(self):
        """Analyze EC point patterns for small scalars"""
        print("\n🔬 EC POINT PATTERNS FOR SMALL SCALARS")
        print("="*60)
        
        # Analyze first 1000 points
        point_patterns = []
        
        for k in range(1, 1001):
            private_key = k.to_bytes(32, 'big')
            public_key = self.scalar_mult_secp256k1(private_key)
            
            # Extract x-coordinate
            x_bytes = public_key[1:33]
            
            # Analyze patterns
            leading_zeros = 0
            for byte in x_bytes:
                if byte == 0:
                    leading_zeros += 1
                else:
                    break
            
            set_bits = sum(bin(b).count('1') for b in x_bytes)
            
            point_patterns.append({
                'k': k,
                'x_bytes': x_bytes,
                'leading_zeros': leading_zeros,
                'set_bits': set_bits,
                'x_hex': x_bytes.hex()
            })
        
        # Find patterns
        print(f"\n   Small scalar patterns (k=1 to 1000):")
        
        # Average leading zeros
        avg_leading = statistics.mean(p['leading_zeros'] for p in point_patterns)
        print(f"   Average leading zero bytes: {avg_leading:.2f}")
        
        # Bit density
        avg_bits = statistics.mean(p['set_bits'] for p in point_patterns)
        print(f"   Average bits set: {avg_bits:.1f}/256 ({avg_bits/256*100:.1f}%)")
        
        # Find points with many leading zeros
        sparse_points = [p for p in point_patterns if p['leading_zeros'] >= 4]
        if sparse_points:
            print(f"\n   ⚠️  Found {len(sparse_points)} points with ≥4 leading zero bytes:")
            for p in sparse_points[:5]:
                print(f"      k={p['k']}: {p['leading_zeros']} leading zeros, x={p['x_hex'][:20]}...")
    
    def test_buffer_underflow_hypothesis(self):
        """Test the buffer underflow hypothesis directly"""
        print("\n🔬 TESTING BUFFER UNDERFLOW HYPOTHESIS")
        print("="*60)
        
        # Generate target hash
        target = bytes.fromhex("abc74eae09e3915ffb9ed4744d1d6447c457db08")
        
        # Test keys with increasing sparsity
        sparsity_results = []
        
        for zero_bytes in range(0, 32, 2):
            test_results = []
            
            for i in range(100):
                # Create key with specific number of zero bytes
                if zero_bytes == 0:
                    private_key = hashlib.sha256(f"test{i}".encode()).digest()
                else:
                    non_zero_bytes = 32 - zero_bytes
                    private_key = (i % (256 ** non_zero_bytes)).to_bytes(32, 'big')
                
                public_key = self.scalar_mult_secp256k1(private_key)
                hash160 = self.hash160(public_key)
                
                # Calculate hamming distance
                hamming_dist = sum(bin(a ^ b).count('1') for a, b in zip(hash160, target))
                
                test_results.append(hamming_dist)
            
            avg_hamming = statistics.mean(test_results)
            min_hamming = min(test_results)
            
            sparsity_results.append({
                'zero_bytes': zero_bytes,
                'avg_hamming': avg_hamming,
                'min_hamming': min_hamming
            })
            
            print(f"   {zero_bytes:2d} zero bytes: avg={avg_hamming:.1f}, min={min_hamming}")
        
        # Check for correlation
        zero_bytes_list = [r['zero_bytes'] for r in sparsity_results]
        avg_hamming_list = [r['avg_hamming'] for r in sparsity_results]
        
        # Simple correlation check
        if avg_hamming_list[0] > avg_hamming_list[-1]:
            print(f"\n   ⚠️  CORRELATION FOUND: More zeros → Lower hamming distance!")
            improvement = avg_hamming_list[0] - avg_hamming_list[-1]
            print(f"   Average improvement: {improvement:.1f} bits")
        
        return sparsity_results
    
    def analyze_hash160_cascading(self):
        """Analyze how patterns cascade through SHA256 -> RIPEMD160"""
        print("\n🔬 HASH160 CASCADE ANALYSIS")
        print("="*60)
        
        # Test specific patterns through the cascade
        patterns = [
            (b'\x00' * 32, "All zeros"),
            (b'\x00' * 31 + b'\x01', "Single bit"),
            (b'\x01' + b'\x00' * 31, "Leading bit"),
            (bytes([i for i in range(32)]), "Sequential"),
        ]
        
        for pattern, name in patterns:
            # Generate public key from pattern
            public_key = self.scalar_mult_secp256k1(pattern)
            
            # Step through the hash cascade
            sha256_output = hashlib.sha256(public_key).digest()
            hash160_output = self.hash160(public_key)
            
            print(f"\n   {name}:")
            print(f"   Private:  {pattern.hex()[:40]}...")
            print(f"   Public:   {public_key.hex()[:40]}...")
            print(f"   SHA256:   {sha256_output.hex()[:40]}...")
            print(f"   Hash160:  {hash160_output.hex()}")
            
            # Analyze bit preservation
            private_bits = sum(bin(b).count('1') for b in pattern)
            public_bits = sum(bin(b).count('1') for b in public_key)
            sha_bits = sum(bin(b).count('1') for b in sha256_output)
            hash160_bits = sum(bin(b).count('1') for b in hash160_output)
            
            print(f"   Bit density: private={private_bits}/256, public={public_bits}/264, "
                  f"sha256={sha_bits}/256, hash160={hash160_bits}/160")


def main():
    analyzer = BufferUnderflowAnalyzer()
    
    print("🔍 BUFFER UNDERFLOW INVESTIGATION")
    print("Theory: Absent bytes (zeros) create exploitable mathematical patterns")
    print("="*80)
    
    # Run all analyses
    analyzer.analyze_zero_patterns(num_samples=500)
    analyzer.analyze_sha256_behavior()
    analyzer.analyze_ec_point_patterns()
    sparsity_results = analyzer.test_buffer_underflow_hypothesis()
    analyzer.analyze_hash160_cascading()
    
    print("\n" + "="*80)
    print("🎯 CONCLUSION:")
    print("If sparse keys (many zeros) consistently produce different hash160")
    print("distributions than dense keys, it confirms the buffer underflow theory:")
    print("The ABSENCE of data creates exploitable structure.")
    print("="*80)


if __name__ == "__main__":
    main()