"""Main API router."""

from fastapi import APIRouter

from backend.api.app.api.routes.authentication import router as authentication_router
from backend.api.app.api.routes.documents import router as documents_router
from backend.api.app.api.routes.health import router as health_router
from backend.api.app.api.routes.workspaces import router as workspaces_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health_router)
api_router.include_router(authentication_router)
api_router.include_router(documents_router)
api_router.include_router(workspaces_router)
