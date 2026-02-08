#!/usr/bin/env python3

import hashlib
import itertools
from decimal import Decimal
import multiprocessing as mp
from functools import partial

# Bitcoin address generation - real implementation
def sha256(data):
    if isinstance(data, str):
        data = data.encode('utf-8')
    return hashlib.sha256(data).digest()

def ripemd160(data):
    return hashlib.new('ripemd160', data).digest()

def base58_encode(data):
    alphabet = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
    result = ''
    x = int.from_bytes(data, 'big')
    while x > 0:
        x, remainder = divmod(x, 58)
        result = alphabet[remainder] + result
    for byte in data:
        if byte == 0:
            result = '1' + result
        else:
            break
    return result

def point_multiply(k, point=None):
    """Simplified secp256k1 point multiplication"""
    # secp256k1 generator point
    Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
    Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
    p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
    
    if point is None:
        point = (Gx, Gy)
    
    if k == 0:
        return None
    if k == 1:
        return point
    
    # Double-and-add algorithm
    result = None
    addend = point
    
    while k:
        if k & 1:
            if result is None:
                result = addend
            else:
                result = point_add(result, addend, p)
        addend = point_double(addend, p)
        k >>= 1
    
    return result

def point_add(p1, p2, mod):
    """Add two points on secp256k1"""
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    
    x1, y1 = p1
    x2, y2 = p2
    
    if x1 == x2:
        if y1 == y2:
            return point_double(p1, mod)
        else:
            return None
    
    s = ((y2 - y1) * pow(x2 - x1, mod - 2, mod)) % mod
    x3 = (s * s - x1 - x2) % mod
    y3 = (s * (x1 - x3) - y1) % mod
    
    return (x3, y3)

def point_double(point, mod):
    """Double a point on secp256k1"""
    x, y = point
    s = ((3 * x * x) * pow(2 * y, mod - 2, mod)) % mod
    x3 = (s * s - 2 * x) % mod
    y3 = (s * (x - x3) - y) % mod
    return (x3, y3)

def private_key_to_address(private_key_hex):
    """Convert private key to Bitcoin address"""
    try:
        private_key_int = int(private_key_hex, 16)
        
        # Get public key point
        public_point = point_multiply(private_key_int)
        if public_point is None:
            return None
        
        x, y = public_point
        
        # Create uncompressed public key (old Mt. Gox style)
        public_key = b'\x04' + x.to_bytes(32, 'big') + y.to_bytes(32, 'big')
        
        # Hash to create address
        sha = sha256(public_key)
        ripe = ripemd160(sha)
        
        # Add version byte and checksum
        versioned = b'\x00' + ripe
        checksum = sha256(sha256(versioned))[:4]
        address_bytes = versioned + checksum
        
        return base58_encode(address_bytes)
    except:
        return None

def generate_user_ids():
    """Generate all possible user ID variations"""
    ids = set()
    
    # Single digits: 0-9
    for i in range(10):
        ids.add(str(i))
    
    # Two digits: 00-99 and 10-99
    for i in range(100):
        ids.add(f"{i:02d}")
        if i >= 10:
            ids.add(str(i))
    
    # Three digits: 000-999 and 100-999
    for i in range(1000):
        ids.add(f"{i:03d}")
        if i >= 100:
            ids.add(str(i))
    
    # Four digits: 0000-9999 and 1000-9999
    for i in range(10000):
        ids.add(f"{i:04d}")
        if i >= 1000:
            ids.add(str(i))
    
    # Five digits: 00000-99999 and 10000-99999
    for i in range(100000):
        ids.add(f"{i:05d}")
        if i >= 10000:
            ids.add(str(i))
    
    # Six digits: 000000-999999 and 100000-999999
    for i in range(1000000):
        ids.add(f"{i:06d}")
        if i >= 100000:
            ids.add(str(i))
    
    return sorted(list(ids))

def generate_timestamps():
    """Generate timestamp variations around March 1, 2011"""
    timestamps = []
    
    # Base timestamps (March 1, 2011 range)
    base_range = range(1298975000, 1298975300)
    
    for ts in base_range:
        timestamps.append(str(ts))
        
        # Decimal variations
        for decimals in ['.0', '.00', '.000', '.0000', '.00000']:
            timestamps.append(f"{ts}{decimals}")
        
        # Common decimal endings
        for ending in ['.1', '.01', '.001', '.123', '.664', '.999', '.12345', '.123456', '.1234567', '.12345678', '.123456789']:
            timestamps.append(f"{ts}{ending}")
    
    return timestamps

