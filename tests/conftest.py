import pytest
from datetime import datetime, timedelta, timezone

from app import create_app
from app.db.session import db as _db
from app.auth.models import Voter
from app.ballots.models import Election
from app.auth.utils import hash_password, issue_backup_codes
from app.ballots.crypto import generate_election_keypair


# ---------------------------------------------------------------------------
# App & client — session-scoped so the Flask app is created once per run
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def app():
    app = create_app("app.config.TestConfig")
    return app


@pytest.fixture(scope="session")
def client(app):
    return app.test_client()


# ---------------------------------------------------------------------------
# Database — function-scoped so each test gets a clean slate
# ---------------------------------------------------------------------------


@pytest.fixture(scope="function")
def db(app):
    with app.app_context():
        _db.create_all()
        yield _db
        _db.session.remove()
        _db.drop_all()


# ---------------------------------------------------------------------------
# Auth fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def registered_voter(db):
    """A fully approved voter ready to log in."""
    voter = Voter(
        email="voter@example.com",
        password_hash=hash_password("Str0ng!Pass"),
        status="approved",
        voted=False,
    )
    db.session.add(voter)
    db.session.commit()
    return voter


@pytest.fixture
def pending_voter(db):
    """A voter whose status is still pending."""
    voter = Voter(
        email="pending@example.com",
        password_hash=hash_password("Str0ng!Pass"),
        status="pending",
        voted=False,
    )
    db.session.add(voter)
    db.session.commit()
    return voter


@pytest.fixture
def approved_voter(db):
    """
    Approved voter used by ballot and MFA tests.
    Returns voter.id. Uses the active db context — no nested app_context.
    """
    voter = Voter(
        email="voter@ballots.com",
        password_hash=hash_password("Str0ng!Pass"),
        status="approved",
        voted=False,
    )
    db.session.add(voter)
    db.session.commit()
    return voter.id


@pytest.fixture
def pending_mfa_voter(db):
    """
    A pending voter used specifically for MFA unapproved-access tests,
    kept separate from pending_voter to avoid email collisions.
    """
    voter = Voter(
        email="pending_mfa@example.com",
        password_hash=hash_password("Password1"),
        status="pending",
    )
    db.session.add(voter)
    db.session.commit()
    return voter


@pytest.fixture
def enrolled_voter(db, approved_voter):
    """
    Approved voter (voter@ballots.com) with TOTP + backup codes enrolled.
    Depends on db so it runs inside the same app context — no nested context needed.
    Returns {"voter_id": int, "backup_codes": [str, ...]}.
    """
    voter = _db.session.get(Voter, approved_voter)
    plaintext, hashed_json = issue_backup_codes()
    voter.totp_secret = "JBSWY3DPEHPK3PXP"  # stable test secret
    voter.backup_codes = hashed_json
    voter.totp_enabled = True
    _db.session.commit()
    return {"voter_id": voter.id, "backup_codes": plaintext}


@pytest.fixture
def voter_token(client, db, approved_voter):
    """
    JWT access token for the approved voter (voter@ballots.com).
    Depends on db (not app) so it runs inside the same context.
    """
    response = client.post(
        "/auth/login",
        json={"email": "voter@ballots.com", "password": "Str0ng!Pass"},
    )
    data = response.get_json()
    assert "access_token" in data, (
        f"voter_token fixture: login failed with status {response.status_code}. "
        f"Response: {data}"
    )
    return data["access_token"]


# ---------------------------------------------------------------------------
# Common request payloads
# ---------------------------------------------------------------------------


@pytest.fixture
def register_payload():
    return {"email": "newvoter@example.com", "password": "Str0ng!Pass"}


@pytest.fixture
def login_payload():
    return {"email": "voter@example.com", "password": "Str0ng!Pass"}


# ---------------------------------------------------------------------------
# Election fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def keypair():
    return generate_election_keypair()


@pytest.fixture
def active_election(db, keypair):
    public_pem, _ = keypair
    now = datetime.now(timezone.utc)
    election = Election(
        name="Test Election",
        candidates="Alice,Bob",
        opens_at=now - timedelta(hours=1),
        closes_at=now + timedelta(hours=1),
        public_key=public_pem,
        status="active",
    )
    _db.session.add(election)
    _db.session.commit()
    return election.id


@pytest.fixture
def draft_election(db, keypair):
    public_pem, _ = keypair
    now = datetime.now(timezone.utc)
    election = Election(
        name="Draft Election",
        candidates="Alice,Bob",
        opens_at=now + timedelta(hours=1),
        closes_at=now + timedelta(hours=2),
        public_key=public_pem,
        status="draft",
    )
    _db.session.add(election)
    _db.session.commit()
    return election.id


@pytest.fixture
def closed_election(db, keypair):
    public_pem, _ = keypair
    now = datetime.now(timezone.utc)
    election = Election(
        name="Closed Election",
        candidates="Alice,Bob",
        opens_at=now - timedelta(hours=2),
        closes_at=now - timedelta(hours=1),
        public_key=public_pem,
        status="closed",
    )
    _db.session.add(election)
    _db.session.commit()
    return election.id
