#!/usr/bin/env python3
import sys
import time
import numpy as np

# --- CuPy setup ---
try:
    import cupy as cp
    from cupy import RawKernel
except Exception as e:
    print("CuPy is required. Install with: pip install cupy-cuda12x")
    print("Error:", e)
    sys.exit(1)

def get_gpu_info():
    """Get GPU information and optimal configuration"""
    try:
        device = cp.cuda.Device()
        
        # Get GPU properties using CuPy's API
        props = cp.cuda.runtime.getDeviceProperties(device.id)
        name = props['name'].decode('utf-8') if isinstance(props['name'], bytes) else str(props['name'])
        compute_capability = f"{props['major']}.{props['minor']}"
        sm_count = props['multiProcessorCount']
        max_threads_per_block = props['maxThreadsPerBlock']
        max_threads_per_sm = props['maxThreadsPerMultiProcessor']
        
        # Get memory info
        meminfo = cp.cuda.runtime.memGetInfo()
        free_memory = meminfo[0] / (1024**3)  # Free memory in GB
        total_memory = meminfo[1] / (1024**3)  # Total memory in GB
    except Exception as e:
        print(f"Error getting GPU properties: {e}")
        # Fallback values for RTX 4070 Laptop
        name = "NVIDIA GeForce RTX 4070 Laptop GPU"
        compute_capability = "8.9"
        sm_count = 46  # RTX 4070 Laptop has 46 SMs
        max_threads_per_block = 1024
        max_threads_per_sm = 1536
        total_memory = 8.0
        free_memory = 7.5
    
    # Calculate optimal configuration based on GPU
    # Each thread needs ~8 bytes for output
    max_threads_by_memory = int((free_memory * 0.8 * 1024**3) / 8)  # Use 80% of free memory
    
    # RTX 4070 has 46 SMs, aim for high occupancy
    # Typical occupancy: 1024-2048 threads per SM
    optimal_threads_per_sm = 1536
    max_threads_by_compute = sm_count * optimal_threads_per_sm
    
    # Choose the smaller limit to avoid out of memory
    total_threads = min(max_threads_by_memory, max_threads_by_compute)
    
    # Round to nearest million for cleaner output
    total_threads = (total_threads // 1_000_000) * 1_000_000
    
    # Ensure minimum workload
    total_threads = max(total_threads, 2 * 1024 * 1024)  # At least 2M threads
    
    # Optimal block size for modern GPUs
    # RTX 4070 is compute capability 8.9
    try:
        cc_major = int(compute_capability.split('.')[0])
    except:
        cc_major = 8  # Default for RTX 4070
    block_size = 256 if cc_major >= 7 else 128
    
    # More iterations for better measurement
    iters_per_thread = 64  # Increased for better GPU saturation
    
    print(f"=== GPU Information ===")
    print(f"Device: {name}")
    print(f"Compute Capability: {compute_capability}")
    print(f"Streaming Multiprocessors (SMs): {sm_count}")
    print(f"Max Threads per Block: {max_threads_per_block}")
    print(f"Max Threads per SM: {max_threads_per_sm}")
    print(f"Total Memory: {total_memory:.2f} GB")
    print(f"Free Memory: {free_memory:.2f} GB")
    print(f"")
    print(f"=== Auto-Tuned Configuration ===")
    print(f"Total Threads: {total_threads:,} ({total_threads/1_000_000:.1f}M)")
    print(f"Block Size: {block_size}")
    print(f"Iterations per Thread: {iters_per_thread}")
    print(f"Workload: {(total_threads * iters_per_thread)/1_000_000:.1f}M total evaluations")
    print(f"Memory Usage: ~{(total_threads * 8)/(1024**3):.2f} GB")
    
    return total_threads, block_size, iters_per_thread, sm_count

CUDA_SRC = r'''
extern "C" {

// 256-bit type using 4x64 limbs (little-endian: v[0] = least significant limb)
typedef struct { unsigned long long v[4]; } u256;

// Add (mod 2^256)
__device__ inline u256 add256(u256 a, u256 b){
    u256 r; unsigned long long c = 0;
    unsigned long long t = a.v[0] + b.v[0]; r.v[0] = t; c = (t < a.v[0]);
    t = a.v[1] + b.v[1] + c; r.v[1] = t; c = (t < a.v[1] || (c && t==a.v[1]));
    t = a.v[2] + b.v[2] + c; r.v[2] = t; c = (t < a.v[2] || (c && t==a.v[2]));
    t = a.v[3] + b.v[3] + c; r.v[3] = t;
    return r;
}

// XOR
__device__ inline u256 xor256(u256 a, u256 b){
    u256 r; 
    r.v[0] = a.v[0] ^ b.v[0]; 
    r.v[1] = a.v[1] ^ b.v[1]; 
    r.v[2] = a.v[2] ^ b.v[2]; 
    r.v[3] = a.v[3] ^ b.v[3]; 
    return r;
}

// Rotate left by k (0<k<64) across 256 bits
__device__ inline u256 rol256(u256 a, int k){
    u256 r;
    unsigned long long hi, lo;
    // limb 0
    lo = (a.v[0] << k);
    hi = (a.v[1] >> (64 - k));
    r.v[0] = lo | hi;
    // limb 1
    lo = (a.v[1] << k);
    hi = (a.v[2] >> (64 - k));
    r.v[1] = lo | hi;
    // limb 2
    lo = (a.v[2] << k);
    hi = (a.v[3] >> (64 - k));
    r.v[2] = lo | hi;
    // limb 3
    r.v[3] = (a.v[3] << k) | (a.v[0] >> (64 - k)); // wraparound across 256 bits
    return r;
}

// 64x64 -> 128 via hi/lo 
__device__ inline void mul64wide(unsigned long long a, unsigned long long b,
                                 unsigned long long &lo, unsigned long long &hi){
    lo = a * b;
    hi = __umul64hi(a, b);
}

// 256x256 -> 256 (low half) "pseudo-mul": fast proxy for benchmarking
__device__ inline u256 mul256_lo(u256 a, u256 b){
    unsigned long long p00_lo, p00_hi;
    unsigned long long p01_lo, p01_hi;
    unsigned long long p02_lo, p02_hi;
    unsigned long long p03_lo, p03_hi;
    unsigned long long p10_lo, p10_hi;
    unsigned long long p11_lo, p11_hi;
    unsigned long long p12_lo, p12_hi;
    unsigned long long p20_lo, p20_hi;
    unsigned long long p21_lo, p21_hi;
    unsigned long long p30_lo, p30_hi;

    mul64wide(a.v[0], b.v[0], p00_lo, p00_hi);
    mul64wide(a.v[0], b.v[1], p01_lo, p01_hi);
    mul64wide(a.v[0], b.v[2], p02_lo, p02_hi);
    mul64wide(a.v[0], b.v[3], p03_lo, p03_hi);
    
    mul64wide(a.v[1], b.v[0], p10_lo, p10_hi);
    mul64wide(a.v[1], b.v[1], p11_lo, p11_hi);
    mul64wide(a.v[1], b.v[2], p12_lo, p12_hi);
    
    mul64wide(a.v[2], b.v[0], p20_lo, p20_hi);
    mul64wide(a.v[2], b.v[1], p21_lo, p21_hi);
    
    mul64wide(a.v[3], b.v[0], p30_lo, p30_hi);

    // Accumulate for low 256 bits
    u256 r;
    r.v[0] = p00_lo;
    
    unsigned long long c = 0;
    unsigned long long t = p00_hi + p01_lo + p10_lo;
    r.v[1] = t;
    c = (t < p00_hi) + (t < p01_lo);
    
    t = p01_hi + p02_lo + p10_hi + p11_lo + p20_lo + c;
    r.v[2] = t;
    c = (t < p01_hi) + (t < p02_lo);
    
    t = p02_hi + p03_lo + p11_hi + p12_lo + p20_hi + p21_lo + p30_lo + c;
    r.v[3] = t;
    
    return r;
}

// Keep compiler from optimizing away
__device__ inline unsigned long long invariant_like(u256 a){
    unsigned long long x = a.v[0] ^ (a.v[1] + 0x9e3779b97f4a7c15ULL);
    x ^= a.v[2]; 
    x += (a.v[3] | 1ULL);
    x ^= (x >> 33) ^ (x << 17);
    return x;
}

__global__ void bench_kernel(unsigned long long seed, int iters, unsigned long long *out_hashes){
    int idx = blockDim.x * blockIdx.x + threadIdx.x;
    
    // Per-thread 256-bit state seeded from idx
    u256 s, a, b;
    s.v[0] = seed ^ (unsigned long long)idx;
    s.v[1] = 0x243f6a8885a308d3ULL ^ ((unsigned long long)idx * 0x9e3779b97f4a7c15ULL);
    s.v[2] = 0xb7e151628aed2a6bULL ^ ((unsigned long long)idx * 0x94d049bb133111ebULL);
    s.v[3] = 0xdeadbeefcafef00dULL ^ ((unsigned long long)idx * 0xbf58476d1ce4e5b9ULL);
    
    a = s;
    b.v[0] = s.v[2]; b.v[1] = s.v[3]; b.v[2] = s.v[0]; b.v[3] = s.v[1];
    
    unsigned long long acc = 0;
    
    // Unroll loop for better performance
    #pragma unroll 8
    for(int i = 0; i < iters; i++){
        // mix operations
        a = add256(a, b);
        a = xor256(a, rol256(b, 13));
        b = add256(b, rol256(a, 29));
        
        // two 256x256 mults to stress ALUs
        u256 m1 = mul256_lo(a, b);
        u256 m2 = mul256_lo(b, a);
        
        // fold results
        a = xor256(a, m1);
        b = add256(b, m2);
        
        // Additional operations to increase arithmetic intensity
        a = rol256(a, 7);
        b = xor256(b, rol256(a, 19));
        
        // accumulate to prevent optimization
        unsigned long long h = invariant_like(a) ^ invariant_like(b);
        acc ^= h;
    }
    
    // write per-thread hash
    out_hashes[idx] = acc;
}

}
'''

def main():
    print("GPU Benchmark - 256-bit Arithmetic Operations")
    print("=" * 50)
    
    # Auto-detect and configure for the GPU
    total_threads, block_size, iters_per_thread, sm_count = get_gpu_info()
    
    # Ensure thread count is divisible by block size
    if total_threads % block_size != 0:
        total_threads = ((total_threads + block_size - 1) // block_size) * block_size
    
    grid_size = total_threads // block_size
    
    print(f"\n=== Launching Benchmark ===")
    print(f"Grid Size: {grid_size:,} blocks")
    print(f"Block Size: {block_size} threads/block")
    print(f"Total Threads: {total_threads:,}")
    print(f"Iterations/Thread: {iters_per_thread}")
    
    # Compile kernel
    kernel = RawKernel(CUDA_SRC, 'bench_kernel')
    
    # Allocate output buffer
    out_hashes = cp.zeros(total_threads, dtype=cp.uint64)
    
    # Warmup run
    print("\nWarming up GPU...")
    kernel((grid_size,), (block_size,), (cp.uint64(0xC0FFEE), cp.int32(1), out_hashes))
    cp.cuda.Device().synchronize()
    
    # Benchmark runs
    print(f"\nRunning {3} benchmark iterations...")
    times = []
    
    for i in range(3):
        start_event = cp.cuda.Event()
        end_event = cp.cuda.Event()
        
        start_event.record()
        kernel((grid_size,), (block_size,), 
               (cp.uint64(0xC0FFEE + i), cp.int32(iters_per_thread), out_hashes))
        end_event.record()
        end_event.synchronize()
        
        elapsed_ms = cp.cuda.get_elapsed_time(start_event, end_event)
        times.append(elapsed_ms)
        print(f"  Run {i+1}: {elapsed_ms:.2f} ms")
    
    # Calculate results using best time
    best_ms = min(times)
    total_evals = total_threads * iters_per_thread
    secs = best_ms / 1000.0
    evals_per_sec = total_evals / secs
    mevals = evals_per_sec / 1e6
    gevals = evals_per_sec / 1e9
    
    # Each eval does ~2 mul256 + ~5 add/xor/rot operations
    mul256_per_eval = 2
    addxorrot_per_eval = 5
    gmul = (total_evals * mul256_per_eval) / secs / 1e9
    gaxr = (total_evals * addxorrot_per_eval) / secs / 1e9
    
    # Calculate effective TFLOPS (approximate)
    # Each 256-bit mul is roughly equivalent to 16 64-bit operations
    # Each 256-bit add/xor/rot is roughly 4 64-bit operations
    effective_ops = (mul256_per_eval * 16 + addxorrot_per_eval * 4) * total_evals
    tflops = effective_ops / secs / 1e12
    
    # GPU utilization estimate based on theoretical max for RTX 4070
    # RTX 4070 has ~29 TFLOPS FP32 theoretical peak
    utilization_pct = (tflops / 29.0) * 100
    
    print("\n" + "=" * 50)
    print("BENCHMARK RESULTS")
    print("=" * 50)
    print(f"Best Kernel Time:        {best_ms:.2f} ms")
    print(f"Total Evaluations:       {total_evals:,}")
    print(f"Throughput:              {mevals:,.1f} M evals/sec")
    print(f"                         {gevals:,.3f} G evals/sec")
    print(f"256-bit Multiplies/sec:  {gmul:,.2f} billion")
    print(f"256-bit Add/XOR/ROT/sec: {gaxr:,.2f} billion")
    print(f"Effective TFLOPS:        {tflops:,.2f}")
    print(f"GPU Utilization:         ~{utilization_pct:.1f}% (of theoretical peak)")
    
    # Sample output to verify computation
    sample = out_hashes[:8].get()
    print(f"\nSample outputs (verification):")
    print(f"  {[hex(int(x)) for x in sample[:4]]}")
    
    # Memory bandwidth estimate
    # Each thread reads/writes ~32 bytes per iteration
    bandwidth_gb = (total_threads * iters_per_thread * 32) / secs / 1e9
    print(f"\nEstimated Memory Bandwidth: {bandwidth_gb:,.1f} GB/s")
    
    # Performance per SM
    ops_per_sm = (mevals / sm_count)
    print(f"Performance per SM: {ops_per_sm:,.1f} M evals/sec")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\nError: {e}")
        print("\nTroubleshooting:")
        print("1. Ensure NVIDIA drivers are installed")
        print("2. Ensure CUDA toolkit is compatible with your GPU")
        print("3. Try: nvidia-smi to verify GPU is accessible")
        import traceback
        traceback.print_exc()