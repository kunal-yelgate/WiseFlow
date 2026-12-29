"""Workspace identity and authorization routes."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.api.app.api.auth import get_current_user, get_session
from backend.api.app.models import Document, User
from backend.api.app.repositories.documents import WorkspaceRepository
from backend.api.app.services.auth import WorkspaceAuthorizationService
from backend.api.app.services.documents import DocumentCatalogService

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)


class WorkspaceResponse(BaseModel):
    id: UUID
    name: str


class DocumentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=500)


class DocumentResponse(BaseModel):
    id: UUID
    workspace_id: UUID
    title: str


@router.post("", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
def create_workspace(
    payload: WorkspaceCreate,
    session: Annotated[Session, Depends(get_session)],
    user: Annotated[User, Depends(get_current_user)],
) -> WorkspaceResponse:
    workspace = WorkspaceRepository(session).add(payload.name.strip())
    WorkspaceRepository(session).add_owner(workspace.id, user.id)
    session.commit()
    return WorkspaceResponse(id=workspace.id, name=workspace.name)


@router.get("", response_model=list[WorkspaceResponse])
def list_workspaces(
    session: Annotated[Session, Depends(get_session)],
    user: Annotated[User, Depends(get_current_user)],
) -> list[WorkspaceResponse]:
    workspaces = WorkspaceAuthorizationService(session).list_workspaces(user)
    return [WorkspaceResponse(id=item.id, name=item.name) for item in workspaces]


@router.post(
    "/{workspace_id}/documents",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_document(
    workspace_id: UUID,
    payload: DocumentCreate,
    session: Annotated[Session, Depends(get_session)],
    user: Annotated[User, Depends(get_current_user)],
) -> DocumentResponse:
    WorkspaceAuthorizationService(session).require_workspace_access(
        user,
        workspace_id,
        allowed_roles={"owner", "admin"},
    )
    document = DocumentCatalogService(session).create_document(workspace_id, payload.title)
    session.commit()
    return DocumentResponse(
        id=document.id, workspace_id=document.workspace_id, title=document.title
    )


@router.get("/{workspace_id}/documents", response_model=list[DocumentResponse])
def list_workspace_documents(
    workspace_id: UUID,
    session: Annotated[Session, Depends(get_session)],
    user: Annotated[User, Depends(get_current_user)],
) -> list[DocumentResponse]:
    WorkspaceAuthorizationService(session).require_workspace_access(user, workspace_id)
    documents = session.query(Document).filter(Document.workspace_id == workspace_id).all()
    return [
        DocumentResponse(id=item.id, workspace_id=item.workspace_id, title=item.title)
        for item in documents
    ]
