# scripts/keygen.py

from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from pathlib import Path


# CONSTANTS

KEYS_DIR = Path("keys")
PUBLIC_KEY_PATH = KEYS_DIR / "public.pem"
PRIVATE_KEY_PATH = KEYS_DIR / "private.pem"
KEY_SIZE = 2048


# =============================================================================
# GENERATE AND SAVE KEYPAIR
# =============================================================================
def generate_and_save():
    KEYS_DIR.mkdir(exist_ok=True)

    if PUBLIC_KEY_PATH.exists() or PRIVATE_KEY_PATH.exists():
        print("\n[Warning] Keys already exist. Nothing created.\n")
        return

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=KEY_SIZE)

    public_key = private_key.public_key()

    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    open(PRIVATE_KEY_PATH, "wb").write(private_pem)

    public_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    open(PUBLIC_KEY_PATH, "wb").write(public_pem)

    print("Public Key Path: ", PUBLIC_KEY_PATH)
    print("Private Key Path: ", PRIVATE_KEY_PATH)
    print("\n[Notice] private.pem must never be committed to git.")


if __name__ == "__main__":
    generate_and_save()
    print("\nKey generation completed.")
    pass
