import hashlib
import hmac
import itertools
from datetime import datetime, timedelta
import time
import os
import gc
import json

# Storage for feedback learning
WORK_DIR = "brain_wallet_search"
os.makedirs(WORK_DIR, exist_ok=True)

# Feedback system - tracks which patterns get close matches
feedback_db = {
    "successful_patterns": {},  # Patterns that got close matches
    "timestamp_formats": {},    # Which timestamp formats work
    "pid_formats": {},         # Which PID formats work
    "separators": {},          # Which separators work
    "mtgox_variants": {},      # Which mtgox spellings work
}

# Load previous feedback if exists
feedback_file = os.path.join(WORK_DIR, "feedback.json")
if os.path.exists(feedback_file):
    with open(feedback_file, "r") as f:
        feedback_db = json.load(f)

print("=== SMART BITCOIN BRAIN WALLET RECOVERY - ROLLING WINDOW ===")
print("Processes one timestamp at a time to save storage")
print("Learns from close matches to prioritize better")
print()

target_address = input("Enter your Bitcoin address (starts with 1): ").strip()

# [Bitcoin functions remain the same - keeping them for completeness]
def modular_inverse(a, m):
    def extended_gcd(a, b):
        if a == 0:
            return b, 0, 1
        gcd, x1, y1 = extended_gcd(b % a, a)
        x = y1 - (b // a) * x1
        y = x1
        return gcd, x, y
    
    _, x, _ = extended_gcd(a % m, m)
    return (x % m + m) % m

def point_add(p1, p2, p_mod):
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    
    x1, y1 = p1
    x2, y2 = p2
    
    if x1 == x2:
        if y1 == y2:
            s = (3 * x1 * x1 * modular_inverse(2 * y1, p_mod)) % p_mod
        else:
            return None
    else:
        s = ((y2 - y1) * modular_inverse(x2 - x1, p_mod)) % p_mod
    
    x3 = (s * s - x1 - x2) % p_mod
    y3 = (s * (x1 - x3) - y1) % p_mod
    
    return (x3, y3)

def point_multiply(k, point, p_mod):
    if k == 0:
        return None
    if k == 1:
        return point
    
    result = None
    addend = point
    
    while k:
        if k & 1:
            result = point_add(result, addend, p_mod)
        addend = point_add(addend, addend, p_mod)
        k >>= 1
    
    return result

def private_key_to_public_key_uncompressed(private_key_hex):
    p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
    n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
    G = (0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
         0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)
    
    private_key = int(private_key_hex, 16)
    public_key_point = point_multiply(private_key, G, p)
    
    if public_key_point is None:
        return None
    
    x, y = public_key_point
    return b'\x04' + x.to_bytes(32, 'big') + y.to_bytes(32, 'big')

def public_key_to_address(public_key_bytes):
    sha256_hash = hashlib.sha256(public_key_bytes).digest()
    ripemd160 = hashlib.new('ripemd160')
    ripemd160.update(sha256_hash)
    public_key_hash = ripemd160.digest()
    versioned = b'\x00' + public_key_hash
    checksum = hashlib.sha256(hashlib.sha256(versioned).digest()).digest()[:4]
    address_bytes = versioned + checksum
    
    alphabet = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
    num = int.from_bytes(address_bytes, 'big')
    encoded = ''
    while num > 0:
        num, remainder = divmod(num, 58)
        encoded = alphabet[remainder] + encoded
    
    for byte in address_bytes:
        if byte == 0:
            encoded = '1' + encoded
        else:
            break
    
    return encoded

def private_key_to_address_uncompressed(private_key_hex):
    public_key = private_key_to_public_key_uncompressed(private_key_hex)
    if public_key:
        return public_key_to_address(public_key)
    return None

def check_similarity(address1, address2):
    """Enhanced similarity check with scoring"""
    if not address1 or not address2:
        return False, "", 0
    
    score = 0
    
    if address1 == address2:
        return True, "EXACT MATCH!!!", 100
    
    if address1.lower() == address2.lower():
        return True, "EXACT MATCH (case insensitive)", 99
    
    # Check prefix matches - these are most important
    for n in range(3, min(len(address1), len(address2))):
        if address1[:n] == address2[:n]:
            score = max(score, n * 10)  # Weight prefix matches heavily
            if n >= 8:
                return True, f"FIRST {n} CHARS MATCH (STRONG)", score
            elif n >= 6:
                return True, f"FIRST {n} CHARS MATCH (GOOD)", score
            elif n >= 4:
                return True, f"FIRST {n} CHARS MATCH (WEAK)", score
    
    # Other checks with scoring
    matches = sum(1 for a, b in zip(address1, address2) if a == b)
    similarity = matches / max(len(address1), len(address2))
    if similarity > 0.5:
        score = max(score, int(similarity * 50))
        return True, f"SIMILARITY: {similarity:.1%}", score
    
    return False, "", score

def generate_timestamp_variants_smart(ts, learned_formats=None):
    """Generate timestamp variants, prioritizing successful formats"""
    variants = []
    
    # Always try most common formats first
    high_priority = [
        str(ts),
        f"{ts}.000000",
        f"0.000000 {ts}",
        datetime.fromtimestamp(ts).strftime("%Y-%m-%d"),
        datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
    ]
    
    # Add learned successful formats
    if learned_formats:
        sorted_formats = sorted(learned_formats.items(), key=lambda x: x[1], reverse=True)
        for fmt, count in sorted_formats[:10]:  # Top 10 successful formats
            if "{micro}" in fmt:
                for micro in [0, 123456, 234567, 345678, 456789]:
                    variants.append(fmt.replace("{ts}", str(ts)).replace("{micro}", str(micro)))
            else:
                variants.append(fmt.replace("{ts}", str(ts)))
    
    variants.extend(high_priority)
    
    # Then generate ALL other variants
    dt = datetime.fromtimestamp(ts)
    
    # All microsecond variants
    for micro in range(0, 1000000):
        # All format variations
        variants.extend([
            f"{ts}.{micro:06d}",
            f"{ts}.{micro:05d}",
            f"{ts}.{micro:04d}",
            f"{ts}.{micro:03d}",
            f"{ts}.{micro:02d}",
            f"{ts}.{micro:01d}",
            f"{ts}.{micro}",
            f"0.{micro:06d} {ts}",
            f"0.{micro:05d} {ts}",
            f"0.{micro:04d} {ts}",
            f"0.{micro:03d} {ts}",
            f"0.{micro:02d} {ts}",
            f"0.{micro:01d} {ts}",
            f"0.{micro} {ts}",
            f"{micro/1000000:.6f} {ts}",
            f"{micro/1000000:.5f} {ts}",
            f"{micro/1000000:.4f} {ts}",
            f"{micro/1000000:.3f} {ts}",
            f"{micro/1000000:.2f} {ts}",
            f"{micro/1000000:.1f} {ts}",
        ])
    
    # All date formats
    date_formats = [
        "%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d", "%Y_%m_%d", "%Y %m %d",
        "%m-%d-%Y", "%m/%d/%Y", "%m.%d.%Y", "%m_%d_%Y", "%m %d %Y",
        "%d-%m-%Y", "%d/%m/%Y", "%d.%m.%Y", "%d_%m_%Y", "%d %m %Y",
        "%Y%m%d", "%y%m%d", "%m%d%Y", "%d%m%Y",
        "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S",
        "%Y-%m-%d-%H-%M-%S", "%Y%m%d%H%M%S",
        "%s", "%Q"
    ]
    
    for fmt in date_formats:
        try:
            variants.append(dt.strftime(fmt))
        except:
            pass
    
    # Deduplication while preserving order
    seen = set()
    unique_variants = []
    for v in variants:
        if v not in seen:
            seen.add(v)
            unique_variants.append(v)
    
    return unique_variants

def process_single_timestamp(ts_value, all_pids, all_derivation_params):
    """Process ALL combinations for a single timestamp"""
    results = {
        "exact_matches": [],
        "close_matches": [],
        "patterns_tried": 0,
        "successful_patterns": {}
    }
    
    # Generate ALL variants for this timestamp
    print(f"\nProcessing timestamp {ts_value} ({datetime.fromtimestamp(ts_value)})")
    timestamp_variants = generate_timestamp_variants_smart(ts_value, feedback_db.get("timestamp_formats"))
    print(f"  Generated {len(timestamp_variants):,} timestamp variants")
    
    # ALL mtgox variants (prioritized by feedback)
    mtgox_variants = ['mtgox', 'MtGox', 'MTGOX', 'mtGox', 'Mt.Gox', 'mt.gox', 'Mt-Gox']
    if "mtgox_variants" in feedback_db:
        successful_variants = sorted(feedback_db["mtgox_variants"].items(), key=lambda x: x[1], reverse=True)
        mtgox_variants = [v[0] for v in successful_variants] + mtgox_variants
    
    # ALL separators (prioritized by feedback)
    separators = ['-', '_', '.', ':', '', ' ', ',', '|', '/']
    if "separators" in feedback_db:
        successful_seps = sorted(feedback_db["separators"].items(), key=lambda x: x[1], reverse=True)
        separators = [s[0] for s in successful_seps] + separators
    
    # Process each timestamp variant
    for ts_variant in timestamp_variants:
        # Try all PIDs
        for pid in all_pids:
            # All orderings
            for mtgox in mtgox_variants:
                for perm in itertools.permutations([mtgox, ts_variant, pid]):
                    for sep in separators:
                        phrase_base = sep.join(map(str, perm))
                        
                        # All brackets
                        brackets = [('(', ')'), ('', ''), ('[', ']'), ('{', '}')]
                        
                        for start_br, end_br in brackets:
                            phrase = f"{start_br}{phrase_base}{end_br}"
                            results["patterns_tried"] += 1
                            
                            # Try all keypool indices and derivation methods
                            for pool_index in range(10001):
                                for method_name, private_key in derive_all_keypool_methods(phrase, pool_index):
                                    address = private_key_to_address_uncompressed(private_key)
                                    
                                    if address:
                                        is_match, match_type, score = check_similarity(address, target_address)
                                        
                                        if is_match:
                                            match_info = {
                                                "phrase": phrase,
                                                "timestamp": ts_variant,
                                                "pid": pid,
                                                "method": method_name,
                                                "pool_index": pool_index,
                                                "private_key": private_key,
                                                "address": address,
                                                "match_type": match_type,
                                                "score": score,
                                                "mtgox_variant": mtgox,
                                                "separator": sep
                                            }
                                            
                                            if "EXACT MATCH" in match_type:
                                                results["exact_matches"].append(match_info)
                                                return results  # FOUND IT!
                                            else:
                                                results["close_matches"].append(match_info)
                                                
                                                # Update feedback
                                                feedback_db["timestamp_formats"][ts_variant] = feedback_db.get("timestamp_formats", {}).get(ts_variant, 0) + score
                                                feedback_db["pid_formats"][str(pid)] = feedback_db.get("pid_formats", {}).get(str(pid), 0) + score
                                                feedback_db["separators"][sep] = feedback_db.get("separators", {}).get(sep, 0) + score
                                                feedback_db["mtgox_variants"][mtgox] = feedback_db.get("mtgox_variants", {}).get(mtgox, 0) + score
                            
                            # Progress
                            if results["patterns_tried"] % 10000 == 0:
                                print(f"    Tried {results['patterns_tried']:,} patterns...")
                                if results["close_matches"]:
                                    print(f"    Found {len(results['close_matches'])} close matches!")
    
    return results

def derive_all_keypool_methods(seed_phrase, index):
    """Simplified but still thorough derivation"""
    # Most common methods first
    yield ("direct", hashlib.sha256(seed_phrase.encode()).hexdigest())
    yield ("concat", hashlib.sha256(f"{seed_phrase}{index}".encode()).hexdigest())
    yield ("concat_colon", hashlib.sha256(f"{seed_phrase}:{index}".encode()).hexdigest())
    yield ("hmac", hmac.new(seed_phrase.encode(), str(index).encode(), hashlib.sha256).hexdigest())
    
    # Then iterations
    for iters in [1, 2, 5, 10, 25, 50, 100, 250, 500, 1000]:
        temp = seed_phrase
        for _ in range(iters):
            temp = hashlib.sha256(f"{temp}{index}".encode()).hexdigest()
        yield (f"iter_{iters}", temp)

def smart_rolling_search():
    """Main search - process one timestamp at a time"""
    # Generate all PIDs once (they're small)
    print("Generating all PID variants...")
    all_pids = []
    for pid in range(0, 65536):
        all_pids.extend([
            str(pid),
            str(pid).zfill(2),
            str(pid).zfill(3),
            str(pid).zfill(4),
            str(pid).zfill(5),
            hex(pid),
            hex(pid)[2:],
        ])
    all_pids.extend(['$$', 'pid', 'PID', 'getmypid()', 'null', '-', '0'])
    print(f"Generated {len(all_pids):,} PID variants")
    
    # Process timestamps one at a time
    start_ts = 1298851200  # Feb 28, 2011
    end_ts = 1299110400    # Mar 2, 2011
    
    total_seconds = end_ts - start_ts
    
    print(f"\nProcessing {total_seconds:,} timestamps")
    print("Each timestamp is fully processed then cleared from memory")
    
    # Resume capability
    resume_file = os.path.join(WORK_DIR, "last_timestamp.txt")
    if os.path.exists(resume_file):
        with open(resume_file, "r") as f:
            start_ts = int(f.read().strip()) + 1
        print(f"Resuming from timestamp {start_ts}")
    
    try:
        for current_ts in range(start_ts, end_ts + 1):
            # Save progress
            with open(resume_file, "w") as f:
                f.write(str(current_ts))
            
            # Process this timestamp completely
            results = process_single_timestamp(current_ts, all_pids, {})
            
            # Check for exact match
            if results["exact_matches"]:
                print("\n" + "="*100)
                print("WALLET FOUND!!!")
                for match in results["exact_matches"]:
                    print(f"Phrase: {match['phrase']}")
                    print(f"Private Key: {match['private_key']}")
                    print(f"Address: {match['address']}")
                    
                    with open(os.path.join(WORK_DIR, "!!!WALLET_FOUND!!!.txt"), "w") as f:
                        json.dump(match, f, indent=2)
                
                return True
            
            # Log close matches
            if results["close_matches"]:
                print(f"\nFound {len(results['close_matches'])} close matches!")
                
                # Sort by score
                results["close_matches"].sort(key=lambda x: x["score"], reverse=True)
                
                with open(os.path.join(WORK_DIR, f"close_matches_{current_ts}.json"), "w") as f:
                    json.dump(results["close_matches"], f, indent=2)
                
                # Show best match
                best = results["close_matches"][0]
                print(f"Best match: {best['match_type']} - {best['phrase']}")
            
            # Save updated feedback
            with open(feedback_file, "w") as f:
                json.dump(feedback_db, f)
            
            # Progress
            progress = (current_ts - 1298851200) / total_seconds * 100
            print(f"Overall progress: {progress:.2f}%")
            
            # Force garbage collection after each timestamp
            gc.collect()
    
    except KeyboardInterrupt:
        print("\nSearch paused. Run again to resume.")
        return False
    
    print("\nSearch complete. No exact matches found.")
    return False

if __name__ == "__main__":
    smart_rolling_search()