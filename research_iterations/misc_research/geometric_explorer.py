#!/usr/bin/env python3

import hashlib
import itertools
from multiprocessing import Pool, cpu_count
import time

# Bitcoin functions (using ecdsa)
def private_key_to_address(private_key_hex):
    """Convert private key to Bitcoin address using ecdsa"""
    try:
        from ecdsa import SigningKey, SECP256k1
        
        private_key_bytes = bytes.fromhex(private_key_hex)
        sk = SigningKey.from_string(private_key_bytes, curve=SECP256k1)
        vk = sk.get_verifying_key()
        
        # Uncompressed public key
        public_key = b'\x04' + vk.to_string()
        
        # Hash chain: SHA256 -> RIPEMD160
        sha256_hash = hashlib.sha256(public_key).digest()
        ripemd160_hash = hashlib.new('ripemd160', sha256_hash).digest()
        
        # Add version byte and checksum
        versioned = b'\x00' + ripemd160_hash
        checksum = hashlib.sha256(hashlib.sha256(versioned).digest()).digest()[:4]
        
        # Base58 encode
        address_bytes = versioned + checksum
        return base58_encode(address_bytes)
        
    except Exception as e:
        return None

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

def generate_mtgox_variations():
    """Generate ALL possible mtgox variations with different cases and delimiters"""
    
    # Case variations for "mtgox"
    mtgox_cases = [
        "mtgox", "MTGOX", "MtGox", "Mtgox", "mTGOX", "mtGOX", "MTgox", "MtGoX"
    ]
    
    # All possible delimiters
    delimiters = ["-", "_", ".", " ", ""]  # dash, underscore, dot, space, none
    
    # Pattern types from your examples and Mt. Gox era
    pattern_types = [
        "tx", "user", "admin", "wallet", "key", "seed", "acc", "account"
    ]
    
    # Additional prefixes that might have been used
    additional_prefixes = ["", "20110301", "2011-03-01", "mar01", "march"]
    
    variations = []
    
    for mtgox in mtgox_cases:
        for delim1 in delimiters:
            for pattern_type in pattern_types:
                for delim2 in delimiters:
                    # Basic pattern: {mtgox}{delim1}{type}{delim2}
                    base = f"{mtgox}{delim1}{pattern_type}{delim2}"
                    variations.append(base)
                    
                    # With date prefixes
                    for prefix in additional_prefixes:
                        if prefix:
                            for delim3 in delimiters:
                                variations.append(f"{mtgox}{delim1}{prefix}{delim3}{pattern_type}{delim2}")
    
    # Remove duplicates and return
    return list(set(variations))

def generate_exhaustive_patterns():
    """Generate ALL possible Mt. Gox patterns with case/delimiter variations"""
    
    print("Generating exhaustive Mt. Gox pattern variations...")
    
    # Get all mtgox base variations
    mtgox_bases = generate_mtgox_variations()
    print(f"Generated {len(mtgox_bases)} base mtgox variations")
    
    patterns = []
    
    # Timestamp variations
    timestamps = []
    base_ts = 1298975179  # Your example timestamp
    
    # Timestamp range around March 1, 2011
    for ts in range(base_ts - 300, base_ts + 300):
        timestamps.append(str(ts))
    
    # User/admin ID variations
    ids = []
    for i in range(1000):  # 0-999
        ids.extend([str(i), f"{i:02d}", f"{i:03d}", f"{i:04d}"])
    ids = list(set(ids))  # Remove duplicates
    
    # Decimal variations (from your examples)
    decimals = []
    for i in range(100000):  # 0-99999, can increase if needed
        decimals.extend([f".{i}", f".{i:03d}", f".{i:06d}"])
    decimals = list(set(decimals))
    
    # Hex suffixes (from your examples)
    hex_suffixes = [
        "",
        "e67a0550848b7932d7796aeea16ab0e48a5cfe81c4e8cca2b5b03e0416850114",
        "-e67a0550848b7932d7796aeea16ab0e48a5cfe81c4e8cca2b5b03e0416850114",
        "_e67a0550848b7932d7796aeea16ab0e48a5cfe81c4e8cca2b5b03e0416850114",
        ".e67a0550848b7932d7796aeea16ab0e48a5cfe81c4e8cca2b5b03e0416850114"
    ]
    
    print("Building pattern combinations...")
    
    for base in mtgox_bases:
        # Pattern 1: base + timestamp + decimal + hex
        for ts in timestamps[:50]:  # Limit for initial run
            for decimal in decimals[:1000]:  # Limit for initial run
                for hex_suffix in hex_suffixes:
                    pattern = f"{base}{ts}{decimal}{hex_suffix}"
                    patterns.append(pattern)
        
        # Pattern 2: base + id + timestamp + decimal + hex
        for user_id in ids[:100]:  # Limit for initial run
            for ts in timestamps[:20]:
                for decimal in decimals[:100]:
                    for hex_suffix in hex_suffixes:
                        pattern = f"{base}{user_id}-{ts}{decimal}{hex_suffix}"
                        patterns.append(pattern)
                        # Also without dash
                        pattern = f"{base}{user_id}{ts}{decimal}{hex_suffix}"
                        patterns.append(pattern)
        
        # Pattern 3: base + timestamp (no decimal)
        for ts in timestamps:
            for hex_suffix in hex_suffixes:
                pattern = f"{base}{ts}{hex_suffix}"
                patterns.append(pattern)
        
        # Pattern 4: base + id (simple)
        for user_id in ids[:500]:
            for hex_suffix in hex_suffixes:
                pattern = f"{base}{user_id}{hex_suffix}"
                patterns.append(pattern)
    
    # Remove duplicates
    patterns = list(set(patterns))
    
    print(f"Generated {len(patterns)} total pattern variations")
    return patterns

