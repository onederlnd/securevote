import pytest
import json
from app.auth.models import Voter
from app.auth.utils import (
    hash_password,
    verify_password,
    check_duplicate_voter,
    issue_signed_token,
    issue_backup_codes,
)
from unittest.mock import patch
from app.db.session import db


# ---------------------------------------------------------------------------
# hash_password
# ---------------------------------------------------------------------------


def test_hash_password_returns_string():
    result = hash_password("Str0ng!Pass")
    assert isinstance(result, str)


def test_hash_password_is_not_plaintext():
    plain = "Str0ng!Pass"
    assert hash_password(plain) != plain


def test_hash_password_unique_per_call():
    """bcrypt salts each hash — same input must not produce the same hash."""
    assert hash_password("Str0ng!Pass") != hash_password("Str0ng!Pass")


def test_hash_empty_string():
    """Empty string should still hash without raising."""
    result = hash_password("")
    assert isinstance(result, str)


# ---------------------------------------------------------------------------
# verify_password
# ---------------------------------------------------------------------------


def test_verify_password_correct():
    hashed = hash_password("Str0ng!Pass")
    assert verify_password("Str0ng!Pass", hashed) is True


def test_verify_password_wrong():
    hashed = hash_password("Str0ng!Pass")
    assert verify_password("WrongPass!", hashed) is False


def test_verify_password_empty_against_hash():
    hashed = hash_password("Str0ng!Pass")
    assert verify_password("", hashed) is False


def test_verify_password_hash_of_empty():
    hashed = hash_password("")
    assert verify_password("", hashed) is True
    assert verify_password("notempty", hashed) is False


def test_verify_password_case_sensitive():
    hashed = hash_password("Str0ng!Pass")
    assert verify_password("str0ng!pass", hashed) is False


# ---------------------------------------------------------------------------
# check_duplicate_voter
# ---------------------------------------------------------------------------


def test_check_duplicate_voter_no_duplicate(db):
    assert check_duplicate_voter("unique@example.com") is False


def test_check_duplicate_voter_detects_existing(db, registered_voter):
    assert check_duplicate_voter("voter@example.com") is True


def test_check_duplicate_voter_case_sensitive(db, registered_voter):
    """Email lookup should be exact — different case is a different email."""
    assert check_duplicate_voter("VOTER@EXAMPLE.COM") is False


def test_check_duplicate_voter_partial_match(db, registered_voter):
    assert check_duplicate_voter("voter@example") is False


# ---------------------------------------------------------------------------
# issue_signed_token
# ---------------------------------------------------------------------------


def test_issue_signed_token_returns_dict(app):
    with app.app_context():
        result = issue_signed_token(1)
        assert isinstance(result, dict)


def test_issue_signed_token_has_access_token(app):
    with app.app_context():
        result = issue_signed_token(1)
        assert "access_token" in result


def test_issue_signed_token_has_refresh_token(app):
    with app.app_context():
        result = issue_signed_token(1)
        assert "refresh_token" in result


def test_issue_signed_token_tokens_are_strings(app):
    with app.app_context():
        result = issue_signed_token(1)
        assert isinstance(result["access_token"], str)
        assert isinstance(result["refresh_token"], str)


def test_issue_signed_token_tokens_are_nonempty(app):
    with app.app_context():
        result = issue_signed_token(1)
        assert len(result["access_token"]) > 0
        assert len(result["refresh_token"]) > 0


def test_issue_signed_token_access_and_refresh_differ(app):
    with app.app_context():
        result = issue_signed_token(1)
        assert result["access_token"] != result["refresh_token"]


def test_issue_signed_token_unique_per_call(app):
    """Two calls for the same voter must not produce identical tokens."""
    with app.app_context():
        a = issue_signed_token(1)
        b = issue_signed_token(1)
        assert a["access_token"] != b["access_token"]
        assert a["refresh_token"] != b["refresh_token"]


def test_issue_signed_token_accepts_string_id(app):
    with app.app_context():
        result = issue_signed_token("abc-uuid-string")
        assert "access_token" in result


