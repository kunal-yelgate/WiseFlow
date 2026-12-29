"""Authorized document read routes."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.api.app.api.auth import get_current_user, get_session
from backend.api.app.core.exceptions import ResourceNotFoundError
from backend.api.app.models import User
from backend.api.app.services.documents import DocumentCatalogService

router = APIRouter(prefix="/documents", tags=["documents"])


class DocumentResponse(BaseModel):
    id: UUID
    workspace_id: UUID
    title: str


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: UUID,
    session: Annotated[Session, Depends(get_session)],
    user: Annotated[User, Depends(get_current_user)],
) -> DocumentResponse:
    document = DocumentCatalogService(session).get_authorized_document(
        session,
        user,
        document_id,
    )
    if document is None:
        raise ResourceNotFoundError("Document")
    return DocumentResponse(
        id=document.id,
        workspace_id=document.workspace_id,
        title=document.title,
    )
