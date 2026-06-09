# app/config.py

import os
from datetime import timedelta


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = os.environ.get("SQLALCHEMY_DATABASE_URI")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        minutes=int(os.environ.get("JWT_ACCESS_TOKEN_EXPIRES", 15))
    )
    JWT_ALGORITHM = os.environ.get("JWT_ALGORITHM")
    TALISMAN_FORCE_HTTPS = os.environ.get("TALISMAN_FORCE_HTTPS")
    RATELIMIT_DEFAULT = os.environ.get("RATELIMIT_DEFAULT")


class DevConfig(Config):
    TALISMAN_FORCE_HTTPS = False
    TALISMAN_CSP = False


class ProdConfig(Config):
    TALISMAN_FORCE_HTTPS = True


class TestConfig(Config):
    TESTING = True
    JWT_ALGORITHM = "HS256"
    SECRET_KEY = os.environ.get("SECRET_KEY", "test-secret-key")
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=1)
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "test-secret_key")
    TALISMAN_FORCE_HTTPS = False
    RATELIMIT_STORAGE_URI = "memory://"
