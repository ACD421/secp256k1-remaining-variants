import hashlib
import time
from decimal import Decimal, getcontext
import multiprocessing as mp
from itertools import product

# Set high precision for decimal operations
getcontext().prec = 50

# Constants
TARGET_ADDRESS = "1FeexV6bAHb8ybZjqQMjJrcCrHGW9sb6uF"

# Potential secrets to try
SECRETS = [
    "e67a0550848b7932d7796aeea16ab0e48a5cfe81c4e8cca2b5b03e0416850114",  # Original leaked secret
    "",  # No secret at all
    "e67a0550848b7932d7796aeea16ab0e48a5cfe81c4e8cca2b5b03e04168501",  # Truncated (missing last 2 chars)
    "e67a0550848b7932d7796aeea16ab0e48a5cfe81c4e8cca2b5b03e0416850114" * 2,  # Double secret
    "14015061e4035b2acc8e4c18efca5e48e0ba61eaea6977d23279b8480550a076",  # Reversed
    # Common passwords/phrases that might have been used
    hashlib.sha256(b"mtgox").hexdigest(),  # SHA256 of "mtgox"
    hashlib.sha256(b"password").hexdigest(),  # SHA256 of "password"
    hashlib.sha256(b"MtGox2011").hexdigest(),  # SHA256 of "MtGox2011"
    hashlib.sha256(b"March2011").hexdigest(),  # SHA256 of "March2011"
    hashlib.sha256(b"jed").hexdigest(),  # SHA256 of "jed" (Jed McCaleb)
    hashlib.sha256(b"mark").hexdigest(),  # SHA256 of "mark" (Mark Karpeles)
    hashlib.sha256(b"bitcoin").hexdigest(),  # SHA256 of "bitcoin"
    hashlib.sha256(b"satoshi").hexdigest(),  # SHA256 of "satoshi"
    hashlib.sha256(b"admin").hexdigest(),  # SHA256 of "admin"
    hashlib.sha256(b"tibanne").hexdigest(),  # SHA256 of "tibanne" (parent company)
    "0" * 64,  # All zeros
    "f" * 64,  # All f's
    "1" * 64,  # All ones
    # Try the first/last 32 chars of the original secret
    "e67a0550848b7932d7796aeea16ab0e4",  # First half
    "8a5cfe81c4e8cca2b5b03e0416850114",  # Second half
    # Common test values
    "0123456789abcdef" * 4,  # Repeated pattern
    "deadbeef" * 8,  # Classic test pattern
]

# Additional timestamp-based secrets (in case secret is derived from timestamp)
def generate_dynamic_secrets(timestamp):
    """Generate secrets that might be derived from the timestamp"""
    secrets = []
    # Timestamp as hex
    secrets.append(hex(int(timestamp))[2:].zfill(64)[:64])
    # SHA256 of timestamp
    secrets.append(hashlib.sha256(str(timestamp).encode()).hexdigest())
    # MD5 of timestamp repeated
    md5_hash = hashlib.md5(str(timestamp).encode()).hexdigest()
    secrets.append(md5_hash * 2)  # MD5 is 32 chars, doubled = 64
    return secrets

# secp256k1 parameters
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8

def point_double(x, y):
    """Double a point on secp256k1"""
    s = (3 * x * x * pow(2 * y, p - 2, p)) % p
    x_new = (s * s - 2 * x) % p
    y_new = (s * (x - x_new) - y) % p
    return x_new, y_new

def point_add(x1, y1, x2, y2):
    """Add two points on secp256k1"""
    if x1 == x2:
        if y1 == y2:
            return point_double(x1, y1)
        else:
            return None, None
    s = ((y2 - y1) * pow(x2 - x1, p - 2, p)) % p
    x3 = (s * s - x1 - x2) % p
    y3 = (s * (x1 - x3) - y1) % p
    return x3, y3

