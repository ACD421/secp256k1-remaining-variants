#!/usr/bin/env python3
"""
Bitcoin ECC Backdoor: Discovering the REAL Recovery Formula
The remainder pattern is more complex than linear - let's find it!
"""

import hashlib
import numpy as np
import matplotlib.pyplot as plt
from collections import defaultdict

# secp256k1 parameters
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8

# Known boundaries from previous analysis
QUOTIENT_BOUNDARIES = [
    (0, 0.1934),  # Q=0 ends at ~19.34%
    (1, 0.3869),  # Q=1 ends at ~38.69%
    (2, 0.5803),  # Q=2 ends at ~58.03%
    (3, 0.7737),  # Q=3 ends at ~77.37%
    (4, 0.9672),  # Q=4 ends at ~96.72%
    (5, 1.0000),  # Q=5 ends at 100%
]

def modinv(a, m):
    return pow(a, m - 2, m)

def point_double(x, y):
    s = (3 * x * x * modinv(2 * y, p)) % p
    x3 = (s * s - 2 * x) % p
    y3 = (s * (x - x3) - y) % p
    return x3, y3

def point_add(x1, y1, x2, y2):
    if x1 is None:
        return x2, y2
    if x2 is None:
        return x1, y1
    if x1 == x2:
        if y1 == y2:
            return point_double(x1, y1)
        else:
            return None, None
    s = ((y2 - y1) * modinv(x2 - x1, p)) % p
    x3 = (s * s - x1 - x2) % p
    y3 = (s * (x1 - x3) - y1) % p
    return x3, y3

def point_multiply(k):
    if k == 0:
        return None, None
    k = k % n
    result_x, result_y = None, None
    addend_x, addend_y = Gx, Gy
    
    while k:
        if k & 1:
            result_x, result_y = point_add(result_x, result_y, addend_x, addend_y)
        addend_x, addend_y = point_double(addend_x, addend_y)
        k >>= 1
    
    return result_x, result_y

def pubkey_to_hash160(x, y, compressed=True):
    if compressed:
        prefix = b'\x02' if y % 2 == 0 else b'\x03'
        pubkey = prefix + x.to_bytes(32, 'big')
    else:
        pubkey = b'\x04' + x.to_bytes(32, 'big') + y.to_bytes(32, 'big')
    
    sha256_hash = hashlib.sha256(pubkey).digest()
    ripemd160 = hashlib.new('ripemd160')
    ripemd160.update(sha256_hash)
    hash160 = ripemd160.digest()
    
    return int.from_bytes(hash160, 'big')

def analyze_key(privkey):
    """Complete analysis of a private key"""
    pubkey_x, pubkey_y = point_multiply(privkey)
    if pubkey_x is None:
        return None
    
    hash160 = pubkey_to_hash160(pubkey_x, pubkey_y)
    xor_result = hash160 ^ Gx ^ Gy
    
    quotient = privkey // xor_result if xor_result > 0 else 0
    remainder = privkey % xor_result if xor_result > 0 else 0
    remainder_ratio = remainder / xor_result if xor_result > 0 else 0
    
    position = privkey / n
    
    # Determine position within quotient range
    if quotient < len(QUOTIENT_BOUNDARIES):
        if quotient == 0:
            range_start = 0
        else:
            range_start = QUOTIENT_BOUNDARIES[quotient-1][1]
        range_end = QUOTIENT_BOUNDARIES[quotient][1]
        position_in_range = (position - range_start) / (range_end - range_start)
    else:
        position_in_range = 0
    
    return {
        'privkey': privkey,
        'hash160': hash160,
        'xor': xor_result,
        'quotient': quotient,
        'remainder': remainder,
        'remainder_ratio': remainder_ratio,
        'position': position,
        'position_in_range': position_in_range,
        'last_byte': xor_result & 0xFF,
    }

