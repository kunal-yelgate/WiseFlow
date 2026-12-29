"""Phase 4 signed-JWT identity and tenant authorization tests."""

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from backend.api.app.api.auth import decode_bearer_identity
from backend.api.app.core.config import Settings
from backend.api.app.core.exceptions import (
    AuthenticationConfigurationError,
    AuthenticationError,
    AuthorizationError,
    IdentityConflictError,
)
from backend.api.app.infrastructure.database.base import Base
from backend.api.app.infrastructure.database.connection import create_session_factory
from backend.api.app.main import app
from backend.api.app.models import (
    Document,
    User,
    Workspace,
    WorkspaceMember,
)
from backend.api.app.services.auth import (
    Identity,
    IdentityRepository,
    WorkspaceAuthorizationService,
)


def test_bearer_identity_requires_valid_signed_token() -> None:
    settings = Settings(
        auth_jwt_secret="test-secret-with-at-least-32-chars",
        auth_jwt_issuer="wiseflow-test",
        auth_jwt_audience="wiseflow-api",
    )
    token = jwt.encode(
        {
            "sub": "auth0|user-1",
            "email": "member@example.test",
            "iss": settings.auth_jwt_issuer,
            "aud": settings.auth_jwt_audience,
        },
        settings.auth_jwt_secret,
        algorithm="HS256",
    )

    identity = decode_bearer_identity(
        f"Bearer {token}",
        settings.auth_jwt_secret,
        settings.auth_jwt_issuer,
        settings.auth_jwt_audience,
    )

    assert identity.subject == "auth0|user-1"
    assert identity.email == "member@example.test"

    with pytest.raises(AuthenticationError):
        decode_bearer_identity(
            "Bearer invalid",
            settings.auth_jwt_secret,
            settings.auth_jwt_issuer,
            settings.auth_jwt_audience,
        )
    with pytest.raises(AuthenticationConfigurationError):
        decode_bearer_identity(
            f"Bearer {token}",
            "too-short",
            settings.auth_jwt_issuer,
            settings.auth_jwt_audience,
        )


def test_cross_workspace_document_access_is_denied() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    with Session(engine) as session, session.begin():
        owner = User(email="owner@example.test", auth_subject="owner-1")
        outsider = User(email="outsider@example.test", auth_subject="outsider-1")
        owned = Workspace(name="Owned")
        foreign = Workspace(name="Foreign")
        session.add_all([owner, outsider, owned, foreign])
        session.flush()

        session.add_all(
            [
                WorkspaceMember(workspace_id=owned.id, user_id=owner.id, role="owner"),
                WorkspaceMember(workspace_id=foreign.id, user_id=owner.id, role="owner"),
                Document(workspace_id=owned.id, title="Private contract"),
            ]
        )
        session.flush()

        authorization = WorkspaceAuthorizationService(session)
        assert authorization.require_workspace_access(owner, owned.id).role == "owner"
        with pytest.raises(AuthorizationError):
            authorization.require_workspace_access(outsider, owned.id)
        with pytest.raises(AuthorizationError):
            authorization.require_workspace_access(owner, owned.id, allowed_roles={"member"})

    engine.dispose()


def test_identity_does_not_link_another_account_by_email() -> None:
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)

    with Session(engine) as session, session.begin():
        existing_user = User(email="same@example.test", auth_subject="provider-a")
        session.add(existing_user)
        session.flush()

        with pytest.raises(IdentityConflictError):
            IdentityRepository(session).get_or_create(
                Identity(
                    provider="jwt",
                    subject="attacker-controlled-subject",
                    email="same@example.test",
                )
            )
        assert existing_user.auth_subject == "provider-a"

    engine.dispose()


def test_api_rejects_document_creation_without_workspace_role() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    settings = Settings(
        auth_jwt_secret="test-secret-with-at-least-32-chars",
        auth_jwt_issuer="wiseflow-test",
        auth_jwt_audience="wiseflow-api",
    )

    with Session(engine) as setup, setup.begin():
        owner = User(
            email="owner@example.test",
            auth_provider="jwt",
            auth_subject="owner-1",
        )
        outsider = User(
            email="outsider@example.test",
            auth_provider="jwt",
            auth_subject="outsider-1",
        )
        workspace = Workspace(name="Private")
        setup.add_all([owner, outsider, workspace])
        setup.flush()
        setup.add(WorkspaceMember(workspace_id=workspace.id, user_id=owner.id, role="owner"))
        private_document = Document(workspace_id=workspace.id, title="Private document")
        setup.add(private_document)
        setup.flush()
        workspace_id = workspace.id
        document_id = private_document.id

    token = jwt.encode(
        {
            "sub": "outsider-1",
            "email": "outsider@example.test",
            "iss": settings.auth_jwt_issuer,
            "aud": settings.auth_jwt_audience,
        },
        settings.auth_jwt_secret,
        algorithm="HS256",
    )

    with TestClient(app) as client:
        app.state.settings = settings
        app.state.session_factory = create_session_factory(engine)
        response = client.post(
            f"/api/v1/workspaces/{workspace_id}/documents",
            headers={"Authorization": f"Bearer {token}"},
            json={"title": "Unauthorized document"},
        )
        document_response = client.get(
            f"/api/v1/documents/{document_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        unauthenticated_response = client.get(f"/api/v1/documents/{document_id}")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert document_response.status_code == 403
    assert unauthenticated_response.status_code == 401
    engine.dispose()


def test_local_registration_login_and_me_endpoint() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    settings = Settings(
        auth_jwt_secret="test-secret-with-at-least-32-chars",
        auth_jwt_issuer="wiseflow-test",
        auth_jwt_audience="wiseflow-api",
    )

    with TestClient(app) as client:
        app.state.settings = settings
        app.state.session_factory = create_session_factory(engine)

        registration = client.post(
            "/api/v1/auth/register",
            json={"email": "Researcher@example.com", "password": "a-very-long-password"},
        )
        assert registration.status_code == 201
        registered = registration.json()
        assert registered["token_type"] == "bearer"
        assert registered["user"]["email"] == "researcher@example.com"
        assert registered["expires_in"] == settings.auth_jwt_access_token_minutes * 60

        me = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {registered['access_token']}"},
        )
        assert me.status_code == 200
        assert me.json() == registered["user"]

        duplicate = client.post(
            "/api/v1/auth/register",
            json={"email": "researcher@example.com", "password": "a-different-password"},
        )
        assert duplicate.status_code == 409

        login = client.post(
            "/api/v1/auth/login",
            json={"email": "RESEARCHER@example.com", "password": "a-very-long-password"},
        )
        assert login.status_code == 200
        assert login.json()["user"] == registered["user"]

        wrong_password = client.post(
            "/api/v1/auth/login",
            json={"email": "researcher@example.com", "password": "wrong-password"},
        )
        unknown_email = client.post(
            "/api/v1/auth/login",
            json={"email": "missing@example.com", "password": "wrong-password"},
        )
        assert wrong_password.status_code == unknown_email.status_code == 401
        assert wrong_password.json() == unknown_email.json()

    with Session(engine) as session:
        user = session.scalar(select(User).where(User.email == "researcher@example.com"))
        assert user is not None
        assert user.password_hash is not None
        assert user.password_hash != "a-very-long-password"
        assert user.auth_subject == str(user.id)

    engine.dispose()
