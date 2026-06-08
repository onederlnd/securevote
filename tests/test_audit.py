# tests/test_crypto.py

import pytest
from app.ballots.crypto import (
    generate_election_keypair,
    encrypt_ballot,
    decrypt_ballot,
    derive_nullifier,
)


# ---------------------------------------------------------------------------
# generate_election_keypair
# ---------------------------------------------------------------------------


def test_generate_election_keypair_returns_tuple():
    result = generate_election_keypair()
    assert isinstance(result, tuple)


def test_generate_election_keypair_returns_two_items():
    result = generate_election_keypair()
    assert len(result) == 2


def test_generate_election_keypair_both_strings():
    public_pem, private_pem = generate_election_keypair()
    assert isinstance(public_pem, str)
    assert isinstance(private_pem, str)


def test_generate_election_keypair_public_pem_header():
    public_pem, _ = generate_election_keypair()
    assert public_pem.startswith("-----BEGIN PUBLIC KEY-----")


def test_generate_election_keypair_private_pem_header():
    _, private_pem = generate_election_keypair()
    assert private_pem.startswith("-----BEGIN PRIVATE KEY-----")


def test_generate_election_keypair_unique_per_call():
    public_pem_a, private_pem_a = generate_election_keypair()
    public_pem_b, private_pem_b = generate_election_keypair()
    assert public_pem_a != public_pem_b
    assert private_pem_a != private_pem_b


def test_generate_election_keypair_public_and_private_differ():
    public_pem, private_pem = generate_election_keypair()
    assert public_pem != private_pem


# ---------------------------------------------------------------------------
# encrypt_ballot
# ---------------------------------------------------------------------------


@pytest.fixture
def keypair():
    return generate_election_keypair()


def test_encrypt_ballot_returns_string(keypair):
    public_pem, _ = keypair
    result = encrypt_ballot({"choice": "Alice"}, public_pem)
    assert isinstance(result, str)


def test_encrypt_ballot_not_plaintext(keypair):
    public_pem, _ = keypair
    result = encrypt_ballot({"choice": "Alice"}, public_pem)
    assert "Alice" not in result


def test_encrypt_ballot_different_each_call(keypair):
    """OAEP padding randomizes ciphertext — same input produces different output."""
    public_pem, _ = keypair
    a = encrypt_ballot({"choice": "Alice"}, public_pem)
    b = encrypt_ballot({"choice": "Alice"}, public_pem)
    assert a != b


def test_encrypt_ballot_nonempty(keypair):
    public_pem, _ = keypair
    result = encrypt_ballot({"choice": "Alice"}, public_pem)
    assert len(result) > 0


def test_encrypt_ballot_different_choices_differ(keypair):
    public_pem, _ = keypair
    a = encrypt_ballot({"choice": "Alice"}, public_pem)
    b = encrypt_ballot({"choice": "Bob"}, public_pem)
    assert a != b


def test_encrypt_ballot_complex_payload(keypair):
    public_pem, _ = keypair
    result = encrypt_ballot({"choice": "Alice", "rank": 1}, public_pem)
    assert isinstance(result, str)


# ---------------------------------------------------------------------------
# decrypt_ballot
# ---------------------------------------------------------------------------


def test_decrypt_ballot_returns_dict(keypair):
    public_pem, private_pem = keypair
    encrypted = encrypt_ballot({"choice": "Alice"}, public_pem)
    result = decrypt_ballot(encrypted, private_pem)
    assert isinstance(result, dict)


def test_decrypt_ballot_recovers_choice(keypair):
    public_pem, private_pem = keypair
    encrypted = encrypt_ballot({"choice": "Alice"}, public_pem)
    result = decrypt_ballot(encrypted, private_pem)
    assert result["choice"] == "Alice"


def test_decrypt_ballot_roundtrip(keypair):
    public_pem, private_pem = keypair
    payload = {"choice": "Bob"}
    encrypted = encrypt_ballot(payload, public_pem)
    decrypted = decrypt_ballot(encrypted, private_pem)
    assert decrypted == payload


def test_decrypt_ballot_wrong_key_raises(keypair):
    public_pem, _ = keypair
    _, other_private_pem = generate_election_keypair()
    encrypted = encrypt_ballot({"choice": "Alice"}, public_pem)
    with pytest.raises(Exception):
        decrypt_ballot(encrypted, other_private_pem)


def test_decrypt_ballot_complex_payload_roundtrip(keypair):
    public_pem, private_pem = keypair
    payload = {"choice": "Alice", "rank": 1, "notes": "test"}
    encrypted = encrypt_ballot(payload, public_pem)
    decrypted = decrypt_ballot(encrypted, private_pem)
    assert decrypted == payload


def test_decrypt_ballot_tampered_ciphertext_raises(keypair):
    public_pem, private_pem = keypair
    encrypted = encrypt_ballot({"choice": "Alice"}, public_pem)
    tampered = encrypted[:-4] + "XXXX"
    with pytest.raises(Exception):
        decrypt_ballot(tampered, private_pem)


# ---------------------------------------------------------------------------
# derive_nullifier
# ---------------------------------------------------------------------------


def test_derive_nullifier_returns_string():
    result = derive_nullifier(1, 1)
    assert isinstance(result, str)


def test_derive_nullifier_nonempty():
    result = derive_nullifier(1, 1)
    assert len(result) > 0


def test_derive_nullifier_deterministic():
    """Same inputs must always produce the same hash."""
    a = derive_nullifier(1, 1)
    b = derive_nullifier(1, 1)
    assert a == b


def test_derive_nullifier_different_voters_differ():
    assert derive_nullifier(1, 1) != derive_nullifier(2, 1)


def test_derive_nullifier_different_elections_differ():
    assert derive_nullifier(1, 1) != derive_nullifier(1, 2)


def test_derive_nullifier_no_collision():
    """voter 1, election 23 must not equal voter 12, election 3."""
    assert derive_nullifier(1, 23) != derive_nullifier(12, 3)


def test_derive_nullifier_is_hex_string():
    result = derive_nullifier(1, 1)
    assert all(c in "0123456789abcdef" for c in result)


def test_derive_nullifier_sha256_length():
    """SHA-256 hex digest is always 64 characters."""
    result = derive_nullifier(1, 1)
    assert len(result) == 64


def test_derive_nullifier_accepts_string_ids():
    result = derive_nullifier("abc", "xyz")
    assert isinstance(result, str)
