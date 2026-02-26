"""
Analytics endpoints
Business analytics and reporting

Provides endpoints for analytics data retrieval and Metabase embedding.
All endpoints require authentication and tenant isolation.
"""

# Import the comprehensive analytics routes from the module
from app.modules.analytics.routes import router

# The router now contains all analytics endpoints:
# - GET /summary - Quick KPIs
# - GET /sales/trends - Sales trends over time
# - GET /inventory/health - Inventory status and health
# - GET /embed/{dashboard_type} - Signed embed URLs
# - GET /dashboards - List available dashboards
# - GET /export/{report_type} - Export reports

__all__ = ["router"]