def test_issue_signed_token_accepts_integer_id(app):
    with app.app_context():
        result = issue_signed_token(99)
        assert "access_token" in result


# ---------------------------------------------------------------------------
# Voter model
# ---------------------------------------------------------------------------


def test_voter_default_status_is_pending(db):
    voter = Voter(
        email="defaults@example.com",
        password_hash=hash_password("pass"),
    )
    db.session.add(voter)
    db.session.commit()
    assert voter.status == "pending"


def test_voter_default_voted_is_false(db):
    voter = Voter(
        email="defaults2@example.com",
        password_hash=hash_password("pass"),
    )
    db.session.add(voter)
    db.session.commit()
    assert voter.voted is False


def test_voter_email_unique_constraint(db):
    v1 = Voter(email="dup@example.com", password_hash=hash_password("pass"))
    v2 = Voter(email="dup@example.com", password_hash=hash_password("pass"))
    db.session.add(v1)
    db.session.commit()
    db.session.add(v2)
    with pytest.raises(Exception):
        db.session.commit()


def test_voter_email_cannot_be_null(db):
    voter = Voter(email=None, password_hash=hash_password("pass"))
    db.session.add(voter)
    with pytest.raises(Exception):
        db.session.commit()


def test_voter_password_hash_cannot_be_null(db):
    voter = Voter(email="nonull@example.com", password_hash=None)
    db.session.add(voter)
    with pytest.raises(Exception):
        db.session.commit()


def test_voter_status_can_be_approved(db):
    voter = Voter(
        email="approved@example.com",
        password_hash=hash_password("pass"),
        status="approved",
    )
    db.session.add(voter)
    db.session.commit()
    assert voter.status == "approved"


def test_voter_voted_flag_can_be_set(db, registered_voter):
    voter = db.session.get(Voter, registered_voter.id)
    voter.voted = True
    db.session.commit()
    refreshed = db.session.get(Voter, registered_voter.id)
    assert refreshed.voted is True


# ---------------------------------------------------------------------------
# Registration endpoint
# ---------------------------------------------------------------------------


def test_register_happy_path(client, db, register_payload):
    response = client.post("/auth/register", json=register_payload)
    assert response.status_code == 201


def test_register_duplicate_email(client, db, registered_voter):
    response = client.post(
        "/auth/register",
        json={"email": "voter@example.com", "password": "Str0ng!Pass"},
    )
    assert response.status_code == 409


def test_register_missing_email(client, db):
    response = client.post("/auth/register", json={"password": "Str0ng!Pass"})
    assert response.status_code == 400


def test_register_missing_password(client, db):
    response = client.post("/auth/register", json={"email": "x@example.com"})
    assert response.status_code == 400


def test_register_empty_payload(client, db):
    response = client.post("/auth/register", json={})
    assert response.status_code == 400


def test_register_invalid_email_format(client, db):
    response = client.post(
        "/auth/register", json={"email": "not-an-email", "password": "Str0ng!Pass"}
    )
    assert response.status_code == 400


def test_register_password_too_short(client, db):
    response = client.post(
        "/auth/register", json={"email": "short@example.com", "password": "abc"}
    )
    assert response.status_code == 400


def test_register_stores_hashed_password(client, db):
    client.post(
        "/auth/register",
        json={"email": "hashcheck@example.com", "password": "Str0ng!Pass"},
    )
    voter = Voter.query.filter_by(email="hashcheck@example.com").first()
    assert voter is not None
    assert voter.password_hash != "Str0ng!Pass"


def test_register_new_voter_status_is_pending(client, db):
    client.post(
        "/auth/register",
        json={"email": "statuscheck@example.com", "password": "Str0ng!Pass"},
    )
    voter = Voter.query.filter_by(email="statuscheck@example.com").first()
    assert voter.status == "pending"


# ---------------------------------------------------------------------------
# Login endpoint
# ---------------------------------------------------------------------------


def test_login_happy_path(client, db, registered_voter, login_payload):
    response = client.post("/auth/login", json=login_payload)
    assert response.status_code == 200


def test_login_returns_access_token(client, db, registered_voter, login_payload):
    response = client.post("/auth/login", json=login_payload)
    assert "access_token" in response.get_json()


