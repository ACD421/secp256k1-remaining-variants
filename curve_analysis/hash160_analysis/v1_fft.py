import numpy as np

def hex_to_binary_array(hex_str):
    scale = 16  # hexadecimal
    num_of_bits = len(hex_str) * 4
    bin_str = bin(int(hex_str, scale))[2:].zfill(num_of_bits)
    return np.array([int(b) for b in bin_str])

def harmonic_resonance_pattern(bit_array):
    # Compute the Fourier Transform to find frequency components (harmonics)
    fft_vals = np.fft.fft(bit_array)
    magnitudes = np.abs(fft_vals)
    return magnitudes

# Example usage:
hash160 = "a0b0d60e5991578ed37cbda2b17d8b2ce23ab295"  # replace with your hash160
bit_array = hex_to_binary_array(hash160)
harmonics = harmonic_resonance_pattern(bit_array)

print("Harmonic magnitudes:")
print(harmonics)
