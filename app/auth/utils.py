# app/auth/utils.py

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
