"""Local account registration and bearer-token issuance."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.api.app.api.auth import (
    create_access_token,
    get_current_user,
    get_session,
    require_jwt_secret,
)
from backend.api.app.core.exceptions import IdentityConflictError
from backend.api.app.models import User
from backend.api.app.services.auth import LocalAuthenticationService

router = APIRouter(prefix="/auth", tags=["authentication"])


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class AuthenticatedUser(BaseModel):
    id: UUID
    email: EmailStr


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: AuthenticatedUser


def _token_response(request: Request, user: User) -> TokenResponse:
    settings = request.app.state.settings
    expires_in = settings.auth_jwt_access_token_minutes * 60
    token = create_access_token(
        user,
        settings.auth_jwt_secret,
        settings.auth_jwt_issuer,
        settings.auth_jwt_audience,
        settings.auth_jwt_access_token_minutes,
    )
    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=AuthenticatedUser(id=user.id, email=user.email),
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    session: Annotated[Session, Depends(get_session)],
) -> TokenResponse:
    require_jwt_secret(request.app.state.settings.auth_jwt_secret)
    try:
        user = LocalAuthenticationService(session).register(payload.email, payload.password)
        session.commit()
    except IdentityConflictError:
        session.rollback()
        raise
    except IntegrityError as exc:
        session.rollback()
        raise IdentityConflictError() from exc
    return _token_response(request, user)


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    session: Annotated[Session, Depends(get_session)],
) -> TokenResponse:
    require_jwt_secret(request.app.state.settings.auth_jwt_secret)
    user = LocalAuthenticationService(session).authenticate(payload.email, payload.password)
    session.commit()
    return _token_response(request, user)


@router.get("/me", response_model=AuthenticatedUser)
def get_me(user: Annotated[User, Depends(get_current_user)]) -> AuthenticatedUser:
    return AuthenticatedUser(id=user.id, email=user.email)
