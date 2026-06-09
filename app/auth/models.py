# app/auth/models.py

from app.db.session import db


class Voter(db.Model):
    """SQLAlchemy model class"""

    __tablename__ = "voters"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(255), default="pending", nullable=False)
    voted = db.Column(db.Boolean, default=False, nullable=False)
    totp_secret = db.Column(db.String, nullable=True)
    totp_enabled = db.Column(db.Boolean, default=False, nullable=False)
    backup_codes = db.Column(db.Text, nullable=True)
