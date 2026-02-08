#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# mu_full_profiler_full.py
#
# A full μ/δb profiler with:
#  - secp256k1 endomorphisms
#  - anchor classes (n/6 structure),
#  - δb statistics,
#  - invariants (Σ*, composite),
#  - mutual information (global & per-class),
#  - Hash160 correlations (SHA256 + RIPEMD160),
#  - cross-lane stats,
#  - small-j=0 toy curves test,
#  - JSON and CSV export with safe key serialization.
#
# Runs fully standalone with no args; adjust constants below if needed.
#
# WARNING: This is a heavy analysis pipeline. Reduce SAMPLES for faster runs.

import os
import sys
import math
import time
import json
import random
import struct
import hashlib
from collections import defaultdict, Counter

#############################
# CONFIGURATION: Adjust if needed
#############################

# Main big-curve sampling
SAMPLES = 400_000      # default: 400k keys
WORKERS = 1            # keep 1 for Windows-safe pure Python; if you have your own parallel wrapper, increase
DO_HASH160 = True
HASH_BITS_LIST = [8, 16, 24]  # test hash160 bit-truncation MI/residual correlation

# Invariant settings
USE_COMPOSITE_INVARIANTS = True
DO_LANE_CORRELATION = True
DO_WEIGHTED_MI = True

# Bucketization for δb profiling
DO_B_SLICING = True
B_STRIDE = 16384       # δb mod stride slicing test

# "small-ec" j=0 demonstration
DO_SMALL_EC = True
EC_SAMPLES = 10_000    # reduced default, increase if you want more stable results

# Export
JSON_OUTPUT = "full_summary.json"
CSV_OUTPUT = "full_runs.csv"   # set to None to disable CSV
SEED = 13371337

#############################
# secp256k1 constants & helpers
#############################

p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F  # field
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141  # group order
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8

# Endomorphism parameters: lambda, mu = lambda + 1 mod n; beta is cube root in F_p
LAM = 0x5363ad4cc05c30e0a5261c028812645a122e22ea20816678df02967c1b23bd72
MU = (LAM + 1) % n

def mod_inv(a, m):
    return pow(a, -1, m)

def mod_sqrt(a, m):
    # Not needed in this script (we won't decode arbitrary points).
    # Provided for completeness; uses Tonelli-Shanks when needed.
    # Here we only use group mul from generator.
    raise NotImplementedError

def is_on_curve(x, y):
    return (y*y - (x*x*x + 7)) % p == 0

# Compute beta (cube root of unity) in F_p: beta^3 = 1 mod p
# For P-256k1: beta = 2^((p-1)/3) mod p? Not guaranteed.
# We'll pre-select a known cube root of unity from literature (works for secp256k1):
# Typically one can take beta = 0x... (a known constant).
# But for safety, we can compute using a small generator `g` and pow(g, (p-1)//3, p).
# We try until we find a nontrivial cube root (not 1).
def find_beta():
    # Known trick: pick random 'a' in field, compute a^((p-1)/3) and if != 1, that's a cube root of unity.
    # repeats until found
    e = (p - 1) // 3
    while True:
        a = random.randrange(2, p-1)
        b = pow(a, e, p)
        if b != 1:
            return b

random.seed(SEED)
beta = find_beta()

def point_add(P, Q):
    if P is None:
        return Q
    if Q is None:
        return P
    (x1, y1) = P
    (x2, y2) = Q
    if x1 == x2 and (y1 != y2 or y1 == 0):
        return None
    if x1 == x2:
        lam = (3 * x1*x1) * mod_inv(2*y1, p) % p
    else:
        lam = (y2 - y1) * mod_inv(x2 - x1, p) % p
    x3 = (lam*lam - x1 - x2) % p
    y3 = (lam*(x1 - x3) - y1) % p
    return (x3, y3)

def point_mul(k, P):
    # double-and-add; not constant-time
    if k % n == 0 or P is None:
        return None
    k = k % n
    R = None
    Q = P
    while k > 0:
        if k & 1:
            R = point_add(R, Q)
        Q = point_add(Q, Q)
        k >>= 1
    return R

