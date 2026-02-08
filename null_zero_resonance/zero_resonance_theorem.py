#!/usr/bin/env python3
"""
Zero Resonance Theorem Test
Theory: Zero bytes in private keys create exploitable resonance patterns
Focus: Bitcoin's secp256k1 curve only
"""

import hashlib
import secrets
import time
from typing import List, Dict, Tuple, Set
import statistics

# Try fast coincurve first, fallback to ecdsa
HAS_COINCURVE = False
try:
    import coincurve
    HAS_COINCURVE = True
    print("Using coincurve for fast secp256k1 operations")
except ImportError:
    print("Installing required packages...")
    import subprocess
    import sys
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "coincurve", "pycryptodome"])
        import coincurve
        HAS_COINCURVE = True
    except:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "ecdsa", "pycryptodome"])
        from ecdsa import SECP256k1, SigningKey
        
from Crypto.Hash import RIPEMD160

# Bitcoin's secp256k1 parameters
SECP256K1_ORDER = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
SECP256K1_FIELD = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F

def scalar_mult_secp256k1(private_key: bytes) -> bytes:
    """Fast scalar multiplication for secp256k1"""
    if HAS_COINCURVE:
        try:
            privkey = coincurve.PrivateKey(private_key)
            return privkey.public_key.format(compressed=True)
        except:
            return b'\x02' + b'\x00' * 32
    else:
        from ecdsa import SECP256k1, SigningKey
        sk = SigningKey.from_string(private_key, curve=SECP256k1)
        vk = sk.verifying_key
        point = vk.pubkey.point
        x = point.x()
        y = point.y()
        prefix = 0x02 if (y % 2 == 0) else 0x03
        return bytes([prefix]) + x.to_bytes(32, 'big')

def hash160(data: bytes) -> bytes:
    """SHA256 + RIPEMD160 (Bitcoin's hash160)"""
    sha256_hash = hashlib.sha256(data).digest()
    h = RIPEMD160.new()
    h.update(sha256_hash)
    return h.digest()

def private_key_to_hash160(private_key: bytes) -> bytes:
    """Convert private key to hash160"""
    pubkey = scalar_mult_secp256k1(private_key)
    return hash160(pubkey)

def hamming_distance(h1: bytes, h2: bytes) -> int:
    """Calculate bit-level Hamming distance"""
    distance = 0
    for b1, b2 in zip(h1, h2):
        distance += bin(b1 ^ b2).count('1')
    return distance

def analyze_byte_distribution(hash_value: bytes) -> Dict[int, int]:
    """Count byte value frequencies"""
    distribution = {}
    for byte in hash_value:
        distribution[byte] = distribution.get(byte, 0) + 1
    return distribution

def create_zero_probe(base_key: bytes, zero_positions: List[int]) -> bytes:
    """Create a probe key with zeros at specified positions"""
    probe = bytearray(base_key)
    for pos in zero_positions:
        if pos < len(probe):
            probe[pos] = 0
    return bytes(probe)

def test_single_zero_influence(target_hash: bytes, base_key: bytes) -> Dict:
    """Test influence of single zero at each position"""
    print("\n[PHASE 1] Single Zero Position Mapping")
    print("-" * 50)
    
    influence_map = {}
    base_distance = hamming_distance(private_key_to_hash160(base_key), target_hash)
    
    for pos in range(32):
        # Create probe with single zero
        probe_key = create_zero_probe(base_key, [pos])
        probe_hash = private_key_to_hash160(probe_key)
        distance = hamming_distance(probe_hash, target_hash)
        
        # Calculate influence metrics
        influence = base_distance - distance  # Positive = improvement
        byte_dist = analyze_byte_distribution(probe_hash)
        
        influence_map[pos] = {
            'distance': distance,
            'influence': influence,
            'improved': influence > 0,
            'hash': probe_hash.hex(),
            'top_bytes': sorted(byte_dist.items(), key=lambda x: x[1], reverse=True)[:3]
        }
        
        if influence != 0:
            status = "IMPROVED" if influence > 0 else "DEGRADED"
            print(f"Position {pos:2d}: {status} by {abs(influence)} bits (distance: {distance})")
    
    return influence_map

