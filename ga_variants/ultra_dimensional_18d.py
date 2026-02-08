#!/usr/bin/env python3
"""
Single Target Ultra-Dimensional GA - 18D Correlation Learning
Full 32-byte awareness with bit/byte correlation web
"""

# Set environment variables BEFORE imports to suppress repeated messages
import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
os.environ['MKL_NUM_THREADS'] = '1'
os.environ['NUMEXPR_NUM_THREADS'] = '1'
os.environ['OMP_NUM_THREADS'] = '1'

import time
import random
import math
import hashlib
import struct
from typing import List, Tuple, Callable, Optional, Dict, Set
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import threading
from collections import deque, defaultdict
import copy
import statistics
import psutil
import gc
from itertools import combinations
import warnings
warnings.filterwarnings('ignore')  # Suppress numpy warnings

# Your existing imports
try:
    import numpy as np
    np.set_printoptions(threshold=10)  # Limit numpy print output
    
    try:
        import coincurve
        CRYPTO_ENGINE = 'coincurve'
        print("✅ Using coincurve for MURDEROUS SPEED")
    except ImportError:
        from ecdsa import SECP256k1, SigningKey
        CRYPTO_ENGINE = 'ecdsa'

    from Crypto.Hash import RIPEMD160
    import multiprocessing as mp
    from multiprocessing import Value, Array, Manager
    from queue import SimpleQueue, Empty
    
    # ML imports for correlation learning
    try:
        from sklearn.ensemble import RandomForestRegressor
        from sklearn.preprocessing import StandardScaler
        HAVE_SKLEARN = True
    except ImportError:
        print("Installing scikit-learn for ML correlations...")
        import subprocess
        import sys
        subprocess.check_call([sys.executable, "-m", "pip", "install", "scikit-learn"])
        from sklearn.ensemble import RandomForestRegressor
        from sklearn.preprocessing import StandardScaler
        HAVE_SKLEARN = True

except ImportError:
    print("Installing required packages...")
    import subprocess
    import sys
    subprocess.check_call([sys.executable, "-m", "pip", "install", "numpy", "ecdsa", "pycryptodome", "psutil", "scikit-learn"])

    import numpy as np
    np.set_printoptions(threshold=10)
    from ecdsa import SECP256k1, SigningKey
    from Crypto.Hash import RIPEMD160
    import multiprocessing as mp
    from multiprocessing import Value, Array, Manager
    from queue import SimpleQueue, Empty
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.preprocessing import StandardScaler
    CRYPTO_ENGINE = 'ecdsa'
    HAVE_SKLEARN = True

# Configure for maximum performance
AVAILABLE_CORES = psutil.cpu_count(logical=True)  # Include hyperthreading
WORKER_CORES = max(1, AVAILABLE_CORES - 2)  # Leave 2 cores for system
print(f"💻 System has {AVAILABLE_CORES} cores (with HT), using {WORKER_CORES} for workers")

print(f"✅ Loaded with {CRYPTO_ENGINE} crypto engine")

# PUT YOUR TARGET HASH160 HERE (40 hex characters)
TARGET_HASH160 = "a24922852051a9002ebf4c864a55acb75bb4cf75"  # ← CHANGE THIS TO YOUR TARGET

# ============================================================================
# UTILITY FUNCTIONS AND CLASSES THAT OTHERS DEPEND ON
# ============================================================================

def hamming_distance_160(h1: bytes, h2: bytes) -> int:
    if len(h1) != 20 or len(h2) != 20:
        return 160
    distance = 0
    for i in range(20):
        xor_byte = h1[i] ^ h2[i]
        distance += bin(xor_byte).count('1')
    return int(distance)  # Ensure it returns int

def calculate_key_diversity_bits(key1: bytes, key2: bytes) -> float:
    if len(key1) != 32 or len(key2) != 32:
        return 0.0
    return float(sum(a != b for a, b in zip(key1, key2)))

class CryptoOps:
    """Crypto operations"""
    def __init__(self):
        self.engine = CRYPTO_ENGINE

    def scalar_mult_secp256k1(self, private_key: bytes) -> bytes:
        if len(private_key) != 32:
            raise ValueError(f"Private key must be 32 bytes, got {len(private_key)}")

        try:
            if self.engine == 'coincurve':
                privkey = coincurve.PrivateKey(private_key)
                return privkey.public_key.format(compressed=True)
            else:
                priv_int = int.from_bytes(private_key, 'big')
                if priv_int == 0 or priv_int >= SECP256k1.order:
                    priv_int = priv_int % (SECP256k1.order - 1) + 1
                    private_key = priv_int.to_bytes(32, 'big')

                sk = SigningKey.from_string(private_key, curve=SECP256k1)
                vk = sk.verifying_key
                point = vk.pubkey.point

                x = point.x()
                y = point.y()
                prefix = 0x02 if (y % 2 == 0) else 0x03
                x_bytes = x.to_bytes(32, 'big')
                return bytes([prefix]) + x_bytes
        except Exception as e:
            # Return a valid but dummy public key on error
            return b'\x02' + b'\x00' * 32

    def hash160(self, data: bytes) -> bytes:
        sha256_hash = hashlib.sha256(data).digest()
        h = RIPEMD160.new()
        h.update(sha256_hash)
        return h.digest()

    def private_key_to_hash160(self, private_key: bytes) -> bytes:
        pubkey = self.scalar_mult_secp256k1(private_key)
        return self.hash160(pubkey)

# ============================================================================
# PARALLEL WORKER FUNCTIONS
# ============================================================================

# Global variables for worker processes
worker_crypto = None
_global_pool = None

def init_worker():
    """Initialize worker process once to avoid repeated setup"""
    global worker_crypto
    # Suppress output in workers
    import warnings
    warnings.filterwarnings('ignore')
    import os
    os.environ['OPENBLAS_NUM_THREADS'] = '1'
    os.environ['MKL_NUM_THREADS'] = '1'
    
    # Initialize crypto engine
    worker_crypto = CryptoOps()

def batch_score_keys(keys: List[bytes], target_hash: bytes) -> List[int]:
    """Score a batch of keys in a worker process"""
    global worker_crypto
    scores = []
    for key in keys:
        try:
            hash160 = worker_crypto.private_key_to_hash160(key)
            distance = hamming_distance_160(hash160, target_hash)
            scores.append(int(distance))
        except:
            scores.append(160)
    return scores

def get_process_pool(num_workers: int):
    """Get or create the global process pool"""
    global _global_pool
    if _global_pool is None:
        _global_pool = ProcessPoolExecutor(
            max_workers=num_workers,
            initializer=init_worker
        )
    return _global_pool

def cleanup_process_pool():
    """Clean up the global process pool"""
    global _global_pool
    if _global_pool is not None:
        _global_pool.shutdown(wait=True)
        _global_pool = None

# Register cleanup on exit
import atexit
atexit.register(cleanup_process_pool)

# ============================================================================
# CONFIGURATION
# ============================================================================

@dataclass
class SingleTargetConfig:
    """Configuration for ultra-dimensional correlation GA"""
    K_POOL: int = 8000                    # Population size
    ELITE_SIZE: int = 400                 # Elite pool size
    
    MUTATION_STRENGTH: float = 0.6
    MUTATION_DECAY: float = 0.97
    MUTATION_INCREASE: float = 1.3
    MUTATION_MIN: float = 0.15
    MUTATION_MAX: float = 1.2

    STAGNATION_ROUNDS: int = 4
    DIVERSITY_INJECTION_RATE: float = 0.4

    # Multi-dimensional correlation parameters
    CORRELATION_DIMENSIONS: int = 18      # 18D correlation space
    BIT_CORRELATION_WINDOW: int = 16     # Look at 16-bit windows for patterns
    BYTE_GROUP_SIZES: List[int] = None   # [2, 3, 4, 8] byte groupings
    CORRELATION_MEMORY_LIMIT: int = 16384  # MB limit for correlation storage (16GB)
    
    # Learning rates - FIXED for precision
    BIT_LEARNING_RATE: float = 0.001      # Ultra-precise bit learning
    BYTE_LEARNING_RATE: float = 0.005     # Byte-level learning
    CORRELATION_LEARNING_RATE: float = 0.01  # Cross-correlation learning
    PATTERN_DECAY: float = 0.995          # Slow decay for pattern memory
    
    # Neural network parameters
    FOREST_ESTIMATORS: int = 50           # Random forest trees
    FOREST_MAX_DEPTH: int = 10           # Depth limit
    PATTERN_BATCH_SIZE: int = 1000       # Patterns to learn at once
    TRANSFORMER_HEADS: int = 8           # Attention heads for correlation
    
    # Performance parameters  
    MAX_ROUNDS: int = 1000
    DETAILED_LOGGING: bool = True
    PARALLEL_WORKERS: int = WORKER_CORES
    BATCH_EVAL_SIZE: int = 100          # Evaluate in batches for speed
    
    def __post_init__(self):
        if self.BYTE_GROUP_SIZES is None:
            self.BYTE_GROUP_SIZES = [2, 3, 4, 8, 16]  # Various group sizes

