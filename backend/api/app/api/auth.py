"""Bearer identity dependency for FastAPI routes."""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import Depends, Header, Request
from sqlalchemy.orm import Session

from backend.api.app.core.exceptions import (
    AuthenticationConfigurationError,
    AuthenticationError,
)
from backend.api.app.models import User
from backend.api.app.services.auth import Identity, IdentityRepository


def require_jwt_secret(secret: str) -> None:
    if len(secret.encode("utf-8")) < 32:
        raise AuthenticationConfigurationError()


def create_access_token(
    user: User,
    secret: str,
    issuer: str,
    audience: str,
    expires_in_minutes: int,
) -> str:
    require_jwt_secret(secret)
    if not user.auth_subject:
        raise AuthenticationError("Account identity is not configured")
    now = datetime.now(UTC)
    claims = {
        "sub": user.auth_subject,
        "email": user.email,
        "iss": issuer,
        "aud": audience,
        "iat": now,
        "exp": now + timedelta(minutes=expires_in_minutes),
    }
    return jwt.encode(claims, secret, algorithm="HS256")


def decode_bearer_identity(
    authorization: str | None,
    secret: str,
    issuer: str,
    audience: str,
) -> Identity:
    require_jwt_secret(secret)
    if authorization is None:
        raise AuthenticationError()
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise AuthenticationError("Bearer authentication required")

    try:
        claims = jwt.decode(
            token,
            secret,
            algorithms=["HS256"],
            issuer=issuer,
            audience=audience,
        )
    except jwt.PyJWTError as exc:
        raise AuthenticationError("Invalid or expired access token") from exc

    subject = claims.get("sub")
    email = claims.get("email")
    if not isinstance(subject, str) or not subject:
        raise AuthenticationError("Access token has no subject")
    if not isinstance(email, str) or not email:
        raise AuthenticationError("Access token has no email")
    return Identity(provider="jwt", subject=subject, email=email)


def get_session(request: Request) -> Iterator[Session]:
    with request.app.state.session_factory() as session:
        yield session


def get_current_user(
    request: Request,
    authorization: str | None = Header(default=None, alias="Authorization"),
    session: Session = Depends(get_session),  # noqa: B008
) -> User:
    settings = request.app.state.settings
    identity = decode_bearer_identity(
        authorization,
        settings.auth_jwt_secret,
        settings.auth_jwt_issuer,
        settings.auth_jwt_audience,
    )
    user = IdentityRepository(session).get_or_create(identity)
    session.commit()
    return user
