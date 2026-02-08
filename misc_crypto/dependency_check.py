import sys
print('PYTHON:', sys.version.split()[0])
try:
    import numpy; print('NUMPY:', numpy.__version__)
except: print('NUMPY: MISSING')
try:
    import torch
    print('TORCH:', torch.__version__)
    print('CUDA:', torch.cuda.is_available())
    if torch.cuda.is_available():
        print('GPU:', torch.cuda.get_device_name(0))
        print('VRAM_GB:', round(torch.cuda.get_device_properties(0).total_memory/1024**3, 1))
except: print('TORCH: MISSING')
try:
    import transformers; print('TRANSFORMERS:', transformers.__version__)
except: print('TRANSFORMERS: MISSING')
