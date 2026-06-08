# tests/test_ballots.py

import pytest
from datetime import datetime, timezone, timedelta
from app.ballots.models import Election, Ballot, Nullifier
from app.auth.models import Voter
from app.auth.utils import hash_password


def test_election_default_status_is_draft(db, app, keypair):
    public_pem, _ = keypair
    with app.app_context():
        now = datetime.now(timezone.utc)
        election = Election(
            name="Test",
            candidates="Alice,Bob",
            opens_at=now,
            closes_at=now + timedelta(hours=1),
            public_key=public_pem,
        )
        db.session.add(election)
        db.session.commit()
        assert election.status == "draft"


def test_election_name_cannot_be_null(db, app, keypair):
    public_pem, _ = keypair
    with app.app_context():
        now = datetime.now(timezone.utc)
        election = Election(
            name=None,
            candidates="Alice,Bob",
            opens_at=now,
            closes_at=now + timedelta(hours=1),
            public_key=public_pem,
        )
        db.session.add(election)
        with pytest.raises(Exception):
            db.session.commit()


def test_election_public_key_cannot_be_null(db, app):
    with app.app_context():
        now = datetime.now(timezone.utc)
        election = Election(
            name="Test",
            candidates="Alice,Bob",
            opens_at=now,
            closes_at=now + timedelta(hours=1),
            public_key=None,
        )
        db.session.add(election)
        with pytest.raises(Exception):
            db.session.commit()


# ---------------------------------------------------------------------------
# Ballot model
# ---------------------------------------------------------------------------


def test_ballot_receipt_token_unique(db, app, active_election):
    with app.app_context():
        b1 = Ballot(
            election_id=active_election,
            encrypted_payload="abc",
            receipt_token="token1",
        )
        b2 = Ballot(
            election_id=active_election,
            encrypted_payload="def",
            receipt_token="token1",
        )
        db.session.add(b1)
        db.session.commit()
        db.session.add(b2)
        with pytest.raises(Exception):
            db.session.commit()


def test_ballot_encrypted_payload_cannot_be_null(db, app, active_election):
    with app.app_context():
        ballot = Ballot(
            election_id=active_election,
            encrypted_payload=None,
            receipt_token="token1",
        )
        db.session.add(ballot)
        with pytest.raises(Exception):
            db.session.commit()


# ---------------------------------------------------------------------------
# Nullifier model
# ---------------------------------------------------------------------------


def test_nullifier_hash_unique(db, app, active_election):
    with app.app_context():
        n1 = Nullifier(hash="abc123", election_id=active_election)
        n2 = Nullifier(hash="abc123", election_id=active_election)
        db.session.add(n1)
        db.session.commit()
        db.session.add(n2)
        with pytest.raises(Exception):
            db.session.commit()


# ---------------------------------------------------------------------------
# Submit ballot endpoint
# ---------------------------------------------------------------------------


def test_submit_ballot_requires_jwt(client, db, active_election):
    response = client.post(
        "/ballots/submit",
        json={"election_id": active_election, "choice": "Alice"},
    )
    assert response.status_code == 401


