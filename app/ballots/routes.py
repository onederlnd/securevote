# app/ballots/routes.py
from flask import request
from flask_restx import Namespace, Resource
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.db.session import db, utcnow
from app.auth.models import Voter
from app.ballots.models import Ballot, Election, Nullifier
from app.ballots.crypto import encrypt_ballot, derive_nullifier
from app.ballots.audit import append_record
import hashlib

ns = Namespace("ballots", description="Ballot operations")


@ns.route("/submit")
class BallotSubmit(Resource):
    @jwt_required()
    def post(self):
        voter_id = get_jwt_identity()
        voter = db.session.get(Voter, voter_id)

        if not voter:
            return {"message": "Voter not found"}, 404

        request_json = request.get_json()
        if request_json is None:
            return {"message": "JSON empty"}, 400

        election_id = request_json.get("election_id")
        choice = request_json.get("choice")
        if not all([election_id, choice]):
            return {"message": "Fields can not be empty"}, 400

        election = db.session.get(Election, election_id)
        if not election:
            return {"message": "Election not found"}, 404

        if election.status != "active":
            return {"message": "Election not active"}, 400

        if not election.opens_at <= utcnow() <= election.closes_at:
            return {"message": "Time window not available"}, 400

        if voter.status != "approved":
            return {"message": "Voter not approved"}, 403

        if voter.voted:
            return {"message": "Unable to vote twice"}, 409

        nullifier = derive_nullifier(voter.id, election_id)
        nullifier_hash = Nullifier.query.filter_by(hash=nullifier).first()
        if nullifier_hash:
            return {"message": "Nullifier already exists"}, 409

        payload = {"choice": choice}
        encrypted_payload = encrypt_ballot(payload, election.public_key)

        receipt_token = hashlib.sha256(encrypted_payload.encode("utf-8")).hexdigest()

        ballot = Ballot(
            election_id=election_id,
            encrypted_payload=encrypted_payload,
            receipt_token=receipt_token,
        )
        db.session.add(ballot)

        nullifier = Nullifier(hash=nullifier, election_id=election_id)
        db.session.add(nullifier)

        voter.voted = True

        db.session.commit()

        append_record("ballot.submitted", {"election_id": election_id})

        return {"receipt": receipt_token}, 201


@ns.route("/verify/<string:receipt>")
class BallotVerify(Resource):
    def get(self, receipt):
        """Allows a voter to confirm their ballot was included"""
        ballot = Ballot.query.filter_by(receipt_token=receipt).first()
        if not ballot:
            return {"message": "Ballot not found"}, 404

        return {
            "included": True,
            "submitted_at": ballot.submitted_at.isoformat(),
        }
