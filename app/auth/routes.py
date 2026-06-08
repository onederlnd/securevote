from flask import request
from flask_restx import Namespace, Resource
from app.db.session import db
from app.auth.models import Voter
from app.auth.utils import (
    hash_password,
    verify_password,
    check_duplicate_voter,
    issue_signed_token,
)
import re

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

        token = issue_signed_token(voter.id)

        return token, 200


@ns.route("/voter/<int:id>")
class VoterAdmin(Resource):
    def get(self, id):
        voter = db.session.get(Voter, id)
        if not voter:
            return {"message": "User not found"}, 404

        return voter_to_dict(voter), 200

    def delete(self, id):

        voter = db.session.get(Voter, id)
        if not voter:
            return {"message": "Voter not found"}, 404

        db.session.delete(voter)
        db.session.commit()

        return {"message": "Voter deleted"}, 200
