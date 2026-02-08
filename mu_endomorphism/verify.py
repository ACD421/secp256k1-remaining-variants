#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
full_experiments.py

A comprehensive test rig for μ/GLV/Σ-based decomposition:
- Exact EC math on secp256k1
- Endomorphism structure (λ, μ = λ + 1, β)
- μ-lane decomposition: kμ^i = a_i + b_i r
- Equivalence index signature Σ and Σ* (negation-stable)
- b-independence tests for Σ/Σ* over (a + b r)G
- μ³ negation consistency and involutive pairing
- Optional GLV-style split experiments (structure only)

USAGE:
  python3 full_experiments.py  --samples 10000  --b-tests 200 --glv-demo
  python3 full_experiments.py  --samples 5000   --b-tests  50
"""

import os, random, math, hashlib, argparse
from collections import defaultdict

# ===============================
# secp256k1 constants
# ===============================
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
G  = (Gx, Gy)

# Endomorphism constants from j=0 / GLV
beta = 0x7AE96A2B657C07106E64479EAC3434E99CF0497512F58995C1396C28719501EE % p    # x -> beta*x
lam  = 0x5363AD4CC05C30E0A5261C028812645A122E22EA20816678DF02967C1B23BD72 % n    # φλ eigenvalue on scalars
mu   = (lam + 1) % n  # μ = λ + 1

# ===== field helpers =====
def modinv(a, m): return pow(a, -1, m)
def tonelli(y2):  return pow(y2, (p+1)//4, p)  # valid for p%4==3

# ===== EC Jacobian ops =====
def to_jac(P):
    if P is None: return (0,1,0)
    x,y = P
    return (x%p, y%p, 1)

def from_jac(J):
    X,Y,Z = J
    if Z == 0: return None
    Zi  = modinv(Z, p)
    Zi2 = (Zi*Zi) % p
    x = (X*Zi2) % p
    y = (Y*Zi2*Zi) % p
    return (x,y)

def j_double(J):
    X1, Y1, Z1 = J
    if Z1 == 0 or Y1 == 0: return (0,1,0)
    S = (4 * X1 * (Y1*Y1 % p)) % p
    M = (3 * X1 * X1) % p
    X3 = (M*M - 2*S) % p
    Y3 = (M*(S - X3) - 8*((Y1*Y1)%p)*((Y1*Y1)%p)) % p
    Z3 = (2 * Y1 * Z1) % p
    return (X3, Y3, Z3)

def j_add(J1, J2):
    X1,Y1,Z1 = J1
    X2,Y2,Z2 = J2
    if Z1 == 0: return J2
    if Z2 == 0: return J1
    Z1Z1 = (Z1*Z1) % p
    Z2Z2 = (Z2*Z2) % p
    U1 = (X1*Z2Z2) % p
    U2 = (X2*Z1Z1) % p
    S1 = (Y1*Z2*Z2Z2) % p
    S2 = (Y2*Z1*Z1Z1) % p
    if U1 == U2:
        if S1 != S2: return (0,1,0)
        return j_double(J1)
    H = (U2 - U1) % p
    I = (4 * H * H) % p
    J = (H * I) % p
    r = (2 * (S2 - S1)) % p
    V = (U1 * I) % p
    X3 = (r*r - J - 2*V) % p
    Y3 = (r*(V - X3) - 2*S1*J) % p
    Z3 = ((Z1 + Z2)**2 - Z1Z1 - Z2Z2) % p
    Z3 = (Z3 * H) % p
    return (X3, Y3, Z3)

def ec_add(P, Q): return from_jac(j_add(to_jac(P), to_jac(Q)))
def ec_double(P):  return from_jac(j_double(to_jac(P)))

def ec_mul(k, P):
    if P is None or k % n == 0: return None
    if k == 1: return P
    k = k % n
    J = (0,1,0)
    B = to_jac(P)
    while k > 0:
        if k & 1:
            J = j_add(J, B)
        B = j_double(B)
        k >>= 1
    return from_jac(J)

def ec_neg(P):
    if P is None: return None
    x,y = P
    return (x, (-y) % p)

# ===== sixth-root scale =====
def compute_r():
    r = int(n ** (1/6))
    while (r+1)**6 <= n: r += 1
    while r**6 > n: r -= 1
    return r

# ===== Endomorphism sanity =====
def endo_sanity():
    print("Endomorphism sanity:")
    print(f"beta^3 % p == 1? {pow(beta,3,p) == 1}")
    print(f"lam^3  % n == 1? {pow(lam,3,n) == 1}")
    print(f"mu = lam+1 % n = {mu}")
    print(f"mu^2 == lam? {pow(mu,2,n) == lam}")
    print(f"mu^3 == -1 mod n? {pow(mu,3,n) == (n-1)%n}")
    print(f"mu^6 == 1 mod n? {pow(mu,6,n) == 1}\n")

# ===== Signatures (Σ and Σ*) =====
def sigma(P):
    """Σ invariant on P: β-orbit of x, sorted; no negation parity; for collision/independence tests."""
    if P is None:
        return b'\x00'*16
    x,y = P
    x1 = (x*beta) % p
    x2 = (x1*beta) % p
    triple = sorted([x,x1,x2])
    h = hashlib.sha256()
    for v in triple:
        h.update(v.to_bytes(32,'big'))
    return h.digest()[:16]

def sigma_star(P):
    """Σ* invariant: Σ applied to [6]P, with parity and ordering; negation-stable."""
    if P is None: 
        return b'\x00'*20
    Q = ec_mul(6, P)
    if Q is None:
        return b'\x00'*20
    x,y = Q
    x1 = (x*beta) % p
    x2 = (x1*beta) % p
    triple = [x, x1, x2]
    sorted_triple = sorted(triple)
    pos = sorted_triple.index(x)
    parity = y & 1
    h = hashlib.sha256()
    for v in sorted_triple:
        h.update(v.to_bytes(32,'big'))
    h.update(bytes([pos, parity]))
    return h.digest()[:20]

# ===== Oracle decomposition of k*μ^i = a_i + b_i r =====
def decompose_k_by_mu(k, r):
    lanes = []
    mu_pows = [pow(mu, i, n) for i in range(6)]
    for i in range(6):
        s_i = (k*mu_pows[i]) % n
        a_i = s_i % r
        b_i = (s_i - a_i)//r
        lanes.append((i, s_i, a_i, b_i))
    return lanes

# ===== Tests =====
def test_oracle_structure(k, r):
    print("=== ORACLE μ-lane structure ===")
    P = ec_mul(k, G)
    for i, s_i, a_i, b_i in decompose_k_by_mu(k, r):
        L = ec_mul(pow(mu,i,n), P)
        L_minus_ai = ec_add(L, ec_neg(ec_mul(a_i, G)))
        rhs = ec_mul(b_i*r, G)
        ok = (L_minus_ai == rhs)
        print(f"lane {i}:")
        print(f"  s_i = k μ^{i} mod n")
        print(f"  a_i = s_i mod r = {a_i}")
        print(f"  b_i = (s_i - a_i)/r = {b_i}  (~2^{math.log2(b_i):.1f} if nonzero)")
        print(f"  Check: [μ^i]P - [a_i]G =? [b_i r]G -> {ok}")
        print(f"  Σ*([μ^i]P)[:6]= {sigma_star(L)[:6].hex()}  Σ*([a_i]G)[:6]= {sigma_star(ec_mul(a_i,G))[:6].hex()}  Σ*([b_i r]G)[:6]= {sigma_star(rhs)[:6].hex()}")

def test_negation_pairs(k, r):
    print("\n=== Negation pairs test (μ^3 = -1) ===")
    lanes = decompose_k_by_mu(k, r)
    ok_all = True
    for i in range(3):
        i3 = i+3
        _, s_i, a_i, b_i = lanes[i]
        _, s_j, a_j, b_j = lanes[i3]
        ok1 = ((s_i + s_j) % n == 0)
        Px = ec_mul(s_i, G); Py = ec_mul(s_j, G)
        ok2 = (ec_add(Px, Py) is None)
        ok3 = ((a_i + a_j + r*(b_i + b_j)) % n == 0)
        print(f"(i={i}, i+3={i3}): s_i+s_{i3}≡0? {ok1},  [s_i]G + [s_{i3}]G == O? {ok2},  (a_i+a_{i3})+r(b_i+b_{i3})≡0? {ok3}")
        ok_all = ok_all and ok1 and ok2 and ok3
    return ok_all

def test_sigma_collision_rates(r, samples=10000):
    """How many Σ/Σ* collisions over range of random a<r?"""
    print("\n=== Signature collision tests over a-domain ===")
    sig_map = {}
    sigstar_map = {}
    coll_sigma = 0
    coll_sigstar = 0
    for _ in range(samples):
        a = random.randrange(0, r)
        Pa = ec_mul(a, G)
        s = sigma(Pa)
        sstar = sigma_star(Pa)
        if s in sig_map: coll_sigma += 1
        else: sig_map[s] = a
        if sstar in sigstar_map: coll_sigstar += 1
        else: sigstar_map[sstar] = a
    print(f"Σ collisions among {samples}: {coll_sigma} ({coll_sigma/samples:.3%})")
    print(f"Σ* collisions among {samples}: {coll_sigstar} ({coll_sigstar/samples:.3%})")
    return coll_sigma, coll_sigstar

def test_b_independence_via_sigma(r, btests=200):
    """
    For random a<r, vary b in some range. Measure if Σ*([ (a + b r) G ]) collides with Σ*([a G]).
    This tests whether Σ* can distinguish 'different b' at fixed a — i.e., b-independence.
    """
    print("\n=== b-independence via Σ* tests ===")
    hits = 0
    trials = 0
    for _ in range(200):
        a = random.randrange(0, r)
        base_sig = sigma_star(ec_mul(a, G))
        for t in range(1, btests+1):
            s = (a + t*r) % n
            comp = sigma_star(ec_mul(s, G))
            trials += 1
            if comp == base_sig:
                hits += 1
    print(f"Σ* collisions seen when varying b (over {trials} trials): {hits} ({hits/max(1,trials):.6%})")
    return hits, trials

def glv_style_demo(r):
    """
    Structural demonstration that if P splits as P1 + P2 (simulating GLV),
    we can attempt to isolate 'a-like' on P1 and 'b-like' on P2 across μ-lanes,
    inspect Σ/Σ* coupling per side, and check involutive identities.
    """
    print("\n=== GLV-style split demo (structure only) ===")
    # Choose random k1,k2
    k1 = random.randrange(1, n)
    k2 = random.randrange(1, n)
    P1 = ec_mul(k1, G)                # "first side"
    phiG = ( (G[0]*beta)%p, G[1] )    # φ(G) on points is (βx,y). On scalars φ(P)=λP.
    P2 = ec_mul(k2, phiG)             # "second side" ~ k2 λ G
    P  = ec_add(P1, P2)

    print(f"Split: P = P1 + P2; k1, k2 are random")
    print(f"P1 Σ*[:6] = {sigma_star(P1)[:6].hex()}   P2 Σ*[:6] = {sigma_star(P2)[:6].hex()}   P Σ*[:6] = {sigma_star(P)[:6].hex()}")

    # μ-lane decomposition on both sides
    print("\nLane analysis (P1 and P2):")
    for i in range(6):
        L1 = ec_mul(pow(mu,i,n), P1)
        L2 = ec_mul(pow(mu,i,n), P2)
        print(f" lane {i}: Σ*([μ^i]P1)[:6]={sigma_star(L1)[:6].hex()}, Σ*([μ^i]P2)[:6]={sigma_star(L2)[:6].hex()}")

    print("Check negation on P (μ^3):")
    P3plus = ec_mul(pow(mu,3,n), P)
    print(f" Check: P + P3plus == O?  {(ec_add(P, P3plus) is None)}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=5000, help="a-domain samples for Σ collision tests")
    ap.add_argument("--b-tests", type=int, default=100, help="b-independence trials per a")
    ap.add_argument("--glv-demo", action="store_true", help="Run GLV-style composite test")
    args = ap.parse_args()

    print("=== μ/Σ/Equivalence Testing Harness ===\n")
    endo_sanity()
    r = compute_r()
    print(f"sixth-root scale r = floor(n^(1/6)) = {r} (~2^{math.log2(r):.5f})\n")

    # Oracle for a random key
    k = random.randrange(1, n)
    print(f"Random k = {k}")
    test_oracle_structure(k, r)
    ok_neg = test_negation_pairs(k, r)
    print(f"\nNegation checks all passed? {ok_neg}")

    # Signature collision tests (a-domain)
    test_sigma_collision_rates(r, samples=args.samples)

    # b-independence tests
    test_b_independence_via_sigma(r, btests=args.b_tests)

    # GLV-style demo
    if args.glv_demo:
        glv_style_demo(r)

if __name__ == "__main__":
    main()
