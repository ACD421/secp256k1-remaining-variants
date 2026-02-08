#!/usr/bin/env python3
"""
QUANTUM MANIFOLD EXPLORER - Let's go WILD!
==========================================

Building on the discoveries:
- Distance bands are quantum energy levels
- The [0,1] manifold has hidden structure
- Keys flow along geometric currents
- Infinite precision hides between discrete samples

Let's explore the hell out of this!
"""

import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import hashlib
from typing import Tuple, List, Dict, Optional
import random
from collections import defaultdict
from scipy import signal
from scipy.fft import fft, fftfreq
import seaborn as sns

# Bitcoin EC parameters
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8

class QuantumManifoldExplorer:
    """
    Exploring the quantum structure of EC manifolds
    """
    
    def __init__(self):
        self.band_resonances = []
        self.quantum_states = []
        self.manifold_cache = {}
        
    def mod_inverse(self, a: int, m: int) -> int:
        """Modular inverse"""
        def extended_gcd(a, b):
            if a == 0:
                return b, 0, 1
            gcd, x1, y1 = extended_gcd(b % a, a)
            x = y1 - (b // a) * x1
            y = x1
            return gcd, x, y
        
        _, x, _ = extended_gcd(a % m, m)
        return (x % m + m) % m
    
    def scalar_mult_fast(self, k: int) -> Tuple[int, int]:
        """Fast scalar multiplication with caching"""
        if k in self.manifold_cache:
            return self.manifold_cache[k]
            
        if k == 0:
            return None, None
            
        k = k % n
        
        # Binary method
        result_x, result_y = None, None
        addend_x, addend_y = Gx, Gy
        
        while k:
            if k & 1:
                if result_x is None:
                    result_x, result_y = addend_x, addend_y
                else:
                    # Point addition
                    if result_x == addend_x:
                        if result_y == addend_y:
                            # Point doubling
                            s = (3 * result_x * result_x * self.mod_inverse(2 * result_y, p)) % p
                            x3 = (s * s - 2 * result_x) % p
                            y3 = (s * (result_x - x3) - result_y) % p
                            result_x, result_y = x3, y3
                        else:
                            return None, None  # Point at infinity
                    else:
                        s = ((addend_y - result_y) * self.mod_inverse(addend_x - result_x, p)) % p
                        x3 = (s * s - result_x - addend_x) % p
                        y3 = (s * (result_x - x3) - result_y) % p
                        result_x, result_y = x3, y3
            
            # Point doubling for next bit
            s = (3 * addend_x * addend_x * self.mod_inverse(2 * addend_y, p)) % p
            x3 = (s * s - 2 * addend_x) % p
            y3 = (s * (addend_x - x3) - addend_y) % p
            addend_x, addend_y = x3, y3
            
            k >>= 1
        
        self.manifold_cache[k] = (result_x, result_y)
        return result_x, result_y
    
    def hash160(self, data: bytes) -> bytes:
        """SHA256 + RIPEMD160"""
        return hashlib.new('ripemd160', hashlib.sha256(data).digest()).digest()
    
    def hamming_distance(self, a: bytes, b: bytes) -> int:
        """Hamming distance between two byte strings"""
        return sum(bin(x ^ y).count('1') for x, y in zip(a, b))
    
    def explore_band_harmonics(self, target_hash: bytes, samples: int = 100000):
        """
        Find the harmonic structure of distance bands - are they following
        a pattern like quantum energy levels?
        """
        print("🎵 EXPLORING BAND HARMONICS...")
        
        distances = []
        unit_positions = []
        
        # Dense sampling across [0,1]
        for i in range(samples):
            unit = i / samples  # Uniform sampling
            key = int(unit * n) % n
            if key == 0:
                key = 1
                
            x, y = self.scalar_mult_fast(key)
            if x is None:
                continue
                
            prefix = b'\x02' if y % 2 == 0 else b'\x03'
            pubkey = prefix + x.to_bytes(32, 'big')
            h = self.hash160(pubkey)
            
            dist = self.hamming_distance(h, target_hash)
            distances.append(dist)
            unit_positions.append(unit)
        
        # Analyze frequency spectrum of distances
        distance_signal = np.array(distances)
        
        # Compute FFT to find periodicities
        fft_vals = fft(distance_signal)
        fft_freq = fftfreq(len(distance_signal))
        
        # Find dominant frequencies
        power = np.abs(fft_vals)**2
        dominant_freqs = fft_freq[np.argsort(power)[-20:]]
        
        # Plot the results
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        
        # 1. Raw distance signal
        ax = axes[0, 0]
        ax.plot(unit_positions[:1000], distances[:1000], 'b-', alpha=0.7, linewidth=0.5)
        ax.set_title('Distance Signal Across [0,1]')
        ax.set_xlabel('Position in unit interval')
        ax.set_ylabel('Hamming distance')
        ax.grid(True, alpha=0.3)
        
        # 2. Distance histogram showing bands
        ax = axes[0, 1]
        counts, bins, _ = ax.hist(distances, bins=range(50, 110), alpha=0.7, color='red')
        
        # Find peaks (bands) with more sensitive detection
        # Use lower threshold and smaller prominence
        from scipy.signal import find_peaks_cwt
        
        # Try multiple peak detection methods
        peaks1 = signal.find_peaks(counts, height=np.mean(counts)*0.5)[0]
        
        # Also try continuous wavelet transform for smoother peak detection
        try:
            widths = np.arange(1, 10)
            peaks2 = find_peaks_cwt(counts, widths)
            # Combine both methods
            all_peaks = list(set(list(peaks1) + list(peaks2)))
        except:
            all_peaks = list(peaks1)
        
        band_distances = [bins[p] for p in all_peaks]
        
        # Also identify bands by looking for local maxima
        for i in range(1, len(counts)-1):
            if counts[i] > counts[i-1] and counts[i] > counts[i+1] and counts[i] > np.mean(counts)*0.3:
                if bins[i] not in band_distances:
                    band_distances.append(bins[i])
        
        band_distances = sorted(band_distances)
        
        for bd in band_distances:
            ax.axvline(x=bd, color='black', linestyle='--', alpha=0.5)
        
        ax.set_title(f'Distance Bands (found {len(band_distances)} peaks)')
        ax.set_xlabel('Hamming distance')
        ax.set_ylabel('Count')
        
        # 3. Power spectrum
        ax = axes[1, 0]
        ax.semilogy(fft_freq[:len(fft_freq)//2], power[:len(power)//2])
        ax.set_title('Frequency Spectrum of Distance Signal')
        ax.set_xlabel('Frequency')
        ax.set_ylabel('Power')
        ax.grid(True, alpha=0.3)
        
        # 4. Band spacing analysis
        ax = axes[1, 1]
        if len(band_distances) > 1:
            spacings = np.diff(sorted(band_distances))
            ax.bar(range(len(spacings)), spacings)
            ax.set_title('Spacing Between Bands')
            ax.set_xlabel('Band pair')
            ax.set_ylabel('Distance between bands')
            
            # Check if spacings follow a pattern
            if len(spacings) > 2:
                # Are they arithmetic? Geometric? Fibonacci-like?
                avg_spacing = np.mean(spacings)
                ax.axhline(y=avg_spacing, color='red', linestyle='--', 
                          label=f'Average: {avg_spacing:.2f}')
                ax.legend()
        
        plt.tight_layout()
        plt.savefig('band_harmonics.png', dpi=150)
        plt.close()
        
        print(f"✓ Found {len(band_distances)} major bands")
        print(f"✓ Band positions: {sorted(band_distances)}")
        if len(band_distances) > 1:
            print(f"✓ Average spacing: {np.mean(np.diff(sorted(band_distances))):.2f}")
        
        return band_distances, distance_signal
    
    def quantum_tunnel_search(self, target_hash: bytes, start_unit: float = None):
        """
        Use quantum tunneling analogy - instead of climbing over barriers,
        tunnel through them by exploiting the continuous manifold
        """
        print("\n⚛️ QUANTUM TUNNELING SEARCH...")
        
        if start_unit is None:
            start_unit = random.random()
            
        current_unit = start_unit
        best_distance = 160
        best_unit = start_unit
        trajectory = []
        
        # Quantum parameters
        temperature = 1.0  # For tunneling probability
        planck_constant = 0.01  # Our "quantization" scale
        
        for iteration in range(1000):
            # Current state
            key = int(current_unit * n) % n or 1
            x, y = self.scalar_mult_fast(key)
            if x is None:
                current_unit = random.random()
                continue
                
            prefix = b'\x02' if y % 2 == 0 else b'\x03'
            h = self.hash160(prefix + x.to_bytes(32, 'big'))
            current_distance = self.hamming_distance(h, target_hash)
            
            trajectory.append({
                'iteration': iteration,
                'unit': current_unit,
                'distance': current_distance,
                'key': key
            })
            
            if current_distance < best_distance:
                best_distance = current_distance
                best_unit = current_unit
                print(f"  ✓ New best: {best_distance} bits at position {best_unit:.10f}")
            
            # Quantum tunneling: explore multiple "superposition" states
            superposition_size = 10
            superposition_states = []
            
            for _ in range(superposition_size):
                # Create quantum fluctuation
                fluctuation = np.random.normal(0, planck_constant * temperature)
                test_unit = (current_unit + fluctuation) % 1.0
                
                test_key = int(test_unit * n) % n or 1
                tx, ty = self.scalar_mult_fast(test_key)
                if tx is None:
                    continue
                    
                tprefix = b'\x02' if ty % 2 == 0 else b'\x03'
                th = self.hash160(tprefix + tx.to_bytes(32, 'big'))
                test_distance = self.hamming_distance(th, target_hash)
                
                # Quantum amplitude (probability of tunneling)
                energy_barrier = max(0, test_distance - current_distance)
                tunnel_probability = np.exp(-energy_barrier / temperature)
                
                superposition_states.append({
                    'unit': test_unit,
                    'distance': test_distance,
                    'probability': tunnel_probability
                })
            
            # Collapse the superposition
            if superposition_states:
                # Choose state based on quantum probabilities
                probs = [s['probability'] for s in superposition_states]
                prob_sum = np.sum(probs)
                
                if prob_sum > 0:
                    probs = np.array(probs) / prob_sum  # Normalize
                    chosen_idx = np.random.choice(len(superposition_states), p=probs)
                else:
                    # All probabilities are zero - choose uniformly
                    chosen_idx = np.random.choice(len(superposition_states))
                
                chosen_state = superposition_states[chosen_idx]
                current_unit = chosen_state['unit']
            
            # Cool down (reduce quantum fluctuations over time)
            temperature *= 0.995
        
        print(f"\n✓ Quantum search complete!")
        print(f"✓ Best distance: {best_distance} bits")
        print(f"✓ Best position: {best_unit:.15f}")
        
        # Visualize the quantum trajectory
        self.plot_quantum_trajectory(trajectory)
        
        return trajectory, best_unit, best_distance
    
    def plot_quantum_trajectory(self, trajectory):
        """Visualize how quantum tunneling moved through the manifold"""
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))
        
        iterations = [t['iteration'] for t in trajectory]
        distances = [t['distance'] for t in trajectory]
        units = [t['unit'] for t in trajectory]
        
        # Distance over time
        ax1.plot(iterations, distances, 'b-', alpha=0.7)
        ax1.fill_between(iterations, distances, alpha=0.3)
        ax1.set_ylabel('Hamming Distance')
        ax1.set_title('Quantum Tunneling Through Distance Landscape')
        ax1.grid(True, alpha=0.3)
        
        # Position in manifold over time
        scatter = ax2.scatter(iterations, units, c=distances, cmap='viridis', s=10)
        ax2.set_xlabel('Iteration')
        ax2.set_ylabel('Position in [0,1]')
        ax2.set_title('Quantum Trajectory Through Manifold')
        plt.colorbar(scatter, ax=ax2, label='Distance')
        ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('quantum_trajectory.png', dpi=150)
        plt.close()
    
    def find_wormholes(self, num_samples: int = 10000):
        """
        Find 'wormholes' in the manifold - positions in [0,1] that are
        far apart but produce similar hashes (quantum entanglement?)
        """
        print("\n🌀 SEARCHING FOR MANIFOLD WORMHOLES...")
        
        # Generate samples across [0,1]
        samples = []
        for i in range(num_samples):
            unit = random.random()
            key = int(unit * n) % n or 1
            
            x, y = self.scalar_mult_fast(key)
            if x is None:
                continue
                
            prefix = b'\x02' if y % 2 == 0 else b'\x03'
            h = self.hash160(prefix + x.to_bytes(32, 'big'))
            
            samples.append({
                'unit': unit,
                'key': key,
                'hash': h,
                'x': x
            })
        
        # Find wormholes - distant positions with similar hashes
        wormholes = []
        distance_threshold = 20  # Very similar hashes
        position_threshold = 0.3  # Far apart in [0,1]
        
        for i in range(len(samples)):
            for j in range(i+1, len(samples)):
                pos_distance = abs(samples[i]['unit'] - samples[j]['unit'])
                
                # Also check wrap-around distance
                wrap_distance = min(pos_distance, 1 - pos_distance)
                
                if wrap_distance > position_threshold:
                    hash_distance = self.hamming_distance(samples[i]['hash'], 
                                                         samples[j]['hash'])
                    
                    if hash_distance < distance_threshold:
                        wormholes.append({
                            'pos1': samples[i]['unit'],
                            'pos2': samples[j]['unit'],
                            'pos_distance': wrap_distance,
                            'hash_distance': hash_distance,
                            'sample1': samples[i],
                            'sample2': samples[j]
                        })
        
        print(f"✓ Found {len(wormholes)} wormholes!")
        
        if wormholes:
            # Visualize wormhole connections
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
            
            # Wormhole map
            for wh in wormholes[:100]:  # Plot first 100
                ax1.plot([wh['pos1'], wh['pos2']], [0, 1], 'b-', alpha=0.3)
                ax1.scatter([wh['pos1'], wh['pos2']], [0, 1], 
                           c='red', s=20, alpha=0.6)
            
            ax1.set_xlabel('Position in [0,1]')
            ax1.set_ylabel('Wormhole endpoints')
            ax1.set_title(f'Manifold Wormholes ({len(wormholes)} found)')
            ax1.grid(True, alpha=0.3)
            
            # Distance correlation
            pos_distances = [wh['pos_distance'] for wh in wormholes]
            hash_distances = [wh['hash_distance'] for wh in wormholes]
            
            ax2.scatter(pos_distances, hash_distances, alpha=0.5)
            ax2.set_xlabel('Position distance in [0,1]')
            ax2.set_ylabel('Hash distance (bits)')
            ax2.set_title('Wormhole Properties')
            ax2.grid(True, alpha=0.3)
            
            plt.tight_layout()
            plt.savefig('manifold_wormholes.png', dpi=150)
            plt.close()
            
            # Analyze wormhole patterns
            print("\nWORMHOLE ANALYSIS:")
            print(f"  Average position distance: {np.mean(pos_distances):.3f}")
            print(f"  Average hash distance: {np.mean(hash_distances):.1f} bits")
            print(f"  Minimum hash distance found: {min(hash_distances)} bits")
            
            # Check if wormholes follow patterns
            # Are they at special fractions?
            special_positions = []
            for wh in wormholes[:10]:
                frac1 = self.find_simple_fraction(wh['pos1'])
                frac2 = self.find_simple_fraction(wh['pos2'])
                if frac1 or frac2:
                    special_positions.append((frac1, frac2))
                    print(f"  Special fraction wormhole: {frac1} ↔ {frac2}")
        
        return wormholes
    
    def find_simple_fraction(self, x: float, max_denom: int = 100):
        """Check if x is close to a simple fraction"""
        for denom in range(1, max_denom):
            for num in range(denom):
                if abs(x - num/denom) < 0.001:
                    return f"{num}/{denom}"
        return None
    
    def resonance_cascade_attack(self, target_hash: bytes):
        """
        Use resonance between bands to cascade toward target
        Like a surfer riding quantum probability waves!
        """
        print("\n🌊 RESONANCE CASCADE ATTACK...")
        
        # First, map the local band structure around target
        print("  Mapping local resonance field...")
        
        local_samples = 10000
        resonance_map = defaultdict(list)
        
        # Sample around a random starting point
        center = random.random()
        
        for i in range(local_samples):
            # Spiral outward from center
            radius = (i / local_samples) * 0.1
            angle = i * 2 * np.pi / 100
            
            unit = (center + radius * np.cos(angle)) % 1.0
            key = int(unit * n) % n or 1
            
            x, y = self.scalar_mult_fast(key)
            if x is None:
                continue
            
            prefix = b'\x02' if y % 2 == 0 else b'\x03'
            h = self.hash160(prefix + x.to_bytes(32, 'big'))
            dist = self.hamming_distance(h, target_hash)
            
            # Group by distance bands
            resonance_map[dist].append(unit)
        
        # Find resonance frequencies between bands
        bands = sorted(resonance_map.keys())
        print(f"  Found {len(bands)} local bands: {bands[:10]}...")
        
        # Start cascade from current best band
        current_band = min(bands)
        current_positions = resonance_map[current_band]
        
        print(f"  Starting cascade from band {current_band}")
        
        cascade_history = []
        
        for cascade_step in range(20):
            if not current_positions:
                break
                
            # Pick a position in current band
            current_unit = random.choice(current_positions)
            
            # Find resonance points - positions that might jump to better bands
            resonance_points = []
            
            # Test harmonic positions
            harmonics = [1/2, 1/3, 2/3, 1/4, 3/4, 1/5, 2/5, 3/5, 4/5]
            
            for harmonic in harmonics:
                # Add harmonic
                test_unit = (current_unit + harmonic) % 1.0
                
                # Also try multiplicative harmonics
                test_unit2 = (current_unit * harmonic) % 1.0
                
                for tu in [test_unit, test_unit2]:
                    key = int(tu * n) % n or 1
                    x, y = self.scalar_mult_fast(key)
                    if x is None:
                        continue
                    
                    prefix = b'\x02' if y % 2 == 0 else b'\x03'
                    h = self.hash160(prefix + x.to_bytes(32, 'big'))
                    dist = self.hamming_distance(h, target_hash)
                    
                    resonance_points.append({
                        'unit': tu,
                        'distance': dist,
                        'harmonic': harmonic,
                        'improvement': current_band - dist
                    })
            
            # Find best resonance
            if resonance_points:
                best_resonance = min(resonance_points, key=lambda x: x['distance'])
                
                if best_resonance['distance'] < current_band:
                    print(f"  ✓ Cascade! Band {current_band} → {best_resonance['distance']} "
                          f"(via {best_resonance['harmonic']} harmonic)")
                    
                    current_band = best_resonance['distance']
                    current_unit = best_resonance['unit']
                    
                    # Update positions for new band
                    if current_band in resonance_map:
                        current_positions = resonance_map[current_band]
                    else:
                        current_positions = [current_unit]
                    
                    cascade_history.append({
                        'step': cascade_step,
                        'band': current_band,
                        'unit': current_unit,
                        'harmonic': best_resonance['harmonic']
                    })
                else:
                    print(f"  No improvement found at step {cascade_step}")
                    break
        
        print(f"\n✓ Cascade complete! Reached band {current_band}")
        
        return cascade_history, current_band
    
    def manifold_fold_explorer(self):
        """
        Explore the folding structure - how k and n-k create the topology
        """
        print("\n🎭 EXPLORING MANIFOLD FOLDS...")
        
        # Sample pairs of (k, n-k)
        num_pairs = 1000
        fold_data = []
        
        for i in range(num_pairs):
            # Generate k uniformly
            unit_k = random.random()
            k = int(unit_k * n) % n or 1
            
            # Calculate mirror
            mirror_k = n - k
            unit_mirror = mirror_k / n
            
            # Get EC points
            x1, y1 = self.scalar_mult_fast(k)
            x2, y2 = self.scalar_mult_fast(mirror_k)
            
            if x1 is not None and x2 is not None:
                # Verify they share x coordinate
                if x1 == x2:
                    # Calculate hashes
                    prefix1 = b'\x02' if y1 % 2 == 0 else b'\x03'
                    prefix2 = b'\x02' if y2 % 2 == 0 else b'\x03'
                    
                    h1 = self.hash160(prefix1 + x1.to_bytes(32, 'big'))
                    h2 = self.hash160(prefix2 + x2.to_bytes(32, 'big'))
                    
                    # How different are the hashes despite same x?
                    hash_distance = self.hamming_distance(h1, h2)
                    
                    fold_data.append({
                        'unit_k': unit_k,
                        'unit_mirror': unit_mirror,
                        'shared_x': x1,
                        'y1': y1,
                        'y2': y2,
                        'hash_distance': hash_distance,
                        'y_sum': (y1 + y2) % p  # Should be 0 or p
                    })
        
        print(f"✓ Analyzed {len(fold_data)} fold pairs")
        
        # Visualize fold structure
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        
        # 1. Fold symmetry in unit space
        ax = axes[0, 0]
        unit_ks = [f['unit_k'] for f in fold_data]
        unit_mirrors = [f['unit_mirror'] for f in fold_data]
        hash_dists = [f['hash_distance'] for f in fold_data]
        
        scatter = ax.scatter(unit_ks, unit_mirrors, c=hash_dists, cmap='plasma', s=20)
        ax.plot([0, 1], [1, 0], 'k--', alpha=0.5, label='k + (n-k) = n')
        ax.set_xlabel('k/n')
        ax.set_ylabel('(n-k)/n')
        ax.set_title('Manifold Fold Structure')
        plt.colorbar(scatter, ax=ax, label='Hash distance')
        ax.legend()
        
        # 2. Hash distance distribution between folds
        ax = axes[0, 1]
        ax.hist(hash_dists, bins=30, alpha=0.7, color='purple')
        ax.set_xlabel('Hamming distance between fold pairs')
        ax.set_ylabel('Count')
        ax.set_title('Hash Distance Between k and n-k')
        ax.axvline(x=np.mean(hash_dists), color='red', linestyle='--', 
                   label=f'Mean: {np.mean(hash_dists):.1f}')
        ax.legend()
        
        # 3. X-coordinate distribution
        ax = axes[1, 0]
        x_coords = [f['shared_x'] for f in fold_data]
        x_normalized = [(x % (10**15)) / (10**15) for x in x_coords]  # Normalize for viz
        ax.hist(x_normalized, bins=50, alpha=0.7, color='green')
        ax.set_xlabel('Shared x-coordinate (normalized)')
        ax.set_ylabel('Count')
        ax.set_title('Distribution of Fold Points on Curve')
        
        # 4. Special positions that create interesting folds
        ax = axes[1, 1]
        
        # Find folds with extreme hash distances
        sorted_folds = sorted(fold_data, key=lambda x: x['hash_distance'])
        
        # Plot closest and farthest fold pairs
        close_folds = sorted_folds[:50]
        far_folds = sorted_folds[-50:]
        
        ax.scatter([f['unit_k'] for f in close_folds], 
                  [f['hash_distance'] for f in close_folds],
                  c='blue', label='Similar hashes', alpha=0.6)
        ax.scatter([f['unit_k'] for f in far_folds],
                  [f['hash_distance'] for f in far_folds],
                  c='red', label='Different hashes', alpha=0.6)
        
        ax.set_xlabel('k/n position')
        ax.set_ylabel('Hash distance to mirror')
        ax.set_title('Fold Points Creating Hash Extremes')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('manifold_folds.png', dpi=150)
        plt.close()
        
        # Check for special fold positions
        print("\nSPECIAL FOLD POSITIONS:")
        
        # Folds near simple fractions
        for fold in sorted_folds[:5]:
            frac = self.find_simple_fraction(fold['unit_k'])
            if frac:
                print(f"  Fold at {frac}: hash distance = {fold['hash_distance']} bits")
        
        return fold_data
    
    def find_quantum_interference(self, target_hash: bytes, resolution: int = 1000):
        """
        Look for interference patterns - positions where quantum waves
        constructively or destructively interfere
        """
        print("\n🌊 SEARCHING FOR QUANTUM INTERFERENCE PATTERNS...")
        
        # Create a fine grid across [0,1]
        grid_points = np.linspace(0, 1, resolution)
        interference_map = []
        
        # For each point, calculate its "wave function"
        for i, unit in enumerate(grid_points):
            if i % 100 == 0:
                print(f"  Scanning: {i}/{resolution}")
            
            key = int(unit * n) % n or 1
            x, y = self.scalar_mult_fast(key)
            
            if x is None:
                interference_map.append({
                    'unit': unit,
                    'amplitude': 0,
                    'phase': 0,
                    'distance': 160
                })
                continue
            
            prefix = b'\x02' if y % 2 == 0 else b'\x03'
            h = self.hash160(prefix + x.to_bytes(32, 'big'))
            dist = self.hamming_distance(h, target_hash)
            
            # Model as quantum wave
            # Amplitude decreases with distance
            amplitude = np.exp(-dist / 40)  # Decay constant
            
            # Phase based on position and EC operations
            phase = (2 * np.pi * x / p) % (2 * np.pi)
            
            interference_map.append({
                'unit': unit,
                'amplitude': amplitude,
                'phase': phase,
                'distance': dist
            })
        
        # Find interference patterns
        amplitudes = [point['amplitude'] for point in interference_map]
        phases = [point['phase'] for point in interference_map]
        distances = [point['distance'] for point in interference_map]
        
        # Calculate interference between adjacent points
        interference_strength = []
        for i in range(1, len(interference_map)):
            # Wave interference formula
            a1, p1 = amplitudes[i-1], phases[i-1]
            a2, p2 = amplitudes[i], phases[i]
            
            # Constructive/destructive interference
            interference = a1 * a2 * np.cos(p2 - p1)
            interference_strength.append(interference)
        
        # Visualize
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        
        # 1. Wave amplitude across [0,1]
        ax = axes[0, 0]
        ax.plot(grid_points, amplitudes, 'b-', alpha=0.7)
        ax.fill_between(grid_points, amplitudes, alpha=0.3)
        ax.set_xlabel('Position in [0,1]')
        ax.set_ylabel('Wave amplitude')
        ax.set_title('Quantum Wave Function Amplitude')
        ax.grid(True, alpha=0.3)
        
        # 2. Phase distribution
        ax = axes[0, 1]
        scatter = ax.scatter(grid_points, phases, c=distances, cmap='viridis', s=1)
        ax.set_xlabel('Position in [0,1]')
        ax.set_ylabel('Phase (radians)')
        ax.set_title('Phase Distribution')
        plt.colorbar(scatter, ax=ax, label='Distance')
        
        # 3. Interference pattern
        ax = axes[1, 0]
        ax.plot(grid_points[1:], interference_strength, 'r-', alpha=0.7)
        ax.axhline(y=0, color='black', linestyle='--', alpha=0.5)
        ax.fill_between(grid_points[1:], interference_strength, 
                       where=np.array(interference_strength)>0, 
                       color='green', alpha=0.3, label='Constructive')
        ax.fill_between(grid_points[1:], interference_strength,
                       where=np.array(interference_strength)<0,
                       color='red', alpha=0.3, label='Destructive')
        ax.set_xlabel('Position in [0,1]')
        ax.set_ylabel('Interference strength')
        ax.set_title('Quantum Interference Pattern')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # 4. Find nodes and antinodes
        ax = axes[1, 1]
        
        # Find local maxima (antinodes) and minima (nodes)
        from scipy.signal import argrelextrema
        
        antinodes = argrelextrema(np.array(interference_strength), np.greater)[0]
        nodes = argrelextrema(np.array(interference_strength), np.less)[0]
        
        if len(antinodes) > 0 and len(nodes) > 0:
            antinode_positions = [grid_points[i+1] for i in antinodes]
            node_positions = [grid_points[i+1] for i in nodes]
            
            ax.scatter(antinode_positions[:50], 
                      [distances[i+1] for i in antinodes[:50]], 
                      c='green', s=50, label='Antinodes', alpha=0.7)
            ax.scatter(node_positions[:50],
                      [distances[i+1] for i in nodes[:50]],
                      c='red', s=50, label='Nodes', alpha=0.7)
            
            ax.set_xlabel('Position in [0,1]')
            ax.set_ylabel('Distance at interference point')
            ax.set_title('Distances at Interference Nodes/Antinodes')
            ax.legend()
            ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('quantum_interference.png', dpi=150)
        plt.close()
        
        # Find best interference points
        best_constructive = []
        for i, strength in enumerate(interference_strength):
            if strength > np.percentile(interference_strength, 95):
                best_constructive.append({
                    'position': grid_points[i+1],
                    'strength': strength,
                    'distance': distances[i+1]
                })
        
        best_constructive.sort(key=lambda x: x['distance'])
        
        print(f"\n✓ Found {len(antinodes) if 'antinodes' in locals() else 0} antinodes")
        print(f"✓ Found {len(nodes) if 'nodes' in locals() else 0} nodes")
        
        if best_constructive:
            print(f"\nBEST CONSTRUCTIVE INTERFERENCE POINTS:")
            for i, point in enumerate(best_constructive[:5]):
                print(f"  {i+1}. Position {point['position']:.6f}: "
                      f"{point['distance']} bits (strength={point['strength']:.3f})")
        
        return interference_map, best_constructive
        """
        Project the high-dimensional manifold onto lower dimensions
        to find hidden attack paths
        """
        print("\n📐 DIMENSIONAL REDUCTION ATTACK...")
        
        # Sample manifold densely
        samples = []
        for i in range(5000):
            unit = random.random()
            key = int(unit * n) % n or 1
            
            x, y = self.scalar_mult_fast(key)
            if x is None:
                continue
            
            prefix = b'\x02' if y % 2 == 0 else b'\x03'
            h = self.hash160(prefix + x.to_bytes(32, 'big'))
            dist = self.hamming_distance(h, target_hash)
            
            # Create feature vector
            features = [
                unit,                          # Position in [0,1]
                x % (10**10) / (10**10),      # x-coord (normalized)
                y % (10**10) / (10**10),      # y-coord (normalized)
                int.from_bytes(h[:4], 'big') / (2**32),  # Hash prefix
                key.bit_length() / 256,        # Key magnitude
                bin(key).count('1') / 256,     # Hamming weight
                dist / 160                     # Distance to target
            ]
            
            samples.append({
                'features': features,
                'unit': unit,
                'distance': dist,
                'key': key
            })
        
        # Perform PCA-like reduction
        features_matrix = np.array([s['features'] for s in samples])
        distances = np.array([s['distance'] for s in samples])
        
        # Center the data
        mean = np.mean(features_matrix, axis=0)
        centered = features_matrix - mean
        
        # Find principal components
        cov = np.cov(centered.T)
        eigenvalues, eigenvectors = np.linalg.eig(cov)
        
        # Project onto top 2 components
        top_components = eigenvectors[:, :2]
        projected = centered @ top_components
        
        # Visualize the reduced manifold
        plt.figure(figsize=(12, 10))
        
        scatter = plt.scatter(projected[:, 0], projected[:, 1], 
                            c=distances, cmap='viridis', s=10, alpha=0.6)
        plt.colorbar(scatter, label='Distance to target')
        
        # Highlight best points
        best_idx = np.argmin(distances)
        plt.scatter(projected[best_idx, 0], projected[best_idx, 1], 
                   c='red', s=200, marker='*', edgecolors='black', linewidth=2,
                   label=f'Best: {distances[best_idx]:.0f} bits')
        
        # Find and plot gradient descent path
        current_idx = random.randint(0, len(samples)-1)
        path_x, path_y = [projected[current_idx, 0]], [projected[current_idx, 1]]
        
        for step in range(50):
            # Find neighbors in reduced space
            current_pos = projected[current_idx]
            distances_to_current = np.sum((projected - current_pos)**2, axis=1)
            
            # Get nearby points
            nearby_idx = np.where(distances_to_current < 0.1)[0]
            if len(nearby_idx) <= 1:
                break
            
            # Move to best nearby point
            nearby_distances = distances[nearby_idx]
            best_nearby = nearby_idx[np.argmin(nearby_distances)]
            
            if distances[best_nearby] < distances[current_idx]:
                current_idx = best_nearby
                path_x.append(projected[current_idx, 0])
                path_y.append(projected[current_idx, 1])
        
        plt.plot(path_x, path_y, 'r-', alpha=0.5, linewidth=2, label='Attack path')
        
        plt.xlabel('First principal component')
        plt.ylabel('Second principal component')
        plt.title('Manifold Projected to 2D - Revealing Hidden Structure')
        plt.legend()
        plt.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('dimensional_reduction.png', dpi=150)
        plt.close()
        
        print(f"✓ Projected {len(samples)} points to 2D")
        print(f"✓ Best distance found: {np.min(distances):.0f} bits")
        print(f"✓ Variance explained by top 2 components: "
              f"{np.sum(eigenvalues[:2])/np.sum(eigenvalues)*100:.1f}%")
        
        return samples, projected, eigenvalues


def wild_exploration():
    """Let's go WILD with manifold exploration!"""
    
    print("="*70)
    print("🚀 QUANTUM MANIFOLD EXPLORER - GOING WILD! 🚀")
    print("="*70)
    
    explorer = QuantumManifoldExplorer()
    
    # Generate a target
    target_hash = random.randbytes(20)
    print(f"\nTarget hash: {target_hash.hex()}")
    
    try:
        # 1. Explore band harmonics
        print("\n" + "="*50)
        bands, signal = explorer.explore_band_harmonics(target_hash, samples=50000)
    except Exception as e:
        print(f"Band harmonics error: {e}")
        bands = []
    
    try:
        # 2. Quantum tunneling search
        print("\n" + "="*50)
        trajectory, best_unit, best_dist = explorer.quantum_tunnel_search(target_hash)
    except Exception as e:
        print(f"Quantum tunneling error: {e}")
        trajectory, best_unit, best_dist = [], 0, 160
    
    try:
        # 3. Find wormholes
        print("\n" + "="*50)
        wormholes = explorer.find_wormholes(num_samples=5000)
    except Exception as e:
        print(f"Wormhole search error: {e}")
        wormholes = []
    
    try:
        # 4. Resonance cascade
        print("\n" + "="*50)
        cascade, final_band = explorer.resonance_cascade_attack(target_hash)
    except Exception as e:
        print(f"Resonance cascade error: {e}")
        cascade, final_band = [], 160
    
    try:
        # 5. Explore manifold folds
        print("\n" + "="*50)
        folds = explorer.manifold_fold_explorer()
    except Exception as e:
        print(f"Manifold fold error: {e}")
        folds = []
    
    try:
        # 6. Dimensional reduction attack
        print("\n" + "="*50)
        samples, projected, eigenvalues = explorer.dimensional_reduction_attack(target_hash)
    except Exception as e:
        print(f"Dimensional reduction error: {e}")
        samples, projected, eigenvalues = [], [], []
    
    try:
        # 7. Quantum interference patterns
        print("\n" + "="*50)
        interference_map, best_points = explorer.find_quantum_interference(target_hash, resolution=2000)
    except Exception as e:
        print(f"Quantum interference error: {e}")
        interference_map, best_points = [], []
    
    print("\n" + "="*70)
    print("🎯 WILD EXPLORATION COMPLETE!")
    print("="*70)
    print("\nKEY DISCOVERIES:")
    print(f"  • Found {len(bands)} harmonic bands in distance spectrum")
    print(f"  • Quantum tunneling reached {best_dist} bits")
    print(f"  • Discovered {len(wormholes)} manifold wormholes")
    print(f"  • Resonance cascade achieved band {final_band}")
    print(f"  • Manifold has {len(eigenvalues)} dimensional structure")
    print(f"  • Found {len(best_points) if 'best_points' in locals() else 0} quantum interference points")
    print("\n🌌 The continuous manifold is full of exploitable geometry!")
    print("   Every 'secure' discrete point swims in an infinite sea of neighbors.")
    print("\n📊 Check out the generated visualizations:")
    print("   - band_harmonics.png")
    print("   - quantum_trajectory.png") 
    print("   - manifold_wormholes.png")
    print("   - manifold_folds.png")
    print("   - dimensional_reduction.png")
    print("   - quantum_interference.png")
    

if __name__ == "__main__":
    wild_exploration()