def test_login_returns_refresh_token(client, db, registered_voter, login_payload):
    response = client.post("/auth/login", json=login_payload)
    assert "refresh_token" in response.get_json()


def test_login_wrong_password(client, db, registered_voter):
    response = client.post(
        "/auth/login",
        json={"email": "voter@example.com", "password": "WrongPass!"},
    )
    assert response.status_code == 401


def test_login_unknown_email(client, db):
    response = client.post(
        "/auth/login",
        json={"email": "ghost@example.com", "password": "Str0ng!Pass"},
    )
    assert response.status_code == 401


def test_login_missing_email(client, db):
    response = client.post("/auth/login", json={"password": "Str0ng!Pass"})
    assert response.status_code == 400


def test_login_missing_password(client, db):
    response = client.post("/auth/login", json={"email": "voter@example.com"})
    assert response.status_code == 400


def test_login_pending_voter_rejected(client, db, pending_voter):
    response = client.post(
        "/auth/login",
        json={"email": "pending@example.com", "password": "Str0ng!Pass"},
    )
    assert response.status_code == 403


def test_login_empty_payload(client, db):
    response = client.post("/auth/login", json={})
    assert response.status_code == 400


def test_login_wrong_password_does_not_leak_user_existence(
    client, db, registered_voter
):
    """Wrong password and unknown email should return the same status code."""
    wrong_pass = client.post(
        "/auth/login",
        json={"email": "voter@example.com", "password": "Bad!Pass99"},
    )
    unknown = client.post(
        "/auth/login",
        json={"email": "ghost@example.com", "password": "Bad!Pass99"},
    )
    assert wrong_pass.status_code == unknown.status_code


# ---------------------------------------------------------------------------
# Admin voter endpoints
# ---------------------------------------------------------------------------


