"""Safe application error types and handlers."""

from fastapi import Request
from fastapi.responses import JSONResponse


class ApplicationError(Exception):
    """Base error for expected application failures."""

    def __init__(self, code: str, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


class AuthenticationError(ApplicationError):
    def __init__(self, message: str = "Authentication required") -> None:
        super().__init__("UNAUTHENTICATED", message, status_code=401)


class AuthenticationConfigurationError(ApplicationError):
    def __init__(self) -> None:
        super().__init__(
            "AUTHENTICATION_UNAVAILABLE",
            "Authentication is not configured on this server",
            status_code=503,
        )


class AuthorizationError(ApplicationError):
    def __init__(self, message: str = "Workspace access denied") -> None:
        super().__init__("FORBIDDEN", message, status_code=403)


class ResourceNotFoundError(ApplicationError):
    def __init__(self, resource: str = "Resource") -> None:
        super().__init__("NOT_FOUND", f"{resource} not found", status_code=404)


class IdentityConflictError(ApplicationError):
    def __init__(self) -> None:
        super().__init__(
            "ACCOUNT_ALREADY_EXISTS",
            "An account with this email already exists",
            status_code=409,
        )


async def application_error_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    del request
    if not isinstance(exc, ApplicationError):
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Internal server error",
                }
            },
        )
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": exc.message}},
    )