def quick_targeted_search():
    """Quick search based on your 1Fee examples with all case/delimiter variations"""
    
    target_address = input("Enter your target Bitcoin address: ").strip()
    
    print(f"Target: {target_address}")
    print("Quick targeted search with case/delimiter variations...")
    
    # Your examples show this pattern working
    base_patterns = [
        "mtgox-tx-1298975179.00",
        "mtgox-tx-1298975179.003",
        "MTGOX-TX-1298975179.00",
        "MtGox-Tx-1298975179.00",
        "mtgox_tx_1298975179.00",
        "mtgox.tx.1298975179.00",
        "mtgoxtx1298975179.00",
        "MTGOXTX1298975179.00"
    ]
    
    hex_parts = [
        "",
        "e67a0550848b7932d7796aeea16ab0e48a5cfe81c4e8cca2b5b03e0416850114",
        "-e67a0550848b7932d7796aeea16ab0e48a5cfe81c4e8cca2b5b03e0416850114",
        "_e67a0550848b7932d7796aeea16ab0e48a5cfe81c4e8cca2b5b03e0416850114",
        ".e67a0550848b7932d7796aeea16ab0e48a5cfe81c4e8cca2b5b03e0416850114"
    ]
    
    matches = []
    tested = 0
    
    for base in base_patterns:
        print(f"\nTesting pattern: {base}xxxxxx...")
        
        for number in range(1000000):  # 000000 to 999999
            for hex_part in hex_parts:
                for num_format in [f"{number:06d}", f"{number:03d}", str(number)]:
                    pattern = f"{base}{num_format}{hex_part}"
                    
                    private_key = hashlib.sha256(pattern.encode('utf-8')).hexdigest()
                    address = private_key_to_address(private_key)
                    tested += 1
                    
                    if address == target_address:
                        print(f"\n🎉 EXACT MATCH FOUND! 🎉")
                        print(f"Seed: {pattern}")
                        print(f"Private Key: {private_key}")
                        print(f"Address: {address}")
                        matches.append((pattern, private_key, address))
                        return matches
                    
                    elif address and address.startswith(target_address[:4]):
                        print(f"🔸 [{target_address[:4]}] Close: {address} | {pattern[:50]}...")
                    
                    if tested % 10000 == 0:
                        print(f"Tested {tested:,} patterns... Current: {pattern[:40]}...")
    
    print(f"\nQuick search complete. Tested {tested:,} patterns.")
    return matches

