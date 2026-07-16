from fastapi import APIRouter

from app.api.v1.endpoints.ai import router as ai_router
from app.api.v1.endpoints.analytics import router as analytics_router
from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.emails import router as emails_router
from app.api.v1.endpoints.gmail import router as gmail_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.knowledge import router as knowledge_router
from app.api.v1.endpoints.tickets import router as tickets_router
from app.api.v1.endpoints.workspaces import router as workspaces_router

api_router = APIRouter()
api_router.include_router(ai_router, prefix="/ai", tags=["ai"])
api_router.include_router(analytics_router, prefix="/analytics", tags=["analytics"])
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(emails_router, prefix="/emails", tags=["emails"])
api_router.include_router(gmail_router, prefix="/gmail", tags=["gmail"])
api_router.include_router(health_router, prefix="/health", tags=["health"])
api_router.include_router(knowledge_router, prefix="/knowledge", tags=["knowledge"])
api_router.include_router(tickets_router, prefix="/tickets", tags=["tickets"])
api_router.include_router(workspaces_router, prefix="/workspaces", tags=["workspaces"])
