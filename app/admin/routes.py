# app/admin/routes.py

from flask import request
from flask_restx import Namespace, Resource
from app.db.session import db
from app.ballots.models import Election, TallyResult
from app.ballots.crypto import generate_election_keypair
from app.ballots.audit import get_log, verify_chain_integrity
from app.admin.tally import (
    fetch_encrypted_ballots,
    decrypt_ballots,
    count_votes,
    sign_result,
)
import json
from datetime import datetime

ns = Namespace("admin", description="Admin operations")


def election_to_dict(e):
    return {
        "id": e.id,
        "name": e.name,
        "status": e.status,
        "opens_at": e.opens_at.isoformat(),
        "closes_at": e.closes_at.isoformat(),
    }


def audit_to_dict(e):
    return {
        "id": e.id,
        "event_type": e.event_type,
        "payload": e.payload,
        "record_hash": e.record_hash,
        "prev_hash": e.prev_hash,
        "created_at": e.created_at.isoformat(),
    }


@ns.route("/elections")
class ElectionList(Resource):
    def get(self):
        """Returns all elections"""
        elections = Election.query.all()

        serialized = [election_to_dict(e) for e in elections]

        return serialized, 200

    def post(self):
        """creates a new election with a freshly generated keypair"""
        data = request.get_json()

        if data is None:
            return {"message": "Missing request body"}, 400

        name = data.get("name")
        candidates = data.get("candidates")
        opens_at = data.get("opens_at")
        closes_at = data.get("closes_at")

        if not all([name, candidates, opens_at, closes_at]):
            return {"message": "Missing required fields"}, 400

        try:
            opens_at = datetime.fromisoformat(opens_at)
            closes_at = datetime.fromisoformat(closes_at)
        except ValueError:
            return {"message": "Invalid data format"}, 400

        if closes_at < opens_at:
            return {"message": "Invalid time window"}, 400

        public_pem, private_pem = generate_election_keypair()

        election = Election(
            name=name,
            candidates=candidates,
            opens_at=opens_at,
            closes_at=closes_at,
            public_key=public_pem,
            status="draft",
        )
        db.session.add(election)
        db.session.commit()

        return {"id": election.id, "private_key": private_pem}, 201


@ns.route("/elections/<int:id>")
class ElectionDetail(Resource):
    def put(self, id):
        """Update an election — only allowed in "draft" status"""
        election = db.session.get(Election, id)
        if not election:
            return {"message": "Election not found"}, 404

        if election.status != "draft":
            return {"message": "Unable to edit"}, 400

        data = request.get_json()

        allowed_fields = [
            "name",
            "description",
            "candidates",
            "opens_at",
            "closes_at",
            "status",
        ]

        status = data.get("status", election.status)

        valid_transitions = {
            "draft": "active",
            "active": "closed",
        }
        if status != election.status:
            if not status == valid_transitions[election.status]:
                return {"message": "Invalid status change"}, 400

        for field in allowed_fields:
            value = data.get(field, getattr(election, field))
            setattr(election, field, value)

        db.session.commit()

        return {"message": "Election updated"}, 200

    def delete(self, id):
        """Delete an election — only allowed in "draft" status"""
        election = db.session.get(Election, id)
        if not election:
            return {"message": "Election not found"}, 404

        if election.status != "draft":
            return {"message": "Can not delete live or closed elections"}, 400

        db.session.delete(election)
        db.session.commit()

        return {"message": "Election deleted"}, 200


@ns.route("/tally/<int:election_id>")
class Tally(Resource):
    def get(self, election_id):
        """
        Decrypt all ballots and produce a signed tally result.
        Only available after election has been closed
        """
        election = db.session.get(Election, election_id)

        if not election:
            return {"message": "Election not found"}, 404

        if election.status != "closed":
            return {"message": "Election not closed."}, 400

        private_key = request.get_json().get("private_key")
        if not private_key:
            return {"message": "No private key"}, 400

        ciphertexts = fetch_encrypted_ballots(election_id)
        payloads = decrypt_ballots(ciphertexts, private_key)

        result = count_votes(payloads)

        signed = sign_result(result)

        tally = TallyResult(
            election_id=election_id,
            result=json.dumps(signed["result"]),
            signature=signed["signature"],
        )
        db.session.add(tally)
        db.session.commit()

        return signed, 200


@ns.route("/audit/log")
class AuditLogView(Resource):
    def get(self):
        """Returns all audit records for admin inspection"""
        log = get_log()
        serialized = [audit_to_dict(record) for record in log]

        return serialized, 200


@ns.route("/audit/verify")
class AuditVerify(Resource):
    def get(self):
        """
        Verifies the entire audit chain is unbroken
        Returns pass/fail with a clear message
        """
        check = verify_chain_integrity()

        if check:
            return {"valid": True, "message": "Audit chain intact"}, 200
        else:
            return {"valid": False, "message": "Audit chain compromised"}, 200
