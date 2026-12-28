"""Workspace-scoped persistence operations for the document catalog."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.api.app.models import Document, Workspace


class WorkspaceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, workspace_id: UUID) -> Workspace | None:
        return self._session.get(Workspace, workspace_id)


class DocumentRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, workspace_id: UUID, title: str) -> Document:
        document = Document(workspace_id=workspace_id, title=title)
        self._session.add(document)
        self._session.flush()
        return document

    def get_for_workspace(self, workspace_id: UUID, document_id: UUID) -> Document | None:
        statement = select(Document).where(
            Document.workspace_id == workspace_id,
            Document.id == document_id,
        )
        return self._session.scalar(statement)