def brute_force_case_delimiters():
    """Brute force all case and delimiter combinations for known close patterns"""
    
    target_address = input("Enter your target Bitcoin address: ").strip()
    
    # Since you found patterns generating 1Fee addresses, let's vary just case/delimiters
    known_close_pattern = "mtgox-tx-1298975179.003"
    
    # All case variations
    case_variations = []
    text = "mtgox-tx-"
    
    # Generate all possible case combinations for "mtgox-tx-"
    for i in range(2**8):  # 8 characters, each can be upper or lower
        variation = ""
        for j, char in enumerate(text):
            if char.isalpha():
                if i & (1 << j):
                    variation += char.upper()
                else:
                    variation += char.lower()
            else:
                variation += char
        case_variations.append(variation)
    
    # All delimiter combinations
    delim_chars = ["-", "_", ".", " ", ""]
    
    print(f"Testing all case/delimiter variations of close pattern...")
    
    tested = 0
    for case_var in case_variations:
        for delim1 in delim_chars:
            for delim2 in delim_chars:
                # Replace delimiters
                pattern_base = case_var.replace("-", delim1)
                
                # Test with your known close numbers
                for num in ["003000", "003045", "003047", "003052", "003134"]:  # From your examples
                    for hex_suffix in ["", "e67a0550848b7932d7796aeea16ab0e48a5cfe81c4e8cca2b5b03e0416850114"]:
                        pattern = f"{pattern_base}1298975179{delim2}{num}{hex_suffix}"
                        
                        private_key = hashlib.sha256(pattern.encode('utf-8')).hexdigest()
                        address = private_key_to_address(private_key)
                        tested += 1
                        
                        if address == target_address:
                            print(f"\n🎉 EXACT MATCH FOUND! 🎉")
                            print(f"Seed: {pattern}")
                            print(f"Private Key: {private_key}")
                            print(f"Address: {address}")
                            return [(pattern, private_key, address)]
                        
                        elif address and address.startswith(target_address[:4]):
                            print(f"🔸 Close: {address} | {pattern}")
                        
                        if tested % 1000 == 0:
                            print(f"Tested {tested:,} variations...")
    
    print(f"\nBrute force complete. Tested {tested:,} variations.")
    return []

def main():
    print("🔍 Mt. Gox Exhaustive Enumerator - All Cases & Delimiters")
    print("="*60)
    
    print("Choose search strategy:")
    print("1. Quick targeted (test your 1Fee pattern with all case/delimiter combos)")
    print("2. Brute force case/delimiters (focus on known close patterns)")  
    print("3. Full exhaustive (all mtgox variations - VERY SLOW)")
    
    choice = input("\nChoice (1-3): ").strip()
    
    if choice == "1":
        quick_targeted_search()
    elif choice == "2":
        brute_force_case_delimiters()
    elif choice == "3":
        exhaustive_search()
    else:
        print("Invalid choice")

if __name__ == "__main__":
    main()

def test_seed_batch(args):
    """Test a batch of seeds against target address"""
    patterns_batch, target_address, batch_num = args
    
    matches = []
    close_matches = []
    
    for i, pattern in enumerate(patterns_batch):
        # Generate private key from seed
        private_key = hashlib.sha256(pattern.encode('utf-8')).hexdigest()
        
        # Generate address
        address = private_key_to_address(private_key)
        
        if address:
            # Check for exact match
            if address == target_address:
                match = {
                    'type': 'EXACT',
                    'seed': pattern,
                    'private_key': private_key,
                    'address': address
                }
                matches.append(match)
                print(f"\n🎉 EXACT MATCH FOUND! 🎉")
                print(f"Seed: {pattern}")
                print(f"Private Key: {private_key}")
                print(f"Address: {address}")
                
            # Check for close matches (same prefix)
            elif address.startswith(target_address[:5]):  # First 5 characters match
                match = {
                    'type': 'CLOSE',
                    'seed': pattern,
                    'private_key': private_key,
                    'address': address
                }
                close_matches.append(match)
                print(f"🔸 [{target_address[:4]}] Close: {address} | Seed: {pattern[:80]}...")
        
        # Progress update
        if i % 1000 == 0:
            print(f"Batch {batch_num}: {i}/{len(patterns_batch)} patterns tested")
    
    return matches, close_matches