def generate_admin_ids():
    """Generate admin ID variations"""
    ids = []
    # Common admin IDs
    for i in [0, 1, 42, 99, 123]:
        ids.extend([str(i), f"{i:02d}", f"{i:03d}", f"{i:04d}"])
    
    # String admin IDs
    ids.extend(['admin', 'root'])
    
    return ids

def generate_mtgox_patterns():
    """Generate all Mt. Gox seed patterns"""
    patterns = []
    
    print("Generating user IDs...")
    user_ids = generate_user_ids()
    print(f"Generated {len(user_ids)} user ID variations")
    
    print("Generating timestamps...")
    timestamps = generate_timestamps()
    print(f"Generated {len(timestamps)} timestamp variations")
    
    # Pattern 1: mtgox-user<ID>-<timestamp>
    print("Generating mtgox-user<ID>-<timestamp> patterns...")
    for user_id in user_ids[:10000]:  # Limit for initial testing
        for timestamp in timestamps[:100]:  # Limit for initial testing
            patterns.append(f"mtgox-user{user_id}-{timestamp}")
    
    # Pattern 2: mtgox-user<ID> (no timestamp)
    print("Generating mtgox-user<ID> patterns...")
    for user_id in user_ids:
        patterns.append(f"mtgox-user{user_id}")
    
    # Pattern 3: mtgox-admin<ID>-<timestamp>
    print("Generating admin patterns...")
    admin_ids = generate_admin_ids()
    for admin_id in admin_ids:
        for timestamp in timestamps[:50]:
            patterns.append(f"mtgox-admin{admin_id}-{timestamp}")
    
    # Pattern 4: mtgox-20110301-user<ID>
    print("Generating date prefix patterns...")
    date_formats = ['20110301', '2011-03-01', '20110228', '20110302']
    for date in date_formats:
        for user_id in user_ids[:1000]:
            patterns.append(f"mtgox-{date}-user{user_id}")
    
    # Pattern 5: mtgox-tx-<timestamp>
    print("Generating transaction patterns...")
    for timestamp in timestamps:
        patterns.append(f"mtgox-tx-{timestamp}")
    
    print(f"Total patterns generated: {len(patterns)}")
    return patterns

def test_seed_batch(patterns_batch, target_address):
    """Test a batch of patterns"""
    matches = []
    for i, pattern in enumerate(patterns_batch):
        if i % 1000 == 0:
            print(f"Testing pattern {i}/{len(patterns_batch)}: {pattern}")
        
        # Generate private key from seed
        private_key_hex = hashlib.sha256(pattern.encode('utf-8')).hexdigest()
        
        # Convert to address
        address = private_key_to_address(private_key_hex)
        
        if address == target_address:
            matches.append({
                'seed': pattern,
                'private_key': private_key_hex,
                'address': address
            })
            print(f"\n🎉 MATCH FOUND! 🎉")
            print(f"Seed: {pattern}")
            print(f"Private Key: {private_key_hex}")
            print(f"Address: {address}")
    
    return matches

def main():
    # SET YOUR TARGET ADDRESS HERE
    TARGET_ADDRESS = input("Enter your Bitcoin address: ").strip()
    
    print(f"Searching for seed that generates address: {TARGET_ADDRESS}")
    print("This may take a while...")
    
    # Generate all patterns
    patterns = generate_mtgox_patterns()
    
    # Test patterns
    print(f"\nTesting {len(patterns)} patterns...")
    
    # For faster processing, you can use multiprocessing
    use_multiprocessing = input("Use multiprocessing? (y/n): ").lower() == 'y'
    
    if use_multiprocessing:
        # Split patterns into chunks for parallel processing
        chunk_size = len(patterns) // mp.cpu_count()
        chunks = [patterns[i:i + chunk_size] for i in range(0, len(patterns), chunk_size)]
        
        with mp.Pool() as pool:
            results = pool.map(partial(test_seed_batch, target_address=TARGET_ADDRESS), chunks)
        
        # Collect all matches
        all_matches = []
        for chunk_matches in results:
            all_matches.extend(chunk_matches)
    else:
        all_matches = test_seed_batch(patterns, TARGET_ADDRESS)
    
    if all_matches:
        print(f"\nFound {len(all_matches)} matches!")
        for match in all_matches:
            print(f"Seed: {match['seed']}")
            print(f"Private Key: {match['private_key']}")
            print(f"Address: {match['address']}")
            print("-" * 50)
    else:
        print("\nNo matches found. You may need to:")
        print("1. Check if your address is correct")
        print("2. Add more pattern variations")
        print("3. Expand the search ranges")

if __name__ == "__main__":
    main()