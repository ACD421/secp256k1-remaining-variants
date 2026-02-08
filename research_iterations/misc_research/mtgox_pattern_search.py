import hashlib

class Secp256k1GeometricTest:
    def __init__(self):
        # secp256k1 parameters
        self.p = 2**256 - 2**32 - 977
        self.n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
        self.Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
        self.Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
        
    def mod_inverse(self, a, m):
        def extended_gcd(a, b):
            if a == 0:
                return b, 0, 1
            gcd, x1, y1 = extended_gcd(b % a, a)
            x = y1 - (b // a) * x1
            y = x1
            return gcd, x, y
        
        g, x, _ = extended_gcd(a % m, m)
        if g != 1:
            raise Exception('Modular inverse does not exist')
        return (x % m + m) % m

    def point_add(self, P, Q):
        if P is None:
            return Q
        if Q is None:
            return P
        
        x1, y1 = P
        x2, y2 = Q
        
        if x1 == x2:
            if y1 == y2:
                # Point doubling
                s = (3 * x1 * x1) * self.mod_inverse(2 * y1, self.p) % self.p
            else:
                return None  # Point at infinity
        else:
            s = (y2 - y1) * self.mod_inverse(x2 - x1, self.p) % self.p
        
        x3 = (s * s - x1 - x2) % self.p
        y3 = (s * (x1 - x3) - y1) % self.p
        
        return (x3, y3)

    def scalar_mult(self, k, point):
        if k == 0:
            return None
        if k == 1:
            return point
        
        result = None
        addend = point
        
        while k:
            if k & 1:
                result = self.point_add(result, addend)
            addend = self.point_add(addend, addend)
            k >>= 1
            
        return result

    def get_public_key(self, private_key):
        return self.scalar_mult(private_key, (self.Gx, self.Gy))

    def get_hash160(self, private_key):
        pubkey = self.get_public_key(private_key)
        if not pubkey:
            return None
        
        x, y = pubkey
        # Uncompressed format: 0x04 + x + y
        pubkey_bytes = b'\x04' + x.to_bytes(32, 'big') + y.to_bytes(32, 'big')
        
        # SHA256
        sha256_hash = hashlib.sha256(pubkey_bytes).digest()
        
        # RIPEMD160
        ripemd160 = hashlib.new('ripemd160')
        ripemd160.update(sha256_hash)
        hash160_bytes = ripemd160.digest()
        
        return int.from_bytes(hash160_bytes, 'big')

    def test_geometric_theory(self):
        print("🔬 TESTING GEOMETRIC THEORY ON SECP256K1")
        print("=" * 80)
        
        # Test k/n-k mirroring
        print("\n📐 TESTING k/n-k X-COORDINATE MIRRORING")
        print("-" * 50)
        
        # Generate 100 diverse test keys
        import random
        test_keys = []
        
        # Strategic keys
        test_keys.extend([1, 2, 3, 7, 42, 1337, 12345])
        
        # Powers of 2 and variants
        for i in range(1, 20):
            test_keys.extend([2**i, 2**i + 1, 2**i - 1])
        
        # Random keys across different ranges
        for _ in range(25):
            test_keys.append(random.randint(1, 0xFFFFFFFF))  # 32-bit
        for _ in range(25):
            test_keys.append(random.randint(0x100000000, 0xFFFFFFFFFFFFFFFF))  # 64-bit
        for _ in range(20):
            test_keys.append(random.randint(0x10000000000000000, self.n - 1))  # Large keys
        
        # Ensure we have exactly 100 unique keys
        test_keys = list(set(test_keys))[:100]
        
        mirror_results = []
        
        for k in test_keys:
            k_mirror = self.n - k
            
            pubkey_k = self.get_public_key(k)
            pubkey_mirror = self.get_public_key(k_mirror)
            
            if pubkey_k and pubkey_mirror:
                x_k, y_k = pubkey_k
                x_mirror, y_mirror = pubkey_mirror
                
                x_match = (x_k == x_mirror)
                y_opposite = ((y_k + y_mirror) % self.p == 0)
                
                hash160_k = self.get_hash160(k)
                hash160_mirror = self.get_hash160(k_mirror)
                
                print(f"\nk = {k} (0x{k:x})")
                print(f"n-k = {k_mirror} (0x{k_mirror:x})")
                print(f"  X coordinates match: {x_match}")
                print(f"  Y coordinates opposite: {y_opposite}")
                print(f"  k X: 0x{x_k:064x}")
                print(f"  (n-k) X: 0x{x_mirror:064x}")
                print(f"  k Y: 0x{y_k:064x}")
                print(f"  (n-k) Y: 0x{y_mirror:064x}")
                print(f"  Y sum mod p: 0x{(y_k + y_mirror) % self.p:064x}")
                print(f"  k hash160: 0x{hash160_k:040x}")
                print(f"  (n-k) hash160: 0x{hash160_mirror:040x}")
                
                mirror_results.append({
                    'k': k,
                    'x_match': x_match,
                    'y_opposite': y_opposite,
                    'hash160_k': hash160_k,
                    'hash160_mirror': hash160_mirror
                })
        
        # Analyze Y-parity vs private key parity
        print(f"\n🧮 TESTING Y-PARITY CORRELATION")
        print("-" * 50)
        
        parity_results = []
        
        for k in test_keys:
            pubkey = self.get_public_key(k)
            if pubkey:
                x, y = pubkey
                hash160 = self.get_hash160(k)
                
                k_parity = "even" if k % 2 == 0 else "odd"
                y_parity = "even" if y % 2 == 0 else "odd"
                hash_parity = "even" if hash160 % 2 == 0 else "odd"
                
                print(f"\nk = {k} (0x{k:x})")
                print(f"  Private key parity: {k_parity}")
                print(f"  Y-coordinate parity: {y_parity}")
                print(f"  Hash160 parity: {hash_parity}")
                print(f"  Y: 0x{y:064x}")
                print(f"  Hash160: 0x{hash160:040x}")
                
                parity_results.append({
                    'k': k,
                    'k_parity': k_parity,
                    'y_parity': y_parity,
                    'hash_parity': hash_parity
                })
        
        # Test Gy threshold theory
        print(f"\n⚖️  TESTING Gy THRESHOLD THEORY")
        print("-" * 50)
        print(f"Gy = 0x{self.Gy:064x}")
        
        threshold_results = []
        
        for k in test_keys:
            pubkey = self.get_public_key(k)
            if pubkey:
                x, y = pubkey
                hash160 = self.get_hash160(k)
                
                above_gy = y > self.Gy
                threshold_class = "above Gy" if above_gy else "below Gy"
                
                print(f"\nk = {k} (0x{k:x})")
                print(f"  Y vs Gy: {threshold_class}")
                print(f"  Y: 0x{y:064x}")
                print(f"  Hash160: 0x{hash160:040x}")
                
                threshold_results.append({
                    'k': k,
                    'above_gy': above_gy,
                    'hash160': hash160
                })
        
        # Summary analysis
        print(f"\n📊 SUMMARY ANALYSIS")
        print("=" * 80)
        
        # X-coordinate mirroring validation
        x_matches = sum(1 for r in mirror_results if r['x_match'])
        y_opposites = sum(1 for r in mirror_results if r['y_opposite'])
        
        print(f"X-coordinate mirroring: {x_matches}/{len(mirror_results)} pairs matched")
        print(f"Y-coordinate opposition: {y_opposites}/{len(mirror_results)} pairs opposite")
        
        # Hash160 relationship analysis
        print(f"\nHASH160 RELATIONSHIPS:")
        for r in mirror_results:
            hash_diff = abs(r['hash160_k'] - r['hash160_mirror'])
            print(f"  k={r['k']}: hash160 difference = 0x{hash_diff:040x}")
        
        # Parity correlation analysis
        k_y_parity_match = sum(1 for r in parity_results if r['k_parity'] == r['y_parity'])
        k_hash_parity_match = sum(1 for r in parity_results if r['k_parity'] == r['hash_parity'])
        y_hash_parity_match = sum(1 for r in parity_results if r['y_parity'] == r['hash_parity'])
        
        print(f"\nPARITY CORRELATIONS:")
        print(f"  k parity = Y parity: {k_y_parity_match}/{len(parity_results)}")
        print(f"  k parity = hash parity: {k_hash_parity_match}/{len(parity_results)}")
        print(f"  Y parity = hash parity: {y_hash_parity_match}/{len(parity_results)}")
        
        # Threshold analysis
        above_count = sum(1 for r in threshold_results if r['above_gy'])
        below_count = len(threshold_results) - above_count
        
        print(f"\nGy THRESHOLD DISTRIBUTION:")
        print(f"  Above Gy: {above_count}/{len(threshold_results)}")
        print(f"  Below Gy: {below_count}/{len(threshold_results)}")
        
        # Hash160 threshold correlation
        above_gy_hashes = [r['hash160'] for r in threshold_results if r['above_gy']]
        below_gy_hashes = [r['hash160'] for r in threshold_results if not r['above_gy']]
        
        if above_gy_hashes and below_gy_hashes:
            above_avg = sum(above_gy_hashes) / len(above_gy_hashes)
            below_avg = sum(below_gy_hashes) / len(below_gy_hashes)
            
            print(f"  Average hash160 (above Gy): 0x{int(above_avg):040x}")
            print(f"  Average hash160 (below Gy): 0x{int(below_avg):040x}")
        
        print(f"\n🎯 THEORY VALIDATION:")
        if x_matches == len(mirror_results):
            print("✅ k/n-k X-coordinate mirroring: CONFIRMED")
        else:
            print("❌ k/n-k X-coordinate mirroring: FAILED")
            
        if y_opposites == len(mirror_results):
            print("✅ k/n-k Y-coordinate opposition: CONFIRMED")
        else:
            print("❌ k/n-k Y-coordinate opposition: FAILED")
        
        if any([k_y_parity_match > len(parity_results)//2, 
                k_hash_parity_match > len(parity_results)//2, 
                y_hash_parity_match > len(parity_results)//2]):
            print("⚠️  Parity correlations detected - structure survives hashing")
        else:
            print("✅ No parity correlations - hashing destroys structure")

if __name__ == "__main__":
    tester = Secp256k1GeometricTest()
    tester.test_geometric_theory()