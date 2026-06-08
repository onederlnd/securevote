# app/admin/tally.py

from app.ballots.models import Ballot
from app.ballots.crypto import decrypt_ballot
import json
import hashlib


def fetch_encrypted_ballots(election_id):
    """Pulls all encrypted ballot payloads for a given election. Return a list of ciphertexts"""
    ballots = Ballot.query.filter_by(election_id=election_id).all()

    ciphertexts = [b.encrypted_payload for b in ballots]

    return ciphertexts


def decrypt_ballots(ballots, private_key):
    """Crypts a list of ciphertext strings into payload dicts. Returns list of payload dicts"""
    payloads = [decrypt_ballot(b, private_key) for b in ballots]

    return payloads


def count_votes(payloads):
    """Takes a list of decrypted payload dicts and counts each choice"""
    tally = {}
    for payload in payloads:
        choice = payload.get("choice")

        if choice is None:
            continue

        if choice not in tally:
            tally[choice] = 0

        tally[choice] += 1

    return tally


def sign_result(result):
    """Produces a tamper-evident signature over the tally result"""
    result_json = json.dumps(result, sort_keys=True)
    signature = hashlib.sha256(result_json.encode("utf-8")).hexdigest()

    signed_result = {
        "result": result,
        "signature": signature,
    }

    return signed_result