def test_get_voter_by_id_happy_path(client, db, registered_voter, voter_token):
    response = client.get(
        f"/auth/voter/{registered_voter.id}",
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    assert response.status_code == 200


def test_get_voter_by_id_not_found(client, db, voter_token):
    response = client.get(
        "/auth/voter/99999",
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    assert response.status_code == 404


def test_delete_voter_happy_path(client, db, registered_voter, voter_token):
    response = client.delete(
        f"/auth/voter/{registered_voter.id}",
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    assert response.status_code == 200


def test_delete_voter_not_found(client, db, voter_token):
    response = client.delete(
        "/auth/voter/99999",
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    assert response.status_code == 404


def test_delete_voter_removes_from_db(client, db, registered_voter, voter_token):
    client.delete(
        f"/auth/voter/{registered_voter.id}",
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    assert db.session.get(Voter, registered_voter.id) is None


# ---------------------------------------------------------------------------
# MFA fixtures (local to this file)
# ---------------------------------------------------------------------------


@pytest.fixture
def enrolled_voter(db, app, approved_voter):
    """Approved voter with TOTP + backup codes enrolled."""
    with app.app_context():
        voter = db.session.get(Voter, approved_voter)
        plaintext, hashed_json = issue_backup_codes()
        voter.totp_secret = "JBSWY3DPEHPK3PXP"  # stable test secret
        voter.backup_codes = hashed_json
        voter.totp_enabled = True
        db.session.commit()
        return {"voter_id": voter.id, "backup_codes": plaintext}


# ---------------------------------------------------------------------------
# Enrollment
# ---------------------------------------------------------------------------


@patch("app.auth.routes.append_log_entry")
@patch("app.auth.routes.generate_qr_uri", return_value="otpauth://totp/test")
@patch("app.auth.routes.generate_totp_secret", return_value="JBSWY3DPEHPK3PXP")
@patch(
    "app.auth.routes.issue_backup_codes",
    return_value=(["abc1", "abc2"], json.dumps(["hashed1", "hashed2"])),
)
def test_enroll_returns_qr_and_backup_codes(
    mock_backup,
    mock_secret,
    mock_qr,
    mock_audit,
    client,
    db,
    app,
    approved_voter,
    voter_token,
):
    res = client.post(
        "/auth/mfa/enroll",
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    data = res.get_json()
    assert res.status_code == 200
    assert "qr_uri" in data
    assert "backup_codes" in data


@patch("app.auth.routes.append_log_entry")
@patch("app.auth.routes.generate_qr_uri", return_value="otpauth://totp/test")
@patch("app.auth.routes.generate_totp_secret", return_value="JBSWY3DPEHPK3PXP")
@patch(
    "app.auth.routes.issue_backup_codes",
    return_value=(["abc1"], json.dumps(["hashed1"])),
)
def test_enroll_sets_totp_enabled(
    mock_backup,
    mock_secret,
    mock_qr,
    mock_audit,
    client,
    db,
    app,
    approved_voter,
    voter_token,
):
    client.post(
        "/auth/mfa/enroll",
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    with app.app_context():
        voter = db.session.get(Voter, approved_voter)
        assert voter.totp_enabled is True
        assert voter.totp_secret == "JBSWY3DPEHPK3PXP"


@patch("app.auth.routes.append_log_entry")
@patch("app.auth.routes.generate_qr_uri", return_value="otpauth://totp/test")
@patch("app.auth.routes.generate_totp_secret", return_value="JBSWY3DPEHPK3PXP")
@patch(
    "app.auth.routes.issue_backup_codes",
    return_value=([], json.dumps([])),
)
def test_enroll_logs_audit_event(
    mock_backup,
    mock_secret,
    mock_qr,
    mock_audit,
    client,
    db,
    app,
    approved_voter,
    voter_token,
):
    client.post(
        "/auth/mfa/enroll",
        headers={"Authorization": f"Bearer {voter_token}"},
    )
    mock_audit.assert_called_once_with(
        "mfa.enrolled", {"voter_id": str(approved_voter)}
    )


def test_enroll_requires_auth(client):
    res = client.post("/auth/mfa/enroll")
    assert res.status_code == 401


# ---------------------------------------------------------------------------
# Verify — TOTP path
# NOTE: enrolled_voter uses approved_voter from conftest, email = voter@ballots.com
# ---------------------------------------------------------------------------


@patch("app.auth.routes.append_log_entry")
@patch("app.auth.routes.verify_totp", return_value=True)
def test_verify_valid_totp_returns_token(
    mock_totp, mock_audit, client, app, enrolled_voter
):
    with app.app_context():
        res = client.post(
            "/auth/mfa/verify",
            json={
                "email": "voter@ballots.com",
                "code": "123456",
            },
        )
        data = res.get_json()
        assert res.status_code == 200
        assert "access_token" in data
        assert "refresh_token" in data


@patch("app.auth.routes.append_log_entry")
@patch("app.auth.routes.verify_totp", return_value=True)
def test_verify_valid_totp_logs_verified(
    mock_totp, mock_audit, client, app, enrolled_voter
):
    with app.app_context():
        client.post(
            "/auth/mfa/verify",
            json={
                "email": "voter@ballots.com",
                "code": "123456",
            },
        )
        mock_audit.assert_called_with(
            "mfa.verified", {"voter_id": enrolled_voter["voter_id"]}
        )


@patch("app.auth.routes.append_log_entry")
@patch("app.auth.routes.verify_totp", return_value=False)
def test_verify_invalid_totp_no_backup_returns_401(
    mock_totp, mock_audit, client, app, enrolled_voter
):
    with app.app_context():
        voter = db.session.get(Voter, enrolled_voter["voter_id"])
        voter.backup_codes = json.dumps([])
        db.session.commit()

        res = client.post(
            "/auth/mfa/verify",
            json={
                "email": "voter@ballots.com",
                "code": "000000",
            },
        )
        assert res.status_code == 401


@patch("app.auth.routes.append_log_entry")
@patch("app.auth.routes.verify_totp", return_value=False)
def test_verify_invalid_totp_logs_failed(
    mock_totp, mock_audit, client, app, enrolled_voter
):
    with app.app_context():
        voter = db.session.get(Voter, enrolled_voter["voter_id"])
        voter.backup_codes = json.dumps([])
        db.session.commit()

        client.post(
            "/auth/mfa/verify",
            json={
                "email": "voter@ballots.com",
                "code": "000000",
            },
        )
        mock_audit.assert_called_with(
            "mfa.failed", {"voter_id": enrolled_voter["voter_id"]}
        )


# ---------------------------------------------------------------------------
# Verify — backup code path
# ---------------------------------------------------------------------------


@patch("app.auth.routes.append_log_entry")
@patch("app.auth.routes.verify_totp", return_value=False)
def test_verify_valid_backup_code_returns_token(
    mock_totp, mock_audit, client, app, enrolled_voter
):
    with app.app_context():
        code = enrolled_voter["backup_codes"][0]
        res = client.post(
            "/auth/mfa/verify",
            json={
                "email": "voter@ballots.com",
                "code": code,
            },
        )
        data = res.get_json()
        assert res.status_code == 200
        assert "access_token" in data


@patch("app.auth.routes.append_log_entry")
@patch("app.auth.routes.verify_totp", return_value=False)
def test_verify_backup_code_is_consumed(
    mock_totp, mock_audit, client, app, enrolled_voter
):
    """Used backup code must not be reusable."""
    with app.app_context():
        code = enrolled_voter["backup_codes"][0]
        client.post(
            "/auth/mfa/verify", json={"email": "voter@ballots.com", "code": code}
        )

        res = client.post(
            "/auth/mfa/verify", json={"email": "voter@ballots.com", "code": code}
        )
        assert res.status_code == 401


@patch("app.auth.routes.append_log_entry")
@patch("app.auth.routes.verify_totp", return_value=False)
def test_verify_backup_code_reduces_stored_count(
    mock_totp, mock_audit, client, app, enrolled_voter
):
    with app.app_context():
        voter = db.session.get(Voter, enrolled_voter["voter_id"])
        before = len(json.loads(voter.backup_codes))

        code = enrolled_voter["backup_codes"][0]
        client.post(
            "/auth/mfa/verify", json={"email": "voter@ballots.com", "code": code}
        )

        db.session.expire(voter)
        after = len(json.loads(voter.backup_codes))
        assert after == before - 1


# ---------------------------------------------------------------------------
# Verify — input validation
# ---------------------------------------------------------------------------


def test_verify_missing_body_returns_400(client):
    res = client.post("/auth/mfa/verify", content_type="application/json", data="")
    assert res.status_code == 400


def test_verify_missing_email_returns_400(client):
    res = client.post("/auth/mfa/verify", json={"code": "123456"})
    assert res.status_code == 400


def test_verify_missing_code_returns_400(client):
    res = client.post("/auth/mfa/verify", json={"email": "voter@ballots.com"})
    assert res.status_code == 400


def test_verify_unknown_email_returns_401(client, db):
    res = client.post(
        "/auth/mfa/verify",
        json={
            "email": "ghost@example.com",
            "code": "123456",
        },
    )
    assert res.status_code == 401


def test_verify_unapproved_voter_returns_403(client, db):
    voter = Voter(
        email="pending_mfa@example.com",
        password_hash=hash_password("Password1"),
        status="pending",
    )
    db.session.add(voter)
    db.session.commit()

    res = client.post(
        "/auth/mfa/verify",
        json={
            "email": "pending_mfa@example.com",
            "code": "123456",
        },
    )
    assert res.status_code == 403


# ---------------------------------------------------------------------------
# Rate limiting — failure accumulation
# ---------------------------------------------------------------------------


@patch("app.auth.routes.append_log_entry")
@patch("app.auth.routes.verify_totp", return_value=False)
def test_repeated_failures_all_return_401(
    mock_totp, mock_audit, client, app, enrolled_voter
):
    """Five consecutive bad codes should all return 401, never 200."""
    with app.app_context():
        voter = db.session.get(Voter, enrolled_voter["voter_id"])
        voter.backup_codes = json.dumps([])
        db.session.commit()

    for _ in range(5):
        res = client.post(
            "/auth/mfa/verify",
            json={
                "email": "voter@ballots.com",
                "code": "badcode",
            },
        )
        assert res.status_code == 401
