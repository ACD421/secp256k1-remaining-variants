# secp256k1 Remaining Research

Additional research iterations and experimental scripts covering the full breadth of secp256k1 cryptographic research.

## Structure

### backdoor_investigation/
ECC backdoor pattern analysis, XOR recovery tests, magic fraction analysis, multiplier pattern decoding (36 files)

### cascade_attacks/
Cascade backdoor implementations, neighborhood attacks (7^16 precision), multi-scale field-aware formulas, data preservation anomaly (31 files)

### ga_variants/
Genetic algorithm variants: adaptive hex, transformer attention, multi-target lattice, FF1 scaling, group theory solvers, DeathNote resonance, diversity constraint experiments (46 files)

### multi_curve/
Multi-curve ECC GA tests across different elliptic curves, FF backup variants, coinformation network attack (18 files)

### ecc_analysis/
Deep ECC structure analysis: torus topology, geodesic attacks, mu-lambda attacks, algebraic structure, vulnerability validation (30 files)

### hash160_analysis/
Hash160 deep pattern analysis: Julia sets, null hypothesis testing, buffer underflow, information leakage detection, RIPEMD-160 implementation (27 files)

### mtgox_gox/
Mt. Gox 1FEEX solver variants, keypool sequence cracking, PHP microsecond GPU recovery (13 files)

### mu_endomorphism/
Mu-endomorphism analysis: BSGS key recovery, CRT attacks, GLV six-lanes demo, residual profiling (14 files)

### null_zero_resonance/
Zero resonance attacks, sparse key collision, byte resonance, null interference patterns, edge case forcing (16 files)

### fiber_manifold/
Fiber structure analysis, quantum manifold exploration, GF(3) pipeline tests, computational substrate (9 files)

### misc_crypto/
Puzzle solvers (135, 140, 160), Jericho convergence engine, SAT encoding, Pollard rho, system utilities (45 files)

### sgm_variants/
SGM research iterations: coalition locking, personal AI, self-improving AI, GPT/transformer variants, academia, benchmarks, experiments (37 files)

## Requirements

- Python 3.10+
- NumPy, SciPy, matplotlib
- ecdsa, hashlib, coincurve
- PyTorch (for SGM transformer variants)
- CuPy (for GPU variants)

## License

MIT
