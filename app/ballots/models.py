# app/ballots/models.py
from app.db.session import db, utcnow


class Election(db.Model):
    __tablename__ = "elections"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String, nullable=False)
    description = db.Column(db.String, nullable=True)
    candidates = db.Column(db.String, nullable=False)
    status = db.Column(db.String, default="draft")
    opens_at = db.Column(db.DateTime, nullable=False)
    closes_at = db.Column(db.DateTime, nullable=False)
    public_key = db.Column(db.Text, nullable=False)


class Ballot(db.Model):
    __tablename__ = "ballots"
    id = db.Column(db.Integer, primary_key=True)
    election_id = db.Column(db.ForeignKey("elections.id"), nullable=False)
    encrypted_payload = db.Column(db.Text, nullable=False)
    receipt_token = db.Column(db.String, unique=True, nullable=False)
    submitted_at = db.Column(db.DateTime, default=utcnow, nullable=False)


class Nullifier(db.Model):
    __tablename__ = "nullifiers"
    id = db.Column(db.Integer, primary_key=True)
    hash = db.Column(db.String, unique=True, nullable=False)
    election_id = db.Column(db.ForeignKey("elections.id"), nullable=False)


class TallyResult(db.Model):
    __tablename__ = "tally_results"
    id = db.Column(db.Integer, primary_key=True)
    election_id = db.Column(db.ForeignKey("elections.id"), unique=True, nullable=False)
    result = db.Column(db.Text, nullable=False)
    signature = db.Column(db.Text, nullable=False)
    tallied_at = db.Column(db.DateTime, default=utcnow, nullable=False)


class AuditEntry(db.Model):
    __tablename__ = "audit_log"

    id = db.Column(db.Integer, primary_key=True)
    event_type = db.Column(db.String, nullable=False)
    payload = db.Column(db.Text, nullable=False)
    record_hash = db.Column(db.String, nullable=False)
    prev_hash = db.Column(db.String, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
