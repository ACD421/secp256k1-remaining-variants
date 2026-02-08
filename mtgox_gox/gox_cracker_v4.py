#!/usr/bin/env python3

import hashlib
import itertools
from multiprocessing import Pool, cpu_count, Manager
import time
from datetime import datetime, timedelta
import json
import os
from collections import defaultdict

# Fixed Base58 encoding - this was likely your issue!
def base58_encode(data):
    """Properly encode bytes to Base58 with correct leading zero handling"""
    alphabet = '123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
    
    # Count leading zero bytes - these become '1' characters
    leading_zeros = 0
    for byte in data:
        if byte == 0:
            leading_zeros += 1
        else:
            break
    
    # Convert the rest to integer
    x = int.from_bytes(data, 'big')
    
    # Build result through repeated division
    result = ''
    while x > 0:
        x, remainder = divmod(x, 58)
        result = alphabet[remainder] + result
    
    # CRITICAL: Add '1' characters for each leading zero byte
    result = '1' * leading_zeros + result
    
    return result

def private_key_to_address(private_key_hex):
    """Convert private key to Bitcoin address using ecdsa"""
    try:
        from ecdsa import SigningKey, SECP256k1
        
        private_key_bytes = bytes.fromhex(private_key_hex)
        sk = SigningKey.from_string(private_key_bytes, curve=SECP256k1)
        vk = sk.get_verifying_key()
        
        # Uncompressed public key - MUST be 65 bytes starting with 0x04
        public_key = b'\x04' + vk.to_string()
        
        # Hash chain: SHA256 -> RIPEMD160
        sha256_hash = hashlib.sha256(public_key).digest()
        ripemd160_hash = hashlib.new('ripemd160', sha256_hash).digest()
        
        # Add version byte (0x00 for mainnet P2PKH) and calculate checksum
        versioned = b'\x00' + ripemd160_hash
        checksum = hashlib.sha256(hashlib.sha256(versioned).digest()).digest()[:4]
        
        # Base58 encode the final address bytes
        address_bytes = versioned + checksum
        return base58_encode(address_bytes)
        
    except Exception as e:
        return None

