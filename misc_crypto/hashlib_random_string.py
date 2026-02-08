import hashlib
import random
import string
import time
import re
from typing import List, Tuple, Dict
from collections import defaultdict

# secp256k1 parameters
P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8

def modinv(a: int, m: int) -> int:
    """Modular inverse"""
    return pow(a, m - 2, m)

def point_add(p1: Tuple[int, int], p2: Tuple[int, int]) -> Tuple[int, int]:
    """Elliptic curve point addition"""
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    
    x1, y1 = p1
    x2, y2 = p2
    
    if x1 == x2:
        if y1 == y2:
            # Point doubling
            s = (3 * x1 * x1 * modinv(2 * y1, P)) % P
        else:
            return None
    else:
        # Point addition
        s = ((y2 - y1) * modinv(x2 - x1, P)) % P
    
    x3 = (s * s - x1 - x2) % P
    y3 = (s * (x1 - x3) - y1) % P
    
    return (x3, y3)

def point_multiply(k: int, point: Tuple[int, int]) -> Tuple[int, int]:
    """Scalar multiplication on elliptic curve"""
    if k == 0:
        return None
    
    result = None
    addend = point
    
    while k:
        if k & 1:
            result = point_add(result, addend)
        addend = point_add(addend, addend)
        k >>= 1
    
    return result

def private_key_to_public_key(private_key_bytes: bytes) -> bytes:
    """Convert private key to uncompressed public key"""
    private_key_int = int.from_bytes(private_key_bytes, 'big')
    
    # Generate public key point
    public_point = point_multiply(private_key_int, (Gx, Gy))
    
    # Uncompressed format: 0x04 + x + y
    x, y = public_point
    return b'\x04' + x.to_bytes(32, 'big') + y.to_bytes(32, 'big')

def base58_encode(data: bytes) -> str:
    """Base58 encoding"""
    alphabet = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
    
    # Convert bytes to integer
    num = int.from_bytes(data, 'big')
    
    # Encode to base58
    encoded = ''
    while num > 0:
        num, remainder = divmod(num, 58)
        encoded = alphabet[remainder] + encoded
    
    # Add leading 1s for leading zeros
    for byte in data:
        if byte == 0:
            encoded = '1' + encoded
        else:
            break
    
    return encoded

def generate_address(secret: str) -> Tuple[str, str]:
    """Generate Bitcoin address from secret string"""
    # SHA256 of secret to get private key
    private_key = hashlib.sha256(secret.encode()).digest()
    
    # Generate uncompressed public key
    public_key = private_key_to_public_key(private_key)
    
    # SHA256 of public key
    sha256_pubkey = hashlib.sha256(public_key).digest()
    
    # RIPEMD160 of SHA256
    h = hashlib.new('ripemd160')
    h.update(sha256_pubkey)
    pubkey_hash = h.digest()
    
    # Add version byte (0x00 for mainnet)
    versioned = b'\x00' + pubkey_hash
    
    # Calculate checksum
    checksum = hashlib.sha256(hashlib.sha256(versioned).digest()).digest()[:4]
    
    # Final address
    address = base58_encode(versioned + checksum)
    
    return address, private_key.hex()

