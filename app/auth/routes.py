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

# CONSTANTS — define once at top, reference by name below
# EMAIL_RE = re.compile(r"[^@]+@[^@]+\.[^@]+")  # compile regex once, not per request
# MIN_PASSWORD_LENGTH = 8


# =============================================================================
# REGISTER
# =============================================================================
@ns.route("/register")
class Register(Resource):
    def post(self):
        # STEP 1 — Parse input
        #   - data = request.get_json()
        #   - guard against data being None before calling .get()
        #     (None happens when body is missing or Content-Type isn't application/json)
        #   - return 400 if either is missing

        # STEP 2 — Validate input
        #   - email: EMAIL_RE.match(email)  ← use the compiled constant above
        #   - password: len(password) < MIN_PASSWORD_LENGTH
        #   - return 400 if invalid

        # STEP 3 — Check for duplicate
        #   - call check_duplicate_voter
        #   - return 409 if already exists

        # STEP 4 — Hash password
        #   - call hash_password on the plain password
        #   - NEVER store plain text

        # STEP 5 — Save to db
        #   - create Voter with status "pending"
        #   - db.session.add(voter) then db.session.commit()

        # STEP 6 — Return 201
        #   - Flask-RESTX: return {"message": "..."}, 201
        pass


# =============================================================================
# LOGIN
# =============================================================================
@ns.route("/login")
class Login(Resource):
    def post(self):
        # STEP 1 — Parse input
        #   - guard against None body
        #   - return 400 if either is missing

        # STEP 2 — Look up voter AND verify password
        #   - Voter.query.filter_by(email=email).first()
        #   - collapse not found + wrong password into single 401
        #   - SECURITY: never tell the caller which one failed (prevents user enumeration)

        # STEP 3 — Check account status
        #   - status must be "approved" — return 403 if not
        #   - comes AFTER credential check on purpose
        #   - so 403 only fires on valid credentials (prevents enumeration via status code)

        # STEP 4 — Issue tokens
        #   - call issue_signed_token with voter.id

        # STEP 5 — Return tokens
        #   - tokens is already a dict, return it directly with 200
        pass


# =============================================================================
# ADMIN — VOTER MANAGEMENT
# =============================================================================
@ns.route("/voter/<int:id>")
class VoterAdmin(Resource):
    def get(self, id):
        # STEP 1 — Look up voter
        #   - db.session.get(Voter, id)  ← preferred over .query.get() in SQLAlchemy 2.x
        #   - return 404 if not found

        # STEP 2 — Return voter data
        #   - Voter has no to_dict() yet, return fields manually
        #   - include: id, email, status, voted
        #   - return {"field": value, ...}, 200
        pass

    def delete(self, id):
        # STEP 1 — Look up voter
        #   - return 404 if not found

        # STEP 2 — Delete and commit
        #   - db.session.delete(voter) then db.session.commit()

        # STEP 3 — Return 200 with confirmation message
        pass