# ============================================================================
# CORRELATION WEB CLASS
# ============================================================================

class BitByteCorrelationWeb:
    """Memory-efficient correlation tracking with 18D awareness and covariance matrices"""
    
    def __init__(self, config: SingleTargetConfig):
        self.config = config
        
        # Bit-level tracking (256 bits in 32 bytes)
        self.bit_weights = np.ones(256, dtype=np.float32) * 0.5  # Start neutral
        self.bit_pair_correlations = {}  # Sparse matrix for bit pairs
        self.bit_triple_correlations = {}  # Track 3-bit correlations
        self.bit_activation_counts = np.zeros(256, dtype=np.int32)
        
        # Byte-level tracking
        self.byte_weights = np.ones(32, dtype=np.float32) * 0.5
        self.byte_correlations = defaultdict(lambda: defaultdict(float))  # byte_pos -> byte_val -> score
        self.byte_group_patterns = defaultdict(list)  # group_size -> patterns
        self.byte_transitions = defaultdict(float)  # Track byte value transitions
        
        # COVARIANCE MATRICES - THE HEART OF CORRELATION
        # 256x160 bit covariance (input bits -> output bits)
        self.bit_covariance = np.zeros((256, 160), dtype=np.float32)
        self.bit_covariance_count = 0
        
        # 32x20 byte covariance (input bytes -> output bytes)
        self.byte_covariance = np.zeros((32, 20), dtype=np.float32)
        self.byte_covariance_count = 0
        
        # Eigenvalue decomposition storage
        self.bit_eigenvectors = None
        self.bit_eigenvalues = None
        self.byte_eigenvectors = None
        self.byte_eigenvalues = None
        self.last_eigen_update = 0
        
        # Prime signature scanning
        self.prime_signatures = {}  # Track keys near prime boundaries
        self.modular_patterns = defaultdict(list)  # modulus -> successful patterns
        self.prime_list = self._generate_primes(1000)  # First 1000 primes
        
        # Multi-dimensional correlation matrices (memory-efficient sparse storage)
        self.correlation_dimensions = []
        for d in range(config.CORRELATION_DIMENSIONS):
            self.correlation_dimensions.append({})  # Each dimension is a sparse dict
            
        # Pattern memory (limited by RAM)
        self.successful_patterns = deque(maxlen=100000)  # Rolling window - increased 10x
        self.pattern_scores = defaultdict(float)
        
        # ML components
        self.forest_model = None
        self.scaler = StandardScaler()
        self.pattern_buffer = []
        self.last_forest_update = 0
        
        # Adaptive feedback buffers
        self.feedback_buffer = deque(maxlen=10000)  # Recent mutation outcomes - increased 10x
        self.learning_momentum = np.zeros(256, dtype=np.float32)  # Momentum for bit learning
        
        # Memory tracking
        self.memory_usage = 0
        self.compression_threshold = config.CORRELATION_MEMORY_LIMIT * 0.95  # 95% threshold - only compress when really needed
        
        self.lock = threading.RLock()
        
        print(f"🕸️ BitByteCorrelationWeb initialized with {config.CORRELATION_DIMENSIONS}D tracking")
        print(f"📊 Covariance matrices: 256x160 bits, 32x20 bytes")
        print(f"🔢 Prime signature scanning enabled (200 primes, extended modular patterns)")
        print(f"🧬 Tracking: bit pairs, bit triples, byte transitions, multi-scale patterns")
        
    def _generate_primes(self, n: int) -> List[int]:
        """Generate first n prime numbers for signature scanning"""
        primes = []
        candidate = 2
        while len(primes) < n:
            is_prime = True
            for p in primes:
                if p * p > candidate:
                    break
                if candidate % p == 0:
                    is_prime = False
                    break
            if is_prime:
                primes.append(candidate)
            candidate += 1
        return primes
    
    def extract_bit_features(self, key: bytes) -> np.ndarray:
        """Extract all 256 bit features from 32-byte key"""
        bits = np.zeros(256, dtype=np.uint8)
        for byte_idx, byte_val in enumerate(key):
            for bit_idx in range(8):
                if byte_val & (1 << bit_idx):
                    bits[byte_idx * 8 + bit_idx] = 1
        return bits
    
    def update_covariance_matrices(self, key: bytes, hash160: bytes, score: int):
        """Update covariance matrices with new sample"""
        with self.lock:
            # Extract features
            key_bits = self.extract_bit_features(key)
            hash_bits = self.extract_bit_features(hash160)
            
            # Update bit covariance using online algorithm
            self.bit_covariance_count += 1
            n = self.bit_covariance_count
            
            # Weighted update based on score quality
            weight = max(0.1, (160 - score) / 160.0)
            
            # Update 256x160 bit covariance
            for i in range(256):
                for j in range(160):
                    # Online covariance update formula
                    delta = (key_bits[i] * hash_bits[j] * weight - self.bit_covariance[i, j])
                    self.bit_covariance[i, j] += delta / n
            
            # Update 32x20 byte covariance
            key_bytes = np.frombuffer(key, dtype=np.uint8)
            hash_bytes = np.frombuffer(hash160, dtype=np.uint8)
            
            for i in range(32):
                for j in range(20):
                    delta = (key_bytes[i] * hash_bytes[j] * weight - self.byte_covariance[i, j])
                    self.byte_covariance[i, j] += delta / n
            
            # Periodically compute eigendecomposition
            if self.bit_covariance_count % 1000 == 0:  # Less frequent but with more data
                self._update_eigendecomposition()
    
    def _update_eigendecomposition(self):
        """Compute eigenvalues and eigenvectors of covariance matrices"""
        try:
            # Skip if we don't have enough samples
            if self.bit_covariance_count < 10:
                return
                
            # Bit covariance eigendecomposition
            # Use correlation matrix (normalized covariance) for better numerical stability
            bit_corr = self.bit_covariance.copy()
            
            # Check if matrix has any variance
            if np.max(np.abs(bit_corr)) < 1e-10:
                return
                
            # Normalize
            bit_std = np.std(bit_corr, axis=1, keepdims=True) + 1e-8
            bit_corr = bit_corr / bit_std
            
            # Compute top eigenvectors using SVD (more stable than eig)
            U, S, Vt = np.linalg.svd(bit_corr, full_matrices=False)
            self.bit_eigenvectors = U[:, :150]  # Top 150 components - increased from 50
            self.bit_eigenvalues = S[:150]
            
            # Byte covariance eigendecomposition
            byte_corr = self.byte_covariance.copy()
            if np.max(np.abs(byte_corr)) < 1e-10:
                return
                
            byte_std = np.std(byte_corr, axis=1, keepdims=True) + 1e-8
            byte_corr = byte_corr / byte_std
            
            U_byte, S_byte, Vt_byte = np.linalg.svd(byte_corr, full_matrices=False)
            self.byte_eigenvectors = U_byte[:, :20]  # Top 20 components - increased from 10
            self.byte_eigenvalues = S_byte[:20]
            
            self.last_eigen_update = time.time()
            
            if self.config.DETAILED_LOGGING:
                print(f"        🔮 Eigendecomposition updated - top bit eigenvalue: {self.bit_eigenvalues[0]:.3f}")
                
        except Exception as e:
            # Eigendecomposition can fail with insufficient data or numerical issues
            if self.config.DETAILED_LOGGING:
                print(f"        ⚠️ Eigendecomposition skipped: {type(e).__name__}")
            pass
    
    def scan_prime_signatures(self, key: bytes, score: int):
        """Scan for prime-related patterns in successful keys"""
        if score >= 130:  # Increased threshold to get more data
            return
            
        with self.lock:
            key_int = int.from_bytes(key, 'big')
            
            # Check proximity to primes
            for p in self.prime_list[:200]:  # Check first 200 primes - increased from 100
                remainder = key_int % p
                if remainder < p * 0.1 or remainder > p * 0.9:  # Near prime boundaries
                    sig = f"prime_{p}_boundary"
                    if sig not in self.prime_signatures:
                        self.prime_signatures[sig] = []
                    self.prime_signatures[sig].append((score, remainder / p))
                    
                    # Limit storage
                    if len(self.prime_signatures[sig]) > 1000:  # Increased from 100
                        self.prime_signatures[sig] = self.prime_signatures[sig][-500:]  # Keep last 500
            
            # Check modular patterns
            moduli = [256, 512, 1024, 2048, 4096, 8192, 16384, 32768, 65536, 2**20, 2**24]  # More powers of 2
            moduli.extend([255, 257, 511, 513, 1023, 1025, 65537])  # More Fermat-like primes
            
            for mod in moduli:
                pattern = key_int % mod
                self.modular_patterns[mod].append((pattern, score))
                
                # Keep only best patterns
                if len(self.modular_patterns[mod]) > 1000:  # Increased from 100
                    self.modular_patterns[mod].sort(key=lambda x: x[1])
                    self.modular_patterns[mod] = self.modular_patterns[mod][:500]  # Keep best 500
    
    def extract_multi_scale_features(self, key: bytes, hash160: bytes) -> dict:
        """Extract features at multiple scales for 18D analysis"""
        features = {
            'bits': self.extract_bit_features(key),
            'bytes': np.frombuffer(key, dtype=np.uint8),
            'hash_bits': self.extract_bit_features(hash160),
            'hash_bytes': np.frombuffer(hash160, dtype=np.uint8),
        }
        
        # Add byte group features
        for group_size in self.config.BYTE_GROUP_SIZES:
            group_features = []
            for i in range(0, 32 - group_size + 1, group_size):
                group_val = int.from_bytes(key[i:i+group_size], 'big')
                group_features.append(group_val)
            features[f'group_{group_size}'] = np.array(group_features)
            
        # Add bit window features
        bit_array = features['bits']
        window_features = []
        for i in range(0, 256 - self.config.BIT_CORRELATION_WINDOW + 1, 8):
            window_val = 0
            for j in range(self.config.BIT_CORRELATION_WINDOW):
                if bit_array[i + j]:
                    window_val |= (1 << j)
            window_features.append(window_val)
        features['bit_windows'] = np.array(window_features)
        
        # Add eigenspace projections if available
        if self.bit_eigenvectors is not None:
            features['bit_eigen_proj'] = np.dot(features['bits'], self.bit_eigenvectors)
        if self.byte_eigenvectors is not None:
            features['byte_eigen_proj'] = np.dot(features['bytes'], self.byte_eigenvectors)
        
        return features
    
    def learn_correlation_adaptive(self, key1: bytes, key2: bytes, hash1: bytes, hash2: bytes, improvement: float):
        """Learn multi-dimensional correlations with adaptive feedback"""
        if improvement <= 0:
            return
            
        with self.lock:
            # Update covariance matrices
            self.update_covariance_matrices(key2, hash2, hamming_distance_160(hash2, hash1))
            
            # Scan for prime signatures
            self.scan_prime_signatures(key2, hamming_distance_160(hash2, hash1))
            
            # Extract features
            features1 = self.extract_multi_scale_features(key1, hash1)
            features2 = self.extract_multi_scale_features(key2, hash2)
            
            # ADAPTIVE FEEDBACK LEARNING
            # Learn bit-level changes with momentum
            bit_diff = features2['bits'] - features1['bits']
            bit_changes = np.where(bit_diff != 0)[0]
            
            for bit_idx in bit_changes:
                # Update with momentum for smoother learning
                self.learning_momentum[bit_idx] = 0.9 * self.learning_momentum[bit_idx] + 0.1 * improvement
                
                # Adaptive learning rate based on momentum
                adaptive_rate = self.config.BIT_LEARNING_RATE * (1 + self.learning_momentum[bit_idx])
                
                self.bit_weights[bit_idx] += improvement * adaptive_rate
                self.bit_weights[bit_idx] = np.clip(self.bit_weights[bit_idx], 0.001, 0.999)  # More sensitive range
                self.bit_activation_counts[bit_idx] += 1
                
                # Learn bit pair correlations using covariance insights
                for other_bit in bit_changes:
                    if other_bit != bit_idx:
                        pair_key = (min(bit_idx, other_bit), max(bit_idx, other_bit))
                        
                        # Use covariance to weight correlation learning
                        if bit_idx < 256 and other_bit < 256:
                            covar_weight = abs(self.bit_covariance[bit_idx, min(other_bit, 159)])
                            correlation_update = improvement * self.config.CORRELATION_LEARNING_RATE * (1 + covar_weight)
                        else:
                            correlation_update = improvement * self.config.CORRELATION_LEARNING_RATE
                            
                        if pair_key not in self.bit_pair_correlations:
                            self.bit_pair_correlations[pair_key] = 0.0
                        self.bit_pair_correlations[pair_key] += correlation_update
                
                # Also track triple bit correlations for really good improvements
                if improvement > 0.1 and len(bit_changes) >= 3:
                    for combo in combinations(bit_changes[:min(10, len(bit_changes))], 3):
                        triple_key = tuple(sorted(combo))
                        if triple_key not in self.bit_triple_correlations:
                            self.bit_triple_correlations[triple_key] = 0.0
                        self.bit_triple_correlations[triple_key] += improvement * 0.5
            
            # Learn byte-level patterns with eigenspace awareness
            byte_diff = features2['bytes'] - features1['bytes']
            byte_changes = np.where(byte_diff != 0)[0]
            
            for byte_idx in byte_changes:
                # Use eigenspace projection to determine importance
                eigen_importance = 1.0
                if self.byte_eigenvectors is not None and byte_idx < 32:
                    # Weight by contribution to top eigenvectors
                    eigen_importance = 1.0 + np.sum(np.abs(self.byte_eigenvectors[byte_idx, :3]))
                
                adaptive_byte_rate = self.config.BYTE_LEARNING_RATE * eigen_importance
                self.byte_weights[byte_idx] += improvement * adaptive_byte_rate
                self.byte_weights[byte_idx] = np.clip(self.byte_weights[byte_idx], 0.001, 0.999)  # More sensitive range
                
                # Track byte value correlations - keep extensive history
                new_val = features2['bytes'][byte_idx]
                old_val = features1['bytes'][byte_idx]
                self.byte_correlations[byte_idx][new_val] += improvement * eigen_importance
                
                # Also track byte transitions (what values lead to what)
                transition_key = (byte_idx, int(old_val), int(new_val))
                self.byte_transitions[transition_key] += improvement * eigen_importance
            
            # Store in multi-dimensional correlation space
            for dim in range(min(self.config.CORRELATION_DIMENSIONS, len(bit_changes))):
                if dim < len(self.correlation_dimensions):
                    dim_key = (improvement, tuple(sorted(bit_changes[:dim+1])))
                    self.correlation_dimensions[dim][dim_key] = self.correlation_dimensions[dim].get(dim_key, 0) + 1
            
            # Store in feedback buffer for analysis
            self.feedback_buffer.append({
                'improvement': improvement,
                'bit_changes': len(bit_changes),
                'byte_changes': len(byte_changes),
                'eigen_proj_change': features2.get('bit_eigen_proj', np.zeros(1))[0] - 
                                   features1.get('bit_eigen_proj', np.zeros(1))[0] if self.bit_eigenvectors is not None else 0
            })
            
            # Learn group patterns - track ALL group sizes
            for group_size in self.config.BYTE_GROUP_SIZES:  # Use all sizes, not just first 3
                for i in range(0, 32 - group_size + 1, 1):  # Step by 1 for overlapping patterns
                    group_key = tuple(key2[i:i+group_size])
                    if len(self.byte_group_patterns[group_size]) < 50000:  # Much higher limit
                        self.byte_group_patterns[group_size].append((group_key, improvement))
                    else:
                        # If at limit, replace worst pattern if this is better
                        worst_idx = min(range(len(self.byte_group_patterns[group_size])), 
                                      key=lambda x: self.byte_group_patterns[group_size][x][1])
                        if improvement > self.byte_group_patterns[group_size][worst_idx][1]:
                            self.byte_group_patterns[group_size][worst_idx] = (group_key, improvement)
            
            # Store successful pattern for ML training
            pattern_data = {
                'key': key2,
                'features': self._flatten_features(features2),
                'improvement': improvement,
                'bit_changes': bit_changes,
                'byte_changes': byte_changes
            }
            self.pattern_buffer.append(pattern_data)
            
            # Update Random Forest if enough patterns
            if len(self.pattern_buffer) >= self.config.PATTERN_BATCH_SIZE:
                self._update_forest_model()
                
            # Memory management
            self._check_memory_usage()
    
    def _flatten_features(self, features: dict) -> np.ndarray:
        """Flatten multi-scale features for ML"""
        flat = []
        flat.extend(features['bits'])
        flat.extend(features['bytes'])
        flat.extend(features.get('bit_windows', []))
        # Add statistical features
        flat.append(np.sum(features['bits']))  # Total set bits
        flat.append(np.std(features['bytes']))  # Byte entropy
        
        # Add eigenspace projections if available
        if 'bit_eigen_proj' in features:
            flat.extend(features['bit_eigen_proj'][:30])  # Top 30 components - increased from 10
        if 'byte_eigen_proj' in features:
            flat.extend(features['byte_eigen_proj'][:10])   # Top 10 components - increased from 5
            
        return np.array(flat, dtype=np.float32)
    
    def _update_forest_model(self):
        """Update Random Forest with accumulated patterns"""
        if not self.pattern_buffer:
            return
            
        with self.lock:
            try:
                # Prepare training data
                X = []
                y = []
                
                # Find the expected feature length from the first pattern
                if self.pattern_buffer:
                    expected_len = len(self.pattern_buffer[0]['features'])
                    
                    for p in self.pattern_buffer:
                        if len(p['features']) == expected_len:  # Only use patterns with correct length
                            X.append(p['features'])
                            y.append(p['improvement'])
                
                if len(X) < 10:  # Need minimum samples
                    return
                    
                X = np.array(X)
                y = np.array(y)
                
                # Scale features
                X_scaled = self.scaler.fit_transform(X)
                
                # Train or update forest
                if self.forest_model is None:
                    self.forest_model = RandomForestRegressor(
                        n_estimators=self.config.FOREST_ESTIMATORS,
                        max_depth=self.config.FOREST_MAX_DEPTH,
                        n_jobs=2,  # Limited parallel to not interfere with main GA
                        random_state=42
                    )
                
                self.forest_model.fit(X_scaled, y)
                
                # Clear buffer
                self.pattern_buffer = []
                self.last_forest_update = time.time()
                
                if self.config.DETAILED_LOGGING:
                    print(f"        🌲 Updated Random Forest with {len(X)} patterns")
                    
            except Exception as e:
                # Forest training can fail with inconsistent data
                if self.config.DETAILED_LOGGING:
                    print(f"        ⚠️ Random Forest update skipped: {type(e).__name__}")
    
    def apply_transformer_attention(self, population: List[bytes], scores: List[int]) -> np.ndarray:
        """Apply transformer-like attention to find correlations in population"""
        if len(population) < 10:
            return np.ones(32)
            
        with self.lock:
            # Create attention matrix for byte positions
            attention_scores = np.zeros((32, 32), dtype=np.float32)
            
            # Analyze top performers
            top_indices = np.argsort(scores)[:min(200, len(scores)//5)]  # Top 20% up to 200
            
            for idx in top_indices:
                key = population[idx]
                # For each byte position pair, check if they have correlated values
                for i in range(32):
                    for j in range(i+1, 32):
                        val_i = key[i]
                        val_j = key[j]
                        # Simple correlation: do these bytes appear together in good solutions?
                        correlation = 1.0 / (1.0 + abs(scores[idx] - 80))  # Weight by score quality
                        attention_scores[i][j] += correlation
                        attention_scores[j][i] += correlation
            
            # Normalize attention scores
            attention_scores = attention_scores / (len(top_indices) + 1e-6)
            
            # Extract importance from attention
            byte_importance = np.sum(attention_scores, axis=0)
            byte_importance = byte_importance / (np.max(byte_importance) + 1e-6)
            
            return byte_importance
    
    def generate_eigen_guided_mutation(self, base_key: bytes, strength: float) -> bytes:
        """Generate mutation guided by eigenanalysis and covariance"""
        with self.lock:
            key_array = bytearray(base_key)
            
            # If we have eigenvectors, use them to guide mutations
            if self.bit_eigenvectors is not None and len(self.bit_eigenvectors) > 0:
                try:
                    # Project key into eigenspace
                    key_bits = self.extract_bit_features(base_key)
                    eigen_coords = np.dot(key_bits, self.bit_eigenvectors)
                    
                    # Mutate in eigenspace (top components)
                    num_components = min(10, len(eigen_coords))
                    for i in range(num_components):
                        if random.random() < strength * (1.0 / (i + 1)):  # Higher components less likely
                            # Mutate along eigenvector
                            mutation_strength = random.gauss(0, strength * self.bit_eigenvalues[i])
                            eigen_coords[i] += mutation_strength
                    
                    # Project back to bit space
                    mutated_bits = np.dot(eigen_coords, self.bit_eigenvectors.T)
                    mutated_bits = np.clip(mutated_bits, 0, 1)
                    
                    # Apply bit changes
                    for i in range(min(256, len(mutated_bits))):
                        byte_idx = i // 8
                        bit_idx = i % 8
                        if byte_idx < 32:
                            if mutated_bits[i] > 0.5 and not (key_array[byte_idx] & (1 << bit_idx)):
                                key_array[byte_idx] |= (1 << bit_idx)
                            elif mutated_bits[i] <= 0.5 and (key_array[byte_idx] & (1 << bit_idx)):
                                key_array[byte_idx] &= ~(1 << bit_idx)
                except Exception:
                    pass  # Fall through to covariance mutations
            
            # Use covariance to find correlated output positions
            if random.random() < strength:
                try:
                    # Find input positions with high covariance to many outputs
                    influential_bits = np.sum(np.abs(self.bit_covariance), axis=1)
                    top_influential = np.argsort(influential_bits)[-20:]
                    
                    # Mutate influential bits
                    for bit_idx in top_influential:
                        if random.random() < strength * 0.5:
                            byte_idx = bit_idx // 8
                            bit_offset = bit_idx % 8
                            if byte_idx < 32:
                                key_array[byte_idx] ^= (1 << bit_offset)
                except Exception:
                    pass
            
            # Apply modular pattern mutations
            if self.modular_patterns and random.random() < strength * 0.3:
                try:
                    # Pick a successful modular pattern
                    mod = random.choice(list(self.modular_patterns.keys()))
                    if self.modular_patterns[mod]:
                        pattern, _ = random.choice(self.modular_patterns[mod][:50])  # More patterns to choose from
                        
                        # Adjust key to match pattern
                        key_int = int.from_bytes(bytes(key_array), 'big')
                        current_remainder = key_int % mod
                        adjustment = pattern - current_remainder
                        
                        new_key_int = key_int + adjustment
                        if new_key_int > 0 and new_key_int < 2**256:
                            key_array = bytearray(new_key_int.to_bytes(32, 'big'))
                except Exception:
                    pass
            
            return bytes(key_array)
    
    def generate_correlated_mutation(self, base_key: bytes, strength: float) -> bytes:
        """Generate mutation using all learned correlations"""
        # Try eigen-guided mutation first
        if self.bit_eigenvectors is not None and random.random() < 0.4:
            return self.generate_eigen_guided_mutation(base_key, strength)
        
        with self.lock:
            key_array = bytearray(base_key)
            
            # Use Random Forest predictions if available
            if self.forest_model is not None:
                features = self.extract_multi_scale_features(base_key, b'\x00' * 20)
                flat_features = self._flatten_features(features).reshape(1, -1)
                try:
                    scaled_features = self.scaler.transform(flat_features)
                    importance_pred = self.forest_model.predict(scaled_features)[0]
                    strength = strength * (1 + importance_pred)  # Boost strength for promising patterns
                except:
                    pass
            
            # Apply bit-level correlated mutations
            bits = self.extract_bit_features(base_key)
            bit_mutations = []
            
            # Find highly weighted bits
            high_weight_bits = np.where(self.bit_weights > 0.6)[0]  # Lowered threshold from 0.7 for more inclusion
            if len(high_weight_bits) > 0 and random.random() < strength:
                # Mutate correlated bit groups
                bit_to_flip = np.random.choice(high_weight_bits)
                bit_mutations.append(int(bit_to_flip))  # Ensure it's an int
                
                # Find correlated bits - check both pairs and triples
                for (b1, b2), correlation in self.bit_pair_correlations.items():
                    if (b1 == bit_to_flip or b2 == bit_to_flip) and correlation > 0.3:  # Lowered threshold
                        other_bit = b2 if b1 == bit_to_flip else b1
                        if random.random() < correlation * strength:
                            bit_mutations.append(int(other_bit))
                
                # Check triple correlations if available
                for triple, correlation in self.bit_triple_correlations.items():
                    if bit_to_flip in triple and correlation > 0.2:
                        for bit in triple:
                            if bit != bit_to_flip and random.random() < correlation * strength * 0.7:
                                bit_mutations.append(int(bit))
            
            # Apply bit mutations
            for bit_idx in bit_mutations:
                byte_idx = bit_idx // 8
                bit_offset = bit_idx % 8
                if byte_idx < 32:
                    key_array[byte_idx] ^= (1 << bit_offset)
            
            # Apply byte-level mutations using correlations
            for byte_idx in range(32):
                if random.random() < self.byte_weights[byte_idx] * strength:
                    current_val = key_array[byte_idx]
                    
                    # Check if we have transition data
                    # Find best transitions from current value
                    best_transitions = []
                    for (idx, from_val, to_val), score in self.byte_transitions.items():
                        if idx == byte_idx and from_val == current_val:
                            best_transitions.append((to_val, score))
                    
                    if best_transitions:
                        # Sort by score and use weighted selection
                        best_transitions.sort(key=lambda x: x[1], reverse=True)
                        if random.random() < 0.7:  # 70% chance to use transition data
                            # Pick from top transitions
                            top_transitions = best_transitions[:min(5, len(best_transitions))]
                            values = [t[0] for t in top_transitions]
                            weights = [t[1] for t in top_transitions]
                            weights = np.array(weights) / sum(weights)
                            try:
                                key_array[byte_idx] = np.random.choice(values, p=weights)
                                continue
                            except:
                                pass
                    
                    # Fall back to value correlations
                    if byte_idx in self.byte_correlations and self.byte_correlations[byte_idx]:
                        # Weight by correlation scores
                        values = list(self.byte_correlations[byte_idx].keys())
                        weights = list(self.byte_correlations[byte_idx].values())
                        if sum(weights) > 0:
                            weights = np.array(weights) / sum(weights)
                            try:
                                key_array[byte_idx] = np.random.choice(values, p=weights)
                            except:
                                key_array[byte_idx] = random.randint(0, 255)
                    else:
                        # Random mutation
                        key_array[byte_idx] = random.randint(0, 255)
            
            # Apply group pattern mutations
            if random.random() < strength * 0.5:
                for group_size, patterns in self.byte_group_patterns.items():
                    if patterns and random.random() < 0.3:
                        try:
                            # Apply a successful pattern
                            recent_patterns = patterns[-1000:] if len(patterns) > 1000 else patterns  # Increased from 100
                            if recent_patterns:
                                pattern, score = random.choice(recent_patterns)
                                insert_pos = random.randint(0, max(0, 32 - group_size))
                                for i, byte_val in enumerate(pattern):
                                    if insert_pos + i < 32:
                                        key_array[insert_pos + i] = byte_val
                        except Exception:
                            continue
            
            return bytes(key_array)
    
    def _check_memory_usage(self):
        """Compress correlation data if memory usage too high"""
        try:
            # Estimate memory usage (rough)
            estimated_mb = (
                (len(self.bit_pair_correlations) * 16) / (1024 * 1024) +  # Each entry ~16 bytes
                (len(self.bit_triple_correlations) * 24) / (1024 * 1024) +  # Triple correlations
                (sum(len(d) for d in self.correlation_dimensions) * 24) / (1024 * 1024) +  # Sparse dicts
                (len(self.pattern_buffer) * 1024) / (1024 * 1024) +  # Each pattern ~1KB
                self.bit_covariance.nbytes / (1024 * 1024) +  # Numpy arrays
                self.byte_covariance.nbytes / (1024 * 1024) +
                (len(self.successful_patterns) * 32) / (1024 * 1024) +  # Pattern storage
                (sum(len(patterns) * 32 for patterns in self.byte_group_patterns.values())) / (1024 * 1024) +
                (len(self.byte_transitions) * 20) / (1024 * 1024)  # Transitions
            )
            
            if estimated_mb > self.compression_threshold:
                # Only prune very low-value correlations
                min_correlation = 0.01  # Much lower threshold - was 0.1
                self.bit_pair_correlations = {
                    k: v for k, v in self.bit_pair_correlations.items() 
                    if v > min_correlation
                }
                
                # Prune triple correlations
                if len(self.bit_triple_correlations) > 50000:
                    sorted_triples = sorted(self.bit_triple_correlations.items(),
                                          key=lambda x: x[1], reverse=True)
                    self.bit_triple_correlations = dict(sorted_triples[:25000])
                
                # Prune byte correlations
                for byte_idx in list(self.byte_correlations.keys()):
                    self.byte_correlations[byte_idx] = {
                        k: v for k, v in self.byte_correlations[byte_idx].items()
                        if v > min_correlation
                    }
                    # Remove empty entries
                    if not self.byte_correlations[byte_idx]:
                        del self.byte_correlations[byte_idx]
                
                # Limit pattern storage - increase limits
                for group_size in list(self.byte_group_patterns.keys()):
                    if len(self.byte_group_patterns[group_size]) > 50000:  # Much higher limit
                        # Keep only best patterns
                        self.byte_group_patterns[group_size].sort(key=lambda x: x[1], reverse=True)
                        self.byte_group_patterns[group_size] = self.byte_group_patterns[group_size][:25000]
                
                # Prune byte transitions
                if len(self.byte_transitions) > 100000:  # Keep lots of transitions
                    sorted_transitions = sorted(self.byte_transitions.items(), 
                                              key=lambda x: x[1], reverse=True)
                    self.byte_transitions = dict(sorted_transitions[:50000])
                
                # Prune prime signatures - increase limit
                if len(self.prime_signatures) > 1000:  # Was 100
                    # Keep only most common signatures
                    sorted_sigs = sorted(self.prime_signatures.items(), 
                                       key=lambda x: len(x[1]), reverse=True)
                    self.prime_signatures = dict(sorted_sigs[:500])  # Was 50
                
                gc.collect()  # Force garbage collection
                
                if self.config.DETAILED_LOGGING:
                    print(f"        🗜️ Compressed correlation data at {estimated_mb:.0f}MB usage")
                    
        except Exception:
            # Don't let memory management crash the system
            pass
    
    def get_correlation_stats(self) -> dict:
        """Get comprehensive correlation statistics"""
        with self.lock:
            top_bits = np.argsort(self.bit_weights)[-10:][::-1]
            top_bytes = np.argsort(self.byte_weights)[-8:][::-1]
            
            # Find strongest bit correlations
            strong_correlations = []
            for (b1, b2), corr in sorted(self.bit_pair_correlations.items(), 
                                        key=lambda x: x[1], reverse=True)[:5]:
                strong_correlations.append({
                    'bit1': b1,
                    'bit2': b2,
                    'correlation': float(corr)
                })
            
            # Eigenvalue info
            eigen_info = {}
            if self.bit_eigenvalues is not None:
                eigen_info['top_bit_eigenvalues'] = self.bit_eigenvalues[:5].tolist()
                eigen_info['bit_eigen_variance_explained'] = float(np.sum(self.bit_eigenvalues[:50]) / (np.sum(self.bit_eigenvalues) + 1e-10))  # More components
            if self.byte_eigenvalues is not None:
                eigen_info['top_byte_eigenvalues'] = self.byte_eigenvalues[:5].tolist()
                eigen_info['byte_eigen_variance_explained'] = float(np.sum(self.byte_eigenvalues[:10]) / (np.sum(self.byte_eigenvalues) + 1e-10))  # More components
            
            # Prime pattern info
            prime_info = {
                'prime_signatures_found': len(self.prime_signatures),
                'modular_patterns': len(self.modular_patterns),
                'top_moduli': list(self.modular_patterns.keys())[:5]
            }
            
            return {
                'top_bits': top_bits.tolist(),
                'top_bit_weights': self.bit_weights[top_bits].tolist(),
                'top_bytes': top_bytes.tolist(),
                'top_byte_weights': self.byte_weights[top_bytes].tolist(),
                'strong_bit_correlations': strong_correlations,
                'total_bit_correlations': len(self.bit_pair_correlations),
                'total_triple_correlations': len(self.bit_triple_correlations),
                'total_byte_transitions': len(self.byte_transitions),
                'forest_trained': self.forest_model is not None,
                'patterns_learned': sum(len(p) for p in self.byte_group_patterns.values()),
                'dimension_correlations': sum(len(d) for d in self.correlation_dimensions),
                'covariance_samples': self.bit_covariance_count,
                'eigen_info': eigen_info,
                'prime_info': prime_info,
                'byte_correlations_tracked': sum(len(vals) for vals in self.byte_correlations.values())
            }

# ============================================================================
# ATOMICS CLASS
# ============================================================================

class SingleTargetAtomics:
    """Atomics for single target testing"""
    def __init__(self, config: SingleTargetConfig):
        self.config = config
        self.global_best_score = Value('i', 160, lock=True)
        self.global_improvements = Value('L', 0, lock=True)
        self.global_evaluations = Value('L', 0, lock=True)
        self.best_key_bytes = Array('B', 32, lock=True)
        self.mutation_strength = Value('f', config.MUTATION_STRENGTH, lock=True)
        self.last_improvement_round = Value('i', 0, lock=True)
        self.start_time = Value('d', 0.0, lock=True)

    def atomic_increment_evals(self, count: int = 1) -> int:
        with self.global_evaluations.get_lock():
            old_val = self.global_evaluations.value
            self.global_evaluations.value = old_val + count
            return self.global_evaluations.value

    def try_update_global_best(self, new_score: int, new_key: bytes) -> bool:
        with self.global_best_score.get_lock():
            current_best = self.global_best_score.value
            if new_score < current_best:
                self.global_best_score.value = new_score
                with self.global_improvements.get_lock():
                    self.global_improvements.value += 1
                with self.best_key_bytes.get_lock():
                    for i, byte_val in enumerate(new_key[:32]):
                        self.best_key_bytes[i] = byte_val
                return True
        return False

    def get_best_key(self) -> bytes:
        with self.best_key_bytes.get_lock():
            return bytes(self.best_key_bytes[:32])

    def atomic_get_all_stats(self) -> dict:
        with self.global_best_score.get_lock():
            best_score = self.global_best_score.value
        with self.global_improvements.get_lock():
            improvements = self.global_improvements.value
        with self.global_evaluations.get_lock():
            evaluations = self.global_evaluations.value
        with self.mutation_strength.get_lock():
            mutation_strength = self.mutation_strength.value

        return {
            'best_score': best_score,
            'improvements': improvements,
            'evaluations': evaluations,
            'mutation_strength': mutation_strength
        }

    def atomic_update_mutation_strength(self, multiplier: float) -> float:
        with self.mutation_strength.get_lock():
            old_value = self.mutation_strength.value
            new_value = old_value * multiplier
            new_value = max(self.config.MUTATION_MIN, min(self.config.MUTATION_MAX, new_value))
            self.mutation_strength.value = new_value
            return new_value

# ============================================================================
# MAIN ENGINE CLASS
# ============================================================================

class SingleTargetEngine:
    """Ultra-dimensional correlation GA engine with full 32-byte awareness"""

    def __init__(self, config: SingleTargetConfig):
        self.config = config
        self.crypto = CryptoOps()
        self.correlation_web = BitByteCorrelationWeb(config)
        self.atomics = SingleTargetAtomics(config)

        # Population storage
        self.population = []
        self.scores = []
        self.elite_keys = []
        self.elite_scores = []

        self.target_hash = None
        
        # Get the global process pool
        self.eval_executor = get_process_pool(config.PARALLEL_WORKERS)

        print(f"🚀 Ultra-Dimensional Correlation Engine initialized")
        print(f"🚀 Population: {self.config.K_POOL}, Elite: {self.config.ELITE_SIZE}")
        print(f"💻 Using {self.config.PARALLEL_WORKERS} parallel workers")
        print(f"🧠 18D correlation tracking enabled")

    def score_keys_batch(self, keys: List[bytes]) -> List[int]:
        """Score multiple keys in parallel using all cores"""
        try:
            # Split keys into batches for parallel processing
            batch_size = max(10, len(keys) // self.config.PARALLEL_WORKERS)
            batches = []
            for i in range(0, len(keys), batch_size):
                batch = keys[i:i + batch_size]
                if batch:  # Only add non-empty batches
                    batches.append(batch)
            
            # Process batches in parallel
            futures = []
            for batch in batches:
                future = self.eval_executor.submit(batch_score_keys, batch, self.target_hash)
                futures.append(future)
            
            # Collect results
            all_scores = []
            for future in futures:
                batch_scores = future.result(timeout=30)  # 30 second timeout
                all_scores.extend(batch_scores)
                
            # Update atomics
            self.atomics.atomic_increment_evals(len(keys))
            
            # Check for improvements
            for key, score in zip(keys, all_scores):
                if score < self.atomics.atomic_get_all_stats()['best_score']:
                    improved = self.atomics.try_update_global_best(score, key)
                    if improved:
                        key_int = int.from_bytes(key, 'big')
                        print(f"      🎯 NEW GLOBAL BEST: {score} bits (key: 0x{key_int:064x})")
            
            return all_scores
            
        except Exception as e:
            print(f"Batch scoring error: {type(e).__name__}: {str(e)}")
            import traceback
            traceback.print_exc()
            # Fallback to single scoring
            return [self.score_key(key) for key in keys]

    def score_key(self, private_key: bytes) -> int:
        """Score single key (fallback method)"""
        try:
            self.atomics.atomic_increment_evals(1)
            hash160 = self.crypto.private_key_to_hash160(private_key)
            distance = hamming_distance_160(hash160, self.target_hash)
            distance_int = int(distance)
            
            improved = self.atomics.try_update_global_best(distance_int, private_key)
            if improved:
                key_int = int.from_bytes(private_key, 'big')
                print(f"      🎯 NEW GLOBAL BEST: {distance_int} bits (key: 0x{key_int:064x})")

            return distance_int
        except Exception as e:
            return 160

    def generate_fresh_key(self) -> bytes:
        """Generate unbiased fresh 32-byte key"""
        # Pure random generation - no bias
        return os.urandom(32)

    def mutate_key_ultra(self, key: bytes, strength: float) -> bytes:
        """Ultra-precise mutation using correlation web"""
        try:
            # Use correlation web for intelligent mutation
            mutated = self.correlation_web.generate_correlated_mutation(key, strength)
            
            # Additional pure random mutations for exploration
            if random.random() < strength * 0.2:
                # Pure bit flips
                key_array = bytearray(mutated)
                num_flips = random.randint(1, max(1, int(strength * 20)))
                for _ in range(num_flips):
                    bit_pos = random.randint(0, 255)
                    byte_idx = bit_pos // 8
                    bit_offset = bit_pos % 8
                    key_array[byte_idx] ^= (1 << bit_offset)
                mutated = bytes(key_array)
            
            return mutated
            
        except Exception as e:
            # On any error, return the original key
            return key

    def crossover_with_correlation(self, parent1: bytes, parent2: bytes) -> bytes:
        """Crossover using learned correlations"""
        # Ensure parents are 32 bytes
        if len(parent1) != 32 or len(parent2) != 32:
            return parent1 if len(parent1) == 32 else parent2
            
        child = bytearray(32)
        
        # Use byte weights for crossover decisions
        byte_weights = self.correlation_web.byte_weights
        
        for i in range(32):
            # Higher weight positions more likely to come from better parent
            if random.random() < byte_weights[i]:
                # Check which parent has better local structure
                p1_score = sum(byte_weights[j] for j in range(max(0, i-2), min(32, i+3)) if parent1[j] > 127)
                p2_score = sum(byte_weights[j] for j in range(max(0, i-2), min(32, i+3)) if parent2[j] > 127)
                
                if p1_score > p2_score:
                    child[i] = parent1[i]
                else:
                    child[i] = parent2[i]
            else:
                # Random choice for low-weight positions
                child[i] = parent1[i] if random.random() < 0.5 else parent2[i]
        
        # Apply group patterns from correlation web
        if random.random() < 0.3:
            for group_size in [2, 4]:
                if group_size in self.correlation_web.byte_group_patterns:
                    patterns = self.correlation_web.byte_group_patterns[group_size]
                    if patterns:
                        try:
                            recent_patterns = patterns[-200:] if len(patterns) > 200 else patterns  # Increased from 20
                            pattern, _ = random.choice(recent_patterns)
                            pos = random.randint(0, max(0, 32 - group_size))
                            for i, byte_val in enumerate(pattern):
                                if pos + i < 32:
                                    child[pos + i] = byte_val
                        except Exception:
                            pass
        
        return bytes(child)

    def evolve_individual(self, base_key: bytes) -> List[bytes]:
        """Generate candidates using ultra-dimensional awareness"""
        # Ensure base_key is 32 bytes
        if len(base_key) != 32:
            base_key = base_key[:32] if len(base_key) > 32 else base_key + b'\x00' * (32 - len(base_key))
            
        candidates = []
        current_strength = self.atomics.atomic_get_all_stats()['mutation_strength']

        # Multiple correlated mutations
        for i in range(6):
            try:
                varying_strength = current_strength * (0.2 + i * 0.15)
                mutated = self.mutate_key_ultra(base_key, varying_strength)
                if len(mutated) == 32:  # Verify mutation produced valid key
                    candidates.append(mutated)
            except Exception:
                continue

        # Elite crossover with correlation awareness
        if len(self.elite_keys) >= 2:
            try:
                # Select parents based on correlation analysis
                elite_subset = self.elite_keys[:20] if len(self.elite_keys) > 20 else self.elite_keys
                if len(elite_subset) >= 2:
                    parent1, parent2 = random.sample(elite_subset, 2)
                    child = self.crossover_with_correlation(parent1, parent2)
                    if len(child) == 32:  # Verify crossover produced valid key
                        candidates.append(child)
            except Exception:
                pass

        # Fresh unbiased generation
        try:
            fresh_key = self.generate_fresh_key()
            if len(fresh_key) == 32:  # Verify fresh key is valid
                candidates.append(fresh_key)
        except Exception:
            pass

        # Ensure we always return at least one candidate
        return candidates if candidates else [base_key]

    def update_elite_pool(self):
        """Update elite pool - no diversity constraints"""
        if not self.population:
            return

        # Get all individuals with valid scores
        scored_individuals = list(zip(self.scores, self.population))
        scored_individuals.sort(key=lambda x: x[0])

        selected_elite = []
        used_keys = set()

        for score, key in scored_individuals:
            if score >= 160:
                continue

            key_bytes = bytes(key)
            if key_bytes in used_keys:
                continue

            selected_elite.append((score, key))
            used_keys.add(key_bytes)

            if len(selected_elite) >= self.config.ELITE_SIZE:
                break

        self.elite_scores = [score for score, _ in selected_elite]
        self.elite_keys = [key for _, key in selected_elite]

    def inject_diversity(self):
        """Inject fresh unbiased diversity"""
        if not self.population:
            return

        num_to_replace = max(1, int(len(self.population) * self.config.DIVERSITY_INJECTION_RATE))

        # Replace worst performers
        scored_individuals = list(zip(self.scores, range(len(self.population))))
        scored_individuals.sort(key=lambda x: x[0], reverse=True)

        fresh_keys = []
        for _ in range(num_to_replace):
            fresh_keys.append(self.generate_fresh_key())
        
        # Score fresh keys in batch
        fresh_scores = self.score_keys_batch(fresh_keys)
        
        # Replace worst individuals
        for i, (score, idx) in enumerate(scored_individuals[:num_to_replace]):
            if i < len(fresh_keys):
                self.population[idx] = fresh_keys[i]
                self.scores[idx] = fresh_scores[i]

        if self.config.DETAILED_LOGGING:
            print(f"    💉 Injected {num_to_replace} fresh unbiased keys")

    def run_optimization(self, target_hash_hex: str) -> dict:
        """Run ultra-dimensional correlation GA optimization"""

        # Parse target
        try:
            self.target_hash = bytes.fromhex(target_hash_hex.replace('0x', ''))
            if len(self.target_hash) != 20:
                raise ValueError(f"Target hash must be 40 hex characters (20 bytes)")
        except Exception as e:
            return {'error': f"Invalid target hash: {e}"}

        print(f"\n🎯 TARGET: {target_hash_hex}")
        print(f"🚀 Starting ultra-dimensional optimization...")
        print(f"🧠 Using {self.config.CORRELATION_DIMENSIONS}D correlation space")

        with self.atomics.start_time.get_lock():
            self.atomics.start_time.value = time.time()

        # Initialize population with full 32-byte keys
        print(f"🧬 Initializing population of {self.config.K_POOL}...")
        initial_keys = [self.generate_fresh_key() for _ in range(self.config.K_POOL)]
        
        # Batch score initial population
        print(f"⚡ Batch scoring initial population using {self.config.PARALLEL_WORKERS} workers...")
        self.scores = self.score_keys_batch(initial_keys)
        self.population = initial_keys

        # Show initial stats
        for i in range(min(5, len(self.population))):
            key_int = int.from_bytes(self.population[i], 'big')
            print(f"  Key {i}: 0x{key_int:064x} → score={self.scores[i]}")

        self.update_elite_pool()
        initial_stats = self.atomics.atomic_get_all_stats()
        print(f"🎯 Initial best: {initial_stats['best_score']} bits")
        print(f"📊 Initial elite mean: {statistics.mean(self.elite_scores) if self.elite_scores else 160:.1f} bits")

        # Main optimization loop
        for round_num in range(self.config.MAX_ROUNDS):
            try:
                round_start_stats = self.atomics.atomic_get_all_stats()
                round_start_time = time.time()

                print(f"\n🔄 Round {round_num + 1}/{self.config.MAX_ROUNDS}")

                # Evolve population in batches
                new_population = []
                candidates_to_score = []
                base_indices = []
                
                # Generate all candidates first
                for i in range(len(self.population)):
                    base_key = self.population[i]
                    candidates = self.evolve_individual(base_key)
                    for candidate in candidates:
                        candidates_to_score.append(candidate)
                        base_indices.append(i)
                
                # Batch score all candidates
                if candidates_to_score:
                    print(f"   ⚡ Scoring {len(candidates_to_score)} candidates in parallel...")
                    candidate_scores = self.score_keys_batch(candidates_to_score)
                    
                    # Learn from improvements
                    learning_events = 0
                    for cand_idx, (candidate, score) in enumerate(zip(candidates_to_score, candidate_scores)):
                        base_idx = base_indices[cand_idx]
                        base_score = self.scores[base_idx]
                        
                        # Always update covariance for all evaluated candidates
                        cand_hash = self.crypto.private_key_to_hash160(candidate)
                        self.correlation_web.update_covariance_matrices(candidate, cand_hash, score)
                        
                        # Scan for prime patterns on good candidates
                        if score < 120:  # Increased threshold from 100
                            self.correlation_web.scan_prime_signatures(candidate, score)
                        
                        if score < base_score:
                            # Learn correlation
                            improvement = (base_score - score) / 160.0
                            base_key = self.population[base_idx]
                            
                            # Get hash160s for correlation learning
                            base_hash = self.crypto.private_key_to_hash160(base_key)
                            
                            self.correlation_web.learn_correlation_adaptive(
                                base_key, candidate, base_hash, cand_hash, improvement
                            )
                            learning_events += 1
                        elif score == base_score and random.random() < 0.1:
                            # Sometimes learn from neutral mutations too
                            base_key = self.population[base_idx]
                            base_hash = self.crypto.private_key_to_hash160(base_key)
                            self.correlation_web.learn_correlation_adaptive(
                                base_key, candidate, base_hash, cand_hash, 0.001
                            )
                    
                    # Select best candidates for each individual
                    new_population = []
                    new_scores = []
                    
                    cand_idx = 0
                    for i in range(len(self.population)):
                        best_key = self.population[i]
                        best_score = self.scores[i]
                        
                        # Check all candidates for this individual
                        while cand_idx < len(base_indices) and base_indices[cand_idx] == i:
                            if candidate_scores[cand_idx] < best_score:
                                best_key = candidates_to_score[cand_idx]
                                best_score = candidate_scores[cand_idx]
                            cand_idx += 1
                        
                        new_population.append(best_key)
                        new_scores.append(best_score)
                    
                    self.population = new_population
                    self.scores = new_scores

                # Update elite pool
                self.update_elite_pool()
                
                # Apply transformer attention to population
                if round_num % 5 == 0:
                    byte_importance = self.correlation_web.apply_transformer_attention(
                        self.population, self.scores
                    )
                    # Update byte weights with transformer insights
                    self.correlation_web.byte_weights = (
                        0.9 * self.correlation_web.byte_weights + 0.1 * byte_importance
                    )

                # Round statistics
                round_end_stats = self.atomics.atomic_get_all_stats()
                round_time = time.time() - round_start_time

                improved = round_end_stats['best_score'] < round_start_stats['best_score']
                if improved:
                    self.atomics.atomic_update_mutation_strength(self.config.MUTATION_DECAY)
                    with self.atomics.last_improvement_round.get_lock():
                        self.atomics.last_improvement_round.value = round_num
                elif round_num % 5 == 0:
                    self.atomics.atomic_update_mutation_strength(self.config.MUTATION_INCREASE)

                # Show round results
                elite_mean = statistics.mean(self.elite_scores) if self.elite_scores else 160
                print(f"   Best: {round_end_stats['best_score']} bits (global)")
                print(f"   Elite: {elite_mean:.1f} bits avg ({len(self.elite_scores)} individuals)")
                print(f"   Learning events: {learning_events}")
                print(f"   Round time: {round_time:.1f}s")
                print(f"   Speed: {round_end_stats['evaluations'] / round_time:.0f} evals/s")

                # Show correlation stats every few rounds
                if round_num % 5 == 0 or improved:
                    corr_stats = self.correlation_web.get_correlation_stats()
                    print(f"   🕸️ Correlation state:")
                    print(f"      Top bits: {corr_stats['top_bits'][:5]}")
                    print(f"      Top bytes: {corr_stats['top_bytes'][:5]}")
                    print(f"      Bit pair correlations: {corr_stats['total_bit_correlations']}")
                    print(f"      Bit triple correlations: {corr_stats.get('total_triple_correlations', 0)}")
                    print(f"      Byte transitions tracked: {corr_stats.get('total_byte_transitions', 0)}")
                    print(f"      Byte value correlations: {corr_stats.get('byte_correlations_tracked', 0)}")
                    print(f"      Covariance samples: {corr_stats['covariance_samples']}")
                    print(f"      ML model: {'Trained' if corr_stats['forest_trained'] else 'Training...'}")
                    
                    # Show eigenvalue info if available
                    if 'eigen_info' in corr_stats and corr_stats['eigen_info']:
                        if 'top_bit_eigenvalues' in corr_stats['eigen_info']:
                            print(f"      Top eigenvalue: {corr_stats['eigen_info']['top_bit_eigenvalues'][0]:.3f}")
                            print(f"      Dimension correlations: {corr_stats.get('dimension_correlations', 0)}")

                # Show elite analysis every 10 rounds
                if round_num % 10 == 0:
                    print(f"\n🔬 ELITE ANALYSIS - Round {round_num}")
                    if self.elite_keys:
                        elite_data = []
                        for i, key in enumerate(self.elite_keys[:20]):
                            key_int = int.from_bytes(key, 'big')
                            try:
                                hash160 = self.crypto.private_key_to_hash160(key)
                                hamming_dist = hamming_distance_160(hash160, self.target_hash)
                                elite_data.append((i+1, key_int, hamming_dist))
                            except:
                                elite_data.append((i+1, key_int, 160))

                        print(f"   Top 10 Elite Keys:")
                        for rank, key_int, hamming_dist in elite_data[:10]:
                            print(f"     #{rank}: 0x{key_int:064x} (hamming: {hamming_dist} bits)")

                # Diversity injection
                if round_num % 8 == 0:
                    self.inject_diversity()

                # Early termination for excellent results
                if round_end_stats['best_score'] <= 20:
                    print(f"\n🎉 EXCELLENT RESULT! Terminating early at round {round_num + 1}")
                    break

            except Exception as e:
                print(f"   ❌ Round {round_num + 1} error: {type(e).__name__}: {str(e)}")
                import traceback
                if self.config.DETAILED_LOGGING:
                    traceback.print_exc()
                continue

        # Collect final results
        try:
            with self.atomics.start_time.get_lock():
                total_time = time.time() - self.atomics.start_time.value

            final_stats = self.atomics.atomic_get_all_stats()
            final_corr_stats = self.correlation_web.get_correlation_stats()
            best_key = self.atomics.get_best_key()
            best_key_int = int.from_bytes(best_key, 'big')

            return {
                'target_hash': target_hash_hex,
                'best_score': final_stats['best_score'],
                'best_key_hex': best_key.hex(),
                'best_key_int': f"0x{best_key_int:064x}",
                'total_evaluations': final_stats['evaluations'],
                'improvements': final_stats['improvements'],
                'total_time': total_time,
                'elite_mean': statistics.mean(self.elite_scores) if self.elite_scores else 160,
                'elite_count': len(self.elite_scores),
                'correlation_stats': final_corr_stats,
                'rounds_completed': min(round_num + 1, self.config.MAX_ROUNDS),
                'evals_per_second': final_stats['evaluations'] / total_time if total_time > 0 else 0
            }
        except Exception as e:
            return {'error': str(e)}

# ============================================================================
# ANALYSIS AND MAIN FUNCTIONS
# ============================================================================

def print_final_analysis(results: dict):
    """Print comprehensive analysis of results"""
    print("\n" + "="*100)
    print("🔬 ULTRA-DIMENSIONAL CORRELATION GA ANALYSIS")
    print("="*100)

    if 'error' in results:
        print(f"❌ Analysis failed: {results['error']}")
        return

    print(f"🎯 Target:            {results['target_hash']}")
    print(f"🏆 Best Score:        {results['best_score']} bits")
    print(f"🔑 Best Key:          {results['best_key_int']}")
    print(f"⚡ Total Evals:       {results['total_evaluations']:,}")
    print(f"📈 Improvements:      {results['improvements']}")
    print(f"⏱️  Total Time:        {results['total_time']:.1f} seconds")
    print(f"🚀 Speed:             {results['evals_per_second']:,.0f} evals/second")
    print(f"🧬 Elite Mean:        {results['elite_mean']:.1f} bits ({results['elite_count']} individuals)")
    print(f"🔄 Rounds:            {results['rounds_completed']}")

    if 'correlation_stats' in results:
        corr_stats = results['correlation_stats']
        print(f"\n🕸️ CORRELATION LEARNING RESULTS:")
        print(f"   Top Weighted Bits:      {corr_stats['top_bits'][:10]}")
        print(f"   Top Bit Weights:        {[f'{w:.3f}' for w in corr_stats['top_bit_weights'][:10]]}")
        print(f"   Top Weighted Bytes:     {corr_stats['top_bytes'][:8]}")
        print(f"   Top Byte Weights:       {[f'{w:.3f}' for w in corr_stats['top_byte_weights'][:8]]}")
        print(f"   Bit Pair Correlations:  {corr_stats['total_bit_correlations']}")
        print(f"   Bit Triple Correlations:{corr_stats.get('total_triple_correlations', 0)}")
        print(f"   Byte Transitions:       {corr_stats.get('total_byte_transitions', 0)}")
        print(f"   Byte Value Correlations:{corr_stats.get('byte_correlations_tracked', 0)}")
        print(f"   Covariance Samples:     {corr_stats['covariance_samples']}")
        print(f"   ML Model Status:        {'Trained' if corr_stats['forest_trained'] else 'Not trained'}")
        print(f"   Patterns Learned:       {corr_stats['patterns_learned']}")
        print(f"   Dimension Correlations: {corr_stats.get('dimension_correlations', 0)}")

        if corr_stats['strong_bit_correlations']:
            print(f"   🔗 Strongest Bit Correlations:")
            for corr in corr_stats['strong_bit_correlations'][:5]:
                print(f"      Bits {corr['bit1']} ↔ {corr['bit2']}: {corr['correlation']:.3f}")
        
        # Eigenvalue analysis
        if 'eigen_info' in corr_stats and corr_stats['eigen_info']:
            eigen = corr_stats['eigen_info']
            print(f"\n   🔮 EIGENANALYSIS:")
            if 'top_bit_eigenvalues' in eigen:
                print(f"   Top Bit Eigenvalues:    {[f'{v:.3f}' for v in eigen['top_bit_eigenvalues']]}")
                print(f"   Bit Variance Explained: {eigen['bit_eigen_variance_explained']:.1%} (top 50 components)")
            if 'top_byte_eigenvalues' in eigen:
                print(f"   Top Byte Eigenvalues:   {[f'{v:.3f}' for v in eigen['top_byte_eigenvalues']]}")
                print(f"   Byte Variance Explained:{eigen['byte_eigen_variance_explained']:.1%} (top 10 components)")
        
        # Prime pattern analysis
        if 'prime_info' in corr_stats:
            prime = corr_stats['prime_info']
            print(f"\n   🔢 PRIME/MODULAR PATTERNS:")
            print(f"   Prime Signatures:       {prime['prime_signatures_found']}")
            print(f"   Modular Patterns:       {prime['modular_patterns']}")
            if prime['top_moduli']:
                print(f"   Top Moduli:             {prime['top_moduli']}")

    # Performance analysis
    improvement_over_random = 80.0 - results['best_score']
    print(f"\n🔬 PERFORMANCE ANALYSIS:")
    print(f"   vs Random Baseline:     {improvement_over_random:.1f} bits better")
    print(f"   Parallel Efficiency:    {results['evals_per_second'] / 10000:.1f}x baseline")

    if improvement_over_random > 15:
        print("   🚨 MAJOR PATTERN DETECTED - Significant algorithmic advantage!")
    elif improvement_over_random > 10:
        print("   ⚠️  STRONG PATTERN - Notable improvement over random search")
    elif improvement_over_random > 5:
        print("   📊 MODERATE PATTERN - Some improvement over random")
    else:
        print("   ✅ Results consistent with statistical noise")

    print("="*100)

def run_single_target_test():
    """Run the ultra-dimensional correlation test"""
    # Validate target
    if not TARGET_HASH160 or len(TARGET_HASH160.replace('0x', '')) != 40:
        print("❌ Please set a valid 40-character hex TARGET_HASH160 at the top of the script")
        return

    config = SingleTargetConfig()
    engine = SingleTargetEngine(config)

    print(f"🔥 ULTRA-DIMENSIONAL CORRELATION TEST")
    print(f"🎯 Target: {TARGET_HASH160}")
    print(f"🧠 {config.CORRELATION_DIMENSIONS}D correlation space")
    print(f"💻 Using {config.PARALLEL_WORKERS} CPU cores")

    results = engine.run_optimization(TARGET_HASH160)
    print_final_analysis(results)

    return results

# ============================================================================
# MAIN EXECUTION
# ============================================================================

if __name__ == "__main__":
    print("🔥 ULTRA-DIMENSIONAL CORRELATION GA - FULL 32-BYTE AWARENESS")
    print("="*70)
    print("🧠 18D correlation learning with bit/byte web tracking")
    print("📊 256x160 bit covariance + 32x20 byte covariance matrices")
    print("🔮 Eigenvalue decomposition for principal component analysis")
    print("🔢 Prime signature and modular pattern scanning")
    print("🌲 Random Forest ML for pattern recognition")
    print("🔀 Transformer-like attention for population analysis")
    print("⚡ Parallel processing with coincurve for maximum speed")
    print("🔬 NO DIVERSITY CONSTRAINTS - Pure performance focus")
    print("🔧 CHANGE TARGET_HASH160 variable at top of script to your target")
    print("="*70)

    # Run the test
    run_single_target_test()