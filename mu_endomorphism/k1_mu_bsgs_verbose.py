#!/usr/bin/env python3
import argparse, sys, math, os, random
from collections import defaultdict

# --- secp256k1 parameters ---
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
Gx= 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
Gy= 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
G = (Gx, Gy)

# GLV constants (standard for secp256k1)
beta = 0x7ae96a2b657c07106e64479eac3434e99cf0497512f58995c1396c28719501ee
lmbda = 0x5363ad4cc05c30e0a5261c028812645a122e22ea20816678df02967c1b23bd72
mu = (lmbda + 1) % n # μ = λ + 1

# --- finite field / EC ops (affine, demonstrative correctness, not constant-time) ---
def inv_mod(a, m): return pow(a, -1, m)

def ec_neg(P):
    if P is None: return None
    x,y = P
    return (x, (-y) % p)

def ec_add(P, Q):
    if P is None: return Q
    if Q is None: return P
    x1,y1 = P; x2,y2 = Q
    if x1 == x2:
        if (y1 + y2) % p == 0:
            return None
        # doubling
        lam = (3 * x1 * x1) * inv_mod((2*y1) % p, p) % p
    else:
        lam = ((y2 - y1) * inv_mod((x2 - x1) % p, p)) % p
    x3 = (lam*lam - x1 - x2) % p
    y3 = (lam * (x1 - x3) - y1) % p
    return (x3, y3)

def ec_mul(k, P):
    k %= n
    R = None
    Q = P
    while k:
        if k & 1: R = ec_add(R, Q)
        Q = ec_add(Q, Q)
        k >>= 1
    return R

# Endomorphisms on points
def phi_lambda(P):
    # (x,y) -> (β x, y)
    if P is None: return None
    x,y = P
    return ((x * beta) % p, y)

def psi_mu(P):
    # ψ_μ = Id + φ_λ
    return ec_add(P, phi_lambda(P))

