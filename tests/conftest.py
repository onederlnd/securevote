import pytest
from app import create_app
from app.db.session import db as _db
from app.auth.models import Voter
from app.auth.utils import hash_password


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
