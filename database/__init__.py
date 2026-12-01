"""Database package for EcoLoop."""

from database.db import db, init_db
from database.models import (
    Analysis,
    EnvironmentalDataset,
    Product,
    Reference,
    Scenario,
)

__all__ = [
    "db",
    "init_db",
    "Product",
    "EnvironmentalDataset",
    "Scenario",
    "Analysis",
    "Reference",
]