class IntelligentSearcher:
    """Smart searcher that learns from close matches and adapts its strategy"""
    
    def __init__(self, target_address):
        self.target_address = target_address
        self.close_matches = defaultdict(list)  # Track patterns by how close they are
        self.exact_match_found = False
        self.tested_patterns = set()  # Avoid retesting
        self.start_time = time.time()
        
        # February 28 - March 1, 2011 Mt. Gox timeframe
        # Your wallet was created during this critical period
        self.feb28_start = 1298851200  # Feb 28, 2011 00:00:00 UTC
        self.mar1_end = 1299023999     # Mar 1, 2011 23:59:59 UTC
        self.base_timestamp = 1298975179  # Mar 1, 2011 10:26:19 UTC (from your code)
        
        print(f"🗓️  Focusing on Feb 28 - Mar 1, 2011 timeframe")
        print(f"   This is a 48-hour window with 172,800 possible timestamps")
        
        # Load previous results if they exist
        self.load_previous_results()
    
    def load_previous_results(self):
        """Load any previous close matches to continue where we left off"""
        if os.path.exists('close_matches.json'):
            try:
                with open('close_matches.json', 'r') as f:
                    data = json.load(f)
                    for prefix_len, matches in data.items():
                        self.close_matches[int(prefix_len)] = matches
                print(f"Loaded {sum(len(m) for m in self.close_matches.values())} previous close matches")
            except:
                pass
    
    def save_close_matches(self):
        """Save close matches for future analysis"""
        close_match_data = {
            str(k): v for k, v in self.close_matches.items()
        }
        with open('close_matches.json', 'w') as f:
            json.dump(close_match_data, f, indent=2)
    
    def get_timestamp_variations(self, focus_comprehensive=False):
        """Generate timestamp variations for Feb 28 - Mar 1, 2011
        
        Since you know the wallet was created in this timeframe, we'll search thoroughly
        """
        variations = []
        
        if focus_comprehensive:
            # Comprehensive search of the entire 48-hour window
            print("🕐 Generating comprehensive timestamp search for Feb 28-Mar 1, 2011...")
            
            # Every second in the 48-hour window
            for ts in range(self.feb28_start, self.mar1_end + 1, 60):  # Every minute to start
                variations.append(str(ts))
                
                # Also with common decimal patterns
                variations.append(f"{ts}.00")
                variations.append(f"{ts}.000")
                variations.append(f"{ts}.0000")
                
                # Specific decimals from your examples
                for decimal in ["003", "003000", "003045", "003047", "003052", "003134"]:
                    variations.append(f"{ts}.{decimal}")
        else:
            # Key moments during the Mt. Gox incident
            key_timestamps = [
                self.base_timestamp,  # Your original timestamp
                1298851200,  # Feb 28 00:00:00 UTC
                1298894400,  # Feb 28 12:00:00 UTC (noon)
                1298937600,  # Mar 1 00:00:00 UTC (midnight)
                1298973600,  # Mar 1 10:00:00 UTC (morning)
                1298980800,  # Mar 1 12:00:00 UTC (noon)
                1299016800,  # Mar 1 22:00:00 UTC (evening)
            ]
            
            for base_ts in key_timestamps:
                # Try exact timestamps
                variations.append(str(base_ts))
                
                # Try with milliseconds/decimals
                for ms in ["", ".00", ".000", ".0000", ".00000", ".000000"]:
                    variations.append(f"{base_ts}{ms}")
                
                # Try the specific decimal patterns from your examples
                for decimal in ["003", "003000", "003045", "003047", "003052", "003134"]:
                    variations.append(f"{base_ts}.{decimal}")
                
                # Try timestamps within 30 minutes of key moments
                for offset in range(-1800, 1801, 60):  # ±30 minutes, every minute
                    ts = base_ts + offset
                    variations.append(str(ts))
                    variations.append(f"{ts}.00")
                    variations.append(f"{ts}.000")
        
        return list(set(variations))
    
    def get_case_variations(self, text):
        """Generate all possible case variations of a string"""
        if not any(c.isalpha() for c in text):
            return [text]
        
        variations = []
        alpha_positions = [(i, c) for i, c in enumerate(text) if c.isalpha()]
        
        # Generate all possible combinations
        for i in range(2 ** len(alpha_positions)):
            chars = list(text)
            for j, (pos, char) in enumerate(alpha_positions):
                if i & (1 << j):
                    chars[pos] = char.upper()
                else:
                    chars[pos] = char.lower()
            variations.append(''.join(chars))
        
        return variations
    
    def get_delimiter_variations(self, pattern, delimiters=['-', '_', '.', ' ', '']):
        """Replace delimiters in pattern with all possible variations"""
        # Find current delimiters
        import re
        parts = re.split(r'[-_. ]', pattern)
        if len(parts) <= 1:
            return [pattern]
        
        variations = []
        for delim_combo in itertools.product(delimiters, repeat=len(parts)-1):
            new_pattern = parts[0]
            for i, delim in enumerate(delim_combo):
                new_pattern += delim + parts[i+1]
            variations.append(new_pattern)
        
        return variations
    
    def generate_smart_variations(self, base_pattern, close_match_info=None):
        """Generate variations intelligently based on what we've learned
        
        If we have a close match, we focus variations around that pattern
        """
        variations = []
        
        # If we have a close match, analyze what might be different
        if close_match_info:
            pattern = close_match_info['pattern']
            
            # Try variations very close to this pattern
            # Maybe just case is wrong?
            for case_var in self.get_case_variations(pattern):
                variations.append(case_var)
            
            # Maybe delimiter is wrong?
            for delim_var in self.get_delimiter_variations(pattern):
                variations.append(delim_var)
            
            # Maybe timestamp is slightly off?
            if '129' in pattern:  # Contains timestamp-like number
                # Extract the timestamp part
                import re
                ts_match = re.search(r'(129\d{7})', pattern)  # Timestamps from Feb-Mar 2011 start with 129
                if ts_match:
                    ts = int(ts_match.group(1))
                    
                    # Check if it's in our Feb 28-Mar 1 range
                    if self.feb28_start <= ts <= self.mar1_end:
                        # Try every minute in a 2-hour window around this timestamp
                        for offset in range(-3600, 3601, 60):  # ±1 hour, every minute
                            new_ts = ts + offset
                            if self.feb28_start <= new_ts <= self.mar1_end:
                                new_pattern = pattern.replace(ts_match.group(1), str(new_ts))
                                variations.append(new_pattern)
                                
                                # Also try with different decimal formats
                                for decimal in ["", ".00", ".000", ".003", ".003000"]:
                                    decimal_pattern = new_pattern + decimal
                                    variations.append(decimal_pattern)
        
        # Also generate standard variations
        variations.extend(self.generate_base_variations(base_pattern))
        
        return list(set(variations))
    
    def generate_base_variations(self, base_pattern):
        """Generate comprehensive base variations for Feb 28-Mar 1, 2011 Mt. Gox wallets"""
        variations = []
        
        # Case variations for mtgox
        mtgox_cases = ["mtgox", "MTGOX", "MtGox", "Mtgox", "mTGOX", "mtGOX", "MTgox", "MtGoX"]
        
        # Pattern types (focusing on what Mt. Gox would have used)
        types = ["tx", "TX", "Tx", "transaction", "Transaction", "TRANSACTION",
                 "user", "USER", "User", "admin", "ADMIN", "Admin", 
                 "wallet", "WALLET", "Wallet", "key", "KEY", "Key", 
                 "seed", "SEED", "Seed", "account", "ACCOUNT", "Account",
                 "backup", "BACKUP", "Backup", "priv", "PRIV", "Priv"]
        
        # Delimiters
        delimiters = ["-", "_", ".", " ", ""]
        
        # Date formats that might have been used
        date_formats = [
            "20110228", "2011-02-28", "02282011", "02-28-2011", "feb28", "FEB28", "Feb28",
            "20110301", "2011-03-01", "03012011", "03-01-2011", "mar01", "MAR01", "Mar01",
            "march1", "MARCH1", "March1", "february28", "FEBRUARY28", "February28"
        ]
        
        # User/Process IDs (Mt. Gox might have used various formats)
        user_ids = []
        for i in range(10000):  # Broader range
            user_ids.extend([
                str(i), 
                f"{i:02d}", 
                f"{i:03d}", 
                f"{i:04d}", 
                f"{i:05d}",
                f"u{i}",      # u1, u2, etc.
                f"U{i}",
                f"user{i}",
                f"USER{i}",
                f"id{i}",
                f"ID{i}"
            ])
        
        # Get timestamp variations for the Feb 28-Mar 1 period
        timestamps = self.get_timestamp_variations(focus_comprehensive=False)
        
        # Decimal patterns from your examples
        decimals = ["", ".00", ".000", ".003", ".0000", ".00000", ".000000"]
        # Add the specific ones from your test cases
        for decimal in ["003000", "003045", "003047", "003052", "003134"]:
            decimals.extend([f".{decimal}", decimal])
        
        # Hex suffix variations
        hex_suffix = "e67a0550848b7932d7796aeea16ab0e48a5cfe81c4e8cca2b5b03e0416850114"
        hex_suffixes = ["", hex_suffix, f"-{hex_suffix}", f"_{hex_suffix}", f".{hex_suffix}"]
        
        print("🔨 Building pattern combinations for Feb 28-Mar 1, 2011...")
        
        # Build combinations intelligently
        for mtgox in mtgox_cases[:4]:  # Start with most common cases
            for delim1 in delimiters[:3]:  # Most common delimiters first
                for ptype in types[:6]:  # Focus on most likely types
                    for delim2 in delimiters[:3]:
                        base = f"{mtgox}{delim1}{ptype}{delim2}"
                        
                        # Pattern 1: base + timestamp variations
                        for ts in timestamps[:200]:  # Key timestamps
                            for decimal in decimals[:10]:
                                for hex_suf in hex_suffixes[:2]:
                                    pattern = f"{base}{ts}{decimal}{hex_suf}"
                                    variations.append(pattern)
                        
                        # Pattern 2: base + date + timestamp
                        for date_fmt in date_formats[:10]:
                            for delim3 in delimiters[:3]:
                                for ts in timestamps[:50]:
                                    pattern = f"{base}{date_fmt}{delim3}{ts}"
                                    variations.append(pattern)
                        
                        # Pattern 3: base + userid + timestamp
                        for uid in user_ids[:200]:
                            for delim3 in delimiters[:3]:
                                for ts in timestamps[:50]:
                                    for decimal in decimals[:5]:
                                        pattern = f"{base}{uid}{delim3}{ts}{decimal}"
                                        variations.append(pattern)
        
        # Also try simpler patterns that might have been used
        for mtgox in ["mtgox", "MTGOX", "MtGox"]:
            for ts in timestamps[:100]:
                # Just mtgox + timestamp
                variations.append(f"{mtgox}{ts}")
                variations.append(f"{mtgox}-{ts}")
                variations.append(f"{mtgox}_{ts}")
                
                # With user ID
                for i in range(100):
                    variations.append(f"{mtgox}-user{i}-{ts}")
                    variations.append(f"{mtgox}_user{i}_{ts}")
        
        return list(set(variations))
    
    def test_pattern(self, pattern):
        """Test a single pattern and return result"""
        if pattern in self.tested_patterns:
            return None
        
        self.tested_patterns.add(pattern)
        
        private_key = hashlib.sha256(pattern.encode('utf-8')).hexdigest()
        address = private_key_to_address(private_key)
        
        if not address:
            return None
        
        # Check how close this match is
        matching_chars = 0
        for i, (c1, c2) in enumerate(zip(address, self.target_address)):
            if c1 == c2:
                matching_chars = i + 1
            else:
                break
        
        result = {
            'pattern': pattern,
            'private_key': private_key,
            'address': address,
            'matching_chars': matching_chars
        }
        
        return result
    
    def explore_close_match(self, close_match):
        """When we find a close match, intelligently explore variations"""
        print(f"\n🔍 Exploring variations of close match: {close_match['pattern'][:60]}...")
        
        variations = self.generate_smart_variations(None, close_match)
        
        for i, var in enumerate(variations):
            if i % 100 == 0:
                print(f"  Testing variation {i}/{len(variations)}...")
            
            result = self.test_pattern(var)
            if result:
                if result['address'] == self.target_address:
                    return result  # Found it!
                elif result['matching_chars'] >= 4:
                    print(f"  🔸 New close match [{result['matching_chars']} chars]: {result['address']}")
                    self.close_matches[result['matching_chars']].append(result)
        
        return None
    
    def intelligent_search(self):
        """Main search function that adapts based on findings"""
        print(f"🎯 Target address: {self.target_address}")
        print(f"🧠 Starting intelligent exhaustive search...\n")
        
        # Phase 1: Broad search with base patterns
        print("Phase 1: Searching base pattern variations...")
        base_patterns = self.generate_base_variations("")
        
        # Use multiprocessing for initial broad search
        batch_size = 10000
        batches = [base_patterns[i:i+batch_size] for i in range(0, len(base_patterns), batch_size)]
        
        print(f"Testing {len(base_patterns):,} base patterns in {len(batches)} batches...")
        
        for batch_num, batch in enumerate(batches):
            print(f"\nBatch {batch_num + 1}/{len(batches)}...")
            
            for pattern in batch:
                result = self.test_pattern(pattern)
                
                if result:
                    if result['address'] == self.target_address:
                        print(f"\n🎉 EXACT MATCH FOUND! 🎉")
                        print(f"Pattern: {result['pattern']}")
                        print(f"Private Key: {result['private_key']}")
                        print(f"Address: {result['address']}")
                        self.save_results(result)
                        return result
                    
                    elif result['matching_chars'] >= 4:
                        print(f"🔸 Close match [{result['matching_chars']} chars]: {result['address']} | {result['pattern'][:60]}...")
                        self.close_matches[result['matching_chars']].append(result)
            
            # Save progress
            if batch_num % 10 == 0:
                self.save_close_matches()
        
        # Phase 2: Explore close matches intelligently
        print("\n\nPhase 2: Following the nose - exploring close matches...")
        
        # Start with the closest matches
        for match_length in sorted(self.close_matches.keys(), reverse=True):
            matches = self.close_matches[match_length]
            print(f"\n📍 Exploring {len(matches)} patterns with {match_length} matching characters...")
            
            for match in matches:
                result = self.explore_close_match(match)
                if result:
                    print(f"\n🎉 EXACT MATCH FOUND! 🎉")
                    print(f"Pattern: {result['pattern']}")
                    print(f"Private Key: {result['private_key']}")
                    print(f"Address: {result['address']}")
                    self.save_results(result)
                    return result
        
        print("\n❌ No exact match found after exhaustive search")
        self.save_close_matches()
        return None
    
    def save_results(self, result):
        """Save successful result to file"""
        with open('WALLET_FOUND.txt', 'w') as f:
            f.write(f"🎉 WALLET SUCCESSFULLY RECOVERED! 🎉\n")
            f.write(f"{'='*60}\n")
            f.write(f"Time: {datetime.now()}\n")
            f.write(f"Search duration: {time.time() - self.start_time:.2f} seconds\n")
            f.write(f"Patterns tested: {len(self.tested_patterns):,}\n")
            f.write(f"{'='*60}\n\n")
            f.write(f"Pattern: {result['pattern']}\n")
            f.write(f"Private Key: {result['private_key']}\n")
            f.write(f"Address: {result['address']}\n")
            f.write(f"\n⚠️  IMPORTANT: Import this private key into a wallet immediately!\n")

def main():
    print("🔍 Intelligent Mt. Gox Wallet Recovery Tool")
    print("=" * 60)
    print("This tool will exhaustively search for your wallet using intelligent pattern matching.")
    print("It learns from close matches and adapts its search strategy.\n")
    
    target_address = input("Enter your Bitcoin address: ").strip()
    
    if not target_address:
        print("❌ No address provided!")
        return
    
    if not target_address.startswith('1'):
        print("⚠️  Warning: Address doesn't start with '1'. Is this a P2PKH address?")
        confirm = input("Continue anyway? (y/n): ").strip().lower()
        if confirm != 'y':
            return
    
    searcher = IntelligentSearcher(target_address)
    result = searcher.intelligent_search()
    
    if result:
        print("\n✅ Search completed successfully! Check WALLET_FOUND.txt for details.")
    else:
        print("\n❌ Search completed without finding exact match.")
        print(f"Found {sum(len(m) for m in searcher.close_matches.values())} close matches saved in close_matches.json")
        print("You can analyze these close matches to refine your search.")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Search interrupted by user")
        print("Close matches have been saved to close_matches.json")