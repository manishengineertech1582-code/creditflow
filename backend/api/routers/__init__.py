"""Router exports for the CreditFlow FastAPI runtime."""

from backend.api.routers.analyst_actions import router as analyst_actions_router
from backend.api.routers.deals import router as deals_router
from backend.api.routers.documents import router as documents_router
from backend.api.routers.health import router as health_router
from backend.api.routers.memos import router as memos_router
from backend.api.routers.underwriting import router as underwriting_router
from backend.api.routers.version import router as version_router

ALL_ROUTERS = (health_router, version_router, deals_router, documents_router, underwriting_router, memos_router, analyst_actions_router)

__all__ = [
    "ALL_ROUTERS",
    "analyst_actions_router",
    "deals_router",
    "documents_router",
    "health_router",
    "memos_router",
    "underwriting_router",
    "version_router",
]
