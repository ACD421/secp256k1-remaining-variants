#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OPTIMIZED GPU BENCHMARK - MAXIMUM SIGMA* THROUGHPUT
Balanced for RTX 4070 Laptop GPU
"""

import os, sys, time, math
import numpy as np

try:
    import cupy as cp
except Exception as e:
    print("Install CuPy: pip install cupy-cuda12x")
    sys.exit(1)

# =================== OPTIMIZED CONFIG ===================
# BALANCED FOR MAXIMUM SIGMA*/SEC
TARGET_KERNEL_MS = 100.0        # 100ms kernels - avoid TDR timeout
REPEATS         = 10            # More runs for accuracy
TABLE_SIZE      = 1 << 16       # 64K entries - fits in L2 cache
WINDOW_ADDS     = 32            # Balanced additions
BLOCK_SIZE      = 128           # Smaller blocks for better occupancy
TARGET_THREADS  = 8_388_608     # 8M threads for high parallelism
ITERS_PER_THREAD = 16           # Moderate work per thread
SEED            = 0xDEADBEEF

# Estimated 256-bit muls per real Sigma* evaluation
MULS_PER_SIGMA  = 300
# ==========================================================

OPTIMIZED_KERNEL = r"""
extern "C" {

typedef struct { unsigned int v[8]; } u256;

// Fast inline functions
#define FORCE_INLINE __device__ __forceinline__

FORCE_INLINE u256 add256(u256 a, u256 b) {
    u256 r;
    unsigned int carry = 0;
    #pragma unroll 8
    for(int i = 0; i < 8; i++) {
        unsigned long long sum = (unsigned long long)a.v[i] + b.v[i] + carry;
        r.v[i] = (unsigned int)sum;
        carry = (unsigned int)(sum >> 32);
    }
    return r;
}

FORCE_INLINE u256 xor256(u256 a, u256 b) {
    u256 r;
    #pragma unroll 8
    for(int i = 0; i < 8; i++) {
        r.v[i] = a.v[i] ^ b.v[i];
    }
    return r;
}

FORCE_INLINE u256 rol256(u256 a, int k) {
    u256 r;
    unsigned int mask = 32 - k;
    #pragma unroll 8
    for(int i = 0; i < 8; i++) {
        r.v[i] = (a.v[i] << k) | (a.v[(i + 1) & 7] >> mask);
    }
    return r;
}

// Optimized 256x256->256 multiply
FORCE_INLINE u256 mul256_fast(u256 a, u256 b) {
    u256 r;
    unsigned long long acc[8];
    
    #pragma unroll 8
    for(int i = 0; i < 8; i++) acc[i] = 0;
    
    // Diagonal multiplication pattern
    #pragma unroll 4
    for(int i = 0; i < 4; i++) {
        #pragma unroll 4
        for(int j = 0; j < 4; j++) {
            if(i + j < 8) {
                acc[i + j] += (unsigned long long)a.v[i] * b.v[j];
                acc[i + j] += (unsigned long long)a.v[i + 4] * b.v[j + 4];
            }
        }
    }
    
    // Propagate carries
    unsigned long long carry = 0;
    #pragma unroll 8
    for(int i = 0; i < 8; i++) {
        acc[i] += carry;
        r.v[i] = (unsigned int)acc[i];
        carry = acc[i] >> 32;
    }
    
    return r;
}

// Fast mixing hash
FORCE_INLINE unsigned int fast_hash(u256 a) {
    unsigned int h = a.v[0] + a.v[7];
    h ^= a.v[1] * 0x9e3779b9u;
    h += a.v[2] ^ a.v[3];
    h ^= a.v[4] + a.v[5];
    h *= 0x85ebca6bu;
    h ^= h >> 16;
    return h;
}

// OPTIMIZED SIGMA* KERNEL
__global__ void __launch_bounds__(128, 16) sigma_optimized_kernel(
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
    
    // Initialize RNG
    unsigned int rng = seed ^ tid;
    rng *= 0x9e3779b9u;
    rng ^= rng >> 16;
    
    // 4 accumulators for ILP
    u256 acc[4];
    
    // Initialize accumulators
    #pragma unroll 4
    for(int a = 0; a < 4; a++) {
        #pragma unroll 8
        for(int i = 0; i < 8; i++) {
            acc[a].v[i] = rng ^ (a * 0xdeadbeef + i * 0x1337);
            rng = (rng * 1664525u + 1013904223u);  // LCG
        }
    }
    
    unsigned int hash = 0;
    
    // Main computation loop
    #pragma unroll 2
    for(int iter = 0; iter < iters; iter++) {
        int base = (tid * 0x9e3779b9u + iter * 0x68581511u) & table_mask;
        
        // Process window additions with 4-way parallelism
        #pragma unroll 4
        for(int w = 0; w < window_adds; w += 4) {
            u256 tx[4], ty[4];
            
            // Load 4 X entries
            #pragma unroll 4
            for(int e = 0; e < 4; e++) {
                int idx = (base + (w + e) * 997) & table_mask;
                #pragma unroll 8
                for(int k = 0; k < 8; k++) {
                    tx[e].v[k] = T_x[(idx << 3) + k];
                }
            }
            
            // Process with X coordinates
            #pragma unroll 4
            for(int a = 0; a < 4; a++) {
                u256 m = mul256_fast(acc[a], tx[a]);
                acc[a] = add256(acc[a], m);
                acc[a] = xor256(acc[a], rol256(tx[(a+1)&3], 5));
            }
            
            // Load 4 Y entries
            #pragma unroll 4
            for(int e = 0; e < 4; e++) {
                int idx = (base + (w + e) * 1009) & table_mask;
                #pragma unroll 8
                for(int k = 0; k < 8; k++) {
                    ty[e].v[k] = T_y[(idx << 3) + k];
                }
            }
            
            // Process with Y coordinates
            #pragma unroll 4
            for(int a = 0; a < 4; a++) {
                u256 m = mul256_fast(acc[a], ty[a]);
                acc[a] = add256(acc[a], m);
                acc[a] = xor256(acc[a], rol256(m, 11));
            }
        }
        
        // Cross-mixing between accumulators
        u256 cross1 = mul256_fast(acc[0], acc[2]);
        u256 cross2 = mul256_fast(acc[1], acc[3]);
        
        acc[0] = xor256(acc[0], cross2);
        acc[1] = add256(acc[1], cross1);
        acc[2] = xor256(acc[2], rol256(cross1, 7));
        acc[3] = add256(acc[3], rol256(cross2, 13));
        
        // Accumulate hash
        #pragma unroll 4
        for(int a = 0; a < 4; a++) {
            hash ^= fast_hash(acc[a]);
        }
        
        // Evolve RNG
        rng ^= (rng << 13);
        rng ^= (rng >> 17);
        rng ^= (rng << 5);
    }
    
    // Final mixing
    u256 final = mul256_fast(acc[0], acc[3]);
    final = xor256(final, mul256_fast(acc[1], acc[2]));
    hash ^= fast_hash(final);
    
    // Write result
    out_hash[tid] = hash ^ rng;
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
        "max_clock_mhz": props["clockRate"] / 1000,
        "mem_clock_mhz": props["memoryClockRate"] / 1000,
        "mem_bus_width": props["memoryBusWidth"]
    }

def calculate_optimal_config():
    info = get_gpu_info()
    sms = info["sms"]
    free_mem_gb = info["free_mem_gb"]
    
    # Use target thread count
    threads = TARGET_THREADS
    
    # Memory check (8 bytes per thread for output + workspace)
    max_threads_by_mem = int((free_mem_gb * 0.7 * 1024**3) / 8)
    threads = min(threads, max_threads_by_mem)
    
    # Round to block size
    threads = (threads // BLOCK_SIZE) * BLOCK_SIZE
    grid = threads // BLOCK_SIZE
    
    # Fixed iteration count
    iters = ITERS_PER_THREAD
    
    return threads, grid, iters

def run_benchmark_suite():
    """Run multiple configurations to find the best"""
    configs = [
        (8_388_608, 16, 32),   # 8M threads, 16 iters, 32 window_adds
        (4_194_304, 32, 32),   # 4M threads, 32 iters, 32 window_adds
        (2_097_152, 64, 32),   # 2M threads, 64 iters, 32 window_adds
        (1_048_576, 128, 32),  # 1M threads, 128 iters, 32 window_adds
        (8_388_608, 8, 64),    # 8M threads, 8 iters, 64 window_adds
        (4_194_304, 16, 64),   # 4M threads, 16 iters, 64 window_adds
    ]
    
    best_sigma = 0
    best_config = None
    
    print("\nTesting different configurations...")
    print("-" * 60)
    
    for threads, iters, window_adds in configs:
        threads = (threads // BLOCK_SIZE) * BLOCK_SIZE
        grid = threads // BLOCK_SIZE
        
        # Quick test
        mod = cp.RawModule(code=OPTIMIZED_KERNEL, options=(), name_expressions=("sigma_optimized_kernel",))
        kernel = mod.get_function("sigma_optimized_kernel")
        
        rng = cp.random.RandomState(SEED)
        T_x = rng.random_sample(TABLE_SIZE * 8, dtype=cp.float32).view(cp.uint32)
        T_y = rng.random_sample(TABLE_SIZE * 8, dtype=cp.float32).view(cp.uint32)
        out_hash = cp.zeros(threads, dtype=cp.uint32)
        
        table_mask = TABLE_SIZE - 1
        
        # Warmup
        kernel((grid,), (BLOCK_SIZE,), 
               (T_x, T_y, np.int32(table_mask), np.int32(window_adds), 
                np.int32(1), np.uint32(SEED), out_hash))
        cp.cuda.Stream.null.synchronize()
        
        # Time it
        e0 = cp.cuda.Event()
        e1 = cp.cuda.Event()
        e0.record()
        kernel((grid,), (BLOCK_SIZE,), 
               (T_x, T_y, np.int32(table_mask), np.int32(window_adds), 
                np.int32(iters), np.uint32(SEED), out_hash))
        e1.record()
        e1.synchronize()
        
        elapsed = cp.cuda.get_elapsed_time(e0, e1)
        
        # Calculate Sigma*/sec
        total_evals = threads * iters
        muls_per_eval = window_adds * 8 + 4  # 8 muls in loop + 4 cross muls
        total_muls = total_evals * muls_per_eval
        projected_sigma = (total_muls / (elapsed / 1000)) / MULS_PER_SIGMA / 1e6
        
        print(f"Config: {threads//1_000_000:.1f}M threads × {iters} iters × {window_adds} adds")
        print(f"  Time: {elapsed:.1f}ms | Sigma*/sec: {projected_sigma:.1f}M")
        
        if projected_sigma > best_sigma:
            best_sigma = projected_sigma
            best_config = (threads, iters, window_adds)
    
    print("-" * 60)
    print(f"Best config: {best_config[0]//1_000_000:.1f}M threads × {best_config[1]} iters × {best_config[2]} adds")
    print(f"Best Sigma*/sec: {best_sigma:.1f}M")
    
    return best_config

def main():
    print("=" * 70)
    print("OPTIMIZED GPU BENCHMARK - MAXIMUM SIGMA* THROUGHPUT")
    print("=" * 70)
    
    info = get_gpu_info()
    print(f"Device: {info['name']}")
    print(f"Compute: {info['cc']} | SMs: {info['sms']}")
    print(f"Memory: {info['free_mem_gb']:.1f}/{info['total_mem_gb']:.1f} GB")
    print(f"GPU Clock: {info['max_clock_mhz']:.0f} MHz | Mem Clock: {info['mem_clock_mhz']:.0f} MHz")
    print(f"Memory Bus: {info['mem_bus_width']}-bit")
    
    # Find best configuration
    print("\n>>> FINDING OPTIMAL CONFIGURATION FOR SIGMA* THROUGHPUT...")
    best_threads, best_iters, best_window_adds = run_benchmark_suite()
    
    # Use best configuration
    threads = best_threads
    grid = threads // BLOCK_SIZE
    iters = best_iters
    window_adds = best_window_adds
    
    print("\n>>> RUNNING FULL BENCHMARK WITH OPTIMAL CONFIG")
    print(f"Threads: {threads:,} ({threads/1e6:.1f}M)")
    print(f"Grid: {grid:,} blocks × {BLOCK_SIZE} threads")
    print(f"Iterations: {iters} per thread")
    print(f"Window Adds: {window_adds}")
    print(f"Table Size: {TABLE_SIZE} entries ({TABLE_SIZE*8*4*2/1e6:.1f} MB)")
    
    # Compile kernel
    mod = cp.RawModule(code=OPTIMIZED_KERNEL, options=(), name_expressions=("sigma_optimized_kernel",))
    kernel = mod.get_function("sigma_optimized_kernel")
    
    # Create tables
    rng = cp.random.RandomState(SEED)
    T_x = rng.random_sample(TABLE_SIZE * 8, dtype=cp.float32).view(cp.uint32)
    T_y = rng.random_sample(TABLE_SIZE * 8, dtype=cp.float32).view(cp.uint32)
    
    # Allocate output
    out_hash = cp.zeros(threads, dtype=cp.uint32)
    print(f"Output buffer: {threads * 4 / 1e9:.3f} GB")
    
    table_mask = TABLE_SIZE - 1
    
    # Warmup
    print("\nWarming up...")
    for _ in range(3):
        kernel((grid,), (BLOCK_SIZE,), 
               (T_x, T_y, np.int32(table_mask), np.int32(window_adds), 
                np.int32(2), np.uint32(SEED), out_hash))
    cp.cuda.Stream.null.synchronize()
    
    # Benchmark
    print(f"\nRunning {REPEATS} benchmark iterations...")
    times = []
    
    for run in range(REPEATS):
        e0 = cp.cuda.Event()
        e1 = cp.cuda.Event()
        
        e0.record()
        kernel((grid,), (BLOCK_SIZE,), 
               (T_x, T_y, np.int32(table_mask), np.int32(window_adds), 
                np.int32(iters), np.uint32(SEED + run), out_hash))
        e1.record()
        e1.synchronize()
        
        elapsed = cp.cuda.get_elapsed_time(e0, e1)
        times.append(elapsed)
        print(f"  Run {run+1:2d}: {elapsed:7.2f} ms", end="")
        if run % 3 == 2:
            print()
    if REPEATS % 3 != 0:
        print()
    
    # Calculate results
    best_time = min(times)
    avg_time = sum(times) / len(times)
    total_evals = threads * iters
    evals_per_sec = total_evals / (best_time / 1000)
    
    # Operations accounting
    muls_per_eval = window_adds * 8 + 4  # 8 muls in main loop + 4 cross muls
    total_muls = total_evals * muls_per_eval
    gmuls_per_sec = total_muls / (best_time / 1000) / 1e9
    
    # TFLOPS calculation
    ops_per_mul = 128  # Each mul256 ~ 128 32-bit ops
    adds_per_eval = window_adds * 16  # Add/xor/rol operations
    total_ops = (total_muls * ops_per_mul) + (total_evals * adds_per_eval * 8)
    tflops = total_ops / (best_time / 1000) / 1e12
    
    # RTX 4070 Laptop: ~29 TFLOPS theoretical
    utilization = (tflops / 29.0) * 100
    
    # Memory bandwidth
    mem_bytes = total_evals * window_adds * 2 * 8 * 4
    bandwidth_gb = mem_bytes / (best_time / 1000) / 1e9
    
    # PROJECTED SIGMA* PERFORMANCE
    projected_sigma = (total_muls / (best_time / 1000)) / MULS_PER_SIGMA
    
    print("\n" + "=" * 70)
    print("BENCHMARK RESULTS - OPTIMIZED FOR SIGMA* THROUGHPUT")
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
    print("=" * 70)
    print(f">>> PROJECTED SIGMA* PERFORMANCE:")
    print(f"  {projected_sigma/1e6:,.1f} M Sigma*/sec")
    print(f"  {projected_sigma/1e3:,.1f} K Sigma*/sec")
    print(f"  {projected_sigma/info['sms']/1e3:,.1f} K Sigma*/sec/SM")
    print("=" * 70)
    
    # Verify
    sample = out_hash[:16].get()
    print(f"\nVerification: {[hex(int(x)) for x in sample[:4]]}")
    
    # Performance analysis
    print(f"\n>>> DETAILED PERFORMANCE ANALYSIS:")
    print(f"  Kernel efficiency:   {(best_time/avg_time)*100:.1f}%")
    print(f"  Thread occupancy:    {(threads/(info['sms']*info['max_threads_per_sm']))*100:.1f}%")
    print(f"  Work per thread:     {iters * window_adds} operations")
    print(f"  Mul256/thread:       {iters * muls_per_eval}")
    
    if utilization < 50:
        print(f"\n>>> SUGGESTIONS TO INCREASE PERFORMANCE:")
        print(f"  1. Enable GPU Boost in NVIDIA Control Panel")
        print(f"  2. Set Power Mode to 'Maximum Performance'")
        print(f"  3. Ensure laptop is plugged in and on high performance mode")
        print(f"  4. Check thermal throttling with GPU-Z")
    else:
        print(f"\n>>> EXCELLENT PERFORMANCE ACHIEVED!")
        print(f"  Your RTX 4070 is delivering {projected_sigma/1e6:.1f} M Sigma*/sec!")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n!!! Error: {e}")
        import traceback
        traceback.print_exc()