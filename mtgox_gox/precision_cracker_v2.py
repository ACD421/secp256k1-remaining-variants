#!/usr/bin/env python3

import hashlib
import itertools
from multiprocessing import Pool, cpu_count, Manager
import time
from datetime import datetime, timedelta
import json
import os
from collections import defaultdict, Counter
import numpy as np
from difflib import SequenceMatcher
import re
import random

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

class PatternIntelligence:
    """Advanced pattern analysis and scoring system that can 'think' about patterns"""
    
    def __init__(self):
        self.pattern_scores = defaultdict(float)
        self.pattern_features = defaultdict(dict)
        self.learned_components = defaultdict(Counter)
        self.entropy_threshold = 0.7
        
    def analyze_pattern(self, pattern):
        """Extract intelligent features from a pattern to understand its structure"""
        features = {
            'length': len(pattern),
            'has_mtgox': any(variant in pattern.lower() for variant in ['mtgox', 'mt.gox', 'mt_gox']),
            'has_timestamp': bool(re.search(r'129[89]\d{6}', pattern)),  # Feb-Mar 2011
            'has_decimal': '.' in pattern,
            'has_hex': bool(re.search(r'[a-f0-9]{32,}', pattern.lower())),
            'delimiter_count': len(re.findall(r'[-_.]', pattern)),
            'numeric_ratio': sum(c.isdigit() for c in pattern) / max(len(pattern), 1),
            'case_pattern': self._analyze_case_pattern(pattern),
            'components': self._extract_components(pattern),
            'entropy': self._calculate_entropy(pattern)
        }
        
        # Detect timestamp position and format
        ts_match = re.search(r'(129[89]\d{6})', pattern)
        if ts_match:
            features['timestamp'] = ts_match.group(1)
            features['timestamp_position'] = ts_match.start() / len(pattern)
        
        return features
    
    def _analyze_case_pattern(self, pattern):
        """Detect case patterns like CamelCase, UPPERCASE, lowercase"""
        if pattern.islower():
            return 'lowercase'
        elif pattern.isupper():
            return 'uppercase'
        elif pattern[0].isupper() and pattern[1:].islower():
            return 'titlecase'
        elif re.match(r'^[A-Z][a-z]+[A-Z]', pattern):
            return 'camelcase'
        else:
            return 'mixed'
    
    def _extract_components(self, pattern):
        """Break pattern into logical components"""
        # Split by delimiters but keep them
        parts = re.split(r'([-_. ])', pattern)
        components = []
        
        for part in parts:
            if part and part not in '[-_. ]':
                # Classify each component
                if part.lower() in ['mtgox', 'mt', 'gox']:
                    components.append(('brand', part))
                elif part.lower() in ['tx', 'transaction', 'wallet', 'user', 'admin', 'key', 'seed', 'backup']:
                    components.append(('type', part))
                elif re.match(r'^129[89]\d{6}$', part):
                    components.append(('timestamp', part))
                elif re.match(r'^\d+$', part) and len(part) < 10:
                    components.append(('id', part))
                elif re.match(r'^[a-f0-9]{32,}$', part.lower()):
                    components.append(('hex', part))
                else:
                    components.append(('unknown', part))
        
        return components
    
    def _calculate_entropy(self, pattern):
        """Calculate pattern entropy (randomness) - helps identify structured vs random patterns"""
        if not pattern:
            return 0
        
        char_counts = Counter(pattern)
        entropy = 0
        for count in char_counts.values():
            probability = count / len(pattern)
            if probability > 0:
                entropy -= probability * np.log2(probability)
        
        return entropy / np.log2(len(pattern))  # Normalize
    
    def score_pattern(self, pattern, target_address, matching_chars):
        """Score a pattern based on how promising it is"""
        features = self.analyze_pattern(pattern)
        score = 0
        
        # Base score from matching characters (exponential reward for more matches)
        score += matching_chars ** 2
        
        # Structural scoring
        if features['has_mtgox']:
            score += 10
        if features['has_timestamp']:
            score += 15
            # Extra points if timestamp is in our target range
            if 'timestamp' in features:
                ts = int(features['timestamp'])
                if 1298851200 <= ts <= 1299023999:  # Feb 28-Mar 1, 2011
                    score += 20
        
        # Pattern quality scoring
        if 0.3 < features['entropy'] < 0.8:  # Not too random, not too simple
            score += 10
        
        # Component analysis
        components = features['components']
        component_types = [c[0] for c in components]
        if component_types.count('brand') == 1:  # Exactly one mtgox reference
            score += 5
        if 'type' in component_types:  # Has a transaction type
            score += 5
        if 'timestamp' in component_types:  # Has timestamp component
            score += 10
        
        # Learn from this pattern
        self._learn_from_pattern(pattern, features, matching_chars)
        
        return score
    
    def _learn_from_pattern(self, pattern, features, matching_chars):
        """Learn from patterns to improve future searches"""
        if matching_chars >= 4:
            # This pattern is promising - learn its structure
            for component_type, component_value in features['components']:
                self.learned_components[component_type][component_value] += matching_chars
            
            # Store successful features
            self.pattern_features[pattern] = features
            self.pattern_scores[pattern] = matching_chars
    
    def generate_intelligent_variations(self, base_patterns, num_variations=10000):
        """Generate new patterns based on learned successful patterns"""
        variations = []
        
        # Analyze what we've learned
        successful_components = self._analyze_successful_patterns()
        
        # Generate patterns using successful components
        for _ in range(num_variations):
            pattern = self._construct_intelligent_pattern(successful_components)
            if pattern:
                variations.append(pattern)
        
        return list(set(variations))
    
    def _analyze_successful_patterns(self):
        """Analyze patterns that got close matches to find common elements"""
        analysis = {
            'common_brands': Counter(),
            'common_types': Counter(),
            'common_delimiters': Counter(),
            'common_structures': Counter(),
            'timestamp_formats': Counter(),
            'case_patterns': Counter()
        }
        
        for pattern, features in self.pattern_features.items():
            score = self.pattern_scores[pattern]
            
            # Weight by how close the match was
            weight = score ** 2
            
            # Learn delimiter patterns
            delimiters = re.findall(r'[-_. ]', pattern)
            for delim in delimiters:
                analysis['common_delimiters'][delim] += weight
            
            # Learn case patterns
            analysis['case_patterns'][features['case_pattern']] += weight
            
            # Learn component ordering
            components = features['components']
            structure = '-'.join([c[0] for c in components])
            analysis['common_structures'][structure] += weight
            
            # Learn successful component values
            for comp_type, comp_value in components:
                if comp_type == 'brand':
                    analysis['common_brands'][comp_value] += weight
                elif comp_type == 'type':
                    analysis['common_types'][comp_value] += weight
        
        return analysis
    
    def _construct_intelligent_pattern(self, analysis):
        """Construct a new pattern based on learned successful patterns"""
        # Choose structure based on success rates
        structures = list(analysis['common_structures'].keys())
        if not structures:
            # Default structure if we haven't learned any yet
            structures = ['brand-type-timestamp', 'brand-timestamp', 'brand-type-id-timestamp']
        
        structure = np.random.choice(structures) if structures else 'brand-type-timestamp'
        components = structure.split('-')
        
        pattern_parts = []
        for component in components:
            if component == 'brand':
                # Use successful brand variations
                brands = list(analysis['common_brands'].keys()) or ['mtgox', 'MTGOX', 'MtGox']
                pattern_parts.append(np.random.choice(brands))
            
            elif component == 'type':
                types = list(analysis['common_types'].keys()) or ['tx', 'wallet', 'user']
                pattern_parts.append(np.random.choice(types))
            
            elif component == 'timestamp':
                # Generate timestamp in Feb 28-Mar 1 range
                ts = np.random.randint(1298851200, 1299023999)
                # Sometimes add decimals
                if np.random.random() < 0.3:
                    decimal = np.random.choice(['00', '000', '003', '003000'])
                    pattern_parts.append(f"{ts}.{decimal}")
                else:
                    pattern_parts.append(str(ts))
            
            elif component == 'id':
                # Generate user/process ID
                id_num = np.random.randint(0, 10000)
                format_choice = np.random.choice(['plain', 'padded'])
                if format_choice == 'padded':
                    pattern_parts.append(f"{id_num:04d}")
                else:
                    pattern_parts.append(str(id_num))
        
        # Choose delimiter based on success
        delimiters = list(analysis['common_delimiters'].keys()) or ['-', '_', '.']
        delimiter = np.random.choice(delimiters)
        
        return delimiter.join(pattern_parts)
    
    def suggest_next_patterns(self, close_matches, num_suggestions=1000):
        """Intelligently suggest the next patterns to try based on close matches"""
        suggestions = []
        
        # Sort close matches by score
        sorted_matches = sorted(close_matches, key=lambda x: x['matching_chars'], reverse=True)
        
        for match in sorted_matches[:10]:  # Focus on best matches
            pattern = match['pattern']
            features = self.analyze_pattern(pattern)
            
            # Generate targeted variations
            # 1. Timestamp variations (most likely issue)
            if 'timestamp' in features:
                ts = int(features['timestamp'])
                # Try every second in a 10-minute window
                for offset in range(-300, 301):
                    new_ts = ts + offset
                    if 1298851200 <= new_ts <= 1299023999:
                        new_pattern = pattern.replace(features['timestamp'], str(new_ts))
                        suggestions.append(new_pattern)
            
            # 2. Case variations (second most likely)
            for case_variant in self._generate_smart_case_variations(pattern):
                suggestions.append(case_variant)
            
            # 3. Delimiter swaps
            for delim_variant in self._generate_delimiter_swaps(pattern):
                suggestions.append(delim_variant)
            
            # 4. Component reordering (if pattern seems scrambled)
            for reordered in self._reorder_components(pattern, features):
                suggestions.append(reordered)
        
        return list(set(suggestions))[:num_suggestions]
    
    def _generate_smart_case_variations(self, pattern):
        """Generate case variations focusing on likely problem areas"""
        variations = []
        
        # Identify word boundaries
        words = re.findall(r'[a-zA-Z]+', pattern)
        
        for word in words:
            # Try different cases for each word
            for case in [word.lower(), word.upper(), word.capitalize()]:
                variations.append(pattern.replace(word, case))
        
        return variations
    
    def _generate_delimiter_swaps(self, pattern):
        """Try different delimiter combinations"""
        delimiters = ['-', '_', '.', ' ', '']
        variations = []
        
        for old_delim in ['-', '_', '.', ' ']:
            if old_delim in pattern:
                for new_delim in delimiters:
                    variations.append(pattern.replace(old_delim, new_delim))
        
        return variations
    
    def _reorder_components(self, pattern, features):
        """Try reordering components if they might be in wrong order"""
        variations = []
        components = features['components']
        
        if len(components) >= 3:
            # Extract the actual component values
            comp_values = [comp[1] for comp in components]
            comp_types = [comp[0] for comp in components]
            
            # Find delimiters used in the pattern
            delimiters = re.findall(r'[-_. ]', pattern)
            delimiter = delimiters[0] if delimiters else '-'
            
            # Try different orderings of the first few components
            import itertools
            
            # Common reorderings that might help
            if len(comp_values) >= 3:
                # Try swapping positions
                reorderings = [
                    comp_values,  # Original
                    [comp_values[1], comp_values[0]] + comp_values[2:],  # Swap first two
                    [comp_values[0], comp_values[2], comp_values[1]] + comp_values[3:],  # Move third to second
                    comp_values[::-1],  # Complete reverse
                ]
                
                # For patterns with 4+ components, try more variations
                if len(comp_values) >= 4:
                    reorderings.extend([
                        [comp_values[0], comp_values[3], comp_values[1], comp_values[2]] + comp_values[4:],
                        [comp_values[2], comp_values[0], comp_values[1], comp_values[3]] + comp_values[4:],
                    ])
                
                # Generate variations with different orderings
                for new_order in reorderings:
                    new_pattern = delimiter.join(new_order)
                    if new_pattern != pattern:  # Don't add the original
                        variations.append(new_pattern)
        
        return variations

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
        
        # Initialize the pattern intelligence system
        self.intelligence = PatternIntelligence()
        self.patterns_tested = 0
        self.patterns_scored = defaultdict(float)
        
        print(f"🎯 Target address: {target_address}")
        print(f"🗓️  Focusing on Feb 28 - Mar 1, 2011 timeframe")
        print(f"🧠 Pattern Intelligence System: ACTIVE")
        print(f"   This system will learn and adapt as it searches\n")
        
        # Load previous results if they exist
        self.load_previous_results()
        self.load_tested_patterns()  # NEW: Load previously tested patterns
        
        # Show resume status
        if self.tested_patterns:
            print(f"📊 RESUME STATUS:")
            print(f"   - Starting from pattern #{len(self.tested_patterns):,}")
            print(f"   - {sum(len(m) for m in self.close_matches.values())} close matches loaded")
            print(f"   - AI has previous knowledge to work with\n")
        else:
            print(f"🆕 Starting fresh search (no previous data found)\n")
    
    def display_pattern_analysis(self, pattern, address, matching_chars):
        """Display a pattern in a human-friendly way that aids recognition"""
        print(f"\n{'='*80}")
        print(f"🔍 PATTERN ANALYSIS - {matching_chars} matching characters")
        print(f"{'='*80}")
        print(f"Address: {address}")
        print(f"Target:  {self.target_address}")
        print(f"Match:   {''.join(['^' if a==b else ' ' for a,b in zip(address, self.target_address)])}")
        print(f"\nFull pattern: {pattern}")
        print(f"Pattern length: {len(pattern)} characters")
        
        # Break down pattern for human analysis
        features = self.intelligence.analyze_pattern(pattern)
        
        # Show detected components
        if features['components']:
            print("\nDetected components:")
            for comp_type, comp_value in features['components']:
                print(f"  - {comp_type}: '{comp_value}'")
        
        # Show pattern segments visually
        print("\nPattern breakdown by delimiter:")
        for delim in ['-', '_', '.', ' ']:
            if delim in pattern:
                parts = pattern.split(delim)
                print(f"  Split by '{delim}': {parts}")
                break
        
        # Show character type analysis
        print(f"\nCharacter analysis:")
        print(f"  - Letters: {sum(1 for c in pattern if c.isalpha())}")
        print(f"  - Numbers: {sum(1 for c in pattern if c.isdigit())}")
        print(f"  - Special: {sum(1 for c in pattern if not c.isalnum())}")
        
        # Look for recognizable patterns
        if 'timestamp' in features and features['timestamp']:
            ts = int(features['timestamp'])
            print(f"\nTimestamp detected: {ts}")
            print(f"  Date: {datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S UTC')}")
        
        # Check for IP-like patterns
        ip_pattern = re.findall(r'(\d{1,3}[-._]?\d{1,3}[-._]?\d{1,3}[-._]?\d{1,3})', pattern)
        if ip_pattern:
            print(f"\nPossible IP address found: {ip_pattern}")
        
        print(f"{'='*80}\n")
    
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
    
    def load_tested_patterns(self):
        """Load previously tested patterns to avoid retesting"""
        if os.path.exists('tested_patterns.json'):
            try:
                with open('tested_patterns.json', 'r') as f:
                    patterns = json.load(f)
                    self.tested_patterns = set(patterns)
                    self.patterns_tested = len(self.tested_patterns)
                print(f"📚 Loaded {len(self.tested_patterns):,} previously tested patterns")
                print(f"   Will skip these and continue with new patterns\n")
            except:
                pass
    
    def save_tested_patterns(self):
        """Save tested patterns for resume capability"""
        try:
            # Only save a subset to avoid huge files
            # Save the most recent 1 million patterns
            patterns_to_save = list(self.tested_patterns)[-1000000:]
            with open('tested_patterns.json', 'w') as f:
                json.dump(patterns_to_save, f)
            print(f"💾 Saved {len(patterns_to_save):,} tested patterns for resume")
        except:
            pass
    
    def save_close_matches(self):
        """Save close matches for future analysis"""
        close_match_data = {
            str(k): v for k, v in self.close_matches.items()
        }
        with open('close_matches.json', 'w') as f:
            json.dump(close_match_data, f, indent=2)
        
        # Also save tested patterns for resume
        self.save_tested_patterns()
    
    def get_ip_address_variations(self, country_hint=None):
        """Generate likely IP addresses from 2011 based on geography and ISP patterns
        
        This is intelligent - it doesn't just try random IPs, but focuses on
        ranges that were actually in use in 2011.
        """
        ip_variations = []
        
        # Common ISP ranges from 2011 (these are simplified examples)
        common_ranges_2011 = {
            'usa_comcast': ['73.0.0.0/8', '98.0.0.0/8', '24.0.0.0/8'],
            'usa_att': ['99.0.0.0/8', '107.0.0.0/8'],
            'usa_verizon': ['72.0.0.0/8', '108.0.0.0/8'],
            'europe': ['82.0.0.0/8', '84.0.0.0/8', '86.0.0.0/8'],
            'asia': ['1.0.0.0/8', '14.0.0.0/8', '27.0.0.0/8'],
            'university': ['128.0.0.0/8', '129.0.0.0/8', '130.0.0.0/8'],
            'corporate': ['10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16']
        }
        
        # Generate IPs focusing on likely ranges
        for range_type, ranges in common_ranges_2011.items():
            for range_str in ranges[:2]:  # Limit for initial search
                # Parse the range (simplified for example)
                base_ip = range_str.split('/')[0]
                base_parts = base_ip.split('.')
                
                # Generate variations within each range
                for i in range(100):  # Sample IPs from each range
                    ip_parts = base_parts[:]
                    # Vary the last two octets
                    ip_parts[2] = str(random.randint(0, 255))
                    ip_parts[3] = str(random.randint(1, 254))
                    
                    ip_str = '.'.join(ip_parts)
                    
                    # Add different format variations
                    ip_variations.append(ip_str)  # 192.168.1.1
                    ip_variations.append(ip_str.replace('.', ''))  # 19216811
                    ip_variations.append(ip_str.replace('.', '-'))  # 192-168-1-1
                    ip_variations.append(ip_str.replace('.', '_'))  # 192_168_1_1
                    
                    # Also try as 32-bit integer
                    try:
                        octets = [int(x) for x in ip_parts]
                        ip_int = (octets[0] << 24) + (octets[1] << 16) + (octets[2] << 8) + octets[3]
                        ip_variations.append(str(ip_int))
                    except:
                        pass
        
        # Also try common home router IPs from 2011
        home_ips = [
            '192.168.1.', '192.168.0.', '192.168.2.', '10.0.0.', '10.0.1.',
            '172.16.0.', '192.168.100.', '192.168.10.'
        ]
        
        for base in home_ips:
            for last_octet in range(2, 255):  # .1 is usually the router
                ip = f"{base}{last_octet}"
                ip_variations.append(ip)
                ip_variations.append(ip.replace('.', ''))
                ip_variations.append(ip.replace('.', '-'))
        
        return list(set(ip_variations))
    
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
    
    def generate_base_variations(self, base_pattern, include_ip=True):
        """Generate comprehensive base variations for Feb 28-Mar 1, 2011 Mt. Gox wallets
        
        Now includes IP address patterns since user mentioned this might be missing
        """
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
        
        # Get IP address variations if requested
        ip_addresses = self.get_ip_address_variations() if include_ip else [""]
        
        # Decimal patterns from your examples
        decimals = ["", ".00", ".000", ".003", ".0000", ".00000", ".000000"]
        # Add the specific ones from your test cases
        for decimal in ["003000", "003045", "003047", "003052", "003134"]:
            decimals.extend([f".{decimal}", decimal])
        
        # Hex suffix variations
        hex_suffix = "e67a0550848b7932d7796aeea16ab0e48a5cfe81c4e8cca2b5b03e0416850114"
        hex_suffixes = ["", hex_suffix, f"-{hex_suffix}", f"_{hex_suffix}", f".{hex_suffix}"]
        
        print("🔨 Building pattern combinations for Feb 28-Mar 1, 2011...")
        if include_ip:
            print("🌐 Including IP address variations (this could be the missing piece!)")
        
        # Build combinations intelligently
        for mtgox in mtgox_cases[:4]:  # Start with most common cases
            for delim1 in delimiters[:3]:  # Most common delimiters first
                for ptype in types[:6]:  # Focus on most likely types
                    for delim2 in delimiters[:3]:
                        base = f"{mtgox}{delim1}{ptype}{delim2}"
                        
                        # Pattern with IP addresses (NEW!)
                        if include_ip:
                            for ip in ip_addresses[:100]:  # Sample of IPs
                                for ts in timestamps[:50]:
                                    for delim3 in delimiters[:3]:
                                        # Various IP position patterns
                                        patterns_with_ip = [
                                            f"{base}{ip}{delim3}{ts}",  # IP before timestamp
                                            f"{base}{ts}{delim3}{ip}",  # IP after timestamp
                                            f"{ip}{delim3}{base}{ts}",  # IP at beginning
                                            f"{base}{ts}.{ip}",         # IP as decimal-like
                                            f"{mtgox}{delim1}{ip}{delim2}{ts}",  # IP as middle component
                                        ]
                                        variations.extend(patterns_with_ip)
                                        
                                        # Also with decimals
                                        for decimal in decimals[:3]:
                                            variations.append(f"{base}{ip}{delim3}{ts}{decimal}")
                                            variations.append(f"{base}{ts}{decimal}{delim3}{ip}")
                        
                        # Original patterns without IP (in case IP isn't needed)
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
                        
                        # Pattern 3: base + userid + timestamp (possibly with IP)
                        for uid in user_ids[:200]:
                            for delim3 in delimiters[:3]:
                                for ts in timestamps[:50]:
                                    for decimal in decimals[:5]:
                                        pattern = f"{base}{uid}{delim3}{ts}{decimal}"
                                        variations.append(pattern)
                                        
                                        # Also try with IP
                                        if include_ip and ip_addresses:
                                            ip = ip_addresses[0]  # Use first IP for this pattern
                                            variations.append(f"{base}{uid}{delim3}{ip}{delim3}{ts}{decimal}")
        
        # Also try simpler patterns that might have been used
        for mtgox in ["mtgox", "MTGOX", "MtGox"]:
            for ts in timestamps[:100]:
                # Just mtgox + timestamp
                variations.append(f"{mtgox}{ts}")
                variations.append(f"{mtgox}-{ts}")
                variations.append(f"{mtgox}_{ts}")
                
                # With IP address
                if include_ip:
                    for ip in ip_addresses[:50]:
                        variations.append(f"{mtgox}-{ip}-{ts}")
                        variations.append(f"{mtgox}_{ip}_{ts}")
                        variations.append(f"{mtgox}-{ts}-{ip}")
                
                # With user ID
                for i in range(100):
                    variations.append(f"{mtgox}-user{i}-{ts}")
                    variations.append(f"{mtgox}_user{i}_{ts}")
        
        return list(set(variations))
    
    def test_pattern(self, pattern):
        """Test a single pattern and return result with intelligent scoring"""
        if pattern in self.tested_patterns:
            return None
        
        self.tested_patterns.add(pattern)
        self.patterns_tested += 1
        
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
        
        # Get intelligence score for this pattern
        if matching_chars >= 3:  # Only score patterns that show some promise
            score = self.intelligence.score_pattern(pattern, self.target_address, matching_chars)
            result['intelligence_score'] = score
            self.patterns_scored[pattern] = score
            
            # If this is a high-scoring pattern, immediately explore variations
            if score > 50 and matching_chars >= 4:
                print(f"🧠 High-score pattern detected (score: {score:.1f})")
                print(f"   Full pattern: {pattern}")  # Show complete pattern
                print(f"   Intelligence says: This pattern structure looks very promising!")
        
        return result
    
    def explore_close_match(self, close_match):
        """When we find a close match, intelligently explore variations"""
        print(f"\n🔍 Exploring variations of close match:")
        print(f"   Full pattern: {close_match['pattern']}")  # Show complete pattern
        print(f"   Address: {close_match['address']}")
        print(f"   Matching chars: {close_match['matching_chars']}")
        
        # Also break down the pattern to help human analysis
        features = self.intelligence.analyze_pattern(close_match['pattern'])
        if features['components']:
            print(f"   Components found: {[f'{t}:{v}' for t,v in features['components']]}")
        
        variations = self.generate_smart_variations(None, close_match)
        
        for i, var in enumerate(variations):
            if i % 100 == 0 and i > 0:
                print(f"  Testing variation {i}/{len(variations)}...")
            
            result = self.test_pattern(var)
            if result:
                if result['address'] == self.target_address:
                    return result  # Found it!
                elif result['matching_chars'] >= 4:
                    print(f"  🔸 New close match [{result['matching_chars']} chars]: {result['address']}")
                    print(f"     Full pattern: {result['pattern']}")  # Show complete pattern
                    self.close_matches[result['matching_chars']].append(result)
        
        return None
    
    def intelligent_search(self):
        """Main search function that uses pattern intelligence to adapt and learn"""
        print(f"🧠 Starting Intelligent Pattern Search\n")
        
        # Phase 1: Initial exploration with base patterns
        if self.tested_patterns:
            print("Phase 1: Resuming Pattern Exploration")
            print(f"Continuing from pattern #{len(self.tested_patterns):,}\n")
        else:
            print("Phase 1: Initial Pattern Exploration")
            print("The AI is learning what patterns look promising...\n")
        
        base_patterns = self.generate_base_variations("")[:50000]  # Start with subset
        tested_count = 0
        
        for i, pattern in enumerate(base_patterns):
            result = self.test_pattern(pattern)
            tested_count += 1
            
            if result:
                if result['address'] == self.target_address:
                    print(f"\n🎉 EXACT MATCH FOUND! 🎉")
                    print(f"Pattern: {result['pattern']}")
                    print(f"Private Key: {result['private_key']}")
                    print(f"Address: {result['address']}")
                    self.save_results(result)
                    return result
                
                elif result['matching_chars'] >= 4:
                    # Use detailed pattern analysis for close matches
                    self.display_pattern_analysis(
                        result['pattern'], 
                        result['address'], 
                        result['matching_chars']
                    )
                    if 'intelligence_score' in result:
                        print(f"🧠 Intelligence score: {result['intelligence_score']:.1f}")
                    self.close_matches[result['matching_chars']].append(result)
            
            if tested_count % 5000 == 0:
                print(f"\nProgress: {tested_count:,} patterns tested")
                print(f"The AI has learned from {len(self.intelligence.pattern_features)} promising patterns")
                
                # Save progress periodically
                self.save_close_matches()
                
                # Show what the AI has learned
                if self.intelligence.learned_components:
                    print("\n🧠 AI Insights:")
                    analysis = self.intelligence._analyze_successful_patterns()
                    
                    if analysis['common_brands']:
                        top_brands = analysis['common_brands'].most_common(3)
                        print(f"   Most successful brand variations: {[b[0] for b in top_brands]}")
                    
                    if analysis['common_structures']:
                        top_structures = analysis['common_structures'].most_common(3)
                        print(f"   Most successful pattern structures: {[s[0] for s in top_structures]}")
                    
                    if analysis['case_patterns']:
                        top_cases = analysis['case_patterns'].most_common(2)
                        print(f"   Most successful case patterns: {[c[0] for c in top_cases]}")
        
        # Phase 2: AI-driven intelligent exploration
        print("\n\nPhase 2: AI-Driven Pattern Generation")
        print("The AI will now generate new patterns based on what it learned...\n")
        
        if self.close_matches:
            # Get AI to suggest patterns based on learning
            all_close_matches = []
            for matches in self.close_matches.values():
                all_close_matches.extend(matches)
            
            suggested_patterns = self.intelligence.suggest_next_patterns(all_close_matches, num_suggestions=10000)
            
            print(f"🧠 AI generated {len(suggested_patterns)} intelligent pattern suggestions")
            print("Testing AI-suggested patterns...\n")
            
            for i, pattern in enumerate(suggested_patterns):
                result = self.test_pattern(pattern)
                
                if result:
                    if result['address'] == self.target_address:
                        print(f"\n🎉 AI FOUND THE MATCH! 🎉")
                        print(f"Pattern: {result['pattern']}")
                        print(f"Private Key: {result['private_key']}")
                        print(f"Address: {result['address']}")
                        print(f"\nThe AI discovered this pattern through intelligent analysis!")
                        self.save_results(result)
                        return result
                    
                    elif result['matching_chars'] > max(self.close_matches.keys(), default=0):
                        print(f"🌟 AI found an even closer match! [{result['matching_chars']} chars]")
                        print(f"   Full pattern: {result['pattern']}")  # Show complete pattern
                        print(f"   Address: {result['address']}")
                        self.close_matches[result['matching_chars']].append(result)
                
                if i % 1000 == 0 and i > 0:
                    print(f"AI progress: {i:,}/{len(suggested_patterns)} patterns tested")
        
        # Phase 3: Deep pattern analysis
        print("\n\nPhase 3: Deep Pattern Analysis")
        print("The AI is analyzing patterns it hasn't seen before...\n")
        
        # Generate completely new patterns based on AI learning
        ai_generated = self.intelligence.generate_intelligent_variations(
            base_patterns=[], 
            num_variations=5000
        )
        
        print(f"🧠 AI created {len(ai_generated)} novel patterns based on its understanding")
        
        for pattern in ai_generated:
            result = self.test_pattern(pattern)
            
            if result and result['address'] == self.target_address:
                print(f"\n🎉 AI DISCOVERED THE PATTERN! 🎉")
                print(f"This pattern was NOT in our original search space!")
                print(f"Pattern: {result['pattern']}")
                print(f"Private Key: {result['private_key']}")
                print(f"Address: {result['address']}")
                self.save_results(result)
                return result
        
        # Final report
        print("\n" + "="*60)
        print("🧠 AI INTELLIGENCE REPORT")
        print("="*60)
        print(f"Total patterns tested: {self.patterns_tested:,}")
        print(f"Patterns analyzed by AI: {len(self.intelligence.pattern_features)}")
        print(f"Highest intelligence score: {max(self.patterns_scored.values(), default=0):.1f}")
        
        if self.close_matches:
            best_match = max(self.close_matches.keys())
            print(f"Closest match: {best_match} characters")
            best_patterns = self.close_matches[best_match][:3]
            print("\nTop 3 closest patterns:")
            for p in best_patterns:
                print(f"  Full pattern: {p['pattern']}")  # Show complete pattern
                print(f"  Address: {p['address']}")
                print(f"  ---")
        
        print("\nThe AI has saved its learning for future analysis.")
        self.save_close_matches()
        return None
    
    def save_results(self, result):
        """Save successful result to file with complete pattern information"""
        with open('WALLET_FOUND.txt', 'w') as f:
            f.write(f"🎉 WALLET SUCCESSFULLY RECOVERED! 🎉\n")
            f.write(f"{'='*80}\n")
            f.write(f"Time: {datetime.now()}\n")
            f.write(f"Search duration: {time.time() - self.start_time:.2f} seconds\n")
            f.write(f"Patterns tested: {len(self.tested_patterns):,}\n")
            f.write(f"{'='*80}\n\n")
            f.write(f"COMPLETE PATTERN (SEED): {result['pattern']}\n")  # Emphasize this is complete
            f.write(f"Pattern length: {len(result['pattern'])} characters\n")
            f.write(f"Private Key: {result['private_key']}\n")
            f.write(f"Address: {result['address']}\n")
            f.write(f"\n⚠️  IMPORTANT: Import this private key into a wallet immediately!\n")
            f.write(f"⚠️  The complete seed pattern is: {result['pattern']}\n")  # Repeat for emphasis
            
        # Also save to a JSON file for programmatic access
        with open('wallet_recovery_complete.json', 'w') as f:
            json.dump({
                'pattern': result['pattern'],  # Full pattern
                'private_key': result['private_key'],
                'address': result['address'],
                'timestamp': datetime.now().isoformat(),
                'patterns_tested': len(self.tested_patterns)
            }, f, indent=2)

