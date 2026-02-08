import hashlib
import ecdsa
import base58

priv_hex = "fd3e8cf165f4d0a1ec43767a4490e2a2970997f19537b0e80aa36cb3a4cf0e7d"
priv_bytes = bytes.fromhex(priv_hex)

# Get public key (compressed)
sk = ecdsa.SigningKey.from_string(priv_bytes, curve=ecdsa.SECP256k1)
vk = sk.verifying_key
x = vk.pubkey.point.x()
y = vk.pubkey.point.y()
prefix = b'\x02' if y % 2 == 0 else b'\x03'
pubkey_compressed = prefix + x.to_bytes(32, 'big')

# Hash160 (for Bitcoin address)
h1 = hashlib.sha256(pubkey_compressed).digest()
h2 = hashlib.new('ripemd160', h1).digest()
addr_bytes = b'\x00' + h2
chk = hashlib.sha256(hashlib.sha256(addr_bytes).digest()).digest()[:4]
b58 = base58.b58encode(addr_bytes + chk)
print("Compressed pubkey:", pubkey_compressed.hex())
print("P2PKH address:", b58.decode())
