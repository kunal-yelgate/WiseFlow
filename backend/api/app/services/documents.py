"""Application service for workspace-scoped document catalog operations."""

from uuid import UUID

from sqlalchemy.orm import Session

from backend.api.app.models import Document, User
from backend.api.app.repositories.documents import DocumentRepository, WorkspaceRepository
from backend.api.app.services.auth import WorkspaceAuthorizationService


class WorkspaceNotFoundError(LookupError):
    """Raised when a document operation references an unknown workspace."""


class DocumentCatalogService:
    def __init__(self, session: Session) -> None:
        self._workspaces = WorkspaceRepository(session)
        self._documents = DocumentRepository(session)

    def create_document(self, workspace_id: UUID, title: str) -> Document:
        normalized_title = title.strip()
        if not normalized_title:
            raise ValueError("Document title must not be empty")
        if self._workspaces.get(workspace_id) is None:
            raise WorkspaceNotFoundError(f"Workspace {workspace_id} does not exist")
        return self._documents.add(workspace_id, normalized_title)

    def get_document(self, workspace_id: UUID, document_id: UUID) -> Document | None:
        return self._documents.get_for_workspace(workspace_id, document_id)

    def get_authorized_document(
        self,
        session: Session,
        user: User,
        document_id: UUID,
    ) -> Document | None:
        document = self._documents.get(document_id)
        if document is None:
            return None
        WorkspaceAuthorizationService(session).require_document_access(user, document.workspace_id)
        return document
