#!/usr/bin/env python3
"""
Quick setup script to download and configure solvers
"""

import os
import requests
import zipfile
import platform
from colorama import init, Fore, Style

init(autoreset=True)

def download_file(url, filename):
    """Download a file with progress bar"""
    response = requests.get(url, stream=True)
    total_size = int(response.headers.get('content-length', 0))
    
    with open(filename, 'wb') as file:
        downloaded = 0
        for data in response.iter_content(chunk_size=1024):
            downloaded += len(data)
            file.write(data)
            if total_size > 0:
                percent = (downloaded / total_size) * 100
                print(f"\r  Downloading: {percent:.1f}%", end='')
    print()

def setup_solvers():
    print(Fore.CYAN + "BITCOIN PUZZLE 71 SOLVER SETUP")
    print("=" * 50)
    
    # Check what's already installed
    solvers = {
        'Kangaroo.exe': False,
        'cuBitCrack.exe': False,
        'KeyHunt.exe': False,
        'rotor-cuda.exe': False
    }
    
    print(Fore.YELLOW + "\nChecking installed solvers...")
    for solver in solvers:
        if os.path.exists(solver):
            solvers[solver] = True
            print(f"  ✓ {solver} found")
        else:
            print(f"  ✗ {solver} not found")
    
    if all(solvers.values()):
        print(Fore.GREEN + "\nAll solvers installed! Run the cracked solver now.")
        return
    
    print(Fore.CYAN + "\nDOWNLOAD OPTIONS:")
    print("\n1. KANGAROO (Recommended - Best for Puzzle 71)")
    print("   - Download from: https://github.com/JeanLucPons/Kangaroo/releases")
    print("   - Get: Kangaroo_CPU_GPU.zip")
    print("   - Extract Kangaroo.exe to this folder")
    
    print("\n2. BITCRACK (Good alternative)")
    print("   - Download from: https://github.com/brichard19/BitCrack/releases")
    print("   - Get: BitCrack_cuda11.zip")
    print("   - Extract cuBitCrack.exe to this folder")
    
    print("\n3. KEYHUNT (CPU/GPU hybrid)")
    print("   - Download from: https://github.com/albertobsd/keyhunt/releases")
    print("   - Get the Windows release")
    
    print("\n4. ROTOR-CUDA (Speed demon)")
    print("   - Download from: https://github.com/phrutis/Rotor-Cuda/releases")
    
    # Create a simple batch file to run after setup
    create_run_script()

def create_run_script():
    """Create a simple run script"""
    script_content = """@echo off
echo ========================================
echo  PUZZLE 71 SOLVER - QUICK START
echo ========================================
echo.

REM Check which solver is available and run it
if exist Kangaroo.exe (
    echo Starting Kangaroo solver...
    Kangaroo.exe -gpu -g 256,256 -d 26 -w work71 -wi 300 ^
    -s 0x400000000000000000 -e 0x7FFFFFFFFFFFFFFFFFF ^
    1PWo3JeB9jrGwfHDNpdGK54CRas7fsVzXU
    goto end
)

if exist cuBitCrack.exe (
    echo Starting BitCrack solver...
    cuBitCrack.exe -b 256 -t 256 -p 2048 ^
    --keyspace 400000000000000000:7FFFFFFFFFFFFFFFFFF ^
    -o found.txt 1PWo3JeB9jrGwfHDNpdGK54CRas7fsVzXU
    goto end
)

echo ERROR: No solver found! Please download one first.
echo.
echo Quick download links:
echo - Kangaroo: https://github.com/JeanLucPons/Kangaroo/releases
echo - BitCrack: https://github.com/brichard19/BitCrack/releases
pause

:end
"""
    
    with open("run_solver.bat", "w") as f:
        f.write(script_content)
    
    print(Fore.GREEN + "\nCreated run_solver.bat - double-click to start!")

def show_optimal_settings():
    """Show optimal settings for RTX 4070"""
    print(Fore.MAGENTA + "\n" + "="*50)
    print("OPTIMAL RTX 4070 SETTINGS FOR EACH SOLVER:")
    print("="*50)
    
    print(Fore.YELLOW + "\nKANGAROO (Best for Puzzle 71):")
    print("  -gpu -g 256,256     # 65,536 kangaroos")
    print("  -d 26               # Distinguished bit")
    print("  -w work71 -wi 300   # Save progress every 5 min")
    
    print(Fore.YELLOW + "\nBITCRACK:")
    print("  -b 256 -t 256       # Optimal for RTX 4070")
    print("  -p 2048             # Points per thread")
    
    print(Fore.YELLOW + "\nKEYHUNT BSGS mode:")
    print("  -m bsgs -k 25       # BSGS with 2^25 baby steps")
    print("  -q                  # Quiet mode for speed")
    
    print(Fore.YELLOW + "\nROTOR-CUDA:")
    print("  -g 256,256          # Grid size")
    print("  -m 3                # Mode 3 for addresses")

if __name__ == "__main__":
    setup_solvers()
    show_optimal_settings()
    
    print(Fore.CYAN + "\n" + "="*50)
    print("NEXT STEPS:")
    print("="*50)
    print("1. Download at least one solver")
    print("2. Extract the .exe file to this folder")
    print("3. Run the cracked_solver.py again")
    print("   OR")
    print("   Double-click run_solver.bat for quick start")
    
    input("\nPress Enter to exit...")