G = (Gx, Gy)  # generator

def phi_lambda_point(P):
    # φλ: (x,y) -> (β * x, y) (endomorphism in F_p)
    if P is None:
        return None
    x, y = P
    return ((beta * x) % p, y)

def mu_pow(i):
    # returns mu^i mod n
    return pow(MU, i, n)

def lam_pow(i):
    return pow(LAM, i, n)

#############################
# Invariant Σ*(point) — a compact hash-like signature on (x, parity)
#############################

def parity_y(P):
    if P is None:
        return 0
    return P[1] & 1

def sigma_star(P, bits=64):
    # Σ* = SHA256(x||parity) -> take lower `bits` bits
    if P is None:
        return 0
    x, y = P
    par = parity_y(P)
    h = hashlib.sha256()
    h.update(x.to_bytes(32, "big"))
    h.update(bytes([par]))
    d = h.digest()
    val = int.from_bytes(d, "big")
    if bits >= 256:
        return val
    return val & ((1 << bits) - 1)

def sigma_star_composite(P, bits=64):
    # Composite variant: Σ*(P) XOR Σ*(φλ(P)) XOR Σ*(φλ^2(P))
    # Good to test if additional Galois action reduces correlation.
    if P is None:
        return 0
    e0 = sigma_star(P, bits)
    P1 = phi_lambda_point(P)
    e1 = sigma_star(P1, bits)
    P2 = phi_lambda_point(P1)
    e2 = sigma_star(P2, bits)
    return e0 ^ e1 ^ e2

#############################
# Hash160 — standard: RIPEMD160(SHA256(pubkey))
#############################

def pubkey_compressed(P):
    if P is None:
        return b""
    x, y = P
    prefix = b"\x03" if (y & 1) else b"\x02"
    return prefix + x.to_bytes(32, "big")

def hash160(P, bits=32):
    pb = pubkey_compressed(P)
    sha = hashlib.sha256(pb).digest()
    ripe = hashlib.new("ripemd160", sha).digest()
    val = int.from_bytes(ripe, "big")
    if bits >= 160:
        return val
    return val & ((1 << bits) - 1)

#############################
# Mutual Information (discrete) — histogram-based
#############################

def histogram(data):
    h = Counter(data)
    total = sum(h.values())
    return h, total

def mutual_information(X, Y):
    # X, Y must be discrete variables (e.g., bucketized)
    hx, Nx = histogram(X)
    hy, Ny = histogram(Y)
    assert Nx == Ny
    joint = Counter(zip(X, Y))
    total = Nx
    mi = 0.0
    for (x, y), cxy in joint.items():
        px = hx[x] / total
        py = hy[y] / total
        pxy = cxy / total
        mi += pxy * math.log2(pxy / (px * py))
    return mi

def equal_freq_binning(vals, bins=64):
    # approx: sort and use quantiles
    if bins <= 1:
        return [0]*len(vals)
    s = sorted(vals)
    N = len(s)
    qs = [s[int(i*N/bins)] for i in range(bins)]
    def bin_idx(v):
        # find largest q <= v
        lo, hi = 0, bins-1
        while lo < hi:
            mid = (lo+hi+1)//2
            if qs[mid] <= v:
                lo = mid
            else:
                hi = mid-1
        return lo
    return [bin_idx(v) for v in vals]

#############################
# Anchor structure
#############################

