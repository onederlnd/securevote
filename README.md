# 🗳️ SecureVote

A cryptographically secure digital voting system with a Python backend.

> ⚠️ **This project is for educational and internal use only.** Real elections require EAC certification under VVSG 2.0. Do not deploy for official elections without proper regulatory approval.

---

## Overview

SecureVote is a full-stack voting application built with security-first principles. It handles voter authentication, ballot encryption, tamper-evident audit logging, and end-to-end verifiability — the core pillars of trustworthy digital voting.

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| Backend API | Python / Flask + Flask-RESTX |
| Database | SQLite + SQLAlchemy (Flask-SQLAlchemy) |
| Cryptography | `cryptography`, `PyNaCl` |
| Auth | Flask-JWT-Extended (short-lived JWT) + MFA |
| Rate Limiting | Flask-Limiter |
| Security Headers | Flask-Talisman |
| Frontend | React (or plain HTML/JS) |
| Deployment | Docker |
| Task Queue | Celery |
| Message Broker | Redis |

---

## Security Architecture

### Ballot Encryption

- Ballots are encrypted before storage using asymmetric encryption (RSA-OAEP)
- Decryption keys are held under a threshold scheme — no single party can decrypt alone
- Tally is computed over encrypted ballots (homomorphic approach, advanced)

### Authentication

- Voters authenticate via issued credentials
- Multi-factor authentication is mandatory
- Sessions use short-lived JWTs with refresh token rotation via Flask-JWT-Extended

### Audit Log

- Append-only, cryptographically chained audit log (SHA-256 hash chain)
- Every ballot submission, auth event, and admin action is logged
- Audit log is independently verifiable

### End-to-End Verifiability

- Each voter receives a cryptographic receipt upon submission
- Voters can independently verify their ballot was included in the tally
- Receipt does not reveal the contents of the vote

### One-Vote Enforcement

- Voter registry tracks participation status without linking identity to ballot content
- Nullifier pattern separates "has voted" from "what they voted"

---

## Project Structure

```bash
securevote/
├── app/
│   ├── __init__.py             # Flask app factory, Api + Namespace registration
│   ├── config.py             # Environment config
│   ├── main.py               # Entry point — runs the dev server
│   ├── auth/
│   │   ├── routes.py         # Login, registration — Flask-RESTX Namespace + Resources
│   │   ├── models.py         # Voter identity models (Flask-SQLAlchemy)
│   │   └── utils.py          # JWT helpers, password hashing, token issuance
│   ├── ballots/
│   │   ├── routes.py         # Submit, verify ballot — Flask-RESTX Namespace + Resources
│   │   ├── models.py         # Ballot, Election, Nullifier, TallyResult models
│   │   ├── crypto.py         # Encryption/decryption logic
│   │   └── audit.py          # udit log chain — AuditLog model lives here, not in models.py
│   ├── admin/
│   │   ├── routes.py         # Election management, tally, audit — Flask-RESTX Namespace + Resources
│   │   └── tally.py          # Tallying logic
│   └── db/
│       ├── session.py        # Flask-SQLAlchemy db instance
│       └── migrations/       # Alembic migrations
├── tests/
│   ├── test_auth.py
│   ├── test_ballots.py
│   ├── test_crypto.py
│   └── test_audit.py
├── scripts/
│   └── keygen.py
├── keys/
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md
```

---

## Getting Started

### Prerequisites

- Python 3.11+
- Docker (recommended)

### Installation

```bash
git clone https://github.com/yourorg/securevote.git
cd securevote
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Environment Variables

Copy `.env.example` to `.env` and configure:

```env
SQLALCHEMY_DATABASE_URI=sqlite:///securevote.db
SECRET_KEY=your-secret-key-here
JWT_SECRET_KEY=jwt-secret-key-here
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRES=15
ENCRYPTION_KEY_PATH=./keys/public.pem
```

### Run with Docker

```bash
docker-compose up --build
```

### Run Locally

```bash
# Apply migrations
alembic upgrade head

# Start Flask dev server
flask run
```

API will be available at `http://localhost:5000`. Swagger docs at `http://localhost:5000/docs`.

---

## API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| POST | `/auth/register` | Register a voter |
| POST | `/auth/login` | Authenticate + receive JWT |
| GET | `/auth/voter/<id>` | Get voter by ID (admin) |
| DELETE | `/auth/voter/<id>` | Revoke voter (admin) |
| POST | `/ballots/submit` | Submit an encrypted ballot |
| GET | `/ballots/verify/<receipt>` | Verify ballot inclusion |
| GET | `/admin/elections` | List elections (admin) |
| POST | `/admin/elections` | Create election (admin) |
| PUT | `/admin/elections/<id>` | Update election (admin) |
| DELETE | `/admin/elections/<id>` | Delete election (admin) |
| GET | `/admin/tally/<election_id>` | Tally results (admin) |
| GET | `/admin/audit/log` | View audit log (admin) |
| GET | `/admin/audit/verify` | Verify audit chain integrity (admin) |

---

## Key Dependencies

```pip-requirements
alembic==1.13.1
pytest==8.1.1
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
cryptography==42.0.5
pynacl==1.5.0
celery==5.3.6
redis==5.0.3
pyotp==2.9.0
bcrypt==4.0.1
python-dotenv==1.0.1
flask==3.0.3
flask-restx==1.3.0
flask-sqlalchemy==3.1.1
flask-jwt-extended==4.6.0
flask-limiter==3.5.0
flask-talisman==1.1.0
```

---

## Testing

```bash
pytest tests/ -v
```

Test coverage targets:

