#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
mu_anchor_sigcheck.py

A Windows-friendly full tester for:
1) μ-structure + anchor claims on secp256k1
2) b residual clustering around q/6 anchors
3) linear constraints among (b_i)
4) ECDSA nonce reuse or bias detection from JSON txs

Run:
  python mu_anchor_sigcheck.py --random-keys 50000 --check-anchors --check-residuals
  python mu_anchor_sigcheck.py --ecdsa-json tx1.json tx2.json ...
"""

import sys, json, math, argparse, random, hashlib
from collections import Counter, defaultdict

# === secp256k1 parameters ===
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
G  = (Gx, Gy)

# 6th-root scale
r = 6981463658331  # floor(n^(1/6))
q = n // r
rem = n % r

# Endomorphism constants
beta = 0x7AE96A2B657C07106E64479EAC3434E99CF0497512F58995C1396C28719501EE % p
lam  = 0x5363AD4CC05C30E0A5261C028812645A122E22EA20816678DF02967C1B23BD72 % n
mu   = (lam + 1) % n

###############################
# Modular arithmetic & EC ops #
###############################
def modinv(a, m):
    return pow(a, -1, m)

def tonelli(y2):
    return pow(y2, (p+1)//4, p)

def to_jac(P):
    if P is None: return (0, 1, 0)
    x, y = P
    return (x % p, y % p, 1)

def from_jac(J):
    X, Y, Z = J
    if Z == 0: return None
    Zi = modinv(Z, p)
    Zi2 = (Zi*Zi) % p
    x = (X*Zi2) % p
    y = (Y*Zi2*Zi) % p
    return (x, y)

def j_double(J):
    X1, Y1, Z1 = J
    if Z1 == 0 or Y1 == 0: return (0, 1, 0)
    S = (4 * X1 * (Y1*Y1 % p)) % p
    M = (3 * X1 * X1) % p
    X3 = (M*M - 2*S) % p
    Y3 = (M*(S - X3) - 8*(Y1*Y1 % p)*(Y1*Y1 % p)) % p
    Z3 = (2 * Y1 * Z1) % p
    return (X3, Y3, Z3)

def j_add(J1, J2):
    X1, Y1, Z1 = J1
    X2, Y2, Z2 = J2
    if Z1 == 0: return J2
    if Z2 == 0: return J1

    Z1Z1 = (Z1*Z1) % p
    Z2Z2 = (Z2*Z2) % p
    U1 = (X1*Z2Z2) % p
    U2 = (X2*Z1Z1) % p
    S1 = (Y1*Z2*Z2Z2) % p
    S2 = (Y2*Z1*Z1Z1) % p

    if U1 == U2:
        if S1 != S2:
            return (0, 1, 0)
        return j_double(J1)

    H = (U2 - U1) % p
    I = (4 * H * H) % p
    J = (H * I) % p
    r_ = (2 * (S2 - S1)) % p
    V = (U1 * I) % p

    X3 = (r_*r_ - J - 2*V) % p
    Y3 = (r_*(V - X3) - 2*S1*J) % p
    Z3 = ((Z1 + Z2)*(Z1 + Z2) - Z1Z1 - Z2Z2) % p
    Z3 = (Z3 * H) % p
    return (X3, Y3, Z3)

def ec_add(P, Q):
    return from_jac(j_add(to_jac(P), to_jac(Q)))

def ec_double(P):
    return from_jac(j_double(to_jac(P)))

def ec_mul(k, P):
    if P is None or k % n == 0: return None
    k %= n
    J = (0, 1, 0)
    B = to_jac(P)
    while k > 0:
        if k & 1:
            J = j_add(J, B)
        B = j_double(B)
        k >>= 1
    return from_jac(J)

def ec_neg(P):
    if P is None: return None
    x, y = P
    return (x, (-y) % p)

def lift_compressed(hex_str):
    h = hex_str.lower()
    if h.startswith("0x"): h = h[2:]
    if len(h) != 66 or h[:2] not in ("02", "03"):
        raise ValueError("Compressed pubkey must be 33 bytes hex starting 02/03")
    prefix = int(h[:2], 16)
    x = int(h[2:], 16)
    y2 = (pow(x, 3, p) + 7) % p
    y = tonelli(y2)
    if (y & 1) != (prefix & 1):
        y = (-y) % p
    return (x, y)

#############################################
# Step A: Endomorphism sanity & per-lane b  #
#############################################
def check_endomorphisms():
    print("Endomorphism sanity:")
    print(f"beta^3 mod p == 1? {pow(beta, 3, p) == 1}")
    print(f"lambda^3 mod n == 1? {pow(lam, 3, n) == 1}")
    print(f"mu = lambda + 1 mod n = {mu}")
    print(f"mu^2 == lambda? {pow(mu, 2, n) == lam}")
    print(f"mu^3 == -1 mod n? {pow(mu, 3, n) == (n-1) % n}")
    print(f"mu^6 == 1 mod n? {pow(mu, 6, n) == 1}\n")

def lane_oracle(k):
    """Return s_i, a_i, b_i for i=0..5."""
    out = []
    mu_pows = [pow(mu, i, n) for i in range(6)]
    for i in range(6):
        s_i = (k * mu_pows[i]) % n
        a_i = s_i % r
        b_i = s_i // r
        out.append((s_i, a_i, b_i))
    return out

#######################################
# Step B: Anchor and residual testing #
#######################################
def anchor_a(i):
    """a_0 at anchor i*n/6 for i=0..6."""
    k_anchor = (n * i) // 6
    return k_anchor % r

def anchor_b(i):
    """b_0 at anchor i*n/6."""
    k_anchor = (n * i) // 6
    return k_anchor // r

def test_anchors_and_residuals(num_keys=10000, check_residuals=False):
    print("=== Anchor and residual tests ===")
    print(f"n = {n}")
    print(f"r = {r}  (~2^{math.log2(r):.3f})")
    print(f"q = n//r = {q}  (~2^{math.log2(q):.3f})")
    print(f"rem = n % r = {rem}\n")

    anchorA = [anchor_a(i) for i in range(7)]
    anchorB = [anchor_b(i) for i in range(7)]

    print("Anchors (i from 0..6):")
    for i in range(7):
        print(f"  i={i}: a={anchorA[i]}, b≈{anchorB[i]}")
    print()

    # Test special keys at anchors
    for i in range(1,6):
        k_anchor = (n * i)//6
        orb = lane_oracle(k_anchor)
        s0,a0,b0 = orb[0]
        print(f"k = {i}n/6: a0={a0}, b0={b0}  expected b0 = {anchorB[i]}")
        print(f"   δb0 = b0 - anchorB = {b0 - anchorB[i]}")
    print()

    # For random keys: classify into a_0 bucket, observe residual δb0
    buckets = defaultdict(list)    # per-class residuals b0 - anchor b
    counts = Counter()
    anch_step = (n // 6) % r  # "n/6 mod r" which is equal to anchorA[1] (expected)
    print(f"Anchor step (n/6 mod r): {anch_step}  (expected {anchorA[1]})\n")

    for _ in range(num_keys):
        k = random.randrange(1, n)
        s0,a0,b0 = lane_oracle(k)[0]
        # determine which class using a0
        # we find i such that anchorA[i] <= a0 < anchorA[i+1], with wrap-around
        i_class = None
        for i in range(6):
            if anchorA[i] <= a0 < anchorA[i+1]:
                i_class = i
                break
        if i_class is None:
            if a0 >= anchorA[5]:
                i_class = 5
            else:
                i_class = 0

        delta_b0 = b0 - anchorB[i_class]
        buckets[i_class].append(delta_b0)
        counts[i_class] += 1

    print("Per-class sample sizes:", dict(counts))
    for i in range(6):
        arr = buckets[i]
        if not arr:
            continue
        mean = sum(arr)/len(arr)
        min_val = min(arr)
        max_val = max(arr)
        print(f"class {i}: δb0 min={min_val}, max={max_val}, mean={mean:.2f}")

        # If requested, do crude uniformity test: e.g. bucket into 10 bins and count hits
        if check_residuals:
            import numpy as np  # If numpy not available, skip
            try:
                arrnp = np.array(arr, dtype=object)
                # fold into range mod (q/6) for better view? or just check sign distribution
                print(f"  sign counts: <0 -> {int((arrnp<0).sum())}, ==0 -> {int((arrnp==0).sum())}, >0 -> {int((arrnp>0).sum())}")
            except Exception as e:
                print("  (skipping numpy-style tests)")

    print("\nObservation:")
    print("  If δb0 spans almost full 2^213 scale uniformly for each class, there is no small residual structure.")
    print("  If δb0 clusters near 0 at scale << 2^213, that would be evidence your class-based approach collapses b.\n")

#############################
# Step C: ECDSA from JSONs  #
#############################
# Parse DER sigscript: 0x30.. r, s etc.; compute z = SHA256^2 of raw tx?
# We will just parse sigscript r/s/pk and let you supply pre-image if needed.
# We can still check for nonce reuse by comparing (r, pubkey).

def parse_der_signature(sighex):
    """Parse DER signature: 30 ll 02 lr rr.. 02 ls ss.. optionally SIGHASH at end (we ignore).
    Returns (r, s).
    """
    h = bytes.fromhex(sighex)
    if len(h) < 2 or h[0] != 0x30:
        raise ValueError("Not a DER sequence")
    # This is simplistic; assume canonical structure.
    idx = 2
    if h[1] > len(h) - 2:
        # maybe parse using actual length
        pass

    if h[idx] != 0x02:
        raise ValueError("Expected integer for r")
    idx += 1
    lr = h[idx]; idx += 1
    r_bytes = h[idx:idx+lr]; idx += lr
    r = int.from_bytes(r_bytes, 'big')

    if h[idx] != 0x02:
        raise ValueError("Expected integer for s")
    idx += 1
    ls = h[idx]; idx += 1
    s_bytes = h[idx:idx+ls]; idx += ls
    s = int.from_bytes(s_bytes, 'big')

    return r, s

def check_ecdsa_json(files):
    """
    For each input JSON (from your provided txs), attempt to extract (r,s,pubkey).
    Group by pubkey and check for nonce reuse (same r).
    If present, 'two-sig same r' attack recovers private key.
    """
    print("\n=== ECDSA JSON analysis ===")
    sigs_by_pub = defaultdict(list)

    for fname in files:
        with open(fname, 'r') as f:
            data = json.load(f)
        txid = data.get('txid')
        inputs = data.get('inputs', [])
        for i, vin in enumerate(inputs):
            # parse sigscript
            sigscript = vin.get('sigscript', '')
            if not sigscript:
                continue
            # Many sigscripts look like: "4730...0121 03pubkey"
            # We parse the leading 0x47.. 0x30 <DERsig> 0x01 (sighash) then pubkey
            sh = sigscript
            if sh.startswith("0x"): sh = sh[2:]
            try:
                # naive: parse prefix 0x47 length etc
                # more robust: find '30' marker and parse until s done
                idx_30 = sh.find("30")
                if idx_30 < 0:
                    continue
                # find start of pubkey (02/03 or 04)
                idx_pk2 = sh.find("02", idx_30+2)
                idx_pk3 = sh.find("03", idx_30+2)
                idx_pk4 = sh.find("04", idx_30+2)
                candidates = [c for c in [idx_pk2, idx_pk3, idx_pk4] if c != -1]
                pk_pos = min(candidates) if candidates else None
                if pk_pos is None:
                    continue
                derhex = sh[idx_30:pk_pos]
                pubhex = sh[pk_pos:]
                # remove probable sighash at end of DER if present (01)
                if derhex.endswith("01"):
                    derhex = derhex[:-2]
                r, s = parse_der_signature(derhex)
                sigs_by_pub[pubhex].append((txid, r, s))
            except Exception as e:
                print(f"[warn] could not parse sig from {fname}, input {i}: {e}")

    # Analyze per pubkey
    reused = []
    for pub, entries in sigs_by_pub.items():
        print(f"\nPubkey: {pub}")
        print(f"  {len(entries)} signature(s)")
        # check repeated r
        rs_map = defaultdict(list)
        for (txid, r, s) in entries:
            rs_map[r].append((txid, s))
        for r, arr in rs_map.items():
            if len(arr) > 1:
                print(f"  Nonce reuse DETECTED: r={r}")
                for (txid, s) in arr:
                    print(f"    tx {txid}: s={s}")
                reused.append((pub, r, arr))
            else:
                print(f"  r={r} (unique)")

    if not reused:
        print("\nNo nonce reuse found in provided JSONs (based on sigscript).")
    else:
        print("\nEXPLOIT LINK:")
        print("  If two signatures with same (r, pubkey) exist, ECDSA leaks private d.")
        print("  You can recover k and then d using standard formulas:\n")
        print("    k = (z1 - z2)/(s1 - s2) mod n")
        print("    d = (s1 * k - z1)/r mod n\n")
        print("  Note: You need 'z' (hash of msg) -- not included in sigscript alone.\n")

#######################
# Command-line driver #
#######################
def main():
    ap = argparse.ArgumentParser(description="μ-anchor residual tester + ECDSA sig analyzer")
    ap.add_argument("--random-keys", type=int, default=10000,
                    help="number of random keys to test anchor/residual behavior")
    ap.add_argument("--check-anchors", action="store_true",
                    help="run anchor tests for k=i*n/6 and random key classification")
    ap.add_argument("--check-residuals", action="store_true",
                    help="if set, tries extra stats on residuals")
    ap.add_argument("--ecdsa-json", nargs="*", default=[],
                    help="JSON files containing the transactions with sigscripts to analyze")
    args = ap.parse_args()

    print("=== μ/Anchor/Signature Test Harness ===\n")
    check_endomorphisms()

    if args.check_anchors:
        test_anchors_and_residuals(num_keys=args.random_keys, check_residuals=args.check_residuals)

    if args.ecdsa_json:
        check_ecdsa_json(args.ecdsa_json)

    print("\n--- Done ---")

if __name__ == "__main__":
    main()
