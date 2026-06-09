# app/ballots/crypto.py

from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import hashes, serialization
import base64
import hashlib
import json


def generate_election_keypair():
    """Returns (public_key_pem and private_key_pem. Called once at election creation time."""

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    public_key = private_key.public_key()

    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    private_pem = private_pem.decode("utf-8")
    public_pem = public_pem.decode("utf-8")

    return (public_pem, private_pem)


def encrypt_ballot(payload, public_key):
    """
    Takes a payload dict and RSA public key PEM string,
    Returns base64-encoded encrypted string safe to store in db
    """
    payload_bytes = json.dumps(payload).encode("utf-8")

    loaded_key = serialization.load_pem_public_key(public_key.encode("utf-8"))

    ciphertext_bytes = loaded_key.encrypt(
        payload_bytes,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        ),
    )

    encrypted_payload = base64.b64encode(ciphertext_bytes).decode("utf-8")

    return encrypted_payload


def decrypt_ballot(ciphertext, private_key):
    """Returns the original payload as a dict"""

    ciphertext_bytes = base64.b64decode(ciphertext)

    loaded_key = serialization.load_pem_private_key(
        private_key.encode("utf-8"), password=None
    )

    plaintext_bytes = loaded_key.decrypt(
        ciphertext_bytes,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        ),
    )

    decrypted_payload = json.loads(plaintext_bytes.decode("utf-8"))

    return decrypted_payload


def derive_nullifier(voter_id, election_id):
    """
    Creates a one-way fingerprint that proves a voter participated
    without revealing who voted for what
    """
    combined = f"{voter_id}:{election_id}"

    nullified_string = hashlib.sha256(combined.encode("utf-8")).hexdigest()

    return nullified_string


def derive_receipt_token(encrypted_ballot):
    """Returns a SHA-256 hex digest of the encrypted ballot payload"""
    return hashlib.sha256(encrypted_ballot.encode("utf-8")).hexdigest()
