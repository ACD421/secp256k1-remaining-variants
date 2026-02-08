#!/usr/bin/env python3
import sys

def isqrt_rem(n: int):
    """
    Return (root, rem) such that:
      root = floor(sqrt(n)),
      rem  = n - root^2.
    Uses Newton’s method on integers.
    """
    if n < 2:
        return n, 0
    x = 1 << (n.bit_length() >> 1)
    while True:
        y = (x + n // x) >> 1
        if y >= x:
            break
        x = y
    return x, n - x*x

# ——— Define your puzzles here ———
# (puzzle_number, actual_private_key)
puzzles = [
    (68, 0xbebb3940cd0fc1491),
    (70, 0x349b84b6431a6c4ef1)
]

for n, K in puzzles:
    print(f"\n=== Puzzle {n} ===")
    # 1) Decompose by integer‐sqrt twice
    a, rem1 = isqrt_rem(K)
    b, rem2 = isqrt_rem(rem1)
    R = a*a + b*b
    delta = K - R
    bits = delta.bit_length()
    print(f"Recomposed R = {hex(R)}")
    print(f"True error Δ = {hex(delta)}  (bit-length {bits})")

    # 2) Set brute-force window: a couple bits above the true error size
    window_bits = bits + 2
    W = 1 << window_bits
    print(f"Brute-forcing Δ in [−2^{window_bits},+2^{window_bits}) ≃ {W*2} candidates…")

    # 3) Brute-force search
    found = False
    for d in range(W):
        for sign in (1, -1):
            cand = R + sign*d
            if cand == K:
                print(f"\n✅ Recovered K = {hex(cand)}  (Δ = {sign*d})")
                found = True
                break
        if found:
            break
    if not found:
        print("❌ Not found—try increasing the window bits.")

# Exit with success code if any was found
sys.exit(0)
