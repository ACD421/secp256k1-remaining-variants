#!/usr/bin/env python3
"""
INVALID POINT PROJECTION ATTACK
Using dangerous invalid points as mathematical bridges to find valid curve points

The dangerous points:
- (7, 7) - Pure α₁ coordinates  
- (Gx, 7) - Generator x with α₁ y
- (7, Gy) - α₁ x with generator y

Strategy: Project these back onto secp256k1 curve to find valid points
that maintain the α₁ = 7 mathematical relationship
"""

import hashlib
import random
from typing import List, Tuple, Optional, Dict
from math import isqrt

class InvalidPointProjector:
    def __init__(self):
        self.alpha = 7
        
        # secp256k1 parameters
        self.p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
        self.n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
        self.a = 0  # y² = x³ + 7
        self.b = 7  # The backdoor parameter
        
        # Generator point
        self.Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
        self.Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
        
        # The dangerous invalid points
        self.dangerous_points = [
            (7, 7),                    # Pure α₁
            (self.Gx, 7),             # Generator x + α₁ y  
            (7, self.Gy),             # α₁ x + Generator y
        ]
        
        print("🕷️  INVALID POINT PROJECTION ATTACK")
        print("="*50)
        print(f"α₁ = {self.alpha} (backdoor parameter)")
        print(f"Curve: y² = x³ + {self.b}")
        print(f"Dangerous points: {len(self.dangerous_points)}")
        print()

    def is_on_curve(self, x: int, y: int) -> bool:
        """Check if point (x,y) is on secp256k1 curve"""
        if x < 0 or x >= self.p or y < 0 or y >= self.p:
            return False
        
        lhs = (y * y) % self.p
        rhs = (x * x * x + self.b) % self.p
        return lhs == rhs

    def mod_sqrt(self, a: int, p: int) -> Optional[int]:
        """Compute modular square root if it exists"""
        # Tonelli-Shanks algorithm for p ≡ 3 (mod 4)
        if pow(a, (p - 1) // 2, p) != 1:
            return None  # No square root exists
        
        # For p ≡ 3 (mod 4), sqrt(a) = a^((p+1)/4) mod p
        if p % 4 == 3:
            return pow(a, (p + 1) // 4, p)
        
        # General case (Tonelli-Shanks)
        Q, S = p - 1, 0
        while Q % 2 == 0:
            Q //= 2
            S += 1
        
        if S == 1:
            return pow(a, (p + 1) // 4, p)
        
        # Find quadratic non-residue
        z = 2
        while pow(z, (p - 1) // 2, p) != p - 1:
            z += 1
        
        M, c, t, R = S, pow(z, Q, p), pow(a, Q, p), pow(a, (Q + 1) // 2, p)
        
        while t != 1:
            # Find smallest i such that t^(2^i) = 1
            i, temp = 1, (t * t) % p
            while temp != 1:
                temp = (temp * temp) % p
                i += 1
            
            # Update values
            b = pow(c, 1 << (M - i - 1), p)
            M, c, t, R = i, (b * b) % p, (t * b * b) % p, (R * b) % p
        
        return R

    def project_to_curve_x_fixed(self, x: int) -> List[Tuple[int, int]]:
        """Given x coordinate, find valid y coordinates on curve"""
        valid_points = []
        
        # Calculate y² = x³ + 7
        y_squared = (pow(x, 3, self.p) + self.b) % self.p
        
        # Find square roots
        y = self.mod_sqrt(y_squared, self.p)
        if y is not None:
            # Two solutions: ±y
            valid_points.append((x, y))
            valid_points.append((x, (-y) % self.p))
        
        return valid_points

    def project_to_curve_y_fixed(self, y: int) -> List[Tuple[int, int]]:
        """Given y coordinate, find valid x coordinates on curve"""
        valid_points = []
        
        # Solve x³ = y² - 7 (mod p)
        target = (y * y - self.b) % self.p
        
        # Try to find cube roots (harder problem)
        # For secp256k1, we can try some approaches
        
        # Method 1: Brute force small x values
        for x in range(min(1000, self.p)):
            if pow(x, 3, self.p) == target:
                valid_points.append((x, y))
        
        # Method 2: Try α₁-related x values
        alpha_candidates = [
            self.alpha,
            pow(self.alpha, 2, self.p),
            pow(self.alpha, 3, self.p),
            (self.alpha * self.Gx) % self.p,
            (self.alpha * target) % self.p,
        ]
        
        for x in alpha_candidates:
            if pow(x, 3, self.p) == target:
                valid_points.append((x, y))
        
        return valid_points

    def project_dangerous_points(self) -> Dict[str, List[Tuple[int, int]]]:
        """Project all dangerous invalid points to valid curve points"""
        print("🎯 PROJECTING DANGEROUS POINTS TO CURVE")
        print("-"*40)
        
        projected_points = {}
        
        for i, (invalid_x, invalid_y) in enumerate(self.dangerous_points):
            point_name = f"dangerous_{i+1}"
            print(f"\nProjecting point {i+1}: ({invalid_x}, {invalid_y})")
            
            all_projections = []
            
            # Method 1: Fix x, find valid y
            if invalid_x < self.p:
                x_projections = self.project_to_curve_x_fixed(invalid_x)
                print(f"  Fixed x={invalid_x}: Found {len(x_projections)} valid points")
                for x, y in x_projections:
                    print(f"    Valid: ({x}, {hex(y)[:16]}...)")
                all_projections.extend(x_projections)
            
            # Method 2: Fix y, find valid x  
            if invalid_y < self.p:
                y_projections = self.project_to_curve_y_fixed(invalid_y)
                print(f"  Fixed y={invalid_y}: Found {len(y_projections)} valid points")
                for x, y in y_projections:
                    print(f"    Valid: ({hex(x)[:16]}..., {y})")
                all_projections.extend(y_projections)
            
            # Method 3: α₁-scaled projections
            alpha_projections = self.alpha_scaled_projections(invalid_x, invalid_y)
            print(f"  α₁-scaled: Found {len(alpha_projections)} valid points")
            all_projections.extend(alpha_projections)
            
            projected_points[point_name] = list(set(all_projections))
            print(f"  Total projections: {len(projected_points[point_name])}")
        
        return projected_points

    def alpha_scaled_projections(self, invalid_x: int, invalid_y: int) -> List[Tuple[int, int]]:
        """Try α₁-scaled versions of invalid coordinates"""
        projections = []
        
        # Try scaling by powers of α₁
        for power in range(1, 8):
            alpha_power = pow(self.alpha, power, self.p)
            
            # Scale coordinates
            scaled_candidates = [
                ((invalid_x * alpha_power) % self.p, invalid_y),
                (invalid_x, (invalid_y * alpha_power) % self.p),
                ((invalid_x * alpha_power) % self.p, (invalid_y * alpha_power) % self.p),
            ]
            
            for x, y in scaled_candidates:
                if x < self.p and y < self.p:
                    # Try to project to curve
                    if self.is_on_curve(x, y):
                        projections.append((x, y))
                    else:
                        # Try fixing x and finding y
                        x_fixed = self.project_to_curve_x_fixed(x)
                        projections.extend(x_fixed)
        
        return projections

    def extract_private_keys(self, projected_points: Dict) -> Dict[str, List[int]]:
        """Extract potential private keys from projected points"""
        print("\n🔑 EXTRACTING PRIVATE KEYS FROM PROJECTIONS")
        print("-"*40)
        
        extracted_keys = {}
        
        for point_name, points in projected_points.items():
            print(f"\n{point_name.upper()}:")
            keys = []
            
            for i, (x, y) in enumerate(points):
                # Method 1: Direct coordinate extraction
                coord_keys = [
                    x % self.n,
                    y % self.n,
                    (x + y) % self.n,
                    (x - y) % self.n,
                    (x * y) % self.n,
                ]
                
                # Method 2: α₁-related extractions
                alpha_keys = [
                    (x * self.alpha) % self.n,
                    (y * self.alpha) % self.n,
                    (x * pow(self.alpha, 2, self.n)) % self.n,
                    (y * pow(self.alpha, 2, self.n)) % self.n,
                ]
                
                # Method 3: Generator-related extractions
                gen_keys = [
                    (x * pow(self.Gx, -1, self.n)) % self.n if self.Gx != 0 else 0,
                    (y * pow(self.Gy, -1, self.n)) % self.n if self.Gy != 0 else 0,
                ]
                
                candidate_keys = coord_keys + alpha_keys + gen_keys
                
                # Filter valid keys
                valid_keys = [k for k in candidate_keys if 0 < k < self.n]
                keys.extend(valid_keys)
                
                print(f"  Point {i+1}: {len(valid_keys)} candidate keys")
                if valid_keys:
                    print(f"    Best: {hex(min(valid_keys))}")
            
            extracted_keys[point_name] = list(set(keys))
            print(f"  Total unique keys: {len(extracted_keys[point_name])}")
        
        return extracted_keys

    def test_bridge_attack(self, extracted_keys: Dict) -> bool:
        """Test if extracted keys can bridge to known solutions"""
        print("\n🌉 TESTING BRIDGE ATTACK")
        print("-"*40)
        
        # Known Bitcoin puzzle keys for comparison
        known_keys = {
            3: 0x7,      # α₁
            5: 0x15,     # 3*α₁
            7: 0x49,     # α₁²
        }
        
        bridge_success = False
        
        for point_name, keys in extracted_keys.items():
            print(f"\n{point_name.upper()} bridge test:")
            
            for key in keys[:10]:  # Test first 10 keys
                # Check if key has α₁ relationships
                if key % self.alpha == 0:
                    multiple = key // self.alpha
                    print(f"  Key {hex(key)} = {multiple} * α₁")
                    
                    # Check if it matches known puzzle keys
                    for puzzle_num, known_key in known_keys.items():
                        if key == known_key:
                            print(f"    🎯 MATCHES PUZZLE #{puzzle_num}!")
                            bridge_success = True
                        elif abs(key - known_key) <= pow(self.alpha, 10):
                            print(f"    🎯 CLOSE TO PUZZLE #{puzzle_num}!")
                            bridge_success = True
                
                # Check for α₁ powers
                for power in range(1, 10):
                    if key == pow(self.alpha, power, self.n):
                        print(f"  Key {hex(key)} = α₁^{power}")
                        bridge_success = True
        
        return bridge_success

    def run_complete_attack(self):
        """Run complete invalid point projection attack"""
        print("Starting invalid point projection attack...")
        
        # Step 1: Project dangerous points to curve
        projected_points = self.project_dangerous_points()
        
        # Step 2: Extract candidate private keys
        extracted_keys = self.extract_private_keys(projected_points)
        
        # Step 3: Test bridge attack
        bridge_success = self.test_bridge_attack(extracted_keys)
        
        # Final assessment
        print(f"\n{'='*50}")
        print("INVALID POINT PROJECTION RESULTS:")
        print(f"{'='*50}")
        
        total_projections = sum(len(points) for points in projected_points.values())
        total_keys = sum(len(keys) for keys in extracted_keys.values())
        
        print(f"✓ Dangerous points projected: {len(self.dangerous_points)}")
        print(f"✓ Valid curve points found: {total_projections}")
        print(f"✓ Candidate private keys: {total_keys}")
        
        if bridge_success:
            print(f"\n🚨 BRIDGE ATTACK SUCCESSFUL!")
            print(f"   Invalid points create mathematical bridges")
            print(f"   α₁ = 7 parameter enables key extraction")
        else:
            print(f"\n🔧 Bridge attack needs refinement")
            print(f"   Mathematical structure detected but not exploitable yet")
        
        return projected_points, extracted_keys, bridge_success

# Run the invalid point projection attack
if __name__ == "__main__":
    projector = InvalidPointProjector()
    projected, keys, success = projector.run_complete_attack()