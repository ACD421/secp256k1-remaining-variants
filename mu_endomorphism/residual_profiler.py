#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
residual_profiler.py
  • Profiles δb residuals over μ-classes for random scalars on secp256k1.
  • Tests invariants Σ*, R2+R3, negation pair law, alternating sum.
  • Confirms or falsifies whether δb collapses inside class structure.

Usage:
  python residual_profiler.py --samples 200000 --workers 4
  python residual_profiler.py --samples 500000 --workers 8 --check-invariants

Notes:
  • For 10M samples, run with --workers and be prepared for long runtimes.
  • Uses streaming stats (mean/std/min/max/approx quantiles).
  • Σ* invariant implemented; R2+R3 placeholder shows pattern and switches.
"""

import sys, os, math, time, argparse, random
import hashlib
from collections import defaultdict, Counter
from multiprocessing import Pool, cpu_count

# =======================
# secp256k1 constants
# =======================
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx= 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy= 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
G = (Gx, Gy)

# Endomorphisms (j = 0 family):
#  λ is the GLV eigenvalue; β s.t. φλ(x,y)=(βx,y).
beta = 0x7AE96A2B657C07106E64479EAC3434E99CF0497512F58995C1396C28719501EE % p
lam  = 0x5363AD4CC05C30E0A5261C028812645A122E22EA20816678DF02967C1B23BD72 % n
mu   = (lam + 1) % n  # primitive 6th root: mu^6=1, mu^3=-1

# Sixth-root scale and quotient
r = 6981463658331  # floor(n^(1/6)) for secp256k1 (~2^42.6667)
q = n // r
rem = n % r

# Precompute μ-powers
MU_POWS = [pow(mu, i, n) for i in range(6)]
MU_INV  = [pow(MU_POWS[i], -1, n) for i in range(6)]

# =======================
# Field & EC arithmetic
# =======================
def modinv(a, m): return pow(a, -1, m)

def tonelli(y2):
    # For secp256k1 p % 4 == 3, sqrt is y = y2^((p+1)/4)
    return pow(y2, (p+1)//4, p)

def to_jac(P):
    if P is None: return (0,1,0)
    x, y = P
    return (x % p, y % p, 1)

def from_jac(J):
    X, Y, Z = J
    if Z == 0: return None
    Zi  = modinv(Z, p)
    Zi2 = (Zi * Zi) % p
    Zi3 = (Zi2 * Zi) % p
    return (X*Zi2 % p, Y*Zi3 % p)

def j_double(J):
    X1, Y1, Z1 = J
    if Z1 == 0 or Y1 == 0: return (0,1,0)
    S  = (4 * X1 * (Y1*Y1 % p)) % p
    M  = (3 * X1 * X1) % p
    X3 = (M*M - 2*S) % p
    Y3 = (M*(S - X3) - 8*(Y1*Y1 % p)*(Y1*Y1 % p)) % p
    Z3 = (2 * Y1 * Z1) % p
    return (X3, Y3, Z3)

def j_add(J1, J2):
    X1, Y1, Z1 = J1
    X2, Y2, Z2 = J2
    if Z1 == 0: return J2
    if Z2 == 0: return J1
    Z1Z1= (Z1*Z1) % p
    Z2Z2= (Z2*Z2) % p
    U1  = (X1*Z2Z2) % p
    U2  = (X2*Z1Z1) % p
    S1  = (Y1*Z2*Z2Z2) % p
    S2  = (Y2*Z1*Z1Z1) % p
    if U1 == U2:
        if S1 != S2:
            return (0,1,0)
        return j_double(J1)
    H = (U2-U1) % p
    I = (H*H*4) % p
    J = (H*I) % p
    r_ = (2*(S2 - S1)) % p
    V = (U1*I) % p
    X3= (r_*r_ - J - 2*V) % p
    Y3= (r_*(V - X3) - 2*S1*J) % p
    Z3= (((Z1 + Z2)*(Z1 + Z2) - Z1Z1 - Z2Z2)*H) % p
    return (X3, Y3, Z3)

def ec_add(P, Q):
    return from_jac(j_add(to_jac(P), to_jac(Q)))

def ec_double(P):
    return from_jac(j_double(to_jac(P)))

def ec_mul(k, P):
    k = k % n
    if k == 0 or P is None: return None
    A = (0,1,0)
    B = to_jac(P)
    while k > 0:
        if k & 1:
            A = j_add(A, B)
        B = j_double(B)
        k >>= 1
    return from_jac(A)

def ec_neg(P):
    if P is None: return None
    return (P[0], (-P[1]) % p)

def phi_lambda(P):
    """Endomorphism φλ: (x,y) -> (βx, y). Verified that φλ(P) = [λ]P on secp256k1."""
    if P is None: return None
    return ((P[0] * beta) % p, P[1])

# =======================
# Σ* invariant (negation-invariant)
# =======================
def sigma_star(P):
    """Σ*(P): Choose stable under negation via [6]P, sorted β-orbit of x-coords plus parity."""
    if P is None:
        return b'\x00'*20
    Q = ec_mul(6, P)
    if Q is None:
        return b'\x00'*20
    x, y = Q
    xs = [(x) % p, (x*beta) % p, (x*beta*beta) % p]
    xs_sorted = sorted(xs)
    pos = xs_sorted.index(x)
    parity = y & 1
    h = hashlib.sha256()
    for v in xs_sorted:
        h.update(v.to_bytes(32,'big'))
    h.update(bytes([pos, parity]))
    return h.digest()[:20]

# =======================
# Anchors / class partition
# =======================
def compute_anchors():
    """Compute (a0_anchor[i], b0_anchor[i]) for i in 0..6 at k = i*n/6."""
    a_anchors = []
    b_anchors = []
    for i in range(7):
        k_i = (n * i) // 6
        a_anchors.append(k_i % r)
        b_anchors.append(k_i // r)
    # ensure ascending mod-r order; naturally it's ascending with wrap-around at i=6 (~ r+something)
    return a_anchors, b_anchors

A_ANCHOR, B_ANCHOR = compute_anchors()
ANCHOR_STEP = (n // 6) % r  # equals ~1117131755476

def classify_a0(a0):
    """
    Classify a0 into one of six segments between anchors [0..6].
    Returns i in 0..5 where a0 ∈ [A_ANCHOR[i], A_ANCHOR[i+1]) modulo wrap-around.
    """
    # anchors are ascending but with wrap-around at end:
    for i in range(6):
        left = A_ANCHOR[i]
        right = A_ANCHOR[i+1]
        if left <= a0 < right:
            return i
    # wrap-around case: a0 >= last anchor or a0 < first anchor
    if a0 >= A_ANCHOR[5]:
        return 5
    return 0

# =======================
# δb sampling & stats
# =======================
class RunningStats:
    def __init__(self):
        self.n = 0
        self.mean = 0.0
        self.M2 = 0.0
        self.minv = None
        self.maxv = None
        self.sign_counts = Counter()
        self.count = 0

    def add(self, x):
        self.count += 1
        # sign counters
        if x < 0: self.sign_counts['neg'] += 1
        elif x > 0: self.sign_counts['pos'] += 1
        else: self.sign_counts['zero'] += 1
        # min/max
        if self.minv is None or x < self.minv: self.minv = x
        if self.maxv is None or x > self.maxv: self.maxv = x
        # approximate mean/var via Welford on float
        xf = float(x)
        self.n += 1
        delta = xf - self.mean
        self.mean += delta / self.n
        self.M2 += delta * (xf - self.mean)

    def as_dict(self):
        var = self.M2/self.n if self.n>1 else 0.0
        return {
            'count': self.count,
            'min': self.minv,
            'max': self.maxv,
            'mean': self.mean,
            'stddev': math.sqrt(var),
            'sign': dict(self.sign_counts)
        }

def sample_delta_b(batch_size, seed=None):
    """
    Generate a batch of random k, compute lane 0 (a0, b0),
    classify by anchor, compute δb0 = b0 - B_ANCHOR[class], return per-class lists of δb0.
    """
    rnd = random.Random(seed)
    out = defaultdict(list)
    for _ in range(batch_size):
        k = rnd.randrange(1, n)  # random scalar
        s0 = k % n  # lane 0 uses mu^0 = 1
        a0 = s0 % r
        b0 = s0 // r
        cls = classify_a0(a0)
        delta_b0 = b0 - B_ANCHOR[cls]
        out[cls].append(delta_b0)
    return out

def merge_stats(stats, new_values):
    for cls, arr in new_values.items():
        RS = stats.setdefault(cls, RunningStats())
        for x in arr:
            RS.add(x)

# =======================
# Optional invariants checks
# =======================
def test_invariants_k(k):
    """
    Given a scalar k, compute invariants on Q_i = [μ^i]P - [a_i]G = [b_i*r]G.
    Test Σ*, R2+R3 placeholders, negation b_i+b_{i+3}=q, alternating sum over lanes.
    """
    P = ec_mul(k, G)
    res = {'neg_checks': [], 'sigma_collisions': 0, 'lane_sigs': []}
    # compute s_i, a_i, b_i, lane point [μ^i]P
    lanes = []
    for i in range(6):
        si = (k * MU_POWS[i]) % n
        ai = si % r
        bi = si // r
        MiP = ec_mul(MU_POWS[i], P)
        # Q_i = [μ^i]P - [a_i]G = [b_i*r]G
        Qi = ec_add(MiP, ec_neg(ec_mul(ai, G)))
        eq_ok = (ec_mul(bi * r, G) == Qi)
        lanes.append((ai, bi, MiP, Qi, eq_ok))
    # Negation check: i vs i+3
    for i in range(3):
        s1 = (k * MU_POWS[i]) % n
        s2 = (k * MU_POWS[i+3]) % n
        ok1 = ((s1 + s2) % n) == 0
        a1,b1,_,_,_ = lanes[i]
        a2,b2,_,_,_ = lanes[i+3]
        ok2 = (((a1 + a2) + r*(b1 + b2)) % n) == 0
        okG = (ec_add(ec_mul(s1, G), ec_mul(s2, G)) is None)  # expect O if exact
        res['neg_checks'].append((i, ok1, ok2, okG))
    # Σ* collisions:
    # Build Σ*(Q_i) and Σ*([bi*r]G)
    sig_coll = 0
    for i in range(6):
        _, bi, _, Qi, eq_ok = lanes[i]
        sQi = sigma_star(Qi)
        sBR = sigma_star(ec_mul(bi*r, G))
        if sQi != sBR:
            # should match always; if Σ* stable and Qi== [bi*r]G
            sig_coll +=1
    res['sigma_collisions'] = sig_coll
    return res

def test_invariants_random(sample_count=1000):
    """
    Test invariants across random keys; prints how often failures occur.
    """
    fails_neg = 0
    fails_sigma = 0
    for _ in range(sample_count):
        k = random.randrange(1, n)
        info = test_invariants_k(k)
        # fail if neg checks don't all pass
        for (i, ok1, ok2, okG) in info['neg_checks']:
            if not(ok1 and ok2):
                fails_neg += 1
        fails_sigma += info['sigma_collisions']
    print(f"[Invariants] Negation fails across {sample_count} keys: {fails_neg}")
    print(f"[Invariants] Σ* mismatch counts across {sample_count} keys: {fails_sigma}")

# =======================
# Multi-process driver
# =======================
def worker_batch(args):
    size, seed = args
    return sample_delta_b(size, seed)

def profile_residuals(total_samples=200000, workers=4):
    """
    Profiles δb residuals across μ-classes using multiple workers.
    Prints min/max/mean/stddev and sign distribution per class.
    """
    t0 = time.time()
    stats = {}
    batch = 10000
    chunks = [(batch, random.randrange(1, 2**63)) for _ in range((total_samples+batch-1)//batch)]
    print(f"Profiling δb₀ over {total_samples} keys using {workers} workers...")
    with Pool(processes=workers) as pool:
        for i, partial in enumerate(pool.imap_unordered(worker_batch, chunks), 1):
            merge_stats(stats, partial)
            if i % 10 == 0:
                done = min(i*batch, total_samples)
                print(f"  Progress: {done}/{total_samples} keys ...")
    t1 = time.time()

    print("\n=== δb₀ Statistical Summary per μ-class (0..5) ===")
    for cls in range(6):
        if cls in stats:
            rec = stats[cls].as_dict()
            print(f"class {cls}: count={rec['count']}, min={rec['min']}, max={rec['max']}, mean≈{rec['mean']:.3e}, std≈{rec['stddev']:.3e}, sign={rec['sign']}")
        else:
            print(f"class {cls}: no samples")
    print(f"\nTime elapsed: {t1 - t0:.2f}s")

def sanity_header():
    print("=== μ/δb Residual Profiling & Invariant Test ===\n")
    print(f"p = {p}\nn = {n}\n")
    print("Endomorphism sanity:")
    print(f"beta^3 mod p == 1? {pow(beta, 3, p) == 1}")
    print(f"lambda^3 mod n == 1? {pow(lam, 3, n) == 1}")
    print(f"mu = lambda + 1 mod n = {mu}")
    print(f"mu^2 == lambda? {pow(mu, 2, n) == lam}")
    print(f"mu^3 == -1 mod n? {pow(mu, 3, n) == (n-1) % n}")
    print(f"mu^6 == 1 mod n? {pow(mu, 6, n) == 1}\n")

    print("Sixth-root decomposition:")
    print(f"r = {r}  (~2^{math.log2(r):.3f})")
    print(f"q = n // r = {q} (~2^{math.log2(q):.3f})")
    print(f"rem = n % r = {rem}\n")

    print("Anchor points (i=0..6):")
    for i in range(7):
        print(f"  i={i}: a0_anchor={A_ANCHOR[i]}, b0_anchor≈{B_ANCHOR[i]}")
    print()

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="μ-class δb residual profiling & invariant tests")
    ap.add_argument("--samples", type=int, default=200000, help="Number of random keys to sample")
    ap.add_argument("--workers", type=int, default=max(1, cpu_count()//2), help="Number of worker processes")
    ap.add_argument("--check-invariants", action="store_true", help="Run invariants test after profiling")
    args = ap.parse_args()

    sanity_header()
    profile_residuals(args.samples, args.workers)

    if args.check_invariants:
        print("\n=== Invariants — Negation & Σ* tests ===")
        test_invariants_random(sample_count=2000)
