"""Application configuration for EcoLoop."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Base configuration."""

    SECRET_KEY = os.getenv("SECRET_KEY", "ecoloop-dev-secret-key-bmsitm")
    INSTANCE_DIR = BASE_DIR / "instance"
    DEFAULT_DB_PATH = INSTANCE_DIR / "ecoloop.db"

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", f"sqlite:///{DEFAULT_DB_PATH.as_posix()}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")
    DATA_DIR = BASE_DIR / "data"
    HOST = os.getenv("HOST", "127.0.0.1")
    PORT = int(os.getenv("PORT", "5000"))
    DEBUG = os.getenv("FLASK_ENV", "development") == "development"


class TestingConfig(Config):
    """Testing configuration using in-memory SQLite."""

    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
