"""SQLAlchemy instance and database initialization helper."""

from pathlib import Path
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def init_db(app, seed_if_empty: bool = True):
    """Create tables and optionally seed initial LCA data."""
    db_uri = app.config.get("SQLALCHEMY_DATABASE_URI", "")
    if db_uri.startswith("sqlite:///") and not db_uri.endswith(":memory:"):
        db_path = Path(db_uri.replace("sqlite:///", "", 1))
        db_path.parent.mkdir(parents=True, exist_ok=True)

    with app.app_context():
        db.create_all()
        if seed_if_empty:
            from database.seed import seed_database

            seed_database(app.config.get("DATA_DIR"))