class VanityGenerator:
    def __init__(self, target_prefix: str):
        self.target_prefix = target_prefix
        self.target_length = len(target_prefix)
        self.successful_patterns = []
        self.pattern_templates = [
            "MtGox.Transaction.{timestamp}.{hex}",
            "mtgox_TX.USER{user}-{timestamp}.{decimal}",
            "MTGOX-Tx-{id}-{timestamp}.{data}",
            "Mtgox.tx_{user}.{timestamp}.{nonce}",
            "MtGox-TRANSACTION.id{id}.{timestamp}.{hex}",
            "mtgox.transaction_USER{user}-{timestamp}.{data}",
        ]
        
    def generate_base_pattern(self) -> str:
        """Generate a random base pattern"""
        template = random.choice(self.pattern_templates)
        
        # Generate random components
        timestamp = random.randint(1298849760, 1299017760)
        user_id = random.randint(0, 20)
        tx_id = random.randint(0, 20)
        decimal = f"{random.randint(0, 999):03d}"
        
        # Generate random hex string for high entropy
        hex_length = random.randint(60, 100)
        hex_chars = ''.join(random.choices('0123456789abcdef', k=hex_length))
        
        # Fill in template
        pattern = template.format(
            timestamp=timestamp,
            user=user_id,
            id=tx_id,
            decimal=decimal,
            hex=hex_chars,
            data=hex_chars,
            nonce=hex_chars
        )
        
        return pattern
    
    def keypool_search(self, base_pattern: str, start: int = 0, end: int = 1000000):
        """Search through keypool by appending incremental numbers"""
        best_match = 0
        best_result = None
        
        print(f"Keypool searching: {base_pattern[:50]}... from {start} to {end}")
        
        for i in range(start, end):
            # Test positive increment
            pattern = f"{base_pattern}{i}"
            address, private_key = generate_address(pattern)
            
            # Check match length
            match_length = 0
            for j in range(min(len(address), self.target_length)):
                if address[j] == self.target_prefix[j]:
                    match_length += 1
                else:
                    break
            
            if match_length > best_match:
                best_match = match_length
                best_result = {
                    'pattern': pattern,
                    'address': address,
                    'private_key': private_key,
                    'match_length': match_length,
                    'increment': i
                }
                print(f"  Keypool +{i}: {address[:match_length]} matches ({match_length} chars)")
                
                if match_length >= 4:
                    self.successful_patterns.append(best_result)
            
            # Test negative increment if applicable
            if i > 0:
                pattern_neg = f"{base_pattern}-{i}"
                address, private_key = generate_address(pattern_neg)
                
                match_length = 0
                for j in range(min(len(address), self.target_length)):
                    if address[j] == self.target_prefix[j]:
                        match_length += 1
                    else:
                        break
                
                if match_length > best_match:
                    best_match = match_length
                    best_result = {
                        'pattern': pattern_neg,
                        'address': address,
                        'private_key': private_key,
                        'match_length': match_length,
                        'increment': -i
                    }
                    print(f"  Keypool -{i}: {address[:match_length]} matches ({match_length} chars)")
                    
                    if match_length >= 4:
                        self.successful_patterns.append(best_result)
            
            # Progress update
            if i % 10000 == 0 and i > 0:
                print(f"  Processed {i} keypools, best: {best_match} chars")
        
        return best_result
    
    def mutate_pattern(self, pattern: str) -> str:
        """Mutate a pattern to create variations"""
        mutation_type = random.choice(['substitute', 'increment', 'modify'])
        
        if mutation_type == 'substitute':
            # Substitute components
            replacements = [
                ('MtGox', random.choice(['Mtgox', 'MTGOX', 'mtgox'])),
                ('Transaction', random.choice(['Tx', 'TX', 'transaction', 'TRANSACTION'])),
                ('USER', random.choice(['user', 'User', 'u', 'U'])),
                ('.', random.choice(['-', '_', '.'])),
            ]
            for old, new in replacements:
                if old in pattern and random.random() < 0.3:
                    pattern = pattern.replace(old, new, 1)
        
        elif mutation_type == 'increment':
            # Find and modify numbers
            numbers = list(re.finditer(r'\d+', pattern))
            if numbers:
                match = random.choice(numbers)
                old_num = int(match.group())
                new_num = old_num + random.randint(-100, 100)
                if new_num < 0:
                    new_num = 0
                pattern = pattern[:match.start()] + str(new_num) + pattern[match.end():]
        
        elif mutation_type == 'modify':
            # Modify hex portions
            hex_match = re.search(r'[0-9a-f]{20,}', pattern)
            if hex_match:
                start, end = hex_match.span()
                hex_str = pattern[start:end]
                # Change a few characters
                hex_list = list(hex_str)
                for _ in range(random.randint(1, 5)):
                    pos = random.randint(0, len(hex_list) - 1)
                    hex_list[pos] = random.choice('0123456789abcdef')
                pattern = pattern[:start] + ''.join(hex_list) + pattern[end:]
        
        return pattern
    
    def find_patterns(self, num_patterns: int = 100, generations: int = 50):
        """Main pattern finding algorithm"""
        print(f"\nSearching for patterns matching: {self.target_prefix}")
        print(f"Target length: {self.target_length} characters\n")
        
        # Phase 1: Generate and test random patterns
        print("Phase 1: Finding promising base patterns...")
        promising_patterns = []
        
        for i in range(num_patterns):
            base_pattern = self.generate_base_pattern()
            address, _ = generate_address(base_pattern)
            
            match_length = 0
            for j in range(min(len(address), self.target_length)):
                if address[j] == self.target_prefix[j]:
                    match_length += 1
                else:
                    break
            
            if match_length >= 2:  # Keep patterns with at least 2 char matches
                promising_patterns.append({
                    'pattern': base_pattern,
                    'match_length': match_length,
                    'address': address
                })
                print(f"  Found promising pattern: {address[:match_length]} matches")
        
        # Phase 2: Evolve promising patterns
        print(f"\nPhase 2: Evolving {len(promising_patterns)} promising patterns...")
        
        for gen in range(generations):
            new_patterns = []
            
            for pattern_info in promising_patterns:
                # Try mutations
                for _ in range(5):
                    mutated = self.mutate_pattern(pattern_info['pattern'])
                    address, _ = generate_address(mutated)
                    
                    match_length = 0
                    for j in range(min(len(address), self.target_length)):
                        if address[j] == self.target_prefix[j]:
                            match_length += 1
                        else:
                            break
                    
                    if match_length >= pattern_info['match_length']:
                        new_patterns.append({
                            'pattern': mutated,
                            'match_length': match_length,
                            'address': address
                        })
                        
                        if match_length > pattern_info['match_length']:
                            print(f"  Gen {gen}: Improved to {match_length} chars: {address[:match_length]}")
            
            # Keep best patterns
            all_patterns = promising_patterns + new_patterns
            all_patterns.sort(key=lambda x: x['match_length'], reverse=True)
            promising_patterns = all_patterns[:num_patterns]
        
        # Phase 3: Keypool search on best patterns
        print(f"\nPhase 3: Keypool search on top patterns...")
        
        best_patterns = promising_patterns[:10]  # Top 10 patterns
        best_overall = None
        
        for i, pattern_info in enumerate(best_patterns):
            # Clean base pattern (remove trailing numbers)
            base_pattern = re.sub(r'\d+$', '', pattern_info['pattern'])
            
            print(f"\nKeypool search {i+1}/10 on pattern with {pattern_info['match_length']} char match")
            
            result = self.keypool_search(base_pattern, 0, 100000)  # 100k attempts per pattern
            
            if result and (best_overall is None or result['match_length'] > best_overall['match_length']):
                best_overall = result
                
                if result['match_length'] >= self.target_length:
                    print(f"\n🎉 FULL MATCH FOUND! 🎉")
                    break
        
        return best_overall

