"""Database connection factory tests."""

from backend.api.app.infrastructure.database.connection import create_database_engine


def test_plain_postgresql_url_uses_psycopg_driver() -> None:
    engine = create_database_engine("postgresql://user:pass@db.example/wiseflow")
    try:
        assert engine.url.drivername == "postgresql+psycopg"
    finally:
        engine.dispose()
