import sys
print('=== SYSTEM CHECK ===')
print(f'Python: {sys.version}')

try:
    import numpy as np
    print(f'NumPy: {np.__version__}')
except: print('NumPy: NOT INSTALLED')

try:
    import torch
    print(f'PyTorch: {torch.__version__}')
    print(f'CUDA: {torch.cuda.is_available()}')
    if torch.cuda.is_available():
        print(f'GPU: {torch.cuda.get_device_name(0)}')
        print(f'VRAM: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB')
except: print('PyTorch: NOT INSTALLED')

try:
    import transformers
    print(f'Transformers: {transformers.__version__}')
except: print('Transformers: NOT INSTALLED')
