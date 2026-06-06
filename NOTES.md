app/db/session.py — create the db instance (5 lines)
app/main.py — wire db into the Flask app factory
app/auth/models.py — write the Voter model
app/ballots/models.py — write Election, Ballot, Nullifier, TallyResult
Run Alembic to generate and apply the migrations (creates the actual .db file)

# SQLAlchemy

# CREATE a row

voter = Voter(email='randy@example.com', password_hash='abc123')
db.session.add(voter)
db.session.commit()

# READ rows

voter = Voter.query.filter_by(email='randy@example.com').first()

# UPDATE a row

voter.email = 'new@example.com'
db.session.commit()

# DELETE a row

db.session.delete(voter)
db.session.commit()



Flask-RESTX specifics

Use ns.payload or request.get_json() to parse the request body
Return tuples like return {"message": "..."}, 201 for non-200 responses
Flask-RESTX returns 200 by default if you just return a dict

Input validation

For email format, Python's built-in re module is fine for a simple regex check, or you can pull in email-validator which is more robust
Minimum password length is just a len() check — decide on your minimum now (8 characters is standard)

App context

All db operations need to happen within the app context — inside a route handler this is automatic, you don't need to wrap anything manually

What will still fail after you implement

test_login_happy_path — passes already since the stub returns 200, but will need the real token response to pass test_login_returns_access_token and test_login_returns_refresh_token
The admin routes (get, delete) are currently unprotected — the tests don't check for auth on them yet, but in Phase 2 you'll add @jwt_required() decorators

One gotcha

SQLite won't enforce nullable=False at the db level the same way Postgres does — your null constraint tests rely on SQLAlchemy raising the error before it hits the db, so make sure you're not catching broad exceptions that swallow it



# Prompts
## ADHD-friendly Notes Stub

I'm building a Flask voting app called SecureVote. We've completed app/auth/ (models, utils, routes) and app/ballots/ (models, crypto, audit, routes templates). Next up is app/admin/tally.py, app/admin/routes.py, scripts/keygen.py, then test files for ballots, crypto, and audit, then Docker/infra.
I have ADHD and am learning Python (studying for PCAP). I have a systems, web dev, and marketing background. When giving me notes for new files, use this format:

Section dividers with # ===== and a title
Numbered # STEP N — comments with sub-items using #   -
Security callouts in # SECURITY: or # NEVER
One thing per step, no bundled thoughts
Keep the function stubs intact, just enrich the TODOs
Do NOT write the implementation for me unless I explicitly ask
Guide me, don't do it for me
Files should all includ # file path (e.g # app/auth/routes.py)