# Main execution
if __name__ == "__main__":
    # Set your target vanity prefix here
    target = "1FeexV6bAHb8ybZjqQMjJrcCrHGW9sb6uF"  # Change this to your desired prefix
    
    generator = VanityGenerator(target)
    
    # Run the pattern search
    start_time = time.time()
    result = generator.find_patterns(num_patterns=100, generations=30)
    end_time = time.time()
    
    print(f"\n{'='*60}")
    print("SEARCH COMPLETE")
    print(f"{'='*60}")
    print(f"Time taken: {end_time - start_time:.2f} seconds")
    
    if result:
        print(f"\nBest match found:")
        print(f"Address: {result['address']}")
        print(f"Matches: {result['match_length']} characters")
        print(f"Pattern: {result['pattern'][:80]}...")
        print(f"Private key: {result['private_key']}")
        print(f"Increment: {result.get('increment', 'N/A')}")
    
    # Show statistics
    print(f"\nTotal successful patterns (4+ chars): {len(generator.successful_patterns)}")
    
    # Group by match length
    by_length = defaultdict(list)
    for p in generator.successful_patterns:
        by_length[p['match_length']].append(p)
    
    print("\nResults by match length:")
    for length in sorted(by_length.keys(), reverse=True):
        print(f"  {length} characters: {len(by_length[length])} patterns found")