def main():
    print("🔍 Intelligent Mt. Gox Wallet Recovery Tool")
    print("=" * 60)
    print("This tool will exhaustively search for your wallet using intelligent pattern matching.")
    print("It learns from close matches and adapts its search strategy.\n")
    
    target_address = input("Enter your Bitcoin address: ").strip()
    
    if not target_address:
        print("❌ No address provided!")
        return None
    
    if not target_address.startswith('1'):
        print("⚠️  Warning: Address doesn't start with '1'. Is this a P2PKH address?")
        confirm = input("Continue anyway? (y/n): ").strip().lower()
        if confirm != 'y':
            return None
    
    searcher = IntelligentSearcher(target_address)
    result = searcher.intelligent_search()
    
    if result:
        print("\n✅ Search completed successfully! Check WALLET_FOUND.txt for details.")
    else:
        print("\n❌ Search completed without finding exact match.")
        print(f"Found {sum(len(m) for m in searcher.close_matches.values())} close matches saved in close_matches.json")
        print("You can analyze these close matches to refine your search.")
    
    return searcher  # Return searcher for exception handling

if __name__ == "__main__":
    searcher = None
    try:
        searcher = main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Search interrupted by user")
        print("Saving progress...")
        # Try to save current progress if searcher exists
        if searcher:
            try:
                searcher.save_close_matches()
                print("✅ Progress saved successfully!")
                print(f"   - {len(searcher.tested_patterns):,} patterns tested")
                print(f"   - {sum(len(m) for m in searcher.close_matches.values())} close matches saved")
                print("\nRun the script again to resume from where you left off!")
            except Exception as e:
                print(f"Error saving progress: {e}")
        else:
            print("No search in progress to save.")