#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
ECC Fractal/Dynamics Experiments (Toy Curves) — Safe Research Mode

This script performs structured experiments to explore:
  1) Finite-field polynomial iteration (Mandelbrot/Julia-style) — f(x) = x^2 + c mod p
  2) ECC orbits under λ, μ on a small j=0 curve E: y^2 = x^3 + 7 mod p
  3) Hensel lifting (p-adic flavor) for y^2 ≡ x^3 + 7 (mod p^k)
  4) "Dragon curve" heuristic mapping onto ECC point transforms (μ and negation)
  5) Mutual Information (MI) between simple ECC invariants and parity/orbit class

EXPLORES STRUCTURE, NOT ATTACK VECTORS.
"""

import math
import random
from collections import defaultdict, Counter
from statistics import mean, median
import itertools
import time

# ----------------------
# Finite field utilities
# ----------------------

def mod_inv(a, m):
    """Modular inverse using extended Euclid. a^{-1} mod m."""
    if a % m == 0:
        raise ZeroDivisionError("No inverse for 0 mod m")
    old_r, r = a % m, m
    old_s, s = 1, 0
    while r:
        q = old_r // r
        old_r, r = r, old_r - q*r
        old_s, s = s, old_s - q*s
    if old_r != 1:
        raise ValueError("Non-invertible element: {}".format(a))
    return old_s % m

def legendre_symbol(a, p):
    """Compute (a|p) — Legendre symbol; a^((p-1)/2) mod p."""
    return pow(a, (p-1)//2, p)

def mod_sqrt(a, p):
    """
    Tonelli-Shanks or simple cases for sqrt in F_p. Returns solutions or [] if none.
    """
    a %= p
    if a == 0:
        return [0]
    if p % 4 == 3:
        # sqrt = a^{(p+1)/4}
        r = pow(a, (p+1)//4, p)
        if (r*r) % p == a:
            if r == p-r:
                return [r]
            return [r, p-r]
        return []
    # Tonelli-Shanks (general)
    # Factor p-1 = q * 2^s with q odd
    s = 0
    q = p-1
    while q % 2 == 0:
        q >>= 1
        s += 1
    # Find z a non-residue
    z = 2
    while legendre_symbol(z, p) != p-1:
        z += 1
    m = s
    c = pow(z, q, p)
    t = pow(a, q, p)
    r = pow(a, (q+1)//2, p)
    while t != 1:
        # find the least i in [1..m) with t^{2^i} = 1
        i = 1
        temp = (t*t) % p
        while i < m and temp != 1:
            temp = (temp*temp) % p
            i += 1
        if i == m:
            return []
        b = pow(c, 1 << (m - i - 1), p)
        m = i
        c = (b*b) % p
        r = (r*b) % p
        t = (t*c) % p
    # Solutions ±r
    if r == p-r:
        return [r]
    return [r, p-r]

# ------------------------------------------
# ECC on toy j=0 curves: E: y^2 = x^3 + 7
# ------------------------------------------

class ToyCurve:
    """
    Simple ECC engine for small prime p, j=0 curve: y^2 = x^3 + 7 mod p
    Not constant-time; for research.
    """
    def __init__(self, p):
        self.p = p
        self.a = 0
        self.b = 7 % p
        self.O = (None, None)  # point at infinity sentinel

        if self.p <= 3:
            raise ValueError("p too small for ECC experiments")

    def is_on_curve(self, P):
        if P == self.O:
            return True
        x, y = P
        x %= self.p
        y %= self.p
        return (y*y - (x*x*x + self.b)) % self.p == 0

    def neg(self, P):
        if P == self.O:
            return self.O
        x, y = P
        return (x % self.p, (-y) % self.p)

    def add(self, P, Q):
        if P == self.O: return Q
        if Q == self.O: return P
        (x1, y1) = P
        (x2, y2) = Q
        p = self.p
        if x1 % p == x2 % p:
            if (y1 + y2) % p == 0:
                return self.O
            # doubling:
            lam = ((3 * x1 * x1) * mod_inv(2*y1, p)) % p
        else:
            lam = ((y2 - y1) * mod_inv((x2 - x1) % p, p)) % p
        x3 = (lam*lam - x1 - x2) % p
        y3 = (lam*(x1 - x3) - y1) % p
        return (x3, y3)

    def mul(self, k, P):
        if P == self.O or k == 0:
            return self.O
        if k < 0:
            return self.mul(-k, self.neg(P))
        R = self.O
        Q = P
        kk = k
        while kk > 0:
            if kk & 1:
                R = self.add(R, Q)
            Q = self.add(Q, Q)
            kk >>= 1
        return R

    def random_point(self):
        while True:
            x = random.randrange(1, self.p)
            rhs = (x*x*x + self.b) % self.p
            roots = mod_sqrt(rhs, self.p)
            if roots:
                return (x, roots[0])

# ---------------------
# Finite Field Dynamics
# ---------------------

def finite_field_mandelbrot(p, c_values, sample_points=2000):
    """
    Explore dynamics f(x) = x^2 + c mod p, classify x by attractor/cycle length.
    """
    results = {}
    for c in c_values:
        # sample random points to detect cycles
        cycles = []
        for _ in range(sample_points):
            x = random.randrange(0, p)
            seen = {}
            seq = []
            t = x
            step = 0
            while True:
                if t in seen:
                    idx = seen[t]
                    cyc_len = step - idx
                    cycles.append(cyc_len)
                    break
                seen[t] = step
                seq.append(t)
                t = (t*t + c) % p
                step += 1
        # summarize
        ccount = Counter(cycles)
        results[c] = {
            "distinct_cycle_lengths": sorted(list(set(cycles))),
            "cycle_hist": dict(ccount),
            "mean_cycle": float(mean(cycles)),
            "median_cycle": float(median(cycles)),
        }
    return results

# ---------------
# Hensel Lifting
# ---------------

def hensel_lift_y_on_curve(x, y_mod_p, p, k, b=7):
    """
    Attempt to lift y^2 = x^3 + 7 mod p^k from mod p solution.
    Given x mod p, and y ≡ y_mod_p (mod p) where y^2 = x^3+7 (mod p),
    produce y mod p^k via Hensel lifting (1D).
    """
    # We want y such that F(y) = y^2 - (x^3 + 7) ≡ 0 mod p^k
    # Start at y0 = y_mod_p
    mod = p
    y = y_mod_p % p
    rhs = (pow(x, 3, p) + b) % p
    if (y*y - rhs) % p != 0:
        return None
    # Lift iteratively
    for _ in range(1, k):
        mod *= p
        # Solve F(y_next) ≡ 0 mod p^m via y_next = y - F(y)/(2y) mod p^m (Newton step)
        F = (y*y - (pow(x,3,mod) + b)) % mod
        dF = (2*y) % mod
        if math.gcd(dF, mod) != 1:
            # singular case, simple approach fails. Return current y if consistent mod p^{m-1}.
            return y % mod
        t = (F * mod_inv(dF, mod)) % mod
        y = (y - t) % mod
    return y % mod

# -----------------------------------------
# Toy ECC Experiment: λ/μ orbits and parity
# -----------------------------------------

def toy_ecc_orbit_experiments():
    """
    Use a small prime p for j=0 curve. Build orbits under a chosen endomorphism-like mapping:
    For educational purposes, define φ(x,y) = (β x, y) where β^3 = 1 mod p, if such β exists.

    We cannot implement true GLV scalar λ mod n without exact n (group order), so we simulate λ-side
    as a structural placeholder: mapping by β on x is the coordinate analogue to φ_λ.
    μ-lane analogues: apply φ multiple times and index orbits mod 6 (synthetic).
    """
    # Choose moderate prime
    p = 131071  # 2^17 - 1 (smallish prime; good for fast experiments)
    curve = ToyCurve(p=p)

    # Find β: primitive cube root of unity mod p => β^3 = 1 (mod p), β != 1
    # If none exist, skip (only exists if 3 divides p-1).
    candidates = []
    for beta in range(2, p-1):
        if pow(beta, 3, p) == 1 and beta != 1:
            candidates.append(beta)
    if not candidates:
        print(f"[ECC] No primitive cube root of unity found in F_{p}. Skipping orbit λ/μ tests.")
        return
    beta = candidates[0]
    print(f"[ECC] Using β={beta} with β^3 ≡ 1 mod p.")

    def phi_lambda(P):
        if P == curve.O:
            return P
        x, y = P
        return ((beta * x) % p, y)

    # μ is a 6th root of unity in scalars for secp256k1; here we simulate a 6-step operator:
    # define psi(P) = φ(φ(P)) (just for 2-step) and also "negation layer" to simulate μ^3 = -1 feel.
    def phi_mu(P, i):
        # apply φ^i; at i=3 also flip y to simulate negation pairing
        R = P
        for k in range(i % 6):
            R = phi_lambda(R)
        if (i % 6) >= 3:
            R = curve.neg(R)
        return R

    # Sample random points and analyze orbits
    N = 2000
    s = {
        "lane_counts": Counter(),
        "y_parity_counts": Counter(),
        "orbit_lengths": [],
        "lane_parity": Counter()  # (lane_index, y_parity)
    }
    for _ in range(N):
        P = curve.random_point()
        # Build a 6-lane orbit
        orbit = [phi_mu(P, i) for i in range(6)]
        # classify by "lane index = index of P in its orbit if it matches"
        # since we constructed from P, lane 0 is P
        # measure parity of each lane
        for i, Q in enumerate(orbit):
            if Q == curve.O:
                continue
            x, y = Q
            ypar = y % 2
            s["lane_counts"][i] += 1
            s["y_parity_counts"][ypar] += 1
            s["lane_parity"][(i, ypar)] += 1

        # discover cycle length under phi_lambda only:
        visited = {}
        V = []
        T = P
        steps = 0
        while True:
            if T in visited:
                cyc_len = steps - visited[T]
                s["orbit_lengths"].append(cyc_len)
                break
            visited[T] = steps
            V.append(T)
            T = phi_lambda(T)
            steps += 1

    print("\n=== Toy ECC Orbit Summary ===")
    print(f"β = {beta} mod p = {p}")
    print("Lane usage counts (synthetic μ-lanes):")
    for i in range(6):
        print(f"  lane {i}: {s['lane_counts'][i]} points")

    print("\nParity distribution across all lanes:")
    print(f"  y even: {s['y_parity_counts'][0]}, y odd: {s['y_parity_counts'][1]}")

    print("\n(y_parity per lane):")
    for i in range(6):
        ve = s["lane_parity"][(i, 0)]
        vo = s["lane_parity"][(i, 1)]
        print(f"  lane {i}: y even={ve}, y odd={vo}")

    print("\nOrbit lengths under φ_λ(x,y) = (βx,y):")
    clen = Counter(s["orbit_lengths"])
    for L, cnt in sorted(clen.items()):
        print(f"  cycle length {L}: count={cnt}")

# ---------------------------------
# "Dragon curve" L-system + ECC map
# ---------------------------------

def dragon_curve_sequence(iterations=15):
    """
    Standard dragon curve L-system:
      A -> A + B
      B -> A - B
    Interpret + as right turn, - as left turn.
    Returns a string with symbols in {A, B, +, -}, then we post-process.
    """
    A = "A"
    B = "B"
    s = "A"
    for _ in range(iterations):
        t = []
        for ch in s:
            if ch == "A":
                t.append("A")
                t.append("+")
                t.append("B")
            elif ch == "B":
                t.append("A")
                t.append("-")
                t.append("B")
            else:
                t.append(ch)
        s = "".join(t)
    return s

def apply_dragon_on_ecc(curve, P, phi_map, max_steps=200):
    """
    Interpret A/B as "apply map", '+' as "toggle MH=negation flag", '-' as "apply one more phi", etc.
    This is a heuristic: not canonical, purely to generate structured paths on ECC.
    """
    s = dragon_curve_sequence(iterations=10)
    R = P
    # interpret: A -> φ(R); B -> φ^2(R); '+' -> negate; '-' -> φ(R) again
    for ch in s[:max_steps]:
        if ch == "A":
            R = phi_map(R, 1)
        elif ch == "B":
            R = phi_map(R, 2)
        elif ch == "+":
            R = curve.neg(R)
        elif ch == "-":
            R = phi_map(R, 1)
    return R

# -----------------------
# Mutual Information (MI)
# -----------------------

def entropy_from_counter(c):
    total = sum(c.values())
    if total == 0:
        return 0.0
    H = 0.0
    for k, v in c.items():
        p = v/total
        if p > 0:
            H -= p*math.log2(p)
    return H

def mutual_information(X, Y):
    """
    Compute empirical I(X;Y). X, Y lists of same length.
    """
    assert len(X) == len(Y)
    N = len(X)
    cx = Counter(X)
    cy = Counter(Y)
    cxy = Counter(zip(X, Y))

    Hx = entropy_from_counter(cx)
    Hy = entropy_from_counter(cy)
    Hxy = entropy_from_counter(cxy)
    return Hx + Hy - Hxy

# ---------------------------------
# Simple Σ* stand-in & MI experiments
# ---------------------------------

def sigma_star_like(point, p):
    """
    Stand-in for a cheap invariant-like mapping Σ*:
    Return first bytes of x ^ (x>>something) ^ y or just x mod small prime.
    Here we do: sig = (x + 7*y) mod small prime near p
    """
    if point == (None, None):
        return 0
    x, y = point
    return (x + 7*y) % p

def run_all():
    print("=== ECC Fractal/Dynamics — Safe Research Mode ===\n")

    # 1) Finite Field "Mandelbrot"
    p_ff = 65537  # 2^16+1; nice for speed
    c_values = [0, 1, 2, 3, 5, 7, 11, 13]
    print(f"[*] Finite-field polynomial dynamics f(x)=x^2+c mod {p_ff}")
    res = finite_field_mandelbrot(p=p_ff, c_values=c_values, sample_points=4000)
    for c, info in res.items():
        print(f"  c = {c}")
        print(f"    distinct cycle lengths: {info['distinct_cycle_lengths']}")
        print(f"    mean cycle length: {info['mean_cycle']:.2f}, median: {info['median_cycle']:.2f}")

    # 2) Toy ECC μ/λ orbits
    toy_ecc_orbit_experiments()

    # 3) Hensel lifting test
    print("\n[*] Hensel lifting experiments (p-adic flavor) on y^2 = x^3 + 7")
    p_small = 131071
    curve = ToyCurve(p_small)
    trials = 20
    success = 0
    for _ in range(trials):
        P = curve.random_point()
        x, y = P
        # start with mod p solution (x,y), try lifting y mod p^k
        for k in [2, 3, 4]:
            y_lift = hensel_lift_y_on_curve(x, y, p_small, k, b=7)
            if y_lift is None:
                print(f"  [k={k}] lift failed for point x={x} mod p")
                continue
            # consistency check modulo p
            if (y_lift % p_small) != (y % p_small):
                print(f"  Inconsistent lift mod p at k={k}")
            # verify modulo p^k
            modk = p_small**k
            lhs = (y_lift * y_lift) % modk
            rhs = (pow(x, 3, modk) + 7) % modk
            if lhs == rhs:
                success += 1
    print(f"  Lifts consistent count: {success} checks out of ~{trials*3} attempts")

    # 4) Dragon curve flow on ECC
    print("\n[*] Dragon curve L-system mapped onto ECC orbits (synthetic)")
    # Reuse curve above; define phi_map ~ φ_λ using β as before
    # (If β not available here, we just use doubling to simulate a structure).
    # Let's try using a "φ-like" map: (x,y) -> (x*α mod p, y) if α^3=1 else fallback to doubling.
    # For p_small, try to find β^3=1
    betas = [b for b in range(2, p_small-1) if pow(b,3,p_small)==1 and b!=1]
    if betas:
        beta = betas[0]
        def phi_map(P, i):
            R = P
            for _ in range(i):
                if R == curve.O:
                    return R
                x, y = R
                R = (((beta * x) % p_small), y % p_small)
            return R
        print(f"  Using φ-map = (β x, y), β={beta}, β^3=1 mod p")
    else:
        def phi_map(P, i):
            return curve.mul(2**i, P)
        print("  No β^3=1 found; using doubling to simulate local structure")

    # Run a few dragon applications and measure y-parity MI
    M = 1000
    y_parity_before = []
    y_parity_after = []
    sig_before = []
    sig_after = []
    for _ in range(M):
        P = curve.random_point()
        x, y = P
        y_parity_before.append(y % 2)
        sig_before.append(sigma_star_like(P, curve.p))

        Q = apply_dragon_on_ecc(curve, P, phi_map, max_steps=150)
        if Q == curve.O:
            # rare; skip or treat
            y_parity_after.append(0)
            sig_after.append(0)
        else:
            y_parity_after.append(Q[1] % 2)
            sig_after.append(sigma_star_like(Q, curve.p))

    print("  MI(y_parity_before ; y_parity_after) = {:.6f} bits".format(mutual_information(y_parity_before, y_parity_after)))
    print("  MI(sig_before ; sig_after) = {:.6f} bits".format(mutual_information(sig_before, sig_after)))

    print("\n=== Done ===")

if __name__ == "__main__":
    random.seed(1337)
    run_all()
