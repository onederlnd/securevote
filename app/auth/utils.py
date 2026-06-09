# app/auth/utils.py

import pyotp
import secrets
import json
from passlib.context import CryptContext
from flask_jwt_extended import create_access_token, create_refresh_token
from app.auth.models import Voter

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain):
    """Returns a hashed version of the plain password."""
    return pwd_context.hash(plain)


def verify_password(plain, hashed):
    "Returns True or False if password is hashed."
    return pwd_context.verify(plain, hashed)


def check_duplicate_voter(email):
    """Returns True or False whether an email has voted."""
    return Voter.query.filter_by(email=email).first() is not None


def issue_signed_token(voter_id):
    """Returns a JWT dictioary when voter passes all checkpoints."""
    identity = str(voter_id)

    access_token = create_access_token(identity=identity)
    refresh_token = create_refresh_token(identity=identity)

    return {"access_token": access_token, "refresh_token": refresh_token}


def generate_totp_secret():
    """Returns a new random base32 TOTP secret."""
    return pyotp.random_base32()


def generate_qr_uri(email, secret):
    """Returns a provisioning URI for QR code display on the frontend."""
    return pyotp.TOTP(secret).provisioning_uri(email, issuer_name="SecureVote")


def verify_totp(secret, code):
    """Returns True if the code is valid for the given secret."""
    return pyotp.TOTP(secret).verify(code)


def issue_backup_codes():
    """Returns plaintext codes (shown once) and hashed codes (stored)."""
    plaintext = [secrets.token_hex(4) for _ in range(8)]
    hashed = [hash_password(code) for code in plaintext]
    return plaintext, json.dumps(hashed)
