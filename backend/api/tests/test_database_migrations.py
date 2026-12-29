"""Database migration and document catalog tests."""

import sqlite3
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event, inspect
from sqlalchemy.orm import Session

from backend.api.app.models import User, Workspace
from backend.api.app.services.documents import DocumentCatalogService, WorkspaceNotFoundError


def _enable_sqlite_foreign_keys(connection: sqlite3.Connection, record: object) -> None:
    del record
    cursor = connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def test_empty_database_migrates_and_document_catalog_is_workspace_scoped(
    tmp_path: Path,
) -> None:
    database_path = tmp_path / "phase3.db"
    engine = create_engine(f"sqlite:///{database_path}")
    event.listen(engine, "connect", _enable_sqlite_foreign_keys)
    config = Config(str(Path(__file__).parents[1] / "alembic.ini"))

    try:
        with engine.connect() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "head")

            assert {
                "users",
                "workspaces",
                "workspace_members",
                "documents",
                "document_versions",
            }.issubset(inspect(connection).get_table_names())
            user_columns = {column["name"] for column in inspect(connection).get_columns("users")}
            assert {"auth_provider", "auth_subject", "password_hash"}.issubset(user_columns)
            current_version_foreign_keys = inspect(connection).get_foreign_keys("documents")
            assert any(
                foreign_key["name"] == "fk_documents_current_version_id_document_versions"
                for foreign_key in current_version_foreign_keys
            )
            command.check(config)

            with Session(bind=connection) as session, session.begin():
                user = User(email="owner@example.test")
                workspace = Workspace(name="Research")
                session.add_all([user, workspace])
                session.flush()

                service = DocumentCatalogService(session)
                document = service.create_document(workspace.id, "  Contract  ")
                assert document.title == "Contract"
                assert service.get_document(workspace.id, document.id) is document
                assert service.get_document(uuid4(), document.id) is None

                with pytest.raises(WorkspaceNotFoundError):
                    service.create_document(uuid4(), "Missing workspace")

                with pytest.raises(ValueError, match="title must not be empty"):
                    service.create_document(workspace.id, "   ")

            command.downgrade(config, "base")
            remaining_tables = set(inspect(connection).get_table_names())
            assert not {
                "users",
                "workspaces",
                "workspace_members",
                "documents",
                "document_versions",
            }.intersection(remaining_tables)
    finally:
        config.attributes.pop("connection", None)
        engine.dispose()
