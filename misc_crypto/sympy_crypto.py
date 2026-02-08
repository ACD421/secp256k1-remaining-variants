import sympy as sp
from Crypto.Util.number import getPrime, inverse

# Define the secp256k1 parameters
p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141

# Verify that p is a Fermat composite
def is_fermat_composite(x):
    k = 0
    while (2**k + 1) <= x:
        if (2**k + 1) == x:
            return True, k
        k += 1
    return False, None

# Verify that x is a sum of two squares
def is_sum_of_two_squares(x):
    a = int(sp.sqrt(x))
    b = int(sp.sqrt(x - a**2))
    return a**2 + b**2 == x

# Find the endomorphism lambda
def find_endomorphism(x):
    lambda_values = []
    for i in range(1, x):
        if (i**2 + i + 1) % x == 0:
            lambda_values.append(i)
    return lambda_values

# Verify the properties of p
is_fermat_p, k_p = is_fermat_composite(p)
print("Is p a Fermat composite?", is_fermat_p)
if is_fermat_p:
    print(f"p is a Fermat composite with k = {k_p}")

print("Is p a sum of two squares?", is_sum_of_two_squares(p))

# Find and print potential endomorphisms for p
lambda_values_p = find_endomorphism(p)
print("Potential endomorphisms (lambda values) for p:", lambda_values_p)

# Verify the properties of n
is_fermat_n, k_n = is_fermat_composite(n)
print("Is n a Fermat composite?", is_fermat_n)
if is_fermat_n:
    print(f"n is a Fermat composite with k = {k_n}")

print("Is n a sum of two squares?", is_sum_of_two_squares(n))

# Find and print potential endomorphisms for n
lambda_values_n = find_endomorphism(n)
print("Potential endomorphisms (lambda values) for n:", lambda_values_n)

# Additional scans for exploits
def scan_for_exploits(x):
    exploits = []
    # Check for small factors
    for i in range(2, int(sp.sqrt(x)) + 1):
        if x % i == 0:
            exploits.append(f"Small factor found: {i}")
    # Check for special structures (e.g., Mersenne primes, etc.)
    if x & (x - 1) == 0:
        exploits.append("x is a power of 2")
    return exploits

# Scan for exploits in p
exploits_p = scan_for_exploits(p)
if exploits_p:
    print("Potential exploits found for p:")
    for exploit in exploits_p:
        print(exploit)
else:
    print("No potential exploits found for p.")

# Scan for exploits in n
exploits_n = scan_for_exploits(n)
if exploits_n:
    print("Potential exploits found for n:")
    for exploit in exploits_n:
        print(exploit)
else:
    print("No potential exploits found for n.")

# Example usage of the endomorphism
def apply_endomorphism(P, lambda_value, x):
    # P is a point on the elliptic curve, represented as (x, y)
    x_coord, y_coord = P
    lambda2 = (lambda_value**2) % x
    new_x = (lambda2 * x_coord) % x
    new_y = (lambda_value * y_coord) % x
    return (new_x, new_y)

# Example point P on the curve
P = (1, 2)  # Replace with an actual point on the curve
lambda_value_p = lambda_values_p[0]  # Use the first found endomorphism for p
new_P_p = apply_endomorphism(P, lambda_value_p, p)
print("Original point P:", P)
print("New point after applying endomorphism for p:", new_P_p)

lambda_value_n = lambda_values_n[0]  # Use the first found endomorphism for n
new_P_n = apply_endomorphism(P, lambda_value_n, n)
print("New point after applying endomorphism for n:", new_P_n)