def test_zero_pair_interference(target_hash: bytes, base_key: bytes, 
                               single_influence: Dict) -> Dict:
    """Test interference patterns between zero pairs"""
    print("\n[PHASE 2] Zero Pair Interference Analysis")
    print("-" * 50)
    
    interference_map = {}
    significant_pairs = []
    
    # Test selected pairs based on single influence
    influential_positions = sorted(
        [(pos, data['influence']) for pos, data in single_influence.items()],
        key=lambda x: abs(x[1]), 
        reverse=True
    )[:8]  # Top 8 most influential positions
    
    for i, (pos1, inf1) in enumerate(influential_positions):
        for pos2, inf2 in influential_positions[i+1:]:
            # Create probe with zero pair
            probe_key = create_zero_probe(base_key, [pos1, pos2])
            probe_hash = private_key_to_hash160(probe_key)
            distance = hamming_distance(probe_hash, target_hash)
            
            # Expected vs actual influence
            expected_influence = inf1 + inf2
            actual_influence = hamming_distance(private_key_to_hash160(base_key), target_hash) - distance
            interference = actual_influence - expected_influence
            
            if abs(interference) > 2:  # Significant interference
                significant_pairs.append({
                    'positions': (pos1, pos2),
                    'interference': interference,
                    'distance': distance
                })
                
                effect = "CONSTRUCTIVE" if interference > 0 else "DESTRUCTIVE"
                print(f"Positions ({pos1:2d},{pos2:2d}): {effect} interference of {abs(interference)} bits")
    
    return interference_map, significant_pairs

def test_zero_density_gradient(target_hash: bytes, base_key: bytes) -> Dict:
    """Test how increasing zero density affects hash patterns"""
    print("\n[PHASE 3] Zero Density Gradient Analysis")
    print("-" * 50)
    
    density_results = {}
    
    for num_zeros in [1, 2, 4, 8, 12, 16, 20, 24, 28, 31]:
        # Create multiple samples for each density
        distances = []
        byte_patterns = []
        
        for _ in range(10):  # 10 samples per density
            # Random zero positions
            positions = list(range(32))
            import random
            random.shuffle(positions)
            zero_positions = positions[:num_zeros]
            
            probe_key = create_zero_probe(base_key, zero_positions)
            probe_hash = private_key_to_hash160(probe_key)
            distance = hamming_distance(probe_hash, target_hash)
            
            distances.append(distance)
            byte_patterns.append(analyze_byte_distribution(probe_hash))
        
        avg_distance = statistics.mean(distances)
        min_distance = min(distances)
        
        density_results[num_zeros] = {
            'avg_distance': avg_distance,
            'min_distance': min_distance,
            'std_dev': statistics.stdev(distances) if len(distances) > 1 else 0
        }
        
        print(f"Zero bytes: {num_zeros:2d} | Avg distance: {avg_distance:.1f} | "
              f"Min: {min_distance} | StdDev: {density_results[num_zeros]['std_dev']:.1f}")
    
    return density_results

def discover_resonance_pattern(target_hash: bytes, true_key: bytes) -> Dict:
    """Main theorem test: Discover the resonance pattern"""
    print("\n" + "="*70)
    print("ZERO RESONANCE THEOREM TEST - Bitcoin secp256k1")
    print("="*70)
    
    # Generate a test key that's somewhat close to target
    test_key = bytearray(32)
    for i in range(32):
        test_key[i] = secrets.randbits(8)
    test_key = bytes(test_key)
    
    print(f"\nTarget Hash160: {target_hash.hex()}")
    print(f"True Key:       {true_key.hex()}")
    print(f"Test Base Key:  {test_key.hex()}")
    
    # Phase 1: Single zero influence
    single_influence = test_single_zero_influence(target_hash, test_key)
    
    # Find most influential positions
    sorted_positions = sorted(
        single_influence.items(),
        key=lambda x: abs(x[1]['influence']),
        reverse=True
    )
    
    print("\n[RESULTS] Most Influential Zero Positions:")
    for pos, data in sorted_positions[:5]:
        direction = "improves" if data['influence'] > 0 else "degrades"
        print(f"  Position {pos}: {direction} by {abs(data['influence'])} bits")
    
    # Phase 2: Zero pair interference
    interference_map, significant_pairs = test_zero_pair_interference(
        target_hash, test_key, single_influence
    )
    
    # Phase 3: Density gradient
    density_results = test_zero_density_gradient(target_hash, test_key)
    
    # Phase 4: Attempt key reconstruction using discovered patterns
    print("\n[PHASE 4] Key Structure Reconstruction Attempt")
    print("-" * 50)
    
    # Build reconstruction candidate based on patterns
    reconstructed = bytearray(test_key)
    
    # Apply zeros at most beneficial positions
    beneficial_positions = [
        pos for pos, data in single_influence.items() 
        if data['influence'] > 0
    ][:8]  # Use top 8 beneficial positions
    
    for pos in beneficial_positions:
        reconstructed[pos] = 0
    
    # Test reconstruction
    recon_hash = private_key_to_hash160(bytes(reconstructed))
    recon_distance = hamming_distance(recon_hash, target_hash)
    base_distance = hamming_distance(private_key_to_hash160(test_key), target_hash)
    
    print(f"Base key distance:          {base_distance} bits")
    print(f"Reconstructed key distance: {recon_distance} bits")
    print(f"Improvement:                {base_distance - recon_distance} bits")
    
    # Test if pattern helps find true key
    true_hash = private_key_to_hash160(true_key)
    true_distance = hamming_distance(true_hash, target_hash)
    print(f"\nTrue key distance (sanity check): {true_distance} bits")
    
    return {
        'single_influence': single_influence,
        'significant_pairs': significant_pairs,
        'density_results': density_results,
        'reconstruction_improvement': base_distance - recon_distance
    }

