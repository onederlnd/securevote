import re
import json
from flask import request
from flask_restx import Namespace, Resource
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.db.session import db
from app.auth.models import Voter
from app.auth.utils import (
    hash_password,
    verify_password,
    check_duplicate_voter,
    issue_signed_token,
    generate_totp_secret,
    generate_qr_uri,
    verify_totp,
    issue_backup_codes,
)
from app.ballots.audit import append_log_entry

ns = Namespace("auth", description="Authentication operations")

EMAIL_RE = re.compile(r"[^@]+@[^@]+\.[^@]+")
MIN_PASSWORD_LENGTH = 8


def voter_to_dict(e):
    return {
        "id": e.id,
        "email": e.email,
        "status": e.status,
        "voted": e.voted,
    }


@ns.route("/register")
class Register(Resource):
    def post(self):
        data = request.get_json()
        if data is None:
            return {"message": "Missing data"}, 400

        email = data.get("email")
        password = data.get("password")
        if not email or not password:
            return {"message": "Email and password required"}, 400

        if not EMAIL_RE.match(email):
            return {"message": "Email mismatch"}, 400

        if len(password) < MIN_PASSWORD_LENGTH:
            return {"message": "Length error"}, 400

        if check_duplicate_voter(email):
            return {"message": "Duplicate voter"}, 409

        hashed_password = hash_password(password)

        voter = Voter(
            email=email,
            password_hash=hashed_password,
            status="pending",
        )
        db.session.add(voter)
        db.session.commit()

        return {"message": "Voter registered successfully"}, 201


@ns.route("/login")
class Login(Resource):
    def post(self):
        data = request.get_json()
        if data is None:
            return {"message": "Missing data"}, 400

        email = data.get("email")
        password = data.get("password")
        if not email or not password:
            return {"message": "Email and password required"}, 400

        voter = Voter.query.filter_by(email=email).first()
        if not voter or not verify_password(password, voter.password_hash):
            return {"message": "Invalid credentials"}, 401

        if voter.status != "approved":
            return {"message": "Account not approved"}, 403

        if voter.totp_enabled:
            return {"requires_mfa": True}, 200

        token = issue_signed_token(voter.id)

        return token, 200


@ns.route("/voter/<int:id>")
class VoterAdmin(Resource):
    @jwt_required()
    def get(self, id):
        voter = db.session.get(Voter, id)
        if not voter:
            return {"message": "User not found"}, 404

        return voter_to_dict(voter), 200

    @jwt_required()
    def delete(self, id):

        voter = db.session.get(Voter, id)
        if not voter:
            return {"message": "Voter not found"}, 404

        db.session.delete(voter)
        db.session.commit()

        return {"message": "Voter deleted"}, 200


@ns.route("/mfa/enroll")
class MFAEnroll(Resource):
    @jwt_required()
    def post(self):
        voter_id = get_jwt_identity()
        voter = db.session.get(Voter, int(voter_id))

        if not voter:
            return {"message": "User not found"}, 404

        secret = generate_totp_secret()
        voter.totp_secret = secret
        plaintext, hashed = issue_backup_codes()
        voter.backup_codes = hashed
        voter.totp_enabled = True

        db.session.commit()

        append_log_entry("mfa.enrolled", {"voter_id": voter_id})

        qr_uri = generate_qr_uri(voter.email, secret)

        return {"qr_uri": qr_uri, "backup_codes": plaintext}, 200


@ns.route("/mfa/verify")
class MFAVerify(Resource):
    def post(self):
        data = request.get_json()
        if data is None:
            return {"message": "Missing data"}, 400

        email = data.get("email")
        code = data.get("code")
        if not email or not code:
            return {"message": "Email and code required"}, 400

        voter = Voter.query.filter_by(email=email).first()
        if not voter:
            return {"message": "Email not found"}, 401

        if voter.status != "approved":
            return {"message": "Account not approved"}, 403

        token = None

        verify = verify_totp(voter.totp_secret, code)
        if verify:
            token = issue_signed_token(voter.id)
            append_log_entry("mfa.verified", {"voter_id": voter.id})
            return token, 200

        stored_codes = json.loads(voter.backup_codes or "[]")
        for i, hashed in enumerate(stored_codes):
            if verify_password(code, hashed):
                stored_codes.pop(i)
                voter.backup_codes = json.dumps(stored_codes)
                db.session.commit()
                token = issue_signed_token(voter.id)
                append_log_entry("mfa.verified", {"voter_id": voter.id})
                return token, 200

        append_log_entry("mfa.failed", {"voter_id": voter.id})
        return {"message": "Invalid code"}, 401
