import hashlib
import ecdsa
import base58

def privkey_to_address_uncompressed(privkey_bytes):
    sk = ecdsa.SigningKey.from_string(privkey_bytes, curve=ecdsa.SECP256k1)
    vk = sk.verifying_key
    pubkey = b'\x04' + vk.to_string()
    sha256_pubkey = hashlib.sha256(pubkey).digest()
    ripemd160 = hashlib.new('ripemd160', sha256_pubkey).digest()
    payload = b'\x00' + ripemd160  # 0x00 is Bitcoin mainnet
    checksum = hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    address = base58.b58encode(payload + checksum)
    return address.decode()

def try_md5_double_seed(seed):
    md5_bytes = hashlib.md5(seed.encode()).digest()
    privkey_bytes = md5_bytes + md5_bytes  # 32 bytes
    try:
        address = privkey_to_address_uncompressed(privkey_bytes)
    except Exception as e:
        address = f"ERROR: {e}"
    return privkey_bytes.hex(), address

target = "1FeexV6bAHb8ybZjqQMjJrcCrHGW9sb6uF"
seeds = [
    "mtgox-user1-1298975169.664",
    "mtgox-usr1-1298975170.01641",
    "mtgox-user-1298975170.03973",
    "mtgox-user1-1298975170.05129",
    "mtgox-ht-1298975170.10723",
    "mtgox-tx-1298975169.807",
    "mtgox-1298975174.038",
    "1298975176.154",
    "mtgox-20110301-1298975181.763",
    "mtgox-server1-1298975175.883"
    # Add more variants, timestamp granularities, etc.
]

for seed in seeds:
    priv_hex, btc_addr = try_md5_double_seed(seed)
    print(f"Seed: {seed}\n  PrivKey: {priv_hex}\n  Address: {btc_addr}\n  Match: {btc_addr == target}\n")
