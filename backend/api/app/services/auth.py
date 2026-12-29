"""Authentication and workspace authorization primitives."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.api.app.core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    IdentityConflictError,
)
from backend.api.app.models import User, Workspace, WorkspaceMember

_password_hasher = PasswordHasher()
_dummy_password_hash = _password_hasher.hash("wiseflow-invalid-login-dummy-password")


@dataclass(frozen=True)
class Identity:
    provider: str
    subject: str
    email: str


class LocalAuthenticationService:
    def __init__(self, session: Session) -> None:
        self._session = session

    def register(self, email: str, password: str) -> User:
        normalized_email = email.strip().lower()
        existing_user = self._session.scalar(
            select(User).where(func.lower(User.email) == normalized_email)
        )
        if existing_user is not None:
            raise IdentityConflictError()

        user = User(
            email=normalized_email,
            auth_provider="jwt",
            password_hash=_password_hasher.hash(password),
        )
        self._session.add(user)
        self._session.flush()
        user.auth_subject = str(user.id)
        self._session.flush()
        return user

    def authenticate(self, email: str, password: str) -> User:
        normalized_email = email.strip().lower()
        user = self._session.scalar(select(User).where(func.lower(User.email) == normalized_email))
        password_hash = user.password_hash if user is not None else None
        try:
            _password_hasher.verify(password_hash or _dummy_password_hash, password)
        except VerificationError:
            raise AuthenticationError("Invalid email or password") from None

        if user is None or password_hash is None:
            raise AuthenticationError("Invalid email or password")
        if _password_hasher.check_needs_rehash(password_hash):
            user.password_hash = _password_hasher.hash(password)
            self._session.flush()
        return user


class IdentityRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_or_create(self, identity: Identity) -> User:
        statement = select(User).where(
            User.auth_provider == identity.provider,
            User.auth_subject == identity.subject,
        )
        user = self._session.scalar(statement)
        if user is not None:
            if user.email != identity.email:
                email_owner = self._session.scalar(
                    select(User).where(
                        User.email == identity.email,
                        User.id != user.id,
                    )
                )
                if email_owner is not None:
                    raise IdentityConflictError()
                user.email = identity.email
                self._session.flush()
            return user

        existing_email = self._session.scalar(select(User).where(User.email == identity.email))
        if existing_email is not None:
            raise IdentityConflictError()

        user = User(
            email=identity.email,
            auth_provider=identity.provider,
            auth_subject=identity.subject,
        )
        self._session.add(user)
        self._session.flush()
        return user


class WorkspaceAuthorizationService:
    def __init__(self, session: Session) -> None:
        self._session = session

    def membership(self, user: User, workspace_id: UUID) -> WorkspaceMember | None:
        statement = select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.user_id == user.id,
        )
        return self._session.scalar(statement)

    def require_workspace_access(
        self,
        user: User,
        workspace_id: UUID,
        allowed_roles: set[str] | None = None,
    ) -> WorkspaceMember:
        membership = self.membership(user, workspace_id)
        if membership is None:
            raise AuthorizationError("Workspace access denied")
        if allowed_roles is not None and membership.role not in allowed_roles:
            raise AuthorizationError("Insufficient workspace role")
        return membership

    def require_document_access(
        self,
        user: User,
        workspace_id: UUID,
        allowed_roles: set[str] | None = None,
    ) -> WorkspaceMember:
        return self.require_workspace_access(user, workspace_id, allowed_roles)

    def list_workspaces(self, user: User) -> list[Workspace]:
        statement = (
            select(Workspace)
            .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
            .where(WorkspaceMember.user_id == user.id)
            .order_by(Workspace.created_at)
        )
        return list(self._session.scalars(statement))