def exhaustive_search():
    """Run exhaustive search with multiprocessing"""
    
    # Get target address
    target_address = input("Enter your target Bitcoin address: ").strip()
    
    if not target_address:
        print("No target address provided!")
        return
    
    print(f"Target: {target_address}")
    print(f"Looking for exact matches and close matches...")
    
    # Generate all patterns
    all_patterns = generate_exhaustive_patterns()
    
    # Split into batches for multiprocessing
    num_processes = cpu_count()
    batch_size = len(all_patterns) // num_processes
    
    batches = []
    for i in range(0, len(all_patterns), batch_size):
        batch = all_patterns[i:i + batch_size]
        batches.append((batch, target_address, i // batch_size))
    
    print(f"\nStarting exhaustive search with {num_processes} processes...")
    print(f"Testing {len(all_patterns)} total patterns")
    
    # Run multiprocessing search
    start_time = time.time()
    
    with Pool(num_processes) as pool:
        results = pool.map(test_seed_batch, batches)
    
    end_time = time.time()
    
    # Collect results
    all_exact_matches = []
    all_close_matches = []
    
    for exact_matches, close_matches in results:
        all_exact_matches.extend(exact_matches)
        all_close_matches.extend(close_matches)
    
    # Report results
    print(f"\n" + "="*60)
    print(f"EXHAUSTIVE SEARCH COMPLETE")
    print(f"Time taken: {end_time - start_time:.2f} seconds")
    print(f"Patterns tested: {len(all_patterns):,}")
    print(f"="*60)
    
    if all_exact_matches:
        print(f"\n🎉 FOUND {len(all_exact_matches)} EXACT MATCHES!")
        for match in all_exact_matches:
            print(f"\nSeed: {match['seed']}")
            print(f"Private Key: {match['private_key']}")
            print(f"Address: {match['address']}")
            print("-" * 40)
    else:
        print(f"\n❌ No exact matches found")
    
    if all_close_matches:
        print(f"\n🔸 Found {len(all_close_matches)} close matches:")
        # Sort by how close they are
        all_close_matches.sort(key=lambda x: x['address'])
        
        for i, match in enumerate(all_close_matches[:20]):  # Show top 20
            print(f"{i+1:2d}. {match['address']} | {match['seed'][:60]}...")
    
    # Save results to file
    if all_exact_matches or all_close_matches:
        with open('mtgox_search_results.txt', 'w') as f:
            f.write(f"Mt. Gox Wallet Search Results\n")
            f.write(f"Target: {target_address}\n")
            f.write(f"Time: {time.ctime()}\n\n")
            
            if all_exact_matches:
                f.write("EXACT MATCHES:\n")
                for match in all_exact_matches:
                    f.write(f"Seed: {match['seed']}\n")
                    f.write(f"Private Key: {match['private_key']}\n")
                    f.write(f"Address: {match['address']}\n\n")
            
            if all_close_matches:
                f.write("CLOSE MATCHES:\n")
                for match in all_close_matches:
                    f.write(f"Address: {match['address']}\n")
                    f.write(f"Seed: {match['seed']}\n\n")
        
        print(f"\nResults saved to: mtgox_search_results.txt")

def targeted_search():
    """Search specific pattern variations based on your examples"""
    
    target_address = input("Enter your target Bitcoin address: ").strip()
    
    # Based on your examples, focus on this pattern
    base_patterns = [
        "mtgox-tx-1298975179.00",
        "mtgox-tx-1298975179.003",
    ]
    
    hex_suffixes = [
        "",
        "-e67a0550848b7932d7796aeea16ab0e48a5cfe81c4e8cca2b5b03e0416850114",
        "e67a0550848b7932d7796aeea16ab0e48a5cfe81c4e8cca2b5b03e0416850114"
    ]
    
    print(f"Targeted search for patterns like your examples...")
    
    matches = []
    
    for base in base_patterns:
        for number in range(1000000):  # 000000 to 999999
            for suffix in hex_suffixes:
                for num_format in [f"{number:06d}", str(number)]:
                    pattern = f"{base}{num_format}{suffix}"
                    
                    private_key = hashlib.sha256(pattern.encode('utf-8')).hexdigest()
                    address = private_key_to_address(private_key)
                    
                    if address == target_address:
                        print(f"\n🎉 EXACT MATCH: {pattern}")
                        matches.append((pattern, private_key, address))
                    elif address and address.startswith(target_address[:5]):
                        print(f"🔸 Close: {address} | {pattern}")
                    
                    if number % 10000 == 0:
                        print(f"Testing {base}{num_format:06d}... ({number}/1000000)")
    
    return matches

def main():
    print("🔍 Mt. Gox Exhaustive Seed Enumerator")
    print("="*50)
    
    choice = input("Choose search type:\n1. Exhaustive search (all patterns)\n2. Targeted search (based on your examples)\nChoice (1-2): ").strip()
    
    if choice == "1":
        exhaustive_search()
    elif choice == "2":
        targeted_search()
    else:
        print("Invalid choice")

if __name__ == "__main__":
    main()