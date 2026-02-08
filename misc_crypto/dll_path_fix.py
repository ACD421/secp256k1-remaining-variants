import sys
import os
# Add DLL search path
os.add_dll_directory(r"C:\Windows\System32")
os.add_dll_directory(r"C:\electrum-mod\electrum-master")

# Now import electrum
sys.path.insert(0, '.')
from electrum import run_electrum
run_electrum.main()