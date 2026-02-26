"""
API v1 Router
Aggregates all v1 endpoints
"""
from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    dashboard,
    inventory,
    sales,
    financial,
    analytics,
    reports,
    tenants,
    users,
)
from app.modules.bibot.router import router as bibot_router

api_router = APIRouter()

# Authentication endpoints
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])

# Tenant management
api_router.include_router(tenants.router, prefix="/tenants", tags=["Tenants"])

# User management
api_router.include_router(users.router, prefix="/users", tags=["Users"])

# Business endpoints
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
api_router.include_router(inventory.router, prefix="/inventory", tags=["Inventory"])
api_router.include_router(sales.router, prefix="/sales", tags=["Sales"])
api_router.include_router(financial.router, prefix="/financial", tags=["Financial"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
api_router.include_router(reports.router, prefix="/reports", tags=["Reports"])

# BI BOT endpoints
api_router.include_router(bibot_router, prefix="/bibot", tags=["BI BOT"])
