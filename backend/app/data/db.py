"""Database connection.

SQLite (a single local file) for development. Later we can point
DATABASE_URL at Postgres without changing any other code.
"""

import os

from sqlmodel import Session, SQLModel, create_engine

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./maple_court.db")

engine = create_engine(DATABASE_URL, echo=False)


def create_tables() -> None:
    from app.data import models  # noqa: F401  (registers the tables)

    SQLModel.metadata.create_all(engine)


def get_session() -> Session:
    return Session(engine)
