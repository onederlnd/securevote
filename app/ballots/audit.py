# app/ballots/audit.py

from app.db.session import db, utcnow
import hashlib
import json


class AuditLog(db.Model):
    __tablename__ = "audit_log"

    id = db.Column(db.Integer, primary_key=True)
    event_type = db.Column(db.String, nullable=False)
    payload = db.Column(db.Text, nullable=False)
    record_hash = db.Column(db.String, nullable=False)
    prev_hash = db.Column(db.String, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)


def append_record(event_type, payload):
    """Adds a new record to the chain called after every significant event in the system"""
    last_record = AuditLog.query.order_by(AuditLog.id.desc()).first()
    if last_record:
        prev_hash = last_record.record_hash
    else:
        prev_hash = "genesis"

    payload_json = json.dumps(payload, sort_keys=True)
    prev_hash = f"{event_type}:{payload_json}:{prev_hash}"

    record_hash = hashlib.sha256(prev_hash.encode("utf-8")).hexdigest()

    record = AuditLog(
        event_type=event_type,
        payload=payload_json,
        record_hash=record_hash,
        prev_hash=prev_hash,
    )
    db.session.add(record)
    db.session.commit()

    return record


def get_log():
    """Returns all audit records in chronological order"""
    records = AuditLog.query.order_by(AuditLog.id.asc()).all()

    return records


def verify_chain():
    """Returns True if intact, False if any tampering is detected"""
    log = get_log()

    if not log:
        return True

    prev_record = None

    for record in log:
        hash_input = f"{record.event_type}:{record.payload}:{record.prev_hash}"
        record_hash = hashlib.sha256(hash_input.encode("utf-8")).hexdigest()

        if record_hash != record.record_hash:
            return False

        if prev_record and not record.prev_hash == prev_record.record_hash:
            return False
        prev_record = record

    return True


def get_record(record_id):
    """Fetch a single audit record by id. Useful for admin inspection or receipt verification"""
    record = db.session.get(AuditLog, record_id)

    return record
