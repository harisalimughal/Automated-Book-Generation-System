from __future__ import annotations

import os
from functools import lru_cache
from urllib.parse import quote

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker


load_dotenv()

Base = declarative_base()


def _database_url() -> str:
    database_url = os.getenv("SUPABASE_DATABASE_URL") or os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("SUPABASE_DATABASE_URL is not configured.")
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql+psycopg2://", 1)
    return _normalize_database_url(database_url)


def _normalize_database_url(database_url: str) -> str:
    # Handle raw passwords with reserved URL chars by safely encoding the password segment.
    if "://" not in database_url:
        return database_url

    scheme, rest = database_url.split("://", 1)
    creds_end = rest.rfind("@")
    if creds_end == -1:
        return database_url

    credentials = rest[:creds_end]
    host_and_path = rest[creds_end + 1 :]

    if ":" not in credentials:
        return database_url

    username, password = credentials.split(":", 1)
    if not password:
        return database_url

    encoded_password = quote(password, safe="")
    return f"{scheme}://{username}:{encoded_password}@{host_and_path}"


def get_engine():
    return _get_engine()


@lru_cache(maxsize=1)
def _get_engine():
    return create_engine(_database_url(), pool_pre_ping=True, future=True)


def get_session_local():
    return sessionmaker(autocommit=False, autoflush=False, bind=get_engine(), future=True)


def init_db() -> None:
    import models  # noqa: F401

    Base.metadata.create_all(bind=get_engine())


def get_db():
    session_local = get_session_local()
    db = session_local()
    try:
        yield db
    finally:
        db.close()