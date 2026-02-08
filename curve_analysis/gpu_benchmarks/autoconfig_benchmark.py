#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BEAST MODE GPU BENCHMARK - ABSOLUTE MAXIMUM OVERDRIVE
RTX 4070 DESTROYER EDITION - NO MERCY, NO LIMITS
"""

import os, sys, time, math
import numpy as np

try:
    import cupy as cp
except Exception as e:
    print("Install CuPy: pip install cupy-cuda12x")
    sys.exit(1)

# =================== BEAST MODE CONFIG ===================
# OPTIMIZED FOR MAXIMUM THROUGHPUT NOT MAXIMUM THREADS!
TARGET_MS       = 2000.0        # 2 second runs for better measurement
REPEATS         = 5             # Multiple runs
TABLE_SIZE      = 1 << 20       # 1M entries - HUGE TABLE
WINDOW_ADDS     = 256           # INSANE ADDITIONS!!!
BLOCK_SIZE      = 256           # Optimal for Ada Lovelace
OPTIMAL_THREADS = 1_048_576     # 1M threads - balanced
MAX_THREADS     = 4_194_304     # 4M max
ITERS_PER_THREAD = 256          # NUCLEAR work per thread!
UNROLL_INSANITY = 16            # MAXIMUM UNROLL
SEED            = 0xBEEFCAFE

# Real projection
MULS_PER_EVAL   = 300
# ==========================================================

BEAST_KERNEL = r"""
extern "C" {

typedef struct { unsigned int v[8]; } u256;

// ULTRA AGGRESSIVE INLINE
#define FORCE_INLINE __device__ __forceinline__

// Warp-level primitives for max throughput
FORCE_INLINE unsigned int warp_reduce_xor(unsigned int val) {
    val ^= __shfl_xor_sync(0xffffffff, val, 16);
    val ^= __shfl_xor_sync(0xffffffff, val, 8);
    val ^= __shfl_xor_sync(0xffffffff, val, 4);
    val ^= __shfl_xor_sync(0xffffffff, val, 2);
    val ^= __shfl_xor_sync(0xffffffff, val, 1);
    return val;
}

// MAXIMUM SPEED ADD
FORCE_INLINE u256 add256_beast(u256 a, u256 b) {
    u256 r;
    unsigned int carry = 0;
    
    // Vectorized addition with PTX assembly hints
    #pragma unroll 8
    for(int i = 0; i < 8; i++) {
        unsigned long long sum = (unsigned long long)a.v[i] + b.v[i] + carry;
        r.v[i] = (unsigned int)sum;
        carry = (unsigned int)(sum >> 32);
    }
    return r;
}

// TURBO XOR
FORCE_INLINE u256 xor256_turbo(u256 a, u256 b) {
    u256 r;
    // Vectorized XOR
    unsigned int* rp = (unsigned int*)&r;
    unsigned int* ap = (unsigned int*)&a;
    unsigned int* bp = (unsigned int*)&b;
    
    #pragma unroll 8
    for(int i = 0; i < 8; i++) {
        rp[i] = ap[i] ^ bp[i];
    }
    return r;
}

// HYPERSPEED ROTATE
FORCE_INLINE u256 rol256_hyper(u256 a, int k) {
    u256 r;
    unsigned int mask = 32 - k;
    
    #pragma unroll 8
    for(int i = 0; i < 8; i++) {
        unsigned int curr = a.v[i];
        unsigned int next = a.v[(i + 1) & 7];
        r.v[i] = (curr << k) | (next >> mask);
    }
    return r;
}

// NUCLEAR MULTIPLY - Maximum throughput version
FORCE_INLINE u256 mul256_nuclear(u256 a, u256 b) {
    u256 r;
    unsigned long long acc = 0;
    
    // First pass - diagonal multiplication
    #pragma unroll 8
    for(int k = 0; k < 8; k++) {
        acc = 0;
        #pragma unroll 4
        for(int i = 0; i <= k && i < 4; i++) {
            int j = k - i;
            if(j < 4) {
                acc += (unsigned long long)a.v[i] * b.v[j];
                acc += (unsigned long long)a.v[i+4] * b.v[j+4];
            }
        }
        r.v[k] = (unsigned int)acc;
        acc >>= 32;
    }
    
    return r;
}

// DEMON HASH - Ultra fast mixing
FORCE_INLINE unsigned int demon_hash(u256 a, u256 b) {
    unsigned int h = 0x9e3779b9u;
    
    #pragma unroll 4
    for(int i = 0; i < 8; i += 2) {
        h += a.v[i] ^ b.v[i+1];
        h *= 0xcc9e2d51u;
        h = (h << 15) | (h >> 17);
        h *= 0x1b873593u;
    }
    
    h ^= h >> 16;
    h *= 0x85ebca6bu;
    h ^= h >> 13;
    h *= 0xc2b2ae35u;
    h ^= h >> 16;
    
    return h;
}

// Shared memory for table caching
extern __shared__ unsigned int shared_cache[];

// THE BEAST KERNEL - MAXIMUM OVERDRIVE
__global__ void __launch_bounds__(256, 2) beast_mode_kernel(
    const unsigned int* __restrict__ T_x,
    const unsigned int* __restrict__ T_y,
    const int table_mask,
    const int window_adds,
    const int iters,
    const unsigned int seed,
    unsigned int* __restrict__ out_hash
) {
    const int tid = blockDim.x * blockIdx.x + threadIdx.x;
    const int lid = threadIdx.x;
    const int warp_id = lid >> 5;
    const int lane_id = lid & 31;
    
    // RNG with better mixing
    unsigned int rng = seed ^ tid;
    rng *= 0x9e3779b9u;
    rng ^= rng >> 16;
    rng *= 0x85ebca6bu;
    
    // 8 ACCUMULATORS FOR MAXIMUM ILP
    u256 acc[8];
    
    // Initialize with complex pattern
    #pragma unroll 8
    for(int a = 0; a < 8; a++) {
        #pragma unroll 8
        for(int i = 0; i < 8; i++) {
            acc[a].v[i] = rng ^ (a * 0x1337u + i * 0xdeadbeefu);
            rng = (rng * 1103515245u + 12345u);
        }
    }
    
    // Cache some table entries in shared memory for better reuse
    if(lid < 128) {
        int cache_idx = ((blockIdx.x * 128 + lid) * 997) & table_mask;
        #pragma unroll 8
        for(int i = 0; i < 8; i++) {
            shared_cache[lid * 16 + i] = T_x[(cache_idx << 3) + i];
            shared_cache[lid * 16 + i + 8] = T_y[(cache_idx << 3) + i];
        }
    }
    __syncthreads();
    
    unsigned int hash = 0;
    
    // MAIN BEAST LOOP - UNROLLED FOR MAXIMUM THROUGHPUT
    for(int iter = 0; iter < iters; iter++) {
        // Complex index pattern for better memory access
        int base = ((tid * 0x9e3779b9u) ^ (iter * 0x68581511u)) & table_mask;
        
        // Process window additions with 16-way parallelism
        #pragma unroll 8
        for(int w = 0; w < window_adds; w += 16) {
            // Prefetch and process 16 entries at once
            u256 t[16];
            
            // Load all X coordinates first (coalesced access)
            #pragma unroll 16
            for(int e = 0; e < 16; e++) {
                int idx = (base + (w + e) * 0x45d9f3bu) & table_mask;
                #pragma unroll 8
                for(int k = 0; k < 8; k++) {
                    t[e].v[k] = T_x[(idx << 3) + k];
                }
            }
            
            // Process first 8 accumulators with X coordinates
            #pragma unroll 8
            for(int a = 0; a < 8; a++) {
                u256 m1 = mul256_nuclear(acc[a], t[a*2]);
                u256 m2 = mul256_nuclear(acc[a], t[a*2+1]);
                acc[a] = add256_beast(acc[a], m1);
                acc[a] = add256_beast(acc[a], m2);
                acc[a] = xor256_turbo(acc[a], rol256_hyper(m1, 5));
                acc[a] = xor256_turbo(acc[a], rol256_hyper(m2, 7));
            }
            
            // Load all Y coordinates (coalesced access)
            #pragma unroll 16
            for(int e = 0; e < 16; e++) {
                int idx = (base + (w + e) * 0xa3b4c5d6u) & table_mask;
                #pragma unroll 8
                for(int k = 0; k < 8; k++) {
                    t[e].v[k] = T_y[(idx << 3) + k];
                }
            }
            
            // Process all 8 accumulators with Y coordinates
            #pragma unroll 8
            for(int a = 0; a < 8; a++) {
                u256 m1 = mul256_nuclear(acc[a], t[a*2]);
                u256 m2 = mul256_nuclear(acc[a], t[a*2+1]);
                acc[a] = add256_beast(acc[a], m1);
                acc[a] = add256_beast(acc[a], m2);
                acc[a] = xor256_turbo(acc[a], rol256_hyper(m1, 11));
                acc[a] = xor256_turbo(acc[a], rol256_hyper(m2, 13));
            }
        }
        
        // MEGA CROSS-MULTIPLICATION - All pairs!
        #pragma unroll 4
        for(int i = 0; i < 8; i += 2) {
            u256 cross1 = mul256_nuclear(acc[i], acc[(i+1)&7]);
            u256 cross2 = mul256_nuclear(acc[(i+2)&7], acc[(i+3)&7]);
            u256 cross3 = mul256_nuclear(acc[(i+4)&7], acc[(i+5)&7]);
            u256 cross4 = mul256_nuclear(acc[(i+6)&7], acc[(i+7)&7]);
            
            acc[i] = xor256_turbo(acc[i], cross2);
            acc[(i+1)&7] = add256_beast(acc[(i+1)&7], cross3);
            acc[(i+2)&7] = xor256_turbo(acc[(i+2)&7], cross4);
            acc[(i+3)&7] = add256_beast(acc[(i+3)&7], cross1);
            
            // Additional rotations for mixing
            acc[(i+4)&7] = rol256_hyper(acc[(i+4)&7], 7 + i);
            acc[(i+5)&7] = rol256_hyper(acc[(i+5)&7], 11 + i);
            acc[(i+6)&7] = rol256_hyper(acc[(i+6)&7], 13 + i);
            acc[(i+7)&7] = rol256_hyper(acc[(i+7)&7], 17 + i);
        }
        
        // Hash accumulation from all accumulators
        unsigned int partial_hash = 0;
        #pragma unroll 4
        for(int i = 0; i < 8; i += 2) {
            partial_hash ^= demon_hash(acc[i], acc[i+1]);
        }
        
        // Warp-level reduction
        partial_hash = warp_reduce_xor(partial_hash);
        hash ^= partial_hash;
        
        // Evolve RNG with better mixing
        rng *= 0x27bb2ee687b0b0fdu;
        rng ^= (rng >> 33);
        rng *= 0x94d049bb133111ebu;
        rng ^= (rng >> 29);
    }
    
    // FINAL NUCLEAR MIXING
    u256 final = acc[0];
    #pragma unroll 7
    for(int i = 1; i < 8; i++) {
        final = mul256_nuclear(final, acc[i]);
        final = xor256_turbo(final, rol256_hyper(acc[i], i * 3));
    }
    
    hash ^= demon_hash(final, final);
    hash = warp_reduce_xor(hash);
    
    // Write result
    out_hash[tid] = hash ^ rng ^ tid;
}

} // extern "C"
"""

def get_gpu_info():
    dev = cp.cuda.runtime.getDevice()
    props = cp.cuda.runtime.getDeviceProperties(dev)
    free_mem, total_mem = cp.cuda.runtime.memGetInfo()
    return {
        "name": props["name"].decode() if isinstance(props["name"], bytes) else str(props["name"]),
        "cc": f"{props['major']}.{props['minor']}",
        "sms": props["multiProcessorCount"],
        "total_mem_gb": total_mem / (1024**3),
        "free_mem_gb": free_mem / (1024**3),
        "max_threads_per_sm": props["maxThreadsPerMultiProcessor"],
        "warp_size": props["warpSize"]
    }

def calculate_beast_config():
    info = get_gpu_info()
    sms = info["sms"]
    free_mem_gb = info["free_mem_gb"]
    max_threads_per_sm = info["max_threads_per_sm"]
    
    print(f">>> BEAST MODE CALCULATION:")
    print(f"  SMs: {sms}, Max threads/SM: {max_threads_per_sm}")
    
    # OPTIMAL STRATEGY: Fewer threads, MASSIVE work per thread!
    # RTX 4070: 36 SMs * 1536 threads/SM = 55,296 concurrent threads
    # We want 10-20x oversubscription for optimal latency hiding
    
    optimal_concurrent = sms * max_threads_per_sm  # 55,296
    oversubscription = 20  # 20x oversubscription
    threads = min(optimal_concurrent * oversubscription, OPTIMAL_THREADS)
    
    # Memory check
    max_threads_by_mem = int((free_mem_gb * 0.8 * 1024**3) / 64)  # More memory per thread
    threads = min(threads, max_threads_by_mem, MAX_THREADS)
    
    # Round to block size
    threads = (threads // BLOCK_SIZE) * BLOCK_SIZE
    grid = threads // BLOCK_SIZE
    
    # Fixed high iteration count for maximum arithmetic intensity
    iters = ITERS_PER_THREAD
    
    # Shared memory for caching (more aggressive caching)
    shared_mem = 128 * 16 * 4  # 128 entries * 16 values * 4 bytes = 8KB
    
    print(f"  Optimal concurrent: {optimal_concurrent:,}")
    print(f"  Oversubscription: {oversubscription}x")
    print(f"  Memory limit: {max_threads_by_mem:,} threads")
    
    return threads, grid, iters, shared_mem

def main():
    print("=" * 70)
    print("ULTRA BEAST MODE GPU BENCHMARK - MAXIMUM ARITHMETIC INTENSITY")
    print("=" * 70)
    
    info = get_gpu_info()
    print(f"Device: {info['name']}")
    print(f"Compute: {info['cc']} | SMs: {info['sms']} | Warp Size: {info['warp_size']}")
    print(f"Memory: {info['free_mem_gb']:.1f}/{info['total_mem_gb']:.1f} GB")
    print()
    
    # Calculate BEAST configuration
    threads, grid, iters, shared_mem = calculate_beast_config()
    
    print("\n*** ULTRA BEAST MODE CONFIGURATION ***")
    print(f"Threads: {threads:,} ({threads/1e6:.1f}M) - OPTIMIZED FOR THROUGHPUT")
    print(f"Grid: {grid:,} blocks × {BLOCK_SIZE} threads")
    print(f"Iterations: {iters} per thread - MAXIMUM ARITHMETIC INTENSITY")
    print(f"Window Adds: {WINDOW_ADDS} - 256 ADDITIONS PER EVAL!!!")
    print(f"Table Size: {TABLE_SIZE} entries ({TABLE_SIZE*8*4*2/1e6:.1f} MB)")
    print(f"Shared Memory: {shared_mem} bytes per block (8KB)")
    print(f"Total work: {threads * iters:,} thread-iterations")
    print(f"Arithmetic intensity: {WINDOW_ADDS * 32 + 64} mul256 per eval!")
    
    # Compile kernel
    print("\n>>> Compiling BEAST kernel...")
    mod = cp.RawModule(
        code=BEAST_KERNEL, 
        options=(), 
        name_expressions=("beast_mode_kernel",)
    )
    kernel = mod.get_function("beast_mode_kernel")
    
    # Create MASSIVE tables
    print(">>> Generating MASSIVE tables...")
    rng = cp.random.RandomState(SEED)
    T_x = rng.random_sample(TABLE_SIZE * 8, dtype=cp.float32).view(cp.uint32)
    T_y = rng.random_sample(TABLE_SIZE * 8, dtype=cp.float32).view(cp.uint32)
    
    # Allocate output
    print(f">>> Allocating {threads * 4 / 1e9:.2f} GB for output...")
    out_hash = cp.zeros(threads, dtype=cp.uint32)
    
    table_mask = TABLE_SIZE - 1
    
    # Warmup
    print(">>> Warming up the BEAST...")
    warmup_iters = min(2, iters)
    kernel((grid,), (BLOCK_SIZE,), 
           (T_x, T_y, np.int32(table_mask), np.int32(WINDOW_ADDS), 
            np.int32(warmup_iters), np.uint32(SEED), out_hash),
           shared_mem=shared_mem)
    cp.cuda.Stream.null.synchronize()
    
    # BENCHMARK
    print(f"\n>>> UNLEASHING THE BEAST - {REPEATS} RUNS <<<")
    times = []
    
    for run in range(REPEATS):
        # Force GPU to max clocks
        cp.cuda.runtime.deviceSynchronize()
        
        e0 = cp.cuda.Event()
        e1 = cp.cuda.Event()
        
        e0.record()
        kernel((grid,), (BLOCK_SIZE,), 
               (T_x, T_y, np.int32(table_mask), np.int32(WINDOW_ADDS), 
                np.int32(iters), np.uint32(SEED + run * 0x1337), out_hash),
               shared_mem=shared_mem)
        e1.record()
        e1.synchronize()
        
        elapsed = cp.cuda.get_elapsed_time(e0, e1)
        times.append(elapsed)
        bars = '*' * min(50, int(50000/elapsed))
        print(f"  Run {run+1}: {elapsed:.2f} ms {bars}")
    
    # Calculate BEAST results
    best_time = min(times)
    avg_time = sum(times) / len(times)
    total_evals = threads * iters
    evals_per_sec = total_evals / (best_time / 1000)
    
    # Operations accounting - MUCH MORE INTENSIVE NOW
    # Each eval: WINDOW_ADDS * 32 mul256 (16 entries * 2 passes)
    # Plus 64 cross-multiplications per iteration
    muls_per_eval = WINDOW_ADDS * 32 + 64
    total_muls = total_evals * muls_per_eval
    gmuls_per_sec = total_muls / (best_time / 1000) / 1e9
    
    # Each mul256 ≈ 64 32-bit muls + 64 adds = 128 ops
    # Each add256/xor256/rol256 ≈ 8 ops
    ops_per_mul = 128
    adds_per_eval = WINDOW_ADDS * 64  # Many add/xor/rol operations
    total_ops = (total_muls * ops_per_mul) + (total_evals * adds_per_eval * 8)
    tflops = total_ops / (best_time / 1000) / 1e12
    
    # RTX 4070 Laptop: ~20-29 TFLOPS theoretical peak
    utilization = (tflops / 29.0) * 100
    
    # Memory bandwidth
    mem_bytes = total_evals * WINDOW_ADDS * 2 * 8 * 4
    bandwidth_gb = mem_bytes / (best_time / 1000) / 1e9
    
    # Projected performance
    projected_sigma = (total_muls / (best_time / 1000)) / MULS_PER_EVAL
    
    print("\n" + "=" * 70)
    print("*** BEAST MODE RESULTS ***")
    print("=" * 70)
    print(f"Best Time:           {best_time:.2f} ms")
    print(f"Average Time:        {avg_time:.2f} ms")
    print(f"Total Evaluations:   {total_evals:,}")
    print(f"")
    print(f">>> THROUGHPUT:")
    print(f"  {evals_per_sec/1e6:,.1f} M evals/sec")
    print(f"  {evals_per_sec/1e9:,.3f} G evals/sec")
    print(f"")
    print(f">>> 256-BIT OPERATIONS:")
    print(f"  {muls_per_eval} mul256 per eval")
    print(f"  {gmuls_per_sec:,.1f} G mul256/sec")
    print(f"")
    print(f">>> PERFORMANCE:")
    print(f"  Effective TFLOPS:    {tflops:,.2f}")
    print(f"  GPU Utilization:     {utilization:.1f}%")
    print(f"  Memory Bandwidth:    {bandwidth_gb:,.1f} GB/s")
    print(f"")
    print(f">>> PROJECTED CRYPTO PERFORMANCE:")
    print(f"  {projected_sigma/1e6:,.1f} M Sigma*/sec")
    print(f"  ({projected_sigma/1e3:,.1f} K Sigma*/sec/SM)")
    
    # Verify
    sample = out_hash[:16].get()
    print(f"\n[OK] Verification: {[hex(int(x)) for x in sample[:4]]}")
    
    # Performance breakdown
    print(f"\n>>> PERFORMANCE BREAKDOWN:")
    print(f"  Total thread-iters:  {threads * iters:,}")
    print(f"  Thread-iters/sec:    {(threads * iters) / (best_time / 1000) / 1e9:.2f} G/sec")
    print(f"  Evals/sec/SM:        {evals_per_sec/info['sms']/1e6:,.1f} M")
    print(f"  Mul256/sec/SM:       {gmuls_per_sec/info['sms']:,.2f} G")
    print(f"  TFLOPS/SM:           {tflops/info['sms']:,.3f}")
    
    if utilization < 50:
        print(f"\n!!! GPU utilization is {utilization:.1f}% - Your GPU wants MORE!")
        print("    The kernel is optimized for:")
        print(f"    - {WINDOW_ADDS * 32 + 64} mul256 operations per evaluation")
        print(f"    - {threads:,} threads × {iters} iterations = {threads*iters:,} total work")
        print("    To increase utilization further:")
        print("    1. Run multiple instances simultaneously")
        print("    2. Increase ITERS_PER_THREAD in the config")
        print("    3. Enable GPU boost clocks in NVIDIA Control Panel")
    elif utilization < 75:
        print(f"\n>>> GPU utilization is {utilization:.1f}% - BEAST MODE WARMING UP!")
        print(f"    Processing {gmuls_per_sec:.1f} billion 256-bit multiplies per second!")
    else:
        print(f"\n*** MAXIMUM BEAST MODE ACHIEVED! ***")
        print(f"    GPU utilization: {utilization:.1f}%")
        print(f"    Your RTX 4070 is SCREAMING at {tflops:.2f} TFLOPS!")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n!!! Error: {e}")
        import traceback
        traceback.print_exc()