"""Pytest fixtures for EcoLoop unit and API integration tests."""

import os
import sys
from pathlib import Path
import pytest

if os.name == "nt":
    os.environ.setdefault("DISABLE_SQLALCHEMY_CEXT", "1")

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import create_app
from config import TestingConfig
from database.db import db


@pytest.fixture()
def app():
    application = create_app(TestingConfig, seed_db=True)
    yield application
    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()
