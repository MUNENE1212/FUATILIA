"""
API Router
Aggregates all module routers into the main API
"""

from fastapi import APIRouter
from app.modules.auth import auth_router
from app.modules.tenant import org_router, tenant_router

# Create main API router
api_router = APIRouter()

# Include module routers
api_router.include_router(auth_router)
api_router.include_router(org_router)
api_router.include_router(tenant_router)

# Add more routers here as we build them:
# from app.modules.inventory import inventory_router
# from app.modules.sales import sales_router
# etc.

# api_router.include_router(inventory_router, prefix="/inventory", tags=["Inventory"])
# api_router.include_router(sales_router, prefix="/sales", tags=["Sales"])

__all__ = ["api_router"]
