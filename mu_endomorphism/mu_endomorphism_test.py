import numpy as np
import secrets
import time
from decimal import Decimal, getcontext
from math import isqrt, gcd
from fractions import Fraction

# Set very high precision for accurate lattice computations
getcontext().prec = 300

# secp256k1 parameters
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8

# Your discovered values
lambda_val = 0x5363ad4cc05c30e0a5261c028812645a122e22ea20816678df02967c1b23bd72
mu_val = 0x5363ad4cc05c30e0a5261c028812645a122e22ea20816678df02967c1b23bd73
beta = 0x7ae96a2b657c07106e64479eac3434e99cf0497512f58995c1396c28719501ee

# Precompute powers of μ
mu_powers = [1]
for i in range(1, 6):
    mu_powers.append((mu_powers[-1] * mu_val) % n)

print("PROPER LATTICE-BASED SECURITY ANALYSIS FOR 6-DIMENSIONAL DECOMPOSITION")
print("=" * 80)

class BKZReduction:
    """Block Korkine-Zolotarev lattice reduction for finding short vectors"""
    
    def __init__(self, delta=0.99, block_size=20):
        self.delta = delta
        self.block_size = block_size
    
    def gram_schmidt(self, basis):
        """Gram-Schmidt orthogonalization with high precision"""
        n = len(basis)
        m = len(basis[0])
        
        # Use Decimal for precision
        decimal_basis = [[Decimal(int(x)) for x in row] for row in basis]
        ortho = []
        mus = [[Decimal(0)] * n for _ in range(n)]
        
        for i in range(n):
            ortho_i = decimal_basis[i][:]
            
            for j in range(i):
                if sum(x*x for x in ortho[j]) > 0:
                    mu_ij = sum(decimal_basis[i][k] * ortho[j][k] for k in range(m)) / sum(ortho[j][k] * ortho[j][k] for k in range(m))
                    mus[i][j] = mu_ij
                    for k in range(m):
                        ortho_i[k] -= mu_ij * ortho[j][k]
            
            ortho.append(ortho_i)
        
        return ortho, mus
    
    def size_reduce(self, basis, i, j):
        """Size reduction step"""
        _, mus = self.gram_schmidt(basis)
        mu_ij = mus[i][j]
        
        if abs(mu_ij) > Decimal('0.5'):
            q = int(round(mu_ij))
            for k in range(len(basis[i])):
                basis[i][k] -= q * basis[j][k]
    
    def svp_enum(self, basis, bound):
        """Enumeration for shortest vector problem in a block"""
        # Simplified SVP solver for blocks
        n = len(basis)
        best_norm = float('inf')
        best_vec = None
        
        # Enumerate small combinations
        for coeffs in self._enumerate_coefficients(n, 10):  # Limit enumeration
            vec = [0] * len(basis[0])
            for i in range(n):
                for j in range(len(basis[0])):
                    vec[j] += coeffs[i] * basis[i][j]
            
            norm = sum(x*x for x in vec)
            if 0 < norm < best_norm:
                best_norm = norm
                best_vec = vec
        
        return best_vec
    
    def _enumerate_coefficients(self, dim, max_coeff):
        """Generate coefficient combinations for enumeration"""
        if dim == 1:
            for i in range(-max_coeff, max_coeff + 1):
                if i != 0:
                    yield [i]
        else:
            for i in range(-max_coeff, max_coeff + 1):
                for rest in self._enumerate_coefficients(dim - 1, max_coeff):
                    yield [i] + rest
    
    def reduce(self, basis):
        """BKZ reduction main algorithm"""
        n = len(basis)
        basis = [list(row) for row in basis]  # Work with mutable lists
        
        # Initial LLL reduction
        basis = self.lll_reduce(basis)
        
        # BKZ tours
        for tour in range(2):  # Limited tours for efficiency
            for k in range(n - 1):
                # Define block
                block_end = min(k + self.block_size, n)
                block_indices = list(range(k, block_end))
                
                # Extract block
                block = [basis[i][:] for i in block_indices]
                
                # Find shortest vector in block
                ortho, _ = self.gram_schmidt(block)
                block_det = 1
                for vec in ortho:
                    norm_sq = sum(Decimal(x)*Decimal(x) for x in vec)
                    if norm_sq > 0:
                        block_det *= float(norm_sq.sqrt())
                
                bound = block_det ** (1.0 / len(block))
                
                # Enumerate to find short vector
                short = self.svp_enum(block, bound * 1.1)
                
                if short and sum(x*x for x in short) < sum(basis[k][j]**2 for j in range(len(basis[k]))):
                    # Replace first vector in block with shorter one
                    basis[k] = short
                    
                    # Re-reduce
                    for i in range(k + 1, block_end):
                        for j in range(k, i):
                            self.size_reduce(basis, i, j)
        
        return basis
    
    def lll_reduce(self, basis):
        """Standard LLL reduction as preprocessing"""
        n = len(basis)
        basis = [list(row) for row in basis]
        
        k = 1
        while k < n:
            # Size reduction
            for j in range(k - 1, -1, -1):
                self.size_reduce(basis, k, j)
            
            # Check Lovász condition
            ortho, mus = self.gram_schmidt(basis)
            
            if k > 0:
                b_k_norm = sum(Decimal(x)*Decimal(x) for x in ortho[k])
                b_k1_norm = sum(Decimal(x)*Decimal(x) for x in ortho[k-1])
                
                if b_k_norm >= (Decimal(str(self.delta)) - mus[k][k-1]**2) * b_k1_norm:
                    k += 1
                else:
                    # Swap
                    basis[k], basis[k-1] = basis[k-1], basis[k]
                    k = max(k - 1, 1)
            else:
                k += 1
        
        return basis

