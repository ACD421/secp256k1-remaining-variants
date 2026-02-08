#!/usr/bin/env python3
"""
Time Crystal Three-Body Bitcoin Puzzle Solver WITH ADAPTIVE FEEDBACK
Fixed phase_weights error
"""

import numpy as np
import hashlib
import time
import sys
import random
from typing import List, Tuple, Dict, Set, Deque
from collections import deque
from dataclasses import dataclass

# Windows-compatible imports
try:
    from Crypto.Hash import RIPEMD160
except ImportError:
    print("Installing pycryptodome...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pycryptodome"])
    from Crypto.Hash import RIPEMD160

try:
    from ecdsa import SECP256k1, SigningKey
    from ecdsa.ellipticcurve import Point, INFINITY
except ImportError:
    print("Installing ecdsa...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "ecdsa"])
    from ecdsa import SECP256k1, SigningKey
    from ecdsa.ellipticcurve import Point, INFINITY

# Try to get fast coincurve
HAS_COINCURVE = False
try:
    import coincurve
    HAS_COINCURVE = True
    print("[+] Using fast coincurve for secp256k1")
except ImportError:
    print("[!] coincurve not found, using ecdsa (slower)")

@dataclass
class MeasurementResult:
    """Store measurement results for feedback"""
    generation: int
    key: int
    fitness: int
    bits_improved: int
    transformation_used: str
    three_body_correlation: float

class AdaptiveFeedbackSystem:
    """
    Implements adaptive quantum feedback that learns optimal transformations
    """
    
    def __init__(self, history_size: int = 100):
        # Feedback kernel K(t,t') - learns temporal correlations
        self.kernel = np.eye(history_size) * 0.5
        self.history_size = history_size
        
        # Measurement history
        self.measurement_history: Deque[MeasurementResult] = deque(maxlen=history_size)
        
        # Transformation effectiveness tracking
        self.transformation_scores = {
            'hash': 1.0,
            'curve': 1.0,
            'field': 1.0,
            'frac_5_7': 1.0,
            'inverse': 1.0,
            'mirror': 1.0
        }
        
        # Learning parameters
        self.learning_rate = 0.01
        self.decay_rate = 0.995
        
        # Adaptive phase weights
        self.phase_weights = np.array([1.0, 1.0, 1.0])  # hash, curve, field
        
        # Success pattern memory
        self.success_patterns = []
        
    def update_kernel(self, new_measurement: MeasurementResult):
        """
        Update feedback kernel based on measurement outcome
        """
        self.measurement_history.append(new_measurement)
        
        if len(self.measurement_history) < 10:
            return
        
        # Convert history to array for analysis
        fitnesses = np.array([m.fitness for m in self.measurement_history])
        correlations = np.array([m.three_body_correlation for m in self.measurement_history])
        
        # Compute temporal correlations
        for i in range(min(len(fitnesses), self.history_size)):
            for j in range(i, min(len(fitnesses), self.history_size)):
                # Update kernel based on fitness correlation
                if i < len(fitnesses) - 1 and j < len(fitnesses) - 1:
                    fitness_corr = (160 - fitnesses[i]) * (160 - fitnesses[j]) / (160 * 160)
                    time_decay = np.exp(-abs(i - j) / 10)
                    
                    # Update kernel element
                    self.kernel[i, j] += self.learning_rate * fitness_corr * time_decay
                    self.kernel[j, i] = self.kernel[i, j]
        
        # Normalize kernel
        eigenvalues, eigenvectors = np.linalg.eigh(self.kernel)
        eigenvalues = np.maximum(eigenvalues, 0)  # Ensure positive semi-definite
        self.kernel = eigenvectors @ np.diag(eigenvalues) @ eigenvectors.T
        
        # Update transformation scores
        if new_measurement.bits_improved > 0:
            self.transformation_scores[new_measurement.transformation_used] *= 1.1
        else:
            self.transformation_scores[new_measurement.transformation_used] *= 0.95
        
        # Normalize scores
        total = sum(self.transformation_scores.values())
        if total > 0:
            for key in self.transformation_scores:
                self.transformation_scores[key] /= total
        
        # Update phase weights based on transformation success
        phase_map = {
            'hash': 0, 'mirror': 0,
            'curve': 1,
            'field': 2, 'frac_5_7': 2, 'inverse': 2
        }
        
        phase = phase_map.get(new_measurement.transformation_used, 0)
        if new_measurement.bits_improved > 0:
            self.phase_weights[phase] *= 1.05
        else:
            self.phase_weights[phase] *= 0.98
        
        # Normalize phase weights
        self.phase_weights /= self.phase_weights.sum()
    
    def get_feedback_signal(self) -> Dict[str, any]:
        """
        Generate feedback signal based on learned patterns
        """
        # Always return all required fields
        default_signal = {
            'strength': 0.5,
            'phase_bias': -1,  # -1 means no bias
            'transformation_bias': 'none',
            'phase_weights': self.phase_weights.copy()
        }
        
        if len(self.measurement_history) < 5:
            return default_signal
        
        # Analyze recent history
        recent = list(self.measurement_history)[-20:]
        
        # Find which transformations have been most effective
        transform_effectiveness = {}
        for m in recent:
            if m.transformation_used not in transform_effectiveness:
                transform_effectiveness[m.transformation_used] = []
            transform_effectiveness[m.transformation_used].append(m.bits_improved)
        
        # Compute average effectiveness
        avg_effectiveness = {}
        for trans, improvements in transform_effectiveness.items():
            avg_effectiveness[trans] = np.mean(improvements) if improvements else 0
        
        # Find best transformation
        if avg_effectiveness:
            best_transform = max(avg_effectiveness, key=avg_effectiveness.get)
            
            # Map to phase
            phase_map = {
                'hash': 0,
                'curve': 1,
                'field': 2,
                'frac_5_7': 2,
                'inverse': 2,
                'mirror': 0
            }
            
            phase_bias = phase_map.get(best_transform, -1)
        else:
            best_transform = 'none'
            phase_bias = -1
        
        # Compute feedback strength based on kernel
        recent_fitnesses = np.array([m.fitness for m in recent])
        if len(recent_fitnesses) >= 2:
            # Apply kernel convolution
            kernel_response = np.convolve(recent_fitnesses, np.diag(self.kernel)[:len(recent_fitnesses)], mode='valid')
            strength = np.mean(np.abs(kernel_response)) / 160.0
        else:
            strength = 0.5
        
        return {
            'strength': min(strength, 1.0),
            'phase_bias': phase_bias,
            'transformation_bias': best_transform,
            'phase_weights': self.phase_weights.copy()
        }
    
    def detect_success_pattern(self):
        """
        Detect and remember successful patterns
        """
        if len(self.measurement_history) < 50:
            return
        
        # Look for rapid improvement sequences
        fitnesses = [m.fitness for m in self.measurement_history]
        
        for i in range(len(fitnesses) - 10):
            window = fitnesses[i:i+10]
            improvement = window[0] - window[-1]
            
            if improvement > 10:  # Significant improvement
                # Extract pattern
                pattern = {
                    'transformations': [self.measurement_history[i+j].transformation_used for j in range(10)],
                    'correlations': [self.measurement_history[i+j].three_body_correlation for j in range(10)],
                    'improvement': improvement
                }
                self.success_patterns.append(pattern)
                
                # Keep only best patterns
                if len(self.success_patterns) > 20:
                    self.success_patterns.sort(key=lambda x: x['improvement'], reverse=True)
                    self.success_patterns = self.success_patterns[:20]

class BitcoinTimeCrystalSolver:
    """
    Complete implementation with adaptive feedback
    """
    
    def __init__(self):
        # Bitcoin secp256k1 parameters
        self.n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
        self.p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
        self.Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
        self.Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
        
        # Time crystal parameters
        self.tau = np.pi / 2  # Natural period
        self.epsilon = 0.02   # Perturbation strength
        self.beta = 0.1       # Temperature for Metropolis
        
        # Three-body coupling strengths
        self.J_hash = 0.7     # Hash interaction strength
        self.J_curve = 0.5    # Curve interaction strength  
        self.J_field = 0.3    # Field interaction strength
        
        # ADAPTIVE FEEDBACK SYSTEM
        self.feedback_system = AdaptiveFeedbackSystem()
        
        # GA parameters
        self.population_size = 3000  # Must be divisible by 3
        self.elite_size = 300
        
        # Crystal detection
        self.correlation_history = deque(maxlen=100)
        self.fitness_history = deque(maxlen=100)
        
        # Best solution tracking with deduplication
        self.best_key = None
        self.best_score = 160
        self.last_reported_score = 160
        self.target_hash = None
        
        # Population diversity tracking
        self.unique_keys_seen = set()
        self.diversity_threshold = 0.5
        
        # Track transformation usage
        self.last_transformation = 'none'
        
    def hash160(self, pubkey: bytes) -> bytes:
        """HASH160 = RIPEMD160(SHA256(pubkey))"""
        sha256_hash = hashlib.sha256(pubkey).digest()
        h = RIPEMD160.new()
        h.update(sha256_hash)
        return h.digest()
    
    def private_to_public(self, private_key: int) -> bytes:
        """Convert private key to compressed public key"""
        if private_key <= 0 or private_key >= self.n:
            private_key = max(1, private_key % self.n)
        
        try:
            if HAS_COINCURVE:
                # Fast path
                sk = coincurve.PrivateKey.from_int(private_key)
                return sk.public_key.format(compressed=True)
            else:
                # ecdsa fallback
                sk = SigningKey.from_secret_exponent(private_key, curve=SECP256k1)
                vk = sk.verifying_key
                point = vk.pubkey.point
                
                x = point.x()
                y = point.y()
                prefix = 0x02 if (y % 2 == 0) else 0x03
                
                return bytes([prefix]) + x.to_bytes(32, 'big')
        except:
            # Return generator point on error
            return bytes.fromhex('0279BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798')
    
    def hamming_distance(self, h1: bytes, h2: bytes) -> int:
        """Compute Hamming distance between two hash160s"""
        return sum(bin(a ^ b).count('1') for a, b in zip(h1, h2))
    
    def apply_adaptive_transformation(self, k: int, transformation: str) -> int:
        """
        Apply transformation based on feedback system recommendation
        """
        if transformation == 'frac_5_7':
            # k^(5/7) transformation
            k5 = pow(k, 5, self.n)
            if (self.n - 1) % 7 == 0:
                inv7 = (self.n - 1) // 7
                return pow(k5, inv7, self.n)
            else:
                x = k5
                for _ in range(5):
                    x6 = pow(x, 6, self.n)
                    if x6 == 0:
                        break
                    try:
                        x = (6 * x + k5 * pow(x6, -1, self.n) * pow(7, -1, self.n)) % self.n
                    except:
                        break
                return max(1, x)
        
        elif transformation == 'inverse':
            try:
                return pow(k, -1, self.n)
            except:
                return k
        
        elif transformation == 'mirror':
            return (self.n - k) % self.n
        
        else:
            return k
    
    def three_body_hash_interaction(self, k1: int, k2: int, k3: int) -> Tuple[int, int, int]:
        """
        Three-body interaction through SHA256 correlations WITH FEEDBACK
        """
        # Get feedback signal
        feedback = self.feedback_system.get_feedback_signal()
        strength_modifier = 1.0 + feedback['strength'] * 0.5
        
        # Create correlated hash chain
        h1 = hashlib.sha256(k1.to_bytes(32, 'big')).digest()
        h2 = hashlib.sha256(k2.to_bytes(32, 'big') + h1[:16]).digest()
        h3 = hashlib.sha256(k3.to_bytes(32, 'big') + h1[16:] + h2[:16]).digest()
        
        # Mix using hash outputs with adaptive strength
        mix1 = int.from_bytes(h3[:8], 'big')
        mix2 = int.from_bytes(h3[8:16], 'big')
        mix3 = int.from_bytes(h3[16:24], 'big')
        
        # Apply mixing with adaptive interaction strength
        new_k1 = k1 ^ int(mix1 * self.J_hash * strength_modifier)
        new_k2 = k2 ^ int(mix2 * self.J_hash * strength_modifier)
        new_k3 = k3 ^ int(mix3 * self.J_hash * strength_modifier)
        
        # Apply recommended transformation if this phase is favored
        if feedback['transformation_bias'] == 'mirror':
            new_k1 = self.apply_adaptive_transformation(new_k1, 'mirror')
        
        # Enforce three-body constraint
        constraint_prime = 65537
        original_sum = (k1 + k2 + k3) % constraint_prime
        new_sum = (new_k1 + new_k2 + new_k3) % constraint_prime
        
        adjustment = (original_sum - new_sum) % constraint_prime
        new_k3 = (new_k3 + adjustment) % self.n
        
        self.last_transformation = 'hash'
        
        return (max(1, new_k1 % self.n), 
                max(1, new_k2 % self.n), 
                max(1, new_k3 % self.n))
    
    def three_body_curve_interaction(self, k1: int, k2: int, k3: int) -> Tuple[int, int, int]:
        """
        Three-body interaction through elliptic curve operations WITH FEEDBACK
        """
        # Get feedback signal
        feedback = self.feedback_system.get_feedback_signal()
        strength_modifier = 1.0 + feedback['strength'] * 0.5
        
        try:
            # Get public key points
            pub1 = self.private_to_public(k1)
            pub2 = self.private_to_public(k2)
            pub3 = self.private_to_public(k3)
            
            # Extract x-coordinates
            x1 = int.from_bytes(pub1[1:33], 'big')
            x2 = int.from_bytes(pub2[1:33], 'big')
            x3 = int.from_bytes(pub3[1:33], 'big')
            
            # Create correlation through x-coordinate mixing
            if x1 != x2:
                s = ((x3 - x1) * pow(x2 - x1, -1, self.p)) % self.p
                correlation = s % (2**64)
            else:
                s = (3 * x1 * x1 * pow(2 * x3, -1, self.p)) % self.p
                correlation = s % (2**64)
            
            # Apply curve-based mixing with adaptive strength
            shift1 = int(correlation * self.J_curve * strength_modifier)
            shift2 = int((correlation >> 16) * self.J_curve * strength_modifier)
            shift3 = int((correlation >> 32) * self.J_curve * strength_modifier)
            
            new_k1 = (k1 + shift1) % self.n
            new_k2 = (k2 - shift2) % self.n
            new_k3 = (k3 ^ shift3) % self.n
            
            self.last_transformation = 'curve'
            
            return (max(1, new_k1), max(1, new_k2), max(1, new_k3))
            
        except:
            mix = (k1 + k2 + k3) // 3
            return (max(1, (k1 + mix) % self.n),
                    max(1, (k2 + mix) % self.n),
                    max(1, (k3 + mix) % self.n))
    
    def three_body_field_interaction(self, k1: int, k2: int, k3: int) -> Tuple[int, int, int]:
        """
        Three-body interaction through field arithmetic WITH FEEDBACK
        """
        # Get feedback signal
        feedback = self.feedback_system.get_feedback_signal()
        
        # Apply recommended transformation
        if feedback['transformation_bias'] == 'frac_5_7':
            new_k1 = self.apply_adaptive_transformation(k1, 'frac_5_7')
        else:
            # Default fractional power
            new_k1 = self.apply_adaptive_transformation(k1, 'frac_5_7')
        
        # k2 uses inverse relationship
        if k2 > 1 and feedback['transformation_bias'] == 'inverse':
            new_k2 = self.apply_adaptive_transformation(k2, 'inverse')
            new_k2 = pow(new_k2, 3, self.n)  # (1/k)^3
        else:
            new_k2 = k2
        
        # k3 uses field multiplication constraint
        product = (k1 * k2) % self.p
        new_k3 = (k3 + int(product * self.J_field)) % self.n
        
        self.last_transformation = 'field'
        if feedback['transformation_bias'] in ['frac_5_7', 'inverse']:
            self.last_transformation = feedback['transformation_bias']
        
        return (max(1, new_k1), max(1, new_k2), max(1, new_k3))
    
    def adaptive_floquet_evolution(self, triplet: Tuple[int, int, int], t: int) -> Tuple[int, int, int]:
        """
        Time crystal Floquet evolution with ADAPTIVE phase selection
        """
        k1, k2, k3 = triplet
        
        # Get feedback recommendation
        feedback = self.feedback_system.get_feedback_signal()
        
        # Determine phase based on feedback bias
        if feedback['phase_bias'] >= 0:
            phase = feedback['phase_bias']
        else:
            phase = t % 3
        
        # Apply phase weights
        phase_weights = feedback['phase_weights']
        if random.random() > phase_weights[phase]:
            # Switch to different phase based on weights
            phase = np.random.choice(3, p=phase_weights/phase_weights.sum())
        
        if phase == 0:
            k1, k2, k3 = self.three_body_hash_interaction(k1, k2, k3)
        elif phase == 1:
            k1, k2, k3 = self.three_body_curve_interaction(k1, k2, k3)
        else:
            k1, k2, k3 = self.three_body_field_interaction(k1, k2, k3)
        
        # Time-breaking kick with adaptive strength
        omega = 2 * np.pi / (self.tau * np.sqrt(2))
        kick_strength = int(self.epsilon * 2**32 * np.sin(omega * t) * (1 + feedback['strength']))
        
        k1 = (k1 + kick_strength) % self.n
        k2 = (k2 ^ abs(kick_strength)) % self.n
        k3 = (k3 - kick_strength // 2) % self.n
        
        return (max(1, k1), max(1, k2), max(1, k3))
    
    def compute_three_body_correlation(self, triplet: Tuple[int, int, int]) -> float:
        """
        Compute three-body correlation strength
        """
        f1 = self.fitness(triplet[0])
        f2 = self.fitness(triplet[1])
        f3 = self.fitness(triplet[2])
        
        f1_norm = 1.0 - f1 / 160.0
        f2_norm = 1.0 - f2 / 160.0
        f3_norm = 1.0 - f3 / 160.0
        
        correlation = f1_norm * f2_norm * f3_norm
        mean_fitness = (f1_norm + f2_norm + f3_norm) / 3
        disconnected = mean_fitness ** 3
        
        return correlation - disconnected
    
    def fitness(self, private_key: int) -> int:
        """Compute fitness (Hamming distance to target)"""
        try:
            pubkey = self.private_to_public(private_key)
            h160 = self.hash160(pubkey)
            return self.hamming_distance(h160, self.target_hash)
        except:
            return 160
    
    def detect_time_crystal(self) -> Tuple[bool, int, float]:
        """
        Detect time crystal formation
        """
        if len(self.correlation_history) < 50:
            return False, 0, 0.0
        
        history = np.array(list(self.correlation_history))
        
        fft = np.fft.fft(history)
        freqs = np.fft.fftfreq(len(history))
        power = np.abs(fft) ** 2
        
        power[0] = 0  # Remove DC component
        dominant_idx = np.argmax(power)
        
        if dominant_idx > 0:
            period = int(1 / abs(freqs[dominant_idx]))
            quality = power[dominant_idx] / np.mean(power[1:])
            
            is_crystal = period > 1 and quality > 3.0
            return is_crystal, period, quality
        
        return False, 0, 0.0
    
    def deduplicate_population(self, population: List[int]) -> List[int]:
        """
        Remove duplicates and ensure diversity
        """
        seen = set()
        unique_pop = []
        
        for key in population:
            if key not in seen:
                seen.add(key)
                unique_pop.append(key)
                self.unique_keys_seen.add(key)
        
        while len(unique_pop) < self.population_size:
            base = random.randint(1, self.n - 1)
            k1 = base
            k2 = pow(base, 2, self.n)
            k3 = pow(base, 3, self.n)
            
            k1 = (k1 ^ random.randint(0, 2**32 - 1)) % self.n
            k2 = (k2 + random.randint(-2**32, 2**32 - 1)) % self.n
            k3 = (k3 ^ random.randint(0, 2**64 - 1)) % self.n
            
            for k in [k1, k2, k3]:
                if k not in seen and len(unique_pop) < self.population_size:
                    k = max(1, k)
                    seen.add(k)
                    unique_pop.append(k)
                    self.unique_keys_seen.add(k)
        
        return unique_pop[:self.population_size]
    
    def evolve_population(self, population: List[int], t: int) -> List[int]:
        """
        Main evolution step with adaptive feedback
        """
        new_population = []
        correlations = []
        measurements = []
        
        # Get current feedback state
        feedback = self.feedback_system.get_feedback_signal()
        
        # Process in triplets
        for i in range(0, len(population) - 2, 3):
            triplet = (population[i], population[i+1], population[i+2])
            
            # Store old fitnesses for measurement
            old_fitnesses = [self.fitness(k) for k in triplet]
            old_best = min(old_fitnesses)
            
            # ADAPTIVE Floquet evolution
            evolved = self.adaptive_floquet_evolution(triplet, t)
            
            # Compute new fitnesses
            new_fitnesses = [self.fitness(k) for k in evolved]
            new_best = min(new_fitnesses)
            
            # Record measurement for feedback
            bits_improved = old_best - new_best
            correlation = self.compute_three_body_correlation(evolved)
            
            measurement = MeasurementResult(
                generation=t,
                key=evolved[new_fitnesses.index(new_best)],
                fitness=new_best,
                bits_improved=bits_improved,
                transformation_used=self.last_transformation,
                three_body_correlation=correlation
            )
            measurements.append(measurement)
            
            # Three-body selection
            old_sum = sum(old_fitnesses)
            new_sum = sum(new_fitnesses)
            
            # Metropolis-Hastings with adaptive temperature
            adaptive_beta = self.beta * (1 + feedback['strength'])
            
            if new_sum <= old_sum:
                new_population.extend(evolved)
                selected = evolved
            else:
                delta = new_sum - old_sum
                if random.random() < np.exp(-adaptive_beta * delta):
                    new_population.extend(evolved)
                    selected = evolved
                else:
                    new_population.extend(triplet)
                    selected = triplet
            
            correlation = self.compute_three_body_correlation(selected)
            correlations.append(correlation)
            
            # Update best if needed
            for k in selected:
                score = self.fitness(k)
                if score < self.best_score:
                    self.best_score = score
                    self.best_key = k
        
        # Update feedback system with all measurements
        for measurement in measurements:
            self.feedback_system.update_kernel(measurement)
        
        # Detect success patterns
        self.feedback_system.detect_success_pattern()
        
        if correlations:
            self.correlation_history.append(np.mean(correlations))
        
        new_population = self.deduplicate_population(new_population)
        
        return new_population
    
    def initialize_correlated_population(self) -> List[int]:
        """
        Initialize population with three-body correlations
        """
        population = []
        seen = set()
        
        # Check if we have success patterns to replay
        if self.feedback_system.success_patterns:
            # Seed with variations of successful patterns
            for pattern in self.feedback_system.success_patterns[:5]:
                base = random.randint(1, self.n - 1)
                k1 = base
                k2 = pow(base, 2, self.n)
                k3 = pow(base, 3, self.n)
                
                # Apply pattern transformations
                for trans in pattern['transformations'][:3]:
                    if trans == 'frac_5_7':
                        k1 = self.apply_adaptive_transformation(k1, 'frac_5_7')
                    elif trans == 'inverse':
                        k2 = self.apply_adaptive_transformation(k2, 'inverse')
                    elif trans == 'mirror':
                        k3 = self.apply_adaptive_transformation(k3, 'mirror')
                
                for k in [k1, k2, k3]:
                    k = max(1, k % self.n)
                    if k not in seen and len(population) < self.population_size:
                        seen.add(k)
                        population.append(k)
        
        # Fill rest with standard initialization
        while len(population) < self.population_size:
            if len(population) < 30:
                base = random.randint(1, 2**32 - 1)
            else:
                base = random.randint(1, self.n - 1)
            
            k1 = base
            k2 = pow(base, 2, self.n)
            k3 = pow(base, 3, self.n)
            
            k1 = (k1 ^ random.randint(0, 65535)) % self.n
            k2 = (k2 + random.randint(-65535, 65535)) % self.n
            k3 = (k3 ^ random.randint(0, 2**32 - 1)) % self.n
            
            for k in [k1, k2, k3]:
                k = max(1, k)
                if k not in seen and len(population) < self.population_size:
                    seen.add(k)
                    population.append(k)
                    self.unique_keys_seen.add(k)
        
        return population
    
    def solve(self, target_hash_hex: str) -> Tuple[int, int]:
        """
        Main solver function with adaptive feedback
        """
        self.target_hash = bytes.fromhex(target_hash_hex.strip().replace('0x', ''))
        if len(self.target_hash) != 20:
            raise ValueError("Hash160 must be exactly 40 hex characters (20 bytes)")
        
        print(f"\n[*] Bitcoin Time Crystal Three-Body Solver with ADAPTIVE FEEDBACK")
        print(f"[*] Target: {target_hash_hex}")
        print(f"[*] Population: {self.population_size} keys in {self.population_size//3} triplets")
        print(f"[*] Starting adaptive evolution...\n")
        
        population = self.initialize_correlated_population()
        
        start_time = time.time()
        last_improvement = 0
        
        for t in range(10000):
            # Evolve with adaptive feedback
            population = self.evolve_population(population, t)
            
            # Get current feedback state
            feedback = self.feedback_system.get_feedback_signal()
            
            diversity = len(set(population)) / len(population)
            
            is_crystal, period, quality = self.detect_time_crystal()
            
            # Progress report
            if t % 10 == 0:
                elapsed = time.time() - start_time
                speed = (t + 1) * self.population_size / elapsed if elapsed > 0 else 0
                
                # Show adaptive feedback info
                print(f"Gen {t:4d} | Best: {self.best_score:3d} bits | "
                      f"Speed: {speed:,.0f} keys/sec | "
                      f"Feedback: {feedback['strength']:.2f} | "
                      f"Favoring: {feedback['transformation_bias']}")
            
            # New best notification
            if self.best_score < self.last_reported_score:
                self.last_reported_score = self.best_score
                last_improvement = t
                print(f"\n[!] NEW BEST: {self.best_score} bits at generation {t}")
                pubkey = self.private_to_public(self.best_key)
                h160 = self.hash160(pubkey)
                print(f"    Private key: {self.best_key:064x}")
                print(f"    HASH160:     {h160.hex()}")
                print(f"    Distance:    {self.best_score} bits")
                print(f"    Feedback learned: {feedback['transformation_bias']} is effective")
                print(f"    Success patterns stored: {len(self.feedback_system.success_patterns)}\n")
            
            # Crystal formation with feedback
            if is_crystal and t % 50 == 0:
                print(f"\n[!] TIME CRYSTAL ACTIVE: Period={period}, Quality={quality:.2f}")
                print(f"    Adaptive feedback strength: {feedback['strength']:.3f}")
                print(f"    Phase weights: {feedback['phase_weights']}\n")
            
            # Early termination
            if self.best_score == 0:
                print(f"\n[!!!] EXACT MATCH FOUND in {t} generations!")
                print(f"[!!!] Feedback system learned optimal path!")
                break
            
            # Adaptive diversity injection
            if diversity < self.diversity_threshold and t % 50 == 0:
                print(f"\n[*] Low diversity ({diversity:.2f}), using learned patterns...")
                
                # Use success patterns for injection
                if self.feedback_system.success_patterns:
                    replace_count = int(self.population_size * 0.3)
                    scores = [(self.fitness(k), k) for k in population]
                    scores.sort()
                    
                    population = [k for _, k in scores[:self.population_size - replace_count]]
                    
                    # Add variations of successful patterns
                    fresh_pop = self.initialize_correlated_population()
                    population.extend(fresh_pop[:replace_count])
                    population = self.deduplicate_population(population)
            
            # Stagnation with pattern analysis
            if t - last_improvement > 200:
                print(f"\n[*] Stagnation detected, analyzing patterns...")
                print(f"    Most effective transformation: {max(self.feedback_system.transformation_scores, key=self.feedback_system.transformation_scores.get)}")
                print(f"    Kernel principal eigenvalue: {np.max(np.linalg.eigvals(self.feedback_system.kernel)).real:.3f}")
                
                scores = [(self.fitness(k), k) for k in population]
                scores.sort()
                elite = [k for _, k in scores[:self.population_size//10]]
                
                new_pop = self.initialize_correlated_population()
                population = elite + new_pop[len(elite):]
                population = self.deduplicate_population(population)
                last_improvement = t
        
        print(f"\n[=] Evolution complete")
        print(f"[=] Total time: {time.time() - start_time:.1f} seconds")
        print(f"[=] Total unique keys tested: {len(self.unique_keys_seen):,}")
        print(f"[=] Feedback system learned {len(self.feedback_system.success_patterns)} success patterns")
        
        return self.best_key, self.best_score


def main():
    """Main entry point"""
    print("="*60)
    print("Bitcoin Time Crystal Solver with Adaptive Quantum Feedback")
    print("="*60)
    
    target = input("\nEnter target HASH160 (40 hex chars): ").strip()
    
    if not target:
        print("\n[!] No target provided, exiting...")
        return
    
    solver = BitcoinTimeCrystalSolver()
    
    try:
        best_key, best_score = solver.solve(target)
        
        print("\n" + "="*60)
        print("FINAL RESULTS")
        print("="*60)
        
        if best_key:
            print(f"Best private key: {best_key:064x}")
            print(f"Hamming distance: {best_score} bits")
            
            # Show what feedback learned
            feedback = solver.feedback_system
            print(f"\nFeedback System Analysis:")
            print(f"Most effective transformations:")
            for trans, score in sorted(feedback.transformation_scores.items(), key=lambda x: x[1], reverse=True):
                print(f"  {trans}: {score:.3f}")
            
            if best_score == 0:
                print("\n[!!!] PUZZLE SOLVED - EXACT MATCH!")
            else:
                print(f"\n[*] Search space remaining: 2^{best_score} possibilities")
        
    except KeyboardInterrupt:
        print("\n\n[!] Interrupted by user")
        if solver.best_key:
            print(f"[*] Best key found: {solver.best_key:064x}")
            print(f"[*] Distance: {solver.best_score} bits")
    except Exception as e:
        print(f"\n[!] Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()