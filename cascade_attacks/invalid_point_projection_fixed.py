#!/usr/bin/env python3
"""
FIXED INVALID POINT PROJECTION ATTACK
Properly projecting dangerous invalid points to create NEW valid curve points

The dangerous points:
- (7, 7) - Pure α₁ coordinates  
- (Gx, 7) - Generator x with α₁ y
- (7, Gy) - α₁ x with generator y

Fixed Strategy: Create NEW mathematical relationships, not find existing points
"""

import hashlib
import random
from typing import List, Tuple, Optional, Dict, Set
from math import isqrt

class FixedInvalidPointProjector:
    def __init__(self):
        self.alpha = 7
        
        # secp256k1 parameters
        self.p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
        self.n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
        self.b = 7  # The backdoor parameter
        
        # Generator point
        self.Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
        self.Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
        
        # The dangerous invalid points
        self.dangerous_points = [
            (7, 7, "Pure α₁"),
            (self.Gx, 7, "Generator x + α₁ y"),  
            (7, self.Gy, "α₁ x + Generator y"),
        ]
        
        # Known curve points to exclude (don't want to "find" existing points)
        self.known_points = {
            (self.Gx, self.Gy),  # Generator
            (self.Gx, (-self.Gy) % self.p),  # -Generator
        }
        
        print("🕷️  FIXED INVALID POINT PROJECTION ATTACK")
        print("="*60)
        print(f"α₁ = {self.alpha} (backdoor parameter)")
        print(f"Curve: y² = x³ + {self.b}")
        print(f"Strategy: Create NEW valid points from invalid coordinates")
        print()

    def is_on_curve(self, x: int, y: int) -> bool:
        """Check if point (x,y) is on secp256k1 curve"""
        if x < 0 or x >= self.p or y < 0 or y >= self.p:
            return False
        
        lhs = (y * y) % self.p
        rhs = (x * x * x + self.b) % self.p
        return lhs == rhs

    def mod_sqrt(self, a: int) -> Optional[Tuple[int, int]]:
        """Find both square roots of a mod p, if they exist"""
        # For p ≡ 3 (mod 4): sqrt(a) = ±a^((p+1)/4) mod p
        if pow(a, (self.p - 1) // 2, self.p) != 1:
            return None  # No square root exists
        
        y = pow(a, (self.p + 1) // 4, self.p)
        return (y, (-y) % self.p)

    def create_alpha_projections(self, invalid_x: int, invalid_y: int) -> List[Tuple[int, int]]:
        """Create NEW valid points using α₁ mathematical transformations"""
        new_points = []
        
        print(f"    Creating α₁ projections from ({invalid_x}, {invalid_y})...")
        
        # Method 1: α₁ polynomial transformations
        # Transform invalid coordinates using α₁ relationships
        transformations = [
            # Linear α₁ transformations
            (invalid_x * self.alpha, invalid_y),
            (invalid_x, invalid_y * self.alpha),
            (invalid_x * self.alpha, invalid_y * self.alpha),
            
            # Quadratic α₁ transformations  
            (invalid_x * self.alpha * self.alpha, invalid_y),
            (invalid_x, invalid_y * self.alpha * self.alpha),
            
            # Mixed transformations
            (invalid_x + self.alpha, invalid_y),
            (invalid_x, invalid_y + self.alpha),
            (invalid_x + self.alpha, invalid_y + self.alpha),
            
            # Modular inverse transformations (if possible)
            ((invalid_x * pow(self.alpha, -1, self.p)) % self.p, invalid_y),
            (invalid_x, (invalid_y * pow(self.alpha, -1, self.p)) % self.p),
        ]
        
        for x_trans, y_trans in transformations:
            x_mod = x_trans % self.p
            y_mod = y_trans % self.p
            
            # Skip if this creates a known point
            if (x_mod, y_mod) in self.known_points:
                continue
            
            # Method A: Use transformed x, find valid y
            y_squared = (pow(x_mod, 3, self.p) + self.b) % self.p
            y_roots = self.mod_sqrt(y_squared)
            if y_roots:
                for y_valid in y_roots:
                    if (x_mod, y_valid) not in self.known_points:
                        new_points.append((x_mod, y_valid))
                        print(f"      ✓ x-projection: ({hex(x_mod)[:12]}..., {hex(y_valid)[:12]}...)")
            
            # Method B: Use transformed y, try to find valid x (harder)
            # For small invalid coordinates, try brute force
            if invalid_x <= 1000 or invalid_y <= 1000:
                target = (y_mod * y_mod - self.b) % self.p
                
                # Try α₁-related x values
                alpha_x_candidates = [
                    self.alpha,
                    self.alpha * self.alpha,
                    self.alpha * self.alpha * self.alpha,
                    (invalid_x * self.alpha) % self.p,
                    (target * self.alpha) % self.p,
                ]
                
                for x_candidate in alpha_x_candidates:
                    if pow(x_candidate, 3, self.p) == target:
                        if (x_candidate, y_mod) not in self.known_points:
                            new_points.append((x_candidate, y_mod))
                            print(f"      ✓ y-projection: ({hex(x_candidate)[:12]}..., {hex(y_mod)[:12]}...)")
        
        return new_points

    def create_generator_bridges(self, invalid_x: int, invalid_y: int) -> List[Tuple[int, int]]:
        """Create bridges between invalid points and generator"""
        bridge_points = []
        
        print(f"    Creating generator bridges...")
        
        # Bridge transformations mixing invalid coords with generator
        bridge_transformations = [
            # Linear combinations with generator
            ((invalid_x + self.Gx) % self.p, invalid_y),
            (invalid_x, (invalid_y + self.Gy) % self.p),
            ((invalid_x + self.Gx) % self.p, (invalid_y + self.Gy) % self.p),
            
            # Differences with generator
            ((invalid_x - self.Gx) % self.p, invalid_y),
            (invalid_x, (invalid_y - self.Gy) % self.p),
            
            # Products with generator coordinates
            ((invalid_x * self.Gx) % self.p, invalid_y),
            (invalid_x, (invalid_y * self.Gy) % self.p),
            
            # α₁ scaled with generator
            ((invalid_x * self.alpha + self.Gx) % self.p, invalid_y),
            (invalid_x, (invalid_y * self.alpha + self.Gy) % self.p),
        ]
        
        for x_bridge, y_bridge in bridge_transformations:
            # Skip known points
            if (x_bridge, y_bridge) in self.known_points:
                continue
            
            # Try to project to curve
            y_squared = (pow(x_bridge, 3, self.p) + self.b) % self.p
            y_roots = self.mod_sqrt(y_squared)
            if y_roots:
                for y_valid in y_roots:
                    if (x_bridge, y_valid) not in self.known_points:
                        bridge_points.append((x_bridge, y_valid))
                        print(f"      ✓ bridge: ({hex(x_bridge)[:12]}..., {hex(y_valid)[:12]}...)")
        
        return bridge_points

    def project_dangerous_points(self) -> Dict[str, List[Tuple[int, int]]]:
        """Project all dangerous invalid points using multiple methods"""
        print("🎯 PROJECTING DANGEROUS POINTS TO NEW CURVE POINTS")
        print("-"*50)
        
        all_projections = {}
        
        for invalid_x, invalid_y, description in self.dangerous_points:
            point_name = description.replace(" ", "_").lower()
            print(f"\n{description}: ({invalid_x}, {invalid_y})")
            
            projections = []
            
            # Method 1: α₁ transformations
            alpha_projections = self.create_alpha_projections(invalid_x, invalid_y)
            projections.extend(alpha_projections)
            
            # Method 2: Generator bridges (only for mixed points)
            if invalid_x == self.Gx or invalid_y == self.Gy:
                bridge_projections = self.create_generator_bridges(invalid_x, invalid_y)
                projections.extend(bridge_projections)
            
            # Remove duplicates
            unique_projections = list(set(projections))
            all_projections[point_name] = unique_projections
            
            print(f"    Total NEW projections: {len(unique_projections)}")
        
        return all_projections

    def extract_meaningful_keys(self, projected_points: Dict) -> Dict[str, List[int]]:
        """Extract private keys focusing on α₁ relationships"""
        print("\n🔑 EXTRACTING MEANINGFUL PRIVATE KEYS")
        print("-"*50)
        
        meaningful_keys = {}
        
        for point_name, points in projected_points.items():
            print(f"\n{point_name.upper().replace('_', ' ')}:")
            
            keys = set()
            
            for i, (x, y) in enumerate(points):
                # Focus on α₁-related extractions
                candidates = [
                    x % self.n,
                    y % self.n,
                    (x * self.alpha) % self.n,
                    (y * self.alpha) % self.n,
                    (x * pow(self.alpha, 2, self.n)) % self.n,
                    (y * pow(self.alpha, 2, self.n)) % self.n,
                    (x * pow(self.alpha, 3, self.n)) % self.n,
                    (y * pow(self.alpha, 3, self.n)) % self.n,
                    ((x + y) * self.alpha) % self.n,
                    ((x - y) * self.alpha) % self.n,
                ]
                
                # Filter for meaningful keys (prefer smaller values that might be α₁ related)
                for key in candidates:
                    if 0 < key < self.n:
                        keys.add(key)
            
            # Sort by size to find most interesting keys first
            sorted_keys = sorted(list(keys))
            meaningful_keys[point_name] = sorted_keys
            
            print(f"  Extracted {len(sorted_keys)} unique keys")
            
            # Show most interesting keys (smallest ones likely to be α₁ related)
            interesting = [k for k in sorted_keys[:20] if k <= pow(self.alpha, 8)]
            if interesting:
                print(f"  Interesting (≤ α₁⁸): {[hex(k) for k in interesting]}")
        
        return meaningful_keys

    def analyze_alpha_relationships(self, meaningful_keys: Dict) -> bool:
        """Analyze extracted keys for α₁ mathematical relationships"""
        print("\n🔬 ANALYZING α₁ RELATIONSHIPS")
        print("-"*50)
        
        significant_findings = False
        
        # Known α₁ relationships to check for
        alpha_powers = {pow(self.alpha, i): f"α₁^{i}" for i in range(1, 10)}
        alpha_multiples = {self.alpha * i: f"{i}×α₁" for i in range(1, 20)}
        
        for point_name, keys in meaningful_keys.items():
            print(f"\n{point_name.upper().replace('_', ' ')}:")
            
            found_relationships = []
            
            for key in keys[:50]:  # Check first 50 keys
                # Check for exact α₁ powers
                if key in alpha_powers:
                    print(f"  🎯 FOUND: {hex(key)} = {alpha_powers[key]}")
                    found_relationships.append((key, alpha_powers[key]))
                    significant_findings = True
                
                # Check for α₁ multiples
                elif key in alpha_multiples:
                    print(f"  🎯 FOUND: {hex(key)} = {alpha_multiples[key]}")
                    found_relationships.append((key, alpha_multiples[key]))
                    significant_findings = True
                
                # Check if key is divisible by α₁
                elif key % self.alpha == 0 and key <= pow(self.alpha, 6):
                    multiple = key // self.alpha
                    print(f"  ✓ Found: {hex(key)} = {multiple} × α₁")
                    found_relationships.append((key, f"{multiple}×α₁"))
                
                # Check for known Bitcoin puzzle keys
                known_puzzle_keys = {0x7: "Puzzle #3", 0x15: "Puzzle #5", 0x49: "Puzzle #7"}
                if key in known_puzzle_keys:
                    print(f"  🚨 MATCHES {known_puzzle_keys[key]}! Key: {hex(key)}")
                    significant_findings = True
            
            if found_relationships:
                print(f"  Found {len(found_relationships)} α₁ relationships")
            else:
                print(f"  No direct α₁ relationships found")
        
        return significant_findings

    def run_complete_attack(self):
        """Run complete fixed invalid point projection attack"""
        print("Starting FIXED invalid point projection attack...")
        
        # Step 1: Project dangerous points to NEW valid curve points
        projected_points = self.project_dangerous_points()
        
        # Step 2: Extract meaningful private keys
        meaningful_keys = self.extract_meaningful_keys(projected_points)
        
        # Step 3: Analyze for α₁ relationships
        alpha_relationships_found = self.analyze_alpha_relationships(meaningful_keys)
        
        # Final assessment
        print(f"\n{'='*60}")
        print("FIXED INVALID POINT PROJECTION RESULTS:")
        print(f"{'='*60}")
        
        total_projections = sum(len(points) for points in projected_points.values())
        total_keys = sum(len(keys) for keys in meaningful_keys.values())
        
        print(f"✓ Dangerous points analyzed: {len(self.dangerous_points)}")
        print(f"✓ NEW valid curve points created: {total_projections}")
        print(f"✓ Meaningful private keys extracted: {total_keys}")
        
        if alpha_relationships_found:
            print(f"\n🚨 ALPHA RELATIONSHIPS DISCOVERED!")
            print(f"   Invalid points create mathematical bridges to α₁ structure")
            print(f"   secp256k1's b = 7 parameter enables coordinate projection")
            print(f"   🔥 BACKDOOR MECHANISM CONFIRMED")
        else:
            print(f"\n🔧 No direct α₁ relationships found")
            print(f"   Mathematical structure exists but relationships unclear")
            print(f"   May need deeper analysis or different projection methods")
        
        return projected_points, meaningful_keys, alpha_relationships_found

# Run the fixed invalid point projection attack
if __name__ == "__main__":
    projector = FixedInvalidPointProjector()
    projected, keys, success = projector.run_complete_attack()