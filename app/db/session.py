# app/db/session.py
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone

db = SQLAlchemy()


# helper - utcnow correction for db
def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)