- Crypto module: 100%
- Auth flows: 100%
- Ballot submission + verification: 100%
- Audit chain integrity: 100%

---

## Cryptography Notes

This project uses:

- **RSA-OAEP** for ballot encryption
- **SHA-256** for audit log chaining
- **TOTP (RFC 6238)** for MFA via `pyotp`
- **bcrypt** for password hashing
- **PyNaCl** for optional NaCl-based signing

Key generation scripts are in `scripts/keygen.py`. In production, keys should be managed by an HSM (Hardware Security Module).

---

## Roadmap

Development is broken into three phases: core infrastructure, security hardening, and advanced cryptography.

---

### Phase 1 — Core Infrastructure

- [x] **Voter registration + identity verification**
  - Voter model with hashed credentials, unique voter ID, and participation status flag
  - Registration endpoint with input validation and duplicate detection
  - Credential issuance flow — voters receive token upon login.
  - Identity verification stubbed initially (real deployments integrate a government ID provider or PKI token)
  - Admin endpoint to manually approve or revoke voter registrations

- [x] **Election creation and management (admin)**
  - Election model: name, description, candidate/option list, open/close timestamps, status enum (draft, active, closed)
  - Admin-only CRUD endpoints for elections
  - Guard rails: cannot modify a live election, cannot reopen a closed one
  - Election key pair generated at creation time — public key stored, private key handled per threshold scheme in Phase 3

- [x] **Ballot encryption and submission**
  - Ballot payload encrypted with the election's RSA public key before any persistence
  - Raw choices never written to the database in plaintext at any point
  - Submission endpoint validates voter eligibility, election window, and ballot structure before accepting
  - Encrypted ballot stored with a server-generated timestamp and election ID — no voter identity linkage

- [x] **One-vote enforcement (nullifier pattern)**
  - On submission, derive a nullifier hash from the voter ID + election ID using a one-way function
  - Store only the nullifier hash in the voter registry — proves participation without linking identity to ballot
  - Submission endpoint checks nullifier existence before accepting; rejects duplicates with a consistent error
  - Nullifier table is append-only; no delete or update permitted at the application layer

- [x] **Tally engine**
  - Admin-only tally endpoint, only accessible after election close
  - Decrypts ballots using the election private key, counts choices, produces a result object
  - Result object is signed by the server before storage to prevent post-hoc tampering
  - Tally operation is logged in full to the audit chain

- [x] **Frontend (React)**
  - Voter-facing: login flow, MFA prompt, ballot form, submission confirmation, receipt display
  - Admin-facing: election management dashboard, voter registry view, tally trigger, live audit log
  - No ballot choices held in client state longer than necessary; cleared on submission
  - All API communication over HTTPS; tokens stored in memory only (not localStorage)

---

### Phase 2 — Security Hardening

- [ ] **MFA (TOTP)**
  - Time-based one-time passwords via `pyotp` using RFC 6238
  - Enrollment flow: QR code generation, authenticator app setup, backup codes issued at enrollment
  - Required for all voter logins; enforced at the middleware level for admin routes
  - Failed MFA attempts rate-limited and logged to the audit chain

- [ ] **Cryptographic receipt + voter verification**
  - On successful ballot submission, issue a unique opaque receipt token to the voter
  - Receipt is derived from a hash of the encrypted ballot — server cannot forge it retroactively
  - After election close, voters query `/ballots/verify/<receipt>` to confirm inclusion in the tally
  - Verification response confirms inclusion only — reveals nothing about ballot contents

- [ ] **SHA-256 audit log chain**
  - Every significant event appended as an immutable record: auth events, ballot submissions, admin actions, tally runs
  - Each record includes a SHA-256 hash of the previous record — tampering any entry breaks the chain forward
  - Append-only enforced at the database layer (insert only; no update or delete on audit table)
  - Periodic chain integrity checks available via admin endpoint; alerts on any discontinuity

- [ ] **Penetration testing**
  - Auth bypass: JWT forgery, token replay, session fixation
  - Ballot integrity: replay attacks, ballot stuffing, malformed payload injection
  - One-vote enforcement: race condition testing on concurrent submissions from the same voter
  - Audit log: direct DB manipulation detection, chain verification under adversarial conditions
  - Admin privilege escalation: horizontal and vertical access control testing
  - Document findings and remediation in a pentest report before any non-educational deployment

---

### Phase 3 — Advanced Cryptography

- [ ] **Homomorphic tally**
  - Tally encrypted ballots directly without ever decrypting individual votes
  - Implement or integrate a partial homomorphic encryption scheme (Paillier is the standard choice for vote tallying)
  - Encrypted ballots are homomorphically summed; only the aggregate result is decrypted
  - Eliminates the decrypt-then-count attack surface — individual vote contents are never exposed even to the server
  - Requires election key pair to support the chosen HE scheme from the start; plan this before Phase 1 key generation

- [ ] **Threshold key management**
  - Split the election decryption key across N trustees using Shamir's Secret Sharing
  - Requires M-of-N keyholders present and cooperating to reconstruct the key for tally
  - No single party — including server admins — can unilaterally decrypt results
  - Key ceremony process: trustee enrollment, share distribution, share verification
  - Share reconstruction only permitted after election close and with full audit logging

---

## Regulatory Reference

- [NIST VVSG 2.0](https://www.nist.gov/publications/voluntary-voting-system-guidelines-vvsg-version-20)
- [EAC Voting System Certification](https://www.eac.gov/voting-equipment/voting-system-testing-and-certification-program)
- [OWASP Authentication Cheatsheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html)

---

## License

MIT — for educational and non-election use. See `LICENSE`.