r = int(n ** (1.0/6.0))  # sixth-root scale
q = n // r
rem = n % r
anchor_step = (n // 6) % r

def compute_anchor_a_values():
    # a0 values for anchors i * n/6
    arr = []
    for i in range(7):
        ka = (n * i) // 6
        ai = ka % r
        arr.append(ai)
    return arr

def compute_anchor_b_values():
    arr = []
    for i in range(7):
        ka = (n * i) // 6
        bi = ka // r
        arr.append(bi)
    return arr

ANCHOR_A = compute_anchor_a_values()
ANCHOR_B = compute_anchor_b_values()

def classify_class(a0):
    # Determine i such that ANCHOR_A[i] <= a0 < ANCHOR_A[i+1] (wrap-around)
    # fallback to integer division by anchor_step inside 0..5.
    if anchor_step == 0:
        return 0
    i = int(a0 // anchor_step)
    if i > 5:  # wrap
        i = 5
    if a0 == 0:
        i = 0
    return i

#############################
# Core big-curve sampling
#############################

def big_curve_run():
    random.seed(SEED)
    t0 = time.time()
    print("=== μ/δb Residual Profiling & Invariant Test (Full) ===\n")
    print(f"p = {p}")
    print(f"n = {n}")
    print("Endomorphism sanity:")
    print(f"beta^3 mod p == 1? {pow(beta, 3, p) == 1}")
    print(f"lambda^3 mod n == 1? {pow(LAM, 3, n) == 1}")
    print(f"mu = lambda + 1 mod n = {MU}")
    print(f"mu^2 == lambda? {pow(MU,2,n) == LAM}")
    print(f"mu^3 == -1 mod n? {pow(MU,3,n) == (n-1)%n}")
    print(f"mu^6 == 1 mod n? {pow(MU,6,n) == 1}\n")

    print(f"Sixth-root r = {r} (~2^{math.log2(r):.3f})")
    print(f"q = {q} (~2^{math.log2(q):.3f})")
    print(f"rem = {rem}\n")
    print(f"Anchor step (n/6 mod r) = {anchor_step}")

    print("\nAnchors (i from 0..6):")
    for i in range(7):
        print(f"  i={i}: a={ANCHOR_A[i]}, b≈{ANCHOR_B[i]}")

    # Stats per class
    class_counts = [0]*6
    delta_b_per_class = [[] for _ in range(6)]
    sigmaP_list = []
    sigmaQ0_list = []
    compositeSigma_list = []
    hash160_map = {bits: [] for bits in HASH_BITS_LIST}

    # For MI/Correlation (global)
    delta_b_all = []
    sigmaP_bins = []
    sigmaQ0_bins = []
    composite_bins = []
    hash_bins_map = {bits: [] for bits in HASH_BITS_LIST}

    # CSV accumulation if needed
    csv_rows = []
    if CSV_OUTPUT:
        if os.path.exists(CSV_OUTPUT):
            os.remove(CSV_OUTPUT)
        with open(CSV_OUTPUT, "w") as f:
            f.write("k,class,a0,b0,delta_b0,sigmaP,sigmaQ0,compositeSig")
            for bits in HASH_BITS_LIST:
                f.write(f",hash160_{bits}")
            f.write("\n")

    # Begin sampling
    print(f"\nSampling total={SAMPLES} ...\n")
    for t in range(SAMPLES):
        # random k in [1, n-1]
        k = random.randrange(1, n)
        P = point_mul(k, G)

        s0 = k
        a0 = s0 % r
        b0 = s0 // r

        # classification: which anchor class
        cls = classify_class(a0)
        class_counts[cls] += 1
        anchor_b = ANCHOR_B[cls]
        delta_b0 = b0 - anchor_b

        # Sigma* invariants
        sP = sigma_star(P, bits=64)
        Q0 = point_add(P, point_mul((-a0) % n, G))  # Q0 = P - [a0]G
        sQ0 = sigma_star(Q0, bits=64)
        sComposite = sigma_star_composite(P, bits=64)

        sigmaP_list.append(sP)
        sigmaQ0_list.append(sQ0)
        compositeSigma_list.append(sComposite)
        delta_b_all.append(delta_b0)

        # hash160
        if DO_HASH160:
            for bits in HASH_BITS_LIST:
                hval = hash160(P, bits=bits)
                hash160_map[bits].append(hval)

        delta_b_per_class[cls].append(delta_b0)

        # record dynamic bins later; store values

        if CSV_OUTPUT:
            row = [k, cls, a0, b0, delta_b0, sP, sQ0, sComposite]
            for bits in HASH_BITS_LIST:
                row.append(hash160_map[bits][-1])
            csv_rows.append(row)

        if (t+1) % 100000 == 0:
            print(f"  Progress: {t+1}/{SAMPLES} keys ...")

    # bin for MI
    sigmaP_bins = equal_freq_binning(sigmaP_list, bins=64)
    sigmaQ0_bins = equal_freq_binning(sigmaQ0_list, bins=64)
    composite_bins = equal_freq_binning(compositeSigma_list, bins=64)
    for bits in HASH_BITS_LIST:
        hash_bins_map[bits] = equal_freq_binning(hash160_map[bits], bins=64)

    print("\n=== Big Curve: δb Per-Class Stats ===")
    for c in range(6):
        arr = delta_b_per_class[c]
        if len(arr) == 0:
            print(f"class {c}: count=0")
            continue
        mn = min(arr)
        mx = max(arr)
        mean = sum(arr)/len(arr)
        signs = {"pos": sum(1 for x in arr if x > 0),
                 "neg": sum(1 for x in arr if x < 0),
                 "zero": sum(1 for x in arr if x == 0)}
        print(f"class {c}: count={len(arr)} min={mn} max={mx} mean≈{mean:.3e} signs: +{signs['pos']} / -{signs['neg']} / 0={signs['zero']}")

    # Global MI
    # For MI we need delta_b discretized too. We can bin δb into 64 bins:
    db_bins = equal_freq_binning(delta_b_all, bins=64)
    mi_sigmaP = mutual_information(db_bins, sigmaP_bins)
    mi_sigmaQ0 = mutual_information(db_bins, sigmaQ0_bins)
    mi_composite = mutual_information(db_bins, composite_bins)
    print("\nMutual Information (big curve):")
    print(f"  I(δb ; Σ*(P))   = {mi_sigmaP:.6f}")
    print(f"  I(δb ; Σ*(Q0))  = {mi_sigmaQ0:.6f}")
    print(f"  I(δb ; Σ*(composite)) = {mi_composite:.6f}")

    if DO_HASH160:
        for bits in HASH_BITS_LIST:
            mi_hash = mutual_information(db_bins, hash_bins_map[bits])
            print(f"  I(δb ; hash160(P)_{bits}b) = {mi_hash:.6f}")

    # Weighted MI across Σ*(P), Σ*(Q0), Σ*(composite) — simple average (JMI-like)
    if DO_WEIGHTED_MI:
        wmi = (mi_sigmaP + mi_sigmaQ0 + mi_composite) / 3.0
        print(f"\nWeighted MI (Σ*(P), Σ*(Q0), Σ*(composite)) = {wmi:.6f}")

    # δb mod stride slicing (bucket by δb0 % B_STRIDE)
    if DO_B_SLICING:
        mod_buckets = [(int(x) % B_STRIDE) for x in delta_b_all]
        mod_bins = equal_freq_binning(mod_buckets, bins=64)
        mi_mod_sigmaP = mutual_information(mod_bins, sigmaP_bins)
        print(f"\nMI( (δb0 mod {B_STRIDE}); Σ*(P) ) = {mi_mod_sigmaP:.6f}")

    # Lane correlation — we only computed lane 0; to do cross-lane, we generate s_i for i=1..5 and measure δb_i
    cross_lane = []
    if DO_LANE_CORRELATION:
        print("\nComputing lane correlations (δb_i across i=0..5) on a subset ...")
        # subset to maybe 100k keys to limit runtime
        subsetN = min(100_000, SAMPLES)
        delta_b_by_lane = [[] for _ in range(6)]
        # re-run subset deterministically (seed again)
        random.seed(SEED+123)
        for t in range(subsetN):
            k = random.randrange(1, n)
            for i in range(6):
                si = (k * mu_pow(i)) % n
                ai = si % r
                bi = si // r
                cls = classify_class(ai)
                anch_b = ANCHOR_B[cls]
                d = bi - anch_b
                delta_b_by_lane[i].append(d)
        # correlation: simple pairwise rank? We'll do Pearson-like on binned data
        # (heavy exact correlation on huge ints is not ideal; bin first).
        lane_bins = [equal_freq_binning(delta_b_by_lane[i], bins=64) for i in range(6)]
        # compute MI between lane bins
        for i in range(6):
            for j in range(i+1, 6):
                cij = mutual_information(lane_bins[i], lane_bins[j])
                cross_lane.append((i, j, cij))
        print("Lane pair MI estimates:")
        for (i, j, mval) in cross_lane[:10]:
            print(f"  I(δb_{i} ; δb_{j}) ≈ {mval:.6f} ...")
        if len(cross_lane) > 10:
            print("  ... (truncated)")

    # CSV flush
    if CSV_OUTPUT and csv_rows:
        with open(CSV_OUTPUT, "a") as f:
            for row in csv_rows:
                f.write(",".join(str(x) for x in row) + "\n")

    elapsed = time.time() - t0
    print(f"\nTotal keys: {SAMPLES} Elapsed: {elapsed:.2f}s\n")

    # Return collected results for JSON
    out = {
        "p": p,
        "n": n,
        "beta_cuberoot_sanity": pow(beta,3,p) == 1,
        "lam_cube_sanity": pow(LAM,3,n) == 1,
        "mu": MU,
        "mu_squared_is_lam": pow(MU,2,n) == LAM,
        "mu_cubed_is_minus1": pow(MU,3,n) == (n-1)%n,
        "mu_sixth_is_one": pow(MU,6,n) == 1,
        "r": r,
        "q": q,
        "anchor_step": anchor_step,
        "class_counts": class_counts,
        "MI": {
            "I_db_sigmaP": mi_sigmaP,
            "I_db_sigmaQ0": mi_sigmaQ0,
            "I_db_composite": mi_composite,
            "I_db_hash160s": {bits: mutual_information(db_bins, hash_bins_map[bits]) for bits in HASH_BITS_LIST},
        },
        "weighted_MI": wmi if DO_WEIGHTED_MI else None,
        "mod_stride": B_STRIDE if DO_B_SLICING else None,
        "MI_mod_stride_sigmaP": mi_mod_sigmaP if DO_B_SLICING else None,
        "lane_MI": [{"i": i, "j": j, "I": m} for (i,j,m) in cross_lane] if DO_LANE_CORRELATION else []
    }
    return out

#############################
# Small j=0 EC testbed
# y^2 = x^3 + b over small-ish p' with p' % 3 == 1 (β exists).
#############################

def is_prime_simple(x):
    if x < 2: return False
    if x % 2 == 0:
        return x == 2
    r = int(math.isqrt(x))
    for t in range(3, r+1, 2):
        if x % t == 0:
            return False
    return True

def small_j0_curve_primes(count=2):
    # pick primes around ~2^31 where p % 3 == 1
    # not cryptographically heavy; just for structural tests
    arr = []
    base = (1<<31) + 1
    x = base | 1
    while len(arr) < count:
        if x % 3 == 1 and is_prime_simple(x):
            arr.append(x)
        x += 2
    return arr

def small_j0_run():
    if not DO_SMALL_EC:
        return None
    print("\n=== Small-EC j=0 demonstration ===")
    primes = small_j0_curve_primes(count=2)
    results = []
    for idx, p2 in enumerate(primes):
        # pick b != 0 in F_{p2}
        b = 7
        # find β2 s.t. β2^3 = 1 mod p2
        e = (p2-1)//3
        while True:
            a = random.randrange(2, p2-1)
            beta2 = pow(a, e, p2)
            if beta2 != 1:
                break
        print(f"  curve {idx}: p'={p2}, b={b}, β^3 ≡ 1? {pow(beta2,3,p2)==1}")

        # define curve ops
        def add2(P, Q):
            if P is None: return Q
            if Q is None: return P
            x1,y1 = P
            x2,y2 = Q
            if x1 == x2 and (y1 != y2 or y1 == 0): 
                return None
            if x1 == x2:
                lam = (3*x1*x1) * pow(2*y1, -1, p2) % p2
            else:
                lam = (y2 - y1) * pow(x2 - x1, -1, p2) % p2
            x3 = (lam*lam - x1 - x2) % p2
            y3 = (lam*(x1 - x3) - y1) % p2
            return (x3, y3)

        def mul2(k, P):
            if k == 0 or P is None:
                return None
            k = k % p2  # approximate group order with p2 (toy)
            R = None
            Q = P
            while k > 0:
                if k & 1:
                    R = add2(R, Q)
                Q = add2(Q, Q)
                k >>= 1
            return R

        def on_curve2(x, y):
            return (y*y - (x*x*x + b)) % p2 == 0

        # find generator-like point
        while True:
            x = random.randrange(1, p2)
            rhs = (x*x*x + b) % p2
            # naive sqrt: try all y to find a point
            # (this is slow but acceptable on tiny primes; we keep it minimal)
            found = None
            for y in range(1, min(2000, p2)):
                if (y*y) % p2 == rhs:
                    found = (x, y)
                    break
            if found is not None:
                G2 = found
                break

        # measure Σ*-style invariants / δb-likes on small curve
        r2 = int(p2 ** (1.0/6.0))
        q2 = p2 // r2
        delta_b_acc = []
        sP_vals = []
        # define Sigma* for small curve
        def sigma_star2(P, bits=32):
            if P is None:
                return 0
            x, y = P
            par = y & 1
            h = hashlib.sha256()
            h.update(x.to_bytes(4, "big", signed=False))
            h.update(bytes([par]))
            d = h.digest()
            v = int.from_bytes(d, "big")
            return v & ((1<<bits)-1)
        # quick run
        for t in range(EC_SAMPLES):
            k = random.randrange(1, p2)
            P = mul2(k, G2)
            s0 = k
            a0 = s0 % r2
            b0 = s0 // r2
            # anchor class: use step = (p2//6) % r2
            step2 = (p2 // 6) % r2
            c2 = a0 // step2 if step2 != 0 else 0
            c2 = min(c2, 5)
            # anchor b
            anchor_b2 = ((p2 * c2) // 6) // r2
            d = b0 - anchor_b2
            delta_b_acc.append(d)
            sP_vals.append(sigma_star2(P, bits=32))
        # MI
        dbin = equal_freq_binning(delta_b_acc, bins=32)
        sbin = equal_freq_binning(sP_vals, bins=32)
        mi2 = mutual_information(dbin, sbin)
        print(f"   small-curve MI(δb ; Σ*(P)) ≈ {mi2:.6f}")
        results.append({
            "p2": p2,
            "beta2": beta2,
            "MI_db_sigmaP": mi2
        })
    return results

#############################
# JSON key stringify
#############################

def stringify_keys(obj):
    if isinstance(obj, dict):
        return {str(k): stringify_keys(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [stringify_keys(x) for x in obj]
    else:
        return obj

#############################
# MAIN
#############################

def main():
    # Overall run
    random.seed(SEED)

    # Big curve run
    out_big = big_curve_run()
    # Small-EC run
    out_small = small_j0_run()

    # JSON export
    out = {
        "big_curve": out_big,
        "small_ec": out_small,
        "SAMPLES": SAMPLES,
        "EC_SAMPLES": EC_SAMPLES,
        "HASH_BITS_LIST": HASH_BITS_LIST,
        "B_STRIDE": B_STRIDE,
        "USE_COMPOSITE_INVARIANTS": USE_COMPOSITE_INVARIANTS,
        "DO_LANE_CORRELATION": DO_LANE_CORRELATION,
        "DO_WEIGHTED_MI": DO_WEIGHTED_MI,
        "DO_HASH160": DO_HASH160,
        "DO_B_SLICING": DO_B_SLICING,
        "DO_SMALL_EC": DO_SMALL_EC,
        "SEED": SEED
    }
    try:
        with open(JSON_OUTPUT, "w") as f:
            json.dump(stringify_keys(out), f, indent=2)
        print(f"\nWrote JSON summary to: {JSON_OUTPUT}")
    except Exception as e:
        print(f"\n[WARN] JSON export failed: {e}")

if __name__ == "__main__":
    main()
