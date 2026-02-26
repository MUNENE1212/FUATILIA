"""
Health Check Module

Provides health check endpoints for monitoring and orchestration.
"""
from app.modules.health.routes import router, health_checker

__all__ = ["router", "health_checker"]