# Compressed pubkey helpers
def lift_x(compressed_hex):
    h = compressed_hex.lower()
    if not (h.startswith("02") or h.startswith("03")) or len(h) != 66:
        raise ValueError("compressed pubkey must be 66 hex chars, starts with 02/03")
    sign = int(h[:2], 16) & 1
    x = int(h[2:], 16)
    # y^2 = x^3 + 7
    y2 = (pow(x,3,p) + 7) % p
    y = pow(y2, (p+1)//4, p) # because p ≡ 3 mod 4
    if (y & 1) != sign:
        y = (-y) % p
    return (x, y)

def compress(P):
    if P is None: return None
    x,y = P
    return ("02" if (y & 1)==0 else "03") + f"{x:064x}"

# Exact floor sixth root
def floor_root_six(N):
    lo, hi = 0, 1<<48 # safe upper bound
    while lo + 1 < hi:
        mid = (lo+hi)//2
        if mid**6 <= N: lo = mid
        else: hi = mid
    return lo

# Σ and Σ★ over [6]P
def Sigma_of_W6(W6):
    if W6 is None: return (0,0,0)
    x0, y0 = W6
    X = [x0 % p, (x0*beta) % p, (x0*beta*beta) % p]
    X.sort()
    return tuple(X)

def Sigma_star_of_W6(W6):
    if W6 is None: return ((0,0,0), 0, 0)
    x0,y0 = W6
    sig = Sigma_of_W6(W6)
    # slot of x0 inside sorted triple
    slot = [sig[0], sig[1], sig[2]].index(x0 % p)
    par0 = y0 & 1
    # second parity: y of [6]ψ_μ(P) = [6]P + φ_λ([6]P)
    W6_phi = ( (x0*beta) % p, y0 )
    W6_psi = ec_add(W6, W6_phi)
    par1 = 0 if W6_psi is None else (W6_psi[1] & 1)
    return (sig, slot, par0, par1)

# Pretty bits
def h(x): return "None" if x is None else hex(x)
def bits(n_): return int(math.log2(n_)) + 1

# ---------------- CLI / main ----------------
def main():
    ap = argparse.ArgumentParser(description="Verbose secp256k1 μ-MITM demo")
    ap.add_argument("--k", help="secret scalar (hex or 'random' or integer); if present, P is derived from k")
    ap.add_argument("--pub", help="compressed pubkey hex (02/03 + 64 hex)")
    ap.add_argument("--M", type=int, default=1<<16, help="baby/giant split size (default 65536; real ~2_640_000)")
    ap.add_argument("--lanes", type=str, default="0,1,2,3,4,5", help="μ-lanes to try (comma list of 0..5)")
    ap.add_argument("--seed", type=int, default=None, help="PRNG seed for --k random")
    args = ap.parse_args()

    # Sanity
    if not args.k and not args.pub:
        ap.error("Provide --k or --pub")
    if args.k and args.pub:
        print("[info] Both --k and --pub provided; using --k for full truth-table demo.\n")

    # ---- 0) Verify endomorphism identities ----
    print("=== Step 0: Verify group/endomorphism identities ===")
    print(f"p = {p}")
    print(f"n = {n}")
    print(f"beta^3 mod p == 1? {pow(beta,3,p) == 1}")
    print(f"lambda^3 mod n == 1? {pow(lmbda,3,n) == 1}")
    print(f"mu = lambda + 1 mod n: {mu}")
    print(f"mu^2 == lambda? {pow(mu,2,n) == lmbda}")
    print(f"mu^3 == -1 mod n? {pow(mu,3,n) == (n-1)%n}")
    print(f"mu^6 == 1 mod n? {pow(mu,6,n) == 1}")
    # Check φ_λ(P) == λP for a random point
    R = ec_mul(random.randrange(1, 1<<64), G)
    lamR = ec_mul(lmbda, R)
    phiR = phi_lambda(R)
    print(f"phi_lambda(P) equals lambda*P for a random P? {phiR == lamR}\n")

    # ---- 1) r = floor(n^(1/6)) ----
    r = floor_root_six(n)
    print("=== Step 1: Sixth-root scale r ===")
    print(f"r = floor(n^(1/6)) = {r} (~2^{math.log2(r):.2f})")
    print(f"Check: r^6 <= n < (r+1)^6 ? {r**6 <= n < (r+1)**6}\n")

    # ---- 2) Get P, and optional known k ----
    if args.k:
        if args.k.lower() == "random":
            if args.seed is not None:
                random.seed(args.seed)
            k = random.randrange(1, n-1)
        else:
            k = int(args.k, 0)
        k %= n
        P = ec_mul(k, G)
        print("=== Step 2: Using known secret k ===")
        print(f"k = {k} (0x{k:x})")
        print(f"P = k*G = ({h(P[0])}, {h(P[1])})")
    else:
        P = lift_x(args.pub)
        print("=== Step 2: Using provided public key ===")
        print(f"P (from compressed) = ({h(P[0])}, {h(P[1])})")
        k = None
    print(f"Compressed(P) = {compress(P)}\n")

    # ---- 3) μ-orbit, [6] mapping, Σ and Σ★ invariance ----
    print("=== Step 3: μ-orbit and Σ / Σ★ on [6]P ===")
    W6_list = []
    Sigs = []
    SigStars = []
    Qi = P
    for i in range(6):
        W6 = ec_mul(6, Qi)
        sig = Sigma_of_W6(W6)
        sigs = Sigma_star_of_W6(W6)
        W6_list.append(W6); Sigs.append(sig); SigStars.append(sigs)
        print(f"i={i}: ψ_μ^{i}(P) compressed = {compress(Qi)}")
        print(f" [6]ψ_μ^{i}(P) x = 0x{W6[0]:x}")
        print(f" Σ([6]·) = {tuple(hex(x) for x in sig)}")
        print(f" Σ★([6]·)= (Σ, slot, y_par, y_par_after_ψ) = {sigs}\n")
        Qi = psi_mu(Qi)
    print(f"Check: Σ equal across all i? {len(set(Sigs))==1}")
    print("Note: Σ★ differs only by the tiny slot/parity bits between halves (i vs i+3).\n")

    # ---- 4) (Optional) truth-table of s_i, a_i, b_i when k is known ----
    if k is not None:
        print("=== Step 4 (truth table): s_i = k·μ^i mod n, and decomposition by r ===")
        for i in range(6):
            mu_i = pow(mu, i, n)
            s_i = (k * mu_i) % n
            a_i = s_i % r
            b_i = s_i // r
            print(f"i={i}: μ^i mod n = {mu_i}")
            print(f" s_i = {s_i}")
            print(f" a_i = {a_i} (< r? {a_i<r})")
            print(f" b_i = {b_i}\n")

    # ---- 5) MITM parameters ----
    lanes = [int(x) for x in args.lanes.split(",") if x.strip()!=""]
    M = int(args.M)
    print("=== Step 5: MITM parameters ===")
    print(f"lanes = {lanes}")
    print(f"M (baby/giant split) = {M}")
    print(f"Memory rough (Σ★ keys): ~ {M * (3*32 + 2) / (1024*1024):.1f} MB (Python tuples add overhead)")
    print("Note: for a *real* run you want M ≈ sqrt(r) ≈ 2_640_000 (hundreds of MB in Python).")
    print("This demo will work with small M only if the hit lies in the reduced window.\n")

    # Precompute [6]G, [6](rG)
    sixG = ec_mul(6, G)
    six_rG = ec_mul((6 * r) % n, G)
    six_rG_neg = ec_neg(six_rG)

    # ---- 6) Baby table H[ Σ★([6](jG)) ] = j ----
    print("=== Step 6: Build baby table H[Σ★([6](jG))]=j for j in [0, M) ===")
    H = dict()
    cur = None # [6](0*G)
    for j in range(M):
        sigstar = Sigma_star_of_W6(cur)
        # keep first j for any duplicate signature (rare but possible small-M collisions)
        if sigstar not in H:
            H[sigstar] = j
        if j < 3:
            print(f" sample baby j={j}: Σ★= {sigstar}")
        cur = ec_add(cur, sixG)
    print(f"Baby table size = {len(H)} unique Σ★ entries (out of M={M})\n")

    # ---- 7) Giants: for each lane i, walk t and check Σ★([6](ψ^i(P) - t rG)) ----
    print("=== Step 7: Giant steps per lane i, seeking Σ★ hit ===")
    for i in lanes:
        Qi = P
        for _ in range(i): Qi = psi_mu(Qi)
        W6_Qi = ec_mul(6, Qi)
        cur = W6_Qi
        print(f"[lane i={i}] start compressed ψ^i(P) = {compress(Qi)}")
        for t in range(M):
            sigstar = Sigma_star_of_W6(cur)
            if t < 3:
                print(f" t={t}: Σ★([6](ψ^i(P) - t r G)) = {sigstar}")
            j = H.get(sigstar)
            if j is not None:
                print(f"\n>>> HIT on lane i={i} at t={t} matching baby j={j}")
                a_i = j
                b_i = t
                s_i = (a_i + b_i * r) % n
                mu_i = pow(mu, i, n)
                mu_i_inv = inv_mod(mu_i, n)
                k_rec = (s_i * mu_i_inv) % n
                print(f"a_i={a_i}, b_i={b_i}, r={r}")
                print(f"s_i = a_i + b_i * r = {s_i}")
                print(f"μ^i mod n = {mu_i}")
                print(f"(μ^i)^{-1} = {mu_i_inv}")
                print(f"Recovered k = {k_rec} (0x{k_rec:x})")
                print(f"Verify k*G == P? {ec_mul(k_rec, G) == P}")
                if k is not None:
                    print(f"Compare against true k: {k_rec == k}")
                print("\nDONE.\n")
                return 0
            # step t -> t+1 : subtract [6](rG)
            cur = ec_add(cur, six_rG_neg)

        print(f"[lane i={i}] No hit within t < M={M}. Try larger M or other lanes.\n")

    print("Search exhausted without a hit in given window. Increase --M near sqrt(r) for a real run.")
    return 1

if __name__ == "__main__":
    sys.exit(main())
