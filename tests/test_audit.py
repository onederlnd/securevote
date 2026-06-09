# tests/test_audit.py

from app.ballots.audit import append_log_entry, verify_chain_integrity, get_log
from app.ballots.models import AuditEntry


def test_append_log_entry_creates_record(db, app):
    with app.app_context():
        append_log_entry("test.event", {"key": "value"})
        assert AuditEntry.query.count() == 1


def test_append_log_entry_stores_event_type(db, app):
    with app.app_context():
        append_log_entry("test.event", {"key": "value"})
        record = AuditEntry.query.first()
        assert record.event_type == "test.event"


def test_first_record_prev_hash_is_genesis(db, app):
    with app.app_context():
        append_log_entry("test.event", {})
        record = AuditEntry.query.first()
        assert "genesis" in record.prev_hash


def test_chain_links_successive_records(db, app):
    with app.app_context():
        append_log_entry("event.one", {})
        append_log_entry("event.two", {})
        records = get_log()
        assert records[1].prev_hash != records[0].prev_hash


def test_verify_chain_integrity_empty_log(db, app):
    with app.app_context():
        assert verify_chain_integrity() is True


def test_verify_chain_integrity_single_record(db, app):
    with app.app_context():
        append_log_entry("test.event", {})
        assert verify_chain_integrity() is True


def test_verify_chain_integrity_multiple_records(db, app):
    with app.app_context():
        append_log_entry("event.one", {})
        append_log_entry("event.two", {})
        append_log_entry("event.three", {})
        assert verify_chain_integrity() is True


def test_verify_chain_detects_tampered_hash(db, app):
    with app.app_context():
        append_log_entry("test.event", {})
        record = AuditEntry.query.first()
        record.record_hash = "deadbeef" * 8
        db.session.commit()
        assert verify_chain_integrity() is False


def test_verify_chain_detects_tampered_payload(db, app):
    with app.app_context():
        append_log_entry("test.event", {"key": "value"})
        record = AuditEntry.query.first()
        record.payload = '{"key": "tampered"}'
        db.session.commit()
        assert verify_chain_integrity() is False


def test_verify_chain_detects_tampered_event_type(db, app):
    with app.app_context():
        append_log_entry("test.event", {})
        record = AuditEntry.query.first()
        record.event_type = "tampered.event"
        db.session.commit()
        assert verify_chain_integrity() is False


def test_verify_chain_detects_broken_link(db, app):
    with app.app_context():
        append_log_entry("event.one", {})
        append_log_entry("event.two", {})
        records = get_log()
        records[1].prev_hash = "broken"
        db.session.commit()
        assert verify_chain_integrity() is False