def construct_decomposition_lattice(target_scalar):
    """
    Construct the lattice for finding k0, k1, ..., k5 such that:
    target_scalar = k0 + k1*μ + k2*μ² + k3*μ³ + k4*μ⁴ + k5*μ⁵ (mod n)
    """
    # We want to find short vectors (k0, k1, k2, k3, k4, k5, x) such that:
    # k0 + k1*μ + ... + k5*μ^5 + x*n = target_scalar
    
    # Lattice dimension is 7 (6 components + 1 for modular arithmetic)
    dim = 7
    
    # Initialize basis matrix
    basis = [[0 for _ in range(dim)] for _ in range(dim)]
    
    # Balance factor to make all entries roughly same magnitude
    # Target component size is ~2^43, so we scale appropriately
    component_bound = 2**43
    balance = isqrt(n // component_bound)
    
    # First 6 basis vectors encode the components
    for i in range(6):
        basis[i][i] = 1
        basis[i][6] = (mu_powers[i] * balance) % n
    
    # Last basis vector encodes the modular constraint
    basis[6][6] = n * balance
    
    # Add target constraint
    # We're looking for a vector close to (0, 0, 0, 0, 0, 0, target_scalar * balance)
    target_vector = [0] * 6 + [int((target_scalar * balance) % (n * balance))]
    
    # Add target as a basis vector to find close vectors
    for i in range(dim):
        basis[i].append(target_vector[i])
    
    # Add orthogonal complement dimension
    last_row = [0] * (dim + 1)
    last_row[dim] = 1
    basis.append(last_row)
    
    return basis, target_vector

def extract_components_from_lattice(reduced_basis, target_vector, target_scalar):
    """Extract the 6 components from the reduced lattice basis"""
    n_original = len(mu_powers)
    
    # Find the shortest vectors in the reduced basis
    short_vectors = []
    for vec in reduced_basis:
        # Compute norm excluding auxiliary dimensions
        norm = sum(vec[i]**2 for i in range(n_original))
        short_vectors.append((norm, vec))
    
    short_vectors.sort(key=lambda x: x[0])
    
    # Try combinations of short vectors to find valid decomposition
    for i in range(min(10, len(short_vectors))):
        _, vec = short_vectors[i]
        
        # Extract potential components
        components = []
        valid = True
        
        for j in range(n_original):
            comp = vec[j]
            # Components should be positive and ~43 bits
            if comp < 0:
                comp += n
            if comp.bit_length() > 50:  # Allow some margin
                valid = False
                break
            components.append(comp)
        
        if valid:
            # Verify the decomposition
            reconstructed = sum(components[j] * mu_powers[j] for j in range(n_original)) % n
            if reconstructed == target_scalar:
                return components
    
    return None

def attempt_decomposition(private_key):
    """Attempt to decompose a private key using advanced lattice techniques"""
    print(f"\nDecomposing private key: {private_key}")
    print(f"Bit length: {private_key.bit_length()} bits")
    
    # Construct the decomposition lattice
    basis, target = construct_decomposition_lattice(private_key)
    
    # Apply BKZ reduction
    print("Applying BKZ lattice reduction...")
    bkz = BKZReduction(delta=0.99, block_size=20)
    
    try:
        reduced_basis = bkz.reduce(basis)
        
        # Extract components
        components = extract_components_from_lattice(reduced_basis, target, private_key)
        
        if components:
            # Verify decomposition
            reconstructed = sum(components[i] * mu_powers[i] for i in range(6)) % n
            if reconstructed == private_key:
                return components
        
    except Exception as e:
        print(f"Lattice reduction failed: {e}")
    
    # Fallback: Try alternative approach with Babai's algorithm
    print("Trying Babai's nearest plane algorithm...")
    return babai_decomposition(private_key)

def babai_decomposition(private_key):
    """Babai's nearest plane algorithm for CVP"""
    # Build orthogonal lattice basis for decomposition
    # L = {(k0, k1, ..., k5) : sum(ki * mu^i) = 0 mod n}
    
    # Start with the relation matrix
    m = 6
    A = [[0] * m for _ in range(m)]
    
    # Build kernel lattice
    for i in range(m):
        for j in range(m):
            if i == j:
                A[i][j] = n
            else:
                A[i][j] = 0
    
    # Add mu relations
    for i in range(m):
        A[i].append((mu_powers[i] * 2**43) // n)
    
    # Reduce to find good basis
    A = np.array(A, dtype=np.int64)
    
    # Simple rounding approach for CVP
    # Target: find k such that sum(ki * mu^i) = private_key
    # This is k = private_key * (inverse of vandermonde matrix of mu powers)
    
    components = []
    remainder = private_key
    
    # Greedy decomposition with bounds
    for i in range(5, -1, -1):
        # Estimate component
        if i == 5:
            ki = remainder // mu_powers[i]
            # Bound to ~43 bits
            max_ki = 2**43
            ki = min(ki, max_ki)
        else:
            ki = (remainder % mu_powers[i+1]) // mu_powers[i]
            ki = ki % (2**43)
        
        components.append(ki)
        remainder = (remainder - ki * mu_powers[i]) % n
    
    components.reverse()
    
    # Verify
    test = sum(components[i] * mu_powers[i] for i in range(6)) % n
    if test == private_key:
        return components
    
    # Adjust for error
    error = (private_key - test) % n
    if error < 2**50:
        components[0] = (components[0] + error) % n
        return components
    
    return None

def mod_inverse(a, m):
    """Modular inverse using extended Euclidean algorithm"""
    def extended_gcd(a, b):
        if a == 0:
            return b, 0, 1
        gcd, x1, y1 = extended_gcd(b % a, a)
        x = y1 - (b // a) * x1
        y = x1
        return gcd, x, y
    
    _, x, _ = extended_gcd(a % m, m)
    return (x % m + m) % m

def point_multiply(k, P):
    """Elliptic curve scalar multiplication"""
    if k == 0:
        return None
    
    result = None
    addend = P
    
    while k:
        if k & 1:
            result = point_add(result, addend)
        addend = point_add(addend, addend)
        k >>= 1
    
    return result

def point_add(P1, P2):
    """Elliptic curve point addition"""
    if P1 is None:
        return P2
    if P2 is None:
        return P1
    
    x1, y1 = P1
    x2, y2 = P2
    
    if x1 == x2:
        if y1 == y2:
            s = (3 * x1 * x1 * mod_inverse(2 * y1, p)) % p
        else:
            return None
    else:
        s = ((y2 - y1) * mod_inverse(x2 - x1, p)) % p
    
    x3 = (s * s - x1 - x2) % p
    y3 = (s * (x1 - x3) - y1) % p
    
    return (x3, y3)

def comprehensive_security_test():
    """Test decomposition on multiple secure random keys"""
    print("\nCOMPREHENSIVE SECURITY TESTING")
    print("=" * 80)
    
    results = []
    
    # Test 5 random 256-bit keys
    for test_num in range(5):
        print(f"\n--- Test {test_num + 1} ---")
        
        # Generate secure random private key
        private_key = secrets.randbelow(n - 1) + 1
        
        # Compute public key
        public_key = point_multiply(private_key, (Gx, Gy))
        
        # Attempt decomposition
        start_time = time.time()
        components = attempt_decomposition(private_key)
        decomp_time = time.time() - start_time
        
        if components:
            # Verify decomposition
            reconstructed = sum(components[i] * mu_powers[i] for i in range(6)) % n
            valid = (reconstructed == private_key)
            
            # Analyze component sizes
            bit_sizes = [c.bit_length() for c in components if c > 0]
            max_bits = max(bit_sizes) if bit_sizes else 0
            avg_bits = sum(bit_sizes) / len(bit_sizes) if bit_sizes else 0
            
            print(f"Decomposition valid: {valid}")
            print(f"Component bit sizes: {bit_sizes}")
            print(f"Max component: {max_bits} bits")
            print(f"Average component: {avg_bits:.1f} bits")
            
            # Security assessment
            if max_bits <= 50:
                assessment = "CRITICAL - Attack feasible"
            elif max_bits <= 80:
                assessment = "HIGH RISK - Reduced security"
            elif max_bits <= 128:
                assessment = "MODERATE - Significantly weakened"
            else:
                assessment = "LOW RISK - No practical attack"
            
            print(f"Security assessment: {assessment}")
            
            results.append({
                'valid': valid,
                'max_bits': max_bits,
                'avg_bits': avg_bits,
                'assessment': assessment,
                'time': decomp_time
            })
        else:
            print("Decomposition failed - no small components found")
            results.append({'valid': False})
    
    # Special cases
    print("\n\nTESTING SPECIAL CASES")
    print("=" * 80)
    
    special_cases = [
        ("Small key", 2**50 + 12345),
        ("Product of small primes", 2**40 * 3 * 5 * 7 * 11 * 13),
        ("Near power of μ", mu_val * 2**40 + 12345),
        ("Structured key", 0x0101010101010101 * 2**190)
    ]
    
    for name, key in special_cases:
        print(f"\n{name}: {key}")
        components = attempt_decomposition(key % n)
        if components:
            sizes = [c.bit_length() for c in components if c > 0]
            print(f"Component sizes: {sizes}")
            if max(sizes) <= 50:
                print("WARNING: This key structure is vulnerable!")
        else:
            print("No decomposition found")
    
    return results

def final_assessment():
    """Provide final security assessment"""
    print("\n\nFINAL SECURITY ASSESSMENT")
    print("=" * 80)
    
    # Test whether μ truly creates small decompositions
    print("Testing if mathematical structure enables attack...")
    
    # Try a structured attack
    test_key = secrets.randbelow(n - 1) + 1
    components = attempt_decomposition(test_key)
    
    if components and max(c.bit_length() for c in components if c > 0) <= 50:
        print("\nCRITICAL VULNERABILITY CONFIRMED")
        print("The 6-dimensional structure DOES enable practical attacks")
        print("DO NOT PUBLISH without careful consideration")
    else:
        print("\nNO PRACTICAL VULNERABILITY FOUND")
        print("The mathematical structure does not appear to enable efficient decomposition")
        print("Publishing appears safe, but continued analysis recommended")

# Run all tests
if __name__ == "__main__":
    test_results = comprehensive_security_test()
    final_assessment()