def test_submit_ballot_happy_path(client, db, app, active_election, voter_token):
    response = client.post(
        "/ballots/submit",
        json={"election_id": active_election, "choice": "Alice"},
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    assert response.status_code == 201


def test_submit_ballot_returns_receipt(client, db, app, active_election, voter_token):
    response = client.post(
        "/ballots/submit",
        json={"election_id": active_election, "choice": "Alice"},
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    assert "receipt" in response.get_json()


def test_submit_ballot_missing_election_id(client, db, voter_token):
    response = client.post(
        "/ballots/submit",
        json={"choice": "Alice"},
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    assert response.status_code == 400


def test_submit_ballot_missing_choice(client, db, active_election, voter_token):
    response = client.post(
        "/ballots/submit",
        json={"election_id": active_election},
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    assert response.status_code == 400


def test_submit_ballot_election_not_found(client, db, voter_token):
    response = client.post(
        "/ballots/submit",
        json={"election_id": 99999, "choice": "Alice"},
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    assert response.status_code == 404


def test_submit_ballot_draft_election_rejected(client, db, draft_election, voter_token):
    response = client.post(
        "/ballots/submit",
        json={"election_id": draft_election, "choice": "Alice"},
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    assert response.status_code == 400


def test_submit_ballot_closed_election_rejected(
    client, db, closed_election, voter_token
):
    response = client.post(
        "/ballots/submit",
        json={"election_id": closed_election, "choice": "Alice"},
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    assert response.status_code == 400


def test_submit_ballot_prevents_double_voting(
    client, db, app, active_election, voter_token
):
    client.post(
        "/ballots/submit",
        json={"election_id": active_election, "choice": "Alice"},
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    response = client.post(
        "/ballots/submit",
        json={"election_id": active_election, "choice": "Bob"},
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    assert response.status_code == 409


def test_submit_ballot_marks_voter_as_voted(
    client, db, app, active_election, voter_token, approved_voter
):
    client.post(
        "/ballots/submit",
        json={"election_id": active_election, "choice": "Alice"},
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    with app.app_context():
        voter = db.session.get(Voter, approved_voter)
        assert voter.voted is True


def test_submit_ballot_unapproved_voter_rejected(client, db, app, active_election):
    with app.app_context():
        voter = Voter(
            email="pending@ballots.com",
            password_hash=hash_password("Str0ng!Pass"),
            status="pending",
            voted=False,
        )
        db.session.add(voter)
        db.session.commit()

    login = client.post(
        "/auth/login",
        json={"email": "pending@ballots.com", "password": "Str0ng!Pass"},
    )
    assert login.status_code == 403


def test_submit_ballot_choice_not_stored_in_plaintext(
    client, db, app, active_election, voter_token
):
    client.post(
        "/ballots/submit",
        json={"election_id": active_election, "choice": "Alice"},
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    with app.app_context():
        ballot = Ballot.query.first()
        assert "Alice" not in ballot.encrypted_payload


def test_submit_ballot_nullifier_created(client, db, app, active_election, voter_token):
    client.post(
        "/ballots/submit",
        json={"election_id": active_election, "choice": "Alice"},
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    with app.app_context():
        assert Nullifier.query.count() == 1


# ---------------------------------------------------------------------------
# Verify ballot endpoint
# ---------------------------------------------------------------------------


def test_verify_ballot_happy_path(client, db, app, active_election, voter_token):
    submit = client.post(
        "/ballots/submit",
        json={"election_id": active_election, "choice": "Alice"},
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    receipt = submit.get_json()["receipt"]
    response = client.get(f"/ballots/verify/{receipt}")
    assert response.status_code == 200


def test_verify_ballot_returns_included_true(
    client, db, app, active_election, voter_token
):
    submit = client.post(
        "/ballots/submit",
        json={"election_id": active_election, "choice": "Alice"},
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    receipt = submit.get_json()["receipt"]
    response = client.get(f"/ballots/verify/{receipt}")
    assert response.get_json()["included"] is True


def test_verify_ballot_returns_submitted_at(
    client, db, app, active_election, voter_token
):
    submit = client.post(
        "/ballots/submit",
        json={"election_id": active_election, "choice": "Alice"},
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    receipt = submit.get_json()["receipt"]
    response = client.get(f"/ballots/verify/{receipt}")
    assert "submitted_at" in response.get_json()


def test_verify_ballot_invalid_receipt_returns_404(client, db):
    response = client.get("/ballots/verify/invalidreceipttoken")
    assert response.status_code == 404


def test_verify_ballot_does_not_reveal_choice(
    client, db, app, active_election, voter_token
):
    submit = client.post(
        "/ballots/submit",
        json={"election_id": active_election, "choice": "Alice"},
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    receipt = submit.get_json()["receipt"]
    response = client.get(f"/ballots/verify/{receipt}")
    data = response.get_json()
    assert "choice" not in data
    assert "encrypted_payload" not in data
    assert "election_id" not in data
