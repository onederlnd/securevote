# OUTLINE — SecureVote File Map

A phase-by-phase breakdown of which files own which features.
Use this alongside the README roadmap to know exactly where to work.

> Stack: Flask + Flask-RESTX + Flask-SQLAlchemy + SQLite

---

## PHASE 1 — Core Infrastructure

---

### 1.1 Voter Registration + Identity Verification

| Check | File | Responsibility |
| --- | --- | --- |
| [x] | `app/auth/models.py` | `Voter` model — credentials, voter ID, participation flag, status |
| [x] | `app/auth/routes.py` | `Register` Resource (`POST /auth/register`), `VoterAdmin` Resource (`GET`, `DELETE /auth/voter/<id>`) |
| [x] | `app/auth/utils.py` | `hash_password()`, `verify_password()`, `check_duplicate_voter()`, `issue_signed_token()` |
| [x] | `app/db/migrations/` | Migration for the `voters` table |
| [x] | `tests/test_auth.py` | Registration happy path, duplicate voter, invalid input, token issuance |

---

### 1.2 Election Creation and Management

| Check | File | Responsibility |
| --- | --- | --- |
| [x] | `app/admin/routes.py` | `ElectionList` Resource (`GET`, `POST /admin/elections`), `Election` Resource (`PUT`, `DELETE /admin/elections/<id>`) |
| [x] | `app/ballots/models.py` | `Election` model — name, candidates, open/close timestamps, status enum, public key ref |
| [x] | `app/ballots/crypto.py` | `generate_election_keypair()` — called on election creation |
| [x] | `app/db/migrations/` | Migration for the `elections` table |
| [x] | `tests/test_ballots.py` | Create election, guard rails (no edit on live, no reopen on closed) |

---

### 1.3 Ballot Encryption and Submission

| Check | File | Responsibility |
| --- | --- | --- |
| [x] | `app/ballots/routes.py` | `BallotSubmit` Resource (`POST /ballots/submit`) — validate eligibility, window, structure, then persist |
| [x] | `app/ballots/models.py` | `Ballot` model — encrypted payload, timestamp, election ID (no voter linkage) |
| [x] | `app/ballots/crypto.py` | `encrypt_ballot(payload, public_key)`, `decrypt_ballot(ciphertext, private_key)` |
| [x] | `tests/test_ballots.py` | Submission happy path, encryption verified, plaintext never stored, invalid structure rejected |
| [x] | `tests/test_crypto.py` | Encrypt/decrypt round-trip, key pair generation, payload integrity |

---

### 1.4 One-Vote Enforcement (Nullifier Pattern)

| Check | File | Responsibility |
| --- | --- | --- |
| [x] | `app/ballots/models.py` | `Nullifier` model — hash of voter ID + election ID, append-only |
| [x] | `app/ballots/routes.py` | Nullifier check inside `BallotSubmit.post()` before accepting ballot |
| [x] | `app/ballots/crypto.py` | `derive_nullifier(voter_id, election_id)` — one-way, deterministic hash |
| [x] | `app/db/migrations/` | Migration for `nullifiers` table with insert-only constraint |
| [x] | `tests/test_ballots.py` | Duplicate submission rejected, nullifier stored correctly, no identity linkage |

---

### 1.5 Tally Engine

| Check | File | Responsibility |
| --- | --- | --- |
| [x] | `app/admin/tally.py` | `fetch_encrypted_ballots()`, `decrypt_ballots()`, `count_votes()`, `sign_result()` |
| [x] | `app/admin/routes.py` | `Tally` Resource (`GET /admin/tally/<election_id>`) — admin-only, post-close only |
| [x] | `app/ballots/crypto.py` | `decrypt_ballot()` reused here for individual ballot decryption during tally |
| [x] | `app/ballots/models.py` | `TallyResult` model — signed result object, stored post-tally |
| [x] | `tests/test_ballots.py` | Tally produces correct count, blocked on open election, result object is signed |

---

### 1.6 Frontend (React)

| Check | File | Responsibility |
| --- | --- | --- |
| [x] | `frontend/src/pages/Login.jsx` | Voter login form, MFA prompt hand-off |
| [x] | `frontend/src/pages/Ballot.jsx` | Ballot form — choices, submission, clears state on submit |
| [x] | `frontend/src/pages/Receipt.jsx` | Receipt display post-submission |
| [x] | `frontend/src/pages/admin/Dashboard.jsx` | Election management UI |
| [x] | `frontend/src/pages/admin/AuditLog.jsx` | Live audit log viewer |
| [x] | `frontend/src/pages/admin/Registry.jsx` | Voter registry viewer |
| [x] | `frontend/src/api/client.js` | Fetch wrapper — HTTPS only, JWT tokens in memory (never localStorage) |

> **Note:** Frontend files are not scaffolded by `scaffold.sh`. Run `npm create vite@latest frontend` to initialize, then add these pages manually.

---

## PHASE 2 — Security Hardening

---

### 2.1 MFA (TOTP)