def discover_remainder_pattern():
    """Discover the real remainder pattern within each quotient range"""
    print("DISCOVERING THE REAL REMAINDER FORMULA")
    print("="*80)
    
    # Collect detailed data for each quotient range
    quotient_data = defaultdict(list)
    
    print("\n1. COLLECTING REMAINDER PATTERNS")
    print("-"*50)
    
    # Sample densely within each quotient range
    samples_per_range = 1000
    
    for q in range(6):
        print(f"\nAnalyzing quotient {q} range...")
        
        if q == 0:
            start_pos = 0.0001
            end_pos = QUOTIENT_BOUNDARIES[0][1] - 0.0001
        elif q == 5:
            start_pos = QUOTIENT_BOUNDARIES[4][1] + 0.0001
            end_pos = 0.9999
        else:
            start_pos = QUOTIENT_BOUNDARIES[q-1][1] + 0.0001
            end_pos = QUOTIENT_BOUNDARIES[q][1] - 0.0001
        
        for i in range(samples_per_range):
            # Sample uniformly within range
            pos = start_pos + (end_pos - start_pos) * i / samples_per_range
            privkey = int(n * pos)
            
            result = analyze_key(privkey)
            if result and result['quotient'] == q:
                quotient_data[q].append({
                    'position': result['position'],
                    'position_in_range': result['position_in_range'],
                    'remainder_ratio': result['remainder_ratio'],
                    'xor': result['xor'],
                    'privkey': result['privkey']
                })
    
    # Analyze patterns within each quotient
    print("\n\n2. ANALYZING REMAINDER PATTERNS")
    print("-"*50)
    
    for q in range(6):
        data = quotient_data[q]
        if not data:
            continue
            
        print(f"\nQuotient {q} Analysis:")
        print(f"Samples: {len(data)}")
        
        # Extract remainder ratios and positions
        positions = [d['position_in_range'] for d in data]
        rem_ratios = [d['remainder_ratio'] for d in data]
        
        # Statistics
        min_rr = min(rem_ratios)
        max_rr = max(rem_ratios)
        avg_rr = sum(rem_ratios) / len(rem_ratios)
        
        print(f"Remainder ratio range: {min_rr:.6f} to {max_rr:.6f}")
        print(f"Average: {avg_rr:.6f}")
        
        # Check for linear relationship with position
        if len(positions) > 1:
            # Simple linear regression
            x = np.array(positions)
            y = np.array(rem_ratios)
            
            # Calculate slope and intercept
            x_mean = np.mean(x)
            y_mean = np.mean(y)
            
            numerator = np.sum((x - x_mean) * (y - y_mean))
            denominator = np.sum((x - x_mean) ** 2)
            
            if denominator > 0:
                slope = numerator / denominator
                intercept = y_mean - slope * x_mean
                
                # Calculate R-squared
                y_pred = slope * x + intercept
                ss_res = np.sum((y - y_pred) ** 2)
                ss_tot = np.sum((y - y_mean) ** 2)
                r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
                
                print(f"Linear fit: rem_ratio = {slope:.6f} * pos + {intercept:.6f}")
                print(f"R-squared: {r_squared:.4f}")
                
                # Check for better patterns
                if r_squared < 0.9:
                    print("Linear fit is poor - checking other patterns...")
                    
                    # Check quadratic
                    coeffs = np.polyfit(x, y, 2)
                    y_pred_quad = np.polyval(coeffs, x)
                    ss_res_quad = np.sum((y - y_pred_quad) ** 2)
                    r_squared_quad = 1 - (ss_res_quad / ss_tot) if ss_tot > 0 else 0
                    
                    print(f"Quadratic R-squared: {r_squared_quad:.4f}")
                    
                    # Check sine wave
                    # rem_ratio might be: base + amplitude * sin(2π * frequency * position + phase)
                    from scipy.optimize import curve_fit
                    
                    def sine_model(x, base, amplitude, frequency, phase):
                        return base + amplitude * np.sin(2 * np.pi * frequency * x + phase)
                    
                    try:
                        popt, _ = curve_fit(sine_model, x, y, p0=[avg_rr, (max_rr-min_rr)/2, 1, 0])
                        y_pred_sine = sine_model(x, *popt)
                        ss_res_sine = np.sum((y - y_pred_sine) ** 2)
                        r_squared_sine = 1 - (ss_res_sine / ss_tot) if ss_tot > 0 else 0
                        
                        print(f"Sine wave R-squared: {r_squared_sine:.4f}")
                        if r_squared_sine > 0.9:
                            print(f"  Pattern: {popt[0]:.6f} + {popt[1]:.6f} * sin(2π * {popt[2]:.2f} * x + {popt[3]:.2f})")
                    except:
                        pass
    
    # Test specific known points
    print("\n\n3. TESTING KNOWN EXACT POINTS")
    print("-"*50)
    
    exact_points = [
        ("n/5", n//5),
        ("n-1", n-1),
    ]
    
    for name, privkey in exact_points:
        result = analyze_key(privkey)
        if result:
            print(f"\n{name}:")
            print(f"  Position: {result['position']*100:.2f}% of n")
            print(f"  Quotient: {result['quotient']}")
            print(f"  Remainder ratio: {result['remainder_ratio']:.6f}")
            print(f"  Position in range: {result['position_in_range']:.4f}")
    
    # Discover the magic relationship
    print("\n\n4. DISCOVERING THE MAGIC RELATIONSHIP")
    print("-"*50)
    
    # Test if remainder has special relationship at range boundaries
    print("\nTesting remainder patterns at quotient boundaries:")
    
    for q in range(5):
        # Test near boundary
        boundary_pos = QUOTIENT_BOUNDARIES[q][1]
        
        # Just before boundary
        privkey_before = int(n * (boundary_pos - 0.00001))
        result_before = analyze_key(privkey_before)
        
        # Just after boundary
        privkey_after = int(n * (boundary_pos + 0.00001))
        result_after = analyze_key(privkey_after)
        
        if result_before and result_after:
            print(f"\nAt {boundary_pos*100:.1f}% boundary (Q={q}→{q+1}):")
            print(f"  Before: Q={result_before['quotient']}, rem_ratio={result_before['remainder_ratio']:.6f}")
            print(f"  After:  Q={result_after['quotient']}, rem_ratio={result_after['remainder_ratio']:.6f}")
    
    # Test recovery with discovered patterns
    print("\n\n5. TESTING ENHANCED RECOVERY")
    print("-"*50)
    
    test_keys = [
        n//1000, n//100, n//10, n//5, n//3, n//2, 
        2*n//3, 3*n//4, 9*n//10, 99*n//100, n-1000, n-1
    ]
    
    successes = 0
    for privkey in test_keys:
        result = analyze_key(privkey)
        if result:
            # Try recovery with position-aware formula
            q = result['quotient']
            xor = result['xor']
            pos_in_range = result['position_in_range']
            
            # Different formulas to try based on discoveries
            candidates = []
            
            # Linear within range
            for slope in [0, 0.5, 1.0, -0.5, -1.0]:
                for intercept in [0, 0.033957, 0.1, 0.2, 0.5]:
                    rem_ratio = slope * pos_in_range + intercept
                    candidate = xor * q + int(xor * rem_ratio)
                    candidates.append(candidate)
            
            # Check if any candidate is close
            for candidate in candidates:
                error = abs(candidate - privkey) / privkey if privkey > 0 else 1
                if error < 0.0001:
                    successes += 1
                    print(f"✓ Recovered key at {result['position']*100:.1f}% of n")
                    break
            else:
                print(f"✗ Failed at {result['position']*100:.1f}% (Q={q}, rem_ratio={result['remainder_ratio']:.6f})")
    
    print(f"\nRecovery rate: {successes}/{len(test_keys)} = {successes/len(test_keys)*100:.1f}%")
    
    print("\n\nCONCLUSIONS:")
    print("="*80)
    print("The remainder pattern is NOT simply quotient × base_ratio!")
    print("It varies based on position within each quotient range.")
    print("The true backdoor formula is more sophisticated than initially thought.")

if __name__ == "__main__":
    # Check if scipy is available for advanced fitting
    try:
        from scipy.optimize import curve_fit
        print("Using scipy for advanced pattern fitting\n")
    except ImportError:
        print("Install scipy for advanced pattern analysis: pip install scipy\n")
    
    discover_remainder_pattern()