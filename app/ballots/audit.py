# app/ballots/audit.py


import hashlib
import json
from app.db.session import db
from app.ballots.models import AuditEntry


def append_log_entry(event_type, payload):
    """Adds a new record to the chain called after every significant event in the system"""
    last_record = AuditEntry.query.order_by(AuditEntry.id.desc()).first()
    if last_record:
        prev_hash = last_record.record_hash
    else:
        prev_hash = "genesis"

    payload_json = json.dumps(payload, sort_keys=True)
    record_hash = compute_chain_hash(event_type, payload_json, prev_hash)

    record = AuditEntry(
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
    records = AuditEntry.query.order_by(AuditEntry.id.asc()).all()

    return records


def verify_chain_integrity():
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
    record = db.session.get(AuditEntry, record_id)

    return record


def compute_chain_hash(event_type, payload_json, prev_hash):
    """Returns SHA-256 hex digest of the chain input string"""
    hash_input = f"{event_type}:{payload_json}:{prev_hash}"
    return hashlib.sha256(hash_input.encode("utf-8")).hexdigest()