def scalar_mult(k, x, y):
    """Multiply point (x,y) by scalar k"""
    if k == 0:
        return None, None
    if k == 1:
        return x, y
    if k % 2 == 0:
        return scalar_mult(k // 2, *point_double(x, y))
    else:
        return point_add(x, y, scalar_mult(k - 1, x, y))

def private_key_to_public_key(private_key_bytes):
    """Convert private key to public key (uncompressed)"""
    private_key_int = int.from_bytes(private_key_bytes, 'big')
    public_key_x, public_key_y = scalar_mult(private_key_int, Gx, Gy)
    # Uncompressed format: 04 + x + y
    return b'\x04' + public_key_x.to_bytes(32, 'big') + public_key_y.to_bytes(32, 'big')

def public_key_to_address(public_key):
    """Convert public key to Bitcoin address"""
    # SHA256 of public key
    sha256_hash = hashlib.sha256(public_key).digest()
    # RIPEMD160 of SHA256
    ripemd160 = hashlib.new('ripemd160')
    ripemd160.update(sha256_hash)
    hash160 = ripemd160.digest()
    
    # Add version byte (0x00 for mainnet)
    versioned = b'\x00' + hash160
    
    # Checksum (first 4 bytes of double SHA256)
    checksum = hashlib.sha256(hashlib.sha256(versioned).digest()).digest()[:4]
    
    # Final address bytes
    address_bytes = versioned + checksum
    
    # Base58 encode
    alphabet = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
    num = int.from_bytes(address_bytes, 'big')
    encoded = ''
    while num > 0:
        num, remainder = divmod(num, 58)
        encoded = alphabet[remainder] + encoded
    
    # Add leading '1's for each leading zero byte
    for byte in address_bytes:
        if byte == 0:
            encoded = '1' + encoded
        else:
            break
    
    return encoded

def test_seed(prefix, timestamp, secret, hash_method='sha256', secret_position='end'):
    """Test a seed with various secret positions and return the Bitcoin address"""
    # Construct seed based on secret position
    if secret_position == 'end':
        seed = prefix + timestamp + secret
    elif secret_position == 'start':
        seed = secret + prefix + timestamp
    elif secret_position == 'middle':
        seed = prefix + secret + timestamp
    elif secret_position == 'none':
        seed = prefix + timestamp  # No secret
    elif secret_position == 'replace':
        # Use secret as the entire seed
        seed = secret
    elif secret_position == 'timestamp_only':
        seed = timestamp
    else:
        seed = prefix + timestamp + secret
    
    # Convert seed to bytes
    seed_bytes = seed.encode('utf-8')
    
    # Apply hashing method
    if hash_method == 'sha256':
        private_key = hashlib.sha256(seed_bytes).digest()
    elif hash_method == 'sha256d':  # Double SHA256
        private_key = hashlib.sha256(hashlib.sha256(seed_bytes).digest()).digest()
    elif hash_method == 'sha256_concat':
        # Try concatenating hashes of parts
        if secret and secret in seed:
            parts = seed.split(secret)
            if len(parts) == 2:
                hash1 = hashlib.sha256(parts[0].encode()).digest()
                hash2 = hashlib.sha256((parts[1] + secret).encode()).digest()
                # Use first 16 bytes of each
                private_key = hash1[:16] + hash2[:16]
            else:
                private_key = hashlib.sha256(seed_bytes).digest()
        else:
            private_key = hashlib.sha256(seed_bytes).digest()
    elif hash_method == 'md5_sha256':
        # Try MD5 first, then SHA256
        md5_hash = hashlib.md5(seed_bytes).digest()
        private_key = hashlib.sha256(md5_hash).digest()
    elif hash_method == 'raw_hex':
        # Try using the secret directly as private key (if it's 64 hex chars)
        if len(secret) == 64 and all(c in '0123456789abcdefABCDEF' for c in secret):
            try:
                private_key = bytes.fromhex(secret)
            except:
                private_key = hashlib.sha256(seed_bytes).digest()
        else:
            private_key = hashlib.sha256(seed_bytes).digest()
    else:
        private_key = hashlib.sha256(seed_bytes).digest()
    
    # Generate public key and address
    public_key = private_key_to_public_key(private_key)
    address = public_key_to_address(public_key)
    
    return address, seed, hash_method, secret_position

def generate_timestamp_variants(base_time, precision=0.00001):
    """Generate timestamp string variants with given precision"""
    variants = []
    
    # Float format with various decimal places
    for decimals in [3, 4, 5, 6, 7, 8, 9]:
        format_str = f"{{:.{decimals}f}}"
        variants.append(format_str.format(base_time))
    
    # Integer microseconds format (no dot)
    micros = int(base_time * 1000000)
    variants.append(str(micros))
    
    # Just seconds (truncated)
    variants.append(str(int(base_time)))
    
    # Padded variants
    variants.append(f"{base_time:.6f}".zfill(20))
    
    return variants

def worker(args):
    """Worker function for multiprocessing"""
    start_time, end_time, step, prefixes, hash_methods, secrets, secret_positions = args
    results = []
    
    current = start_time
    while current <= end_time:
        # Generate all timestamp variants
        timestamp_variants = generate_timestamp_variants(current)
        
        # Add dynamic secrets based on current timestamp
        all_secrets = list(secrets) + generate_dynamic_secrets(current)
        
        # Test all combinations
        for prefix, ts_variant, secret, hash_method, secret_pos in product(
            prefixes, timestamp_variants, all_secrets, hash_methods, secret_positions
        ):
            address, seed_used, method_used, pos_used = test_seed(
                prefix, ts_variant, secret, hash_method, secret_pos
            )
            
            # Check for matches
            if address == TARGET_ADDRESS:
                print(f"\n🎯 FOUND IT! 🎯")
                print(f"Address: {address}")
                print(f"Full seed: {seed_used}")
                print(f"Prefix: {prefix}")
                print(f"Timestamp: {ts_variant}")
                print(f"Secret: {secret[:32]}..." if len(secret) > 32 else f"Secret: {secret}")
                print(f"Secret position: {pos_used}")
                print(f"Hash method: {method_used}")
                return ('FOUND', seed_used, address, prefix, ts_variant, secret, method_used, pos_used)
            
            # Track close matches
            matching_chars = 0
            for i in range(min(len(address), len(TARGET_ADDRESS))):
                if address[i] == TARGET_ADDRESS[i]:
                    matching_chars += 1
                else:
                    break
            
            if matching_chars >= 4:
                results.append((matching_chars, address, seed_used, prefix, ts_variant, 
                              secret[:32] + "..." if len(secret) > 32 else secret, 
                              method_used, pos_used))
        
        current += step
    
    return ('PARTIAL', results)

def main():
    # Based on your findings
    start_timestamp = 1298975169.664
    end_timestamp = 1298975170.10723
    
    # All prefix variants you've discovered
    prefixes = [
        'mtgox-user1-', 'mtgox-usr1-', 'mtgox-user-', 'mtgox-tx-',
        'mtgox-ht-', 'mtgox-', 'mtgox-server1-', 'mtgox-server-',
        'mtgox-admin-', 'mtgox-admin1-', 'mtgox-cold-', 'mtgox-hot-',
        '',  # No prefix
        'mtgox-user2-', 'mtgox-usr2-',  # Try user2 variants
        'mtgox-deposit-', 'mtgox-withdrawal-',
        'mt-gox-', 'mt_gox-', 'MTGOX-',  # Case variants
        'mtgox-tx1-', 'mtgox-tx2-',
        'mtgox-2011-', 'mtgox-20110301-',  # Date variants
        'tx-', 'user-', 'usr-', 'server-', 'admin-',  # Short variants
    ]
    
    # Hash methods to try
    hash_methods = ['sha256', 'sha256d', 'sha256_concat', 'md5_sha256', 'raw_hex']
    
    # Secret positions
    secret_positions = ['end', 'start', 'middle', 'none', 'timestamp_only']
    
    # Use finer steps as you suggested
    step_size = 0.00001
    
    print(f"Starting comprehensive brute force search...")
    print(f"Target: {TARGET_ADDRESS}")
    print(f"Time range: {start_timestamp} - {end_timestamp}")
    print(f"Step size: {step_size}")
    print(f"Testing {len(prefixes)} prefixes, {len(SECRETS)} secrets, {len(secret_positions)} positions, and {len(hash_methods)} hash methods")
    
    # Calculate total iterations
    total_steps = int((end_timestamp - start_timestamp) / step_size) + 1
    total_iterations = total_steps * len(prefixes) * 10 * len(SECRETS) * len(hash_methods) * len(secret_positions)
    print(f"Estimated iterations: {total_iterations:,}")
    
    # Set up multiprocessing
    num_workers = mp.cpu_count()
    print(f"Using {num_workers} CPU cores")
    
    # First, try with just the timestamp (no prefix, no secret) since you were so close
    print("\n🔍 Quick test: timestamp-only approach...")
    current = start_timestamp
    while current <= end_timestamp:
        for ts_variant in generate_timestamp_variants(current):
            for hash_method in hash_methods:
                # Try timestamp alone
                address, _, _, _ = test_seed("", ts_variant, "", hash_method, "timestamp_only")
                if address == TARGET_ADDRESS:
                    print(f"\n✅ FOUND! Timestamp only: {ts_variant}")
                    print(f"Hash method: {hash_method}")
                    return
        current += step_size
    
    # Also try using the leaked secret directly as private key
    print("\n🔍 Testing if secret is used directly as private key...")
    for secret in SECRETS:
        if len(secret) == 64 and all(c in '0123456789abcdefABCDEF' for c in secret):
            try:
                private_key = bytes.fromhex(secret)
                public_key = private_key_to_public_key(private_key)
                address = public_key_to_address(public_key)
                if address == TARGET_ADDRESS:
                    print(f"\n✅ FOUND! Secret used directly as private key: {secret}")
                    return
            except:
                pass
    
    print("❌ Simple approaches didn't work, trying full search...")
    
    # Divide work among processes
    chunk_size = (end_timestamp - start_timestamp) / num_workers
    tasks = []
    
    for i in range(num_workers):
        worker_start = start_timestamp + (i * chunk_size)
        worker_end = start_timestamp + ((i + 1) * chunk_size)
        if i == num_workers - 1:
            worker_end = end_timestamp
        tasks.append((worker_start, worker_end, step_size, prefixes, hash_methods, SECRETS, secret_positions))
    
    # Run parallel search
    close_matches = []
    with mp.Pool(num_workers) as pool:
        for result in pool.imap_unordered(worker, tasks):
            if result[0] == 'FOUND':
                print("\n✅ SUCCESS! Private key recovered!")
                _, seed, address, prefix, timestamp, secret, method, position = result
                print(f"\nFinal configuration:")
                print(f"Seed formula: {position}")
                print(f"Full seed: {seed}")
                print(f"\nTo verify: {method}('{seed}') -> private key -> {address}")
                return
            elif result[0] == 'PARTIAL':
                _, matches = result
                close_matches.extend(matches)
                
                # Print best matches periodically
                if matches:
                    best = max(matches, key=lambda x: x[0])
                    if best[0] >= 5:
                        print(f"\nClose match ({best[0]} chars): {best[1]}")
                        print(f"  Config: {best[3]}{best[4]} | Secret: {best[5]} | Method: {best[6]} | Position: {best[7]}")
    
    # If we get here, we didn't find exact match
    print("\n❌ Exact match not found in this range")
    print("\nBest matches:")
    close_matches.sort(key=lambda x: x[0], reverse=True)
    seen = set()
    for match in close_matches[:20]:
        chars, addr, seed, prefix, ts, secret, method, position = match
        # Avoid duplicate addresses
        if addr not in seen:
            seen.add(addr)
            print(f"{chars} chars: {addr}")
            print(f"  Prefix: {prefix} | Timestamp: {ts}")
            print(f"  Secret: {secret} | Method: {method} | Position: {position}")
            print()

if __name__ == "__main__":
    main()