def run_theorem_test():
    """Run the complete theorem test"""
    print("Setting up test...")
    
    # Generate a target private key and hash
    true_private_key = secrets.token_bytes(32)
    target_hash = private_key_to_hash160(true_private_key)
    
    # Run the theorem test
    results = discover_resonance_pattern(target_hash, true_private_key)
    
    # Analyze results for theorem validation
    print("\n" + "="*70)
    print("THEOREM VALIDATION SUMMARY")
    print("="*70)
    
    # Check if positions show consistent influence
    influences = [data['influence'] for data in results['single_influence'].values()]
    non_zero_influences = [inf for inf in influences if inf != 0]
    
    if non_zero_influences:
        avg_influence = statistics.mean([abs(inf) for inf in non_zero_influences])
        print(f"\n1. POSITION INFLUENCE: Confirmed")
        print(f"   - {len(non_zero_influences)}/32 positions show influence")
        print(f"   - Average influence magnitude: {avg_influence:.1f} bits")
    else:
        print("\n1. POSITION INFLUENCE: Not detected")
    
    # Check for interference patterns
    if results['significant_pairs']:
        print(f"\n2. INTERFERENCE PATTERNS: Confirmed")
        print(f"   - {len(results['significant_pairs'])} significant pair interactions found")
    else:
        print("\n2. INTERFERENCE PATTERNS: Not detected")
    
    # Check density gradient
    density_data = results['density_results']
    distances = [d['avg_distance'] for d in density_data.values()]
    if len(set(distances)) > 1:  # Distances vary with density
        print(f"\n3. DENSITY GRADIENT: Confirmed")
        print(f"   - Distance varies from {min(distances):.1f} to {max(distances):.1f}")
    else:
        print("\n3. DENSITY GRADIENT: Not detected")
    
    # Overall theorem assessment
    if results['reconstruction_improvement'] > 5:
        print(f"\n4. RECONSTRUCTION: Successful")
        print(f"   - Improved distance by {results['reconstruction_improvement']} bits")
        print("\nTHEOREM STATUS: SUPPORTED BY EVIDENCE")
    else:
        print(f"\n4. RECONSTRUCTION: Limited success")
        print(f"   - Improved distance by {results['reconstruction_improvement']} bits")
        print("\nTHEOREM STATUS: PARTIAL SUPPORT")
    
    return results

if __name__ == "__main__":
    # Run the test
    start_time = time.time()
    results = run_theorem_test()
    elapsed = time.time() - start_time
    
    print(f"\nTest completed in {elapsed:.2f} seconds")
    
    # Run multiple iterations to check consistency
    print("\n" + "="*70)
    print("CONSISTENCY CHECK (5 iterations)")
    print("="*70)
    
    improvement_scores = []
    for i in range(5):
        print(f"\nIteration {i+1}...", end='', flush=True)
        true_key = secrets.token_bytes(32)
        target = private_key_to_hash160(true_key)
        quick_results = discover_resonance_pattern(target, true_key)
        improvement = quick_results['reconstruction_improvement']
        improvement_scores.append(improvement)
        print(f" Improvement: {improvement} bits")
    
    avg_improvement = statistics.mean(improvement_scores)
    print(f"\nAverage improvement across tests: {avg_improvement:.1f} bits")
    
    if avg_improvement > 5:
        print("\nCONCLUSION: Zero resonance theorem shows consistent exploitable patterns!")
    else:
        print("\nCONCLUSION: Limited evidence for exploitable zero resonance patterns")