| Check | File | Responsibility |
| --- | --- | --- |
| [x] | `app/auth/utils.py` | `generate_totp_secret()`, `generate_qr_code()`, `issue_backup_codes()`, `verify_totp()` |
| [x] | `app/auth/routes.py` | `MFAEnroll` Resource (`POST /auth/mfa/enroll`), `MFAVerify` Resource (`POST /auth/mfa/verify`) |
| [x] | `app/auth/models.py` | Add `totp_secret` + `backup_codes` fields to `Voter` model |
| [x] | `app/db/migrations/` | Migration to add MFA fields to `voters` table |
| [x] | `tests/test_auth.py` | Enrollment flow, valid TOTP accepted, invalid rejected, rate limiting on failures |

---

### 2.2 Cryptographic Receipt + Voter Verification

| Check | File | Responsibility |
| --- | --- | --- |
| [x] | `app/ballots/crypto.py` | `derive_receipt_token(encrypted_ballot)` — hash of encrypted payload |
| [x] | `app/ballots/routes.py` | Receipt returned in `BallotSubmit.post()` response; `BallotVerify` Resource (`GET /ballots/verify/<receipt>`) |
| [x] | `app/ballots/models.py` | `receipt_token` field on `Ballot` model |
| [x] | `tests/test_ballots.py` | Receipt issued on submit, verify confirms inclusion, reveals no ballot contents |

---

### 2.3 SHA-256 Audit Log Chain

| Check | File | Responsibility |
| --- | --- | --- |
| [x] | `app/ballots/audit.py` | `append_log_entry()`, `compute_chain_hash()`, `verify_chain_integrity()` |
| [x] | `app/ballots/models.py` | `AuditEntry` model — event type, payload, timestamp, previous hash, current hash |
| [x] | `app/admin/routes.py` | `AuditLog` Resource (`GET /admin/audit/log`), `AuditVerify` Resource (`GET /admin/audit/verify`) |
| [x] | `app/db/migrations/` | Migration for `audit_log` table — insert-only enforced |
| [x] | `tests/test_audit.py` | Chain builds correctly, tampered entry detected, append-only enforced |

---

### 2.4 Penetration Testing

| Check | File | Responsibility |
| --- | --- | --- |
| [] | `tests/test_auth.py` | JWT forgery, token replay, session fixation cases |
| [] | `tests/test_ballots.py` | Ballot replay, stuffing, malformed payload injection, race condition on nullifier |
| [] | `tests/test_audit.py` | Direct DB manipulation detection, chain verification under adversarial input |
| [] | `scripts/pentest_report.md` | Document findings and remediation — create manually after testing |

---

## PHASE 3 — Advanced Cryptography

---

### 3.1 Homomorphic Tally

| Check | File | Responsibility |
| --- | --- | --- |
| [] | `app/ballots/crypto.py` | Swap RSA for Paillier; add `homomorphic_sum()` for encrypted ballot aggregation |
| [] | `app/admin/tally.py` | Replace `decrypt_ballots()` + `count_votes()` with homomorphic sum → single aggregate decrypt |
| [] | `app/ballots/models.py` | Update `Ballot` model to store Paillier ciphertext format |
| [] | `tests/test_crypto.py` | Paillier encrypt/decrypt round-trip, homomorphic addition correctness |
| [] | `tests/test_ballots.py` | Tally result matches expected without individual decryption |

> **Dependency note:** Paillier scheme must be decided before Phase 1 key generation. If planning to implement Phase 3, use a Paillier-compatible key pair from the start.

---

### 3.2 Threshold Key Management

| Check | File | Responsibility |
| --- | --- | --- |
| [] | `app/ballots/crypto.py` | `split_key()`, `verify_share()`, `reconstruct_key()` — Shamir's Secret Sharing |
| [] | `app/admin/routes.py` | `TrusteeEnroll` Resource (`POST /admin/trustees/enroll`), `KeyReconstruct` Resource (`POST /admin/tally/reconstruct`) |
| [] | `app/ballots/models.py` | `Trustee` model — ID, encrypted share, enrollment status |
| [] | `app/db/migrations/` | Migration for `trustees` table |
| [] | `tests/test_crypto.py` | Share split + reconstruct round-trip, below-threshold reconstruction fails, audit logged |

---

## File Quick Reference

```bash
app/
├── auth/
│   ├── models.py       → Phase 1.1, 2.1
│   ├── routes.py       → Phase 1.1, 2.1
│   └── utils.py        → Phase 1.1, 2.1
├── ballots/
│   ├── models.py       → Phase 1.2, 1.3, 1.4, 1.5, 2.2, 2.3, 3.1, 3.2
│   ├── routes.py       → Phase 1.3, 1.4, 2.2, 2.3
│   ├── crypto.py       → Phase 1.2, 1.3, 1.4, 1.5, 2.2, 3.1, 3.2
│   └── audit.py        → Phase 2.3
├── admin/
│   ├── routes.py       → Phase 1.2, 1.5, 2.3, 3.2
│   └── tally.py        → Phase 1.5, 3.1
└── db/
    └── migrations/     → Phase 1.1, 1.2, 1.4, 2.1, 2.3, 3.2

tests/
├── test_auth.py        → Phase 1.1, 2.1, 2.4
├── test_ballots.py     → Phase 1.2, 1.3, 1.4, 1.5, 2.2, 2.4, 3.1
├── test_crypto.py      → Phase 1.3, 3.1, 3.2
└── test_audit.py       → Phase 2.3, 2.4
```
