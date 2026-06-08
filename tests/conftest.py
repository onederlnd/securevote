import pytest
from app import create_app
from app.db.session import db as _db
from app.auth.models import Voter
from app.ballots.models import Election
from app.auth.utils import hash_password
from datetime import datetime, timedelta, timezone
from app.ballots.crypto import generate_election_keypair


@pytest.fixture(scope="session")
def app():
    app = create_app("app.config.TestConfig")
    return app


@pytest.fixture(scope="session")
def client(app):
    return app.test_client()


@pytest.fixture(scope="function")
def db(app):
    with app.app_context():
        _db.create_all()
        yield _db
        _db.session.remove()
        _db.drop_all()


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
def register_payload():
    return {"email": "newvoter@example.com", "password": "Str0ng!Pass"}


@pytest.fixture
def login_payload():
    return {"email": "voter@example.com", "password": "Str0ng!Pass"}


@pytest.fixture
def keypair():
    return generate_election_keypair()


@pytest.fixture
def active_election(db, app, keypair):
    public_pem, _ = keypair
    with app.app_context():
        now = datetime.now(timezone.utc)
        election = Election(
            name="Test Election",
            candidates="Alice,Bob",
            opens_at=now - timedelta(hours=1),
            closes_at=now + timedelta(hours=1),
            public_key=public_pem,
            status="active",
        )
        db.session.add(election)
        db.session.commit()
        return election.id


@pytest.fixture
def draft_election(db, app, keypair):
    public_pem, _ = keypair
    with app.app_context():
        now = datetime.now(timezone.utc)
        election = Election(
            name="Draft Election",
            candidates="Alice,Bob",
            opens_at=now + timedelta(hours=1),
            closes_at=now + timedelta(hours=2),
            public_key=public_pem,
            status="draft",
        )
        db.session.add(election)
        db.session.commit()
        return election.id


@pytest.fixture
def closed_election(db, app, keypair):
    public_pem, _ = keypair
    with app.app_context():
        now = datetime.now(timezone.utc)
        election = Election(
            name="Closed Election",
            candidates="Alice,Bob",
            opens_at=now - timedelta(hours=2),
            closes_at=now - timedelta(hours=1),
            public_key=public_pem,
            status="closed",
        )
        db.session.add(election)
        db.session.commit()
        return election.id


@pytest.fixture
def approved_voter(db, app):
    with app.app_context():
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
def voter_token(client, db, app, approved_voter):
    response = client.post(
        "/auth/login",
        json={"email": "voter@ballots.com", "password": "Str0ng!Pass"},
    )
    return response.get_json()["access_token"]
