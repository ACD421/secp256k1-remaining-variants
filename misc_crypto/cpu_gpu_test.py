#!/usr/bin/env python3
"""
CPU and GPU Test Script
Tests CPU and GPU functionality with performance benchmarks
"""

import time
import sys
import platform
import numpy as np
from multiprocessing import cpu_count

def check_dependencies():
    """Check if required packages are installed"""
    print("Checking dependencies...")
    
    missing = []
    
    try:
        import psutil
        print("✅ psutil")
    except ImportError:
        missing.append("psutil")
        print("❌ psutil")
    
    try:
        import torch
        import torchvision 
        import torchaudio
        print(f"✅ torch {torch.__version__}")
    except ImportError:
        missing.append("torch")
        print("❌ torch")
    
    try:
        import tensorflow as tf
        print(f"✅ tensorflow {tf.__version__}")
    except ImportError:
        missing.append("tensorflow")
        print("❌ tensorflow")
    
    if missing:
        print(f"\n❌ Missing packages: {', '.join(missing)}")
        print("\nInstall commands:")
        if "torch" in missing:
            print("pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121")
        if "tensorflow" in missing:
            print("pip install tensorflow[and-cuda]")
        if "psutil" in missing:
            print("pip install psutil")
        sys.exit(1)
    
    print("✅ All dependencies found\n")

def test_cpu():
    """Test CPU functionality and performance"""
    print("=" * 50)
    print("CPU TESTS")
    print("=" * 50)
    
    # Basic CPU info
    print(f"CPU: {platform.processor()}")
    print(f"Cores: {cpu_count()}")
    print(f"Architecture: {platform.machine()}")
    
    try:
        import psutil
        memory = psutil.virtual_memory()
        print(f"Memory: {memory.used/1024**3:.1f}GB / {memory.total/1024**3:.1f}GB")
    except ImportError:
        print("Memory info unavailable (psutil not installed)")
    
    # CPU stress test - matrix multiplication
    print("\n[CPU] Running matrix multiplication test...")
    size = 2000
    start_time = time.time()
    
    a = np.random.random((size, size)).astype(np.float32)
    b = np.random.random((size, size)).astype(np.float32)
    c = np.dot(a, b)
    
    cpu_time = time.time() - start_time
    print(f"[CPU] {size}x{size} matrix multiplication: {cpu_time:.2f}s")
    
    return cpu_time

def test_gpu():
    """Test GPU functionality and performance"""
    print("\n" + "=" * 50)
    print("GPU TESTS")
    print("=" * 50)
    
    try:
        import torch
        import torchvision
        print(f"✅ PyTorch {torch.__version__} loaded")
        print(f"✅ TorchVision {torchvision.__version__} loaded")
        
        # Check CUDA availability
        if torch.cuda.is_available():
            print(f"✅ CUDA is available!")
            print(f"CUDA version: {torch.version.cuda}")
            
            # List all GPUs
            gpu_count = torch.cuda.device_count()
            print(f"GPUs found: {gpu_count}")
            for i in range(gpu_count):
                name = torch.cuda.get_device_name(i)
                memory = torch.cuda.get_device_properties(i).total_memory / 1024**3
                print(f"  GPU {i}: {name} ({memory:.1f}GB)")
            
            # Find NVIDIA RTX GPU - FAIL if not found
            rtx_gpu = None
            for i in range(gpu_count):
                gpu_name = torch.cuda.get_device_name(i)
                if "RTX" in gpu_name or "GeForce" in gpu_name:
                    rtx_gpu = i
                    break
            
            if rtx_gpu is None:
                print("❌ FATAL: No NVIDIA RTX/GeForce GPU found!")
                print("Available GPUs:")
                for i in range(gpu_count):
                    print(f"  GPU {i}: {torch.cuda.get_device_name(i)}")
                sys.exit(1)
            
            print(f"\n✅ Locked onto GPU {rtx_gpu}: {torch.cuda.get_device_name(rtx_gpu)}")
            device = torch.device(f'cuda:{rtx_gpu}')
            
            # LIGHT GPU test to avoid overheating
            print("\n[GPU] Running light matrix test...")
            size = 1000  # Much smaller to be safe
            
            start_time = time.time()
            a = torch.randn(size, size, device=device)
            b = torch.randn(size, size, device=device)
            c = torch.mm(a, b)
            torch.cuda.synchronize()
            gpu_time = time.time() - start_time
            
            print(f"[GPU] {size}x{size} matrix multiplication: {gpu_time:.3f}s")
            
            # Memory usage
            allocated = torch.cuda.memory_allocated(device) / 1024**3
            cached = torch.cuda.memory_reserved(device) / 1024**3
            print(f"[GPU] Memory allocated: {allocated:.2f}GB")
            print(f"[GPU] Memory cached: {cached:.2f}GB")
            
            # Clean up
            del a, b, c
            torch.cuda.empty_cache()
            
            return gpu_time
            
        else:
            print("❌ CUDA not available")
            return None
            
    except ImportError:
        print("❌ PyTorch not installed")
        return None

def test_tensorflow_gpu():
    """Test TensorFlow GPU functionality"""
    print("\n" + "=" * 30)
    print("TENSORFLOW GPU TEST")
    print("=" * 30)
    
    try:
        import tensorflow as tf
        print(f"TensorFlow version: {tf.__version__}")
        
        # Check GPU devices
        gpus = tf.config.list_physical_devices('GPU')
        if gpus:
            print(f"✅ TensorFlow GPU devices found: {len(gpus)}")
            for i, gpu in enumerate(gpus):
                print(f"  GPU {i}: {gpu}")
            
            # Simple GPU test
            with tf.device('/GPU:0'):
                a = tf.random.normal([1000, 1000])
                b = tf.random.normal([1000, 1000])
                c = tf.matmul(a, b)
            print("✅ TensorFlow GPU test successful")
            
        else:
            print("❌ No TensorFlow GPU devices found")
            
    except ImportError:
        print("TensorFlow not installed")
        print("Install with: pip install tensorflow[and-cuda]")

def performance_comparison():
    """Compare CPU vs GPU performance"""
    print("\n" + "=" * 50)
    print("PERFORMANCE COMPARISON")
    print("=" * 50)
    
    # CPU test
    cpu_time = test_cpu()
    
    # GPU test  
    gpu_time = test_gpu()
    
    if gpu_time and cpu_time:
        speedup = cpu_time / gpu_time
        print(f"\n🚀 GPU Speedup: {speedup:.1f}x faster than CPU")
    
    test_tensorflow_gpu()

def main():
    """Main test function"""
    print("Hardware Test Script")
    print("Testing CPU and GPU functionality...\n")
    
    # Check dependencies first
    check_dependencies()
    
    performance_comparison()
    
    print("\n" + "=" * 50)
    print("TEST COMPLETE")
    print("=" * 50)
    print("If you see ✅ for both CPU and GPU, everything is working!")

if __name__ == "__main__":
    main()