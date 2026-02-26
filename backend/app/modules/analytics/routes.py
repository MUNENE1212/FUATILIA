"""
Analytics API Routes

Provides endpoints for analytics data retrieval and Metabase embedding.
All endpoints require authentication and tenant isolation.
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from jose import jwt
import structlog

from app.modules.auth.dependencies import get_current_user
from app.shared.config import settings

logger = structlog.get_logger()
router = APIRouter(tags=["Analytics"])


async def get_current_tenant(current_user = Depends(get_current_user)) -> str:
    """Extract tenant_id from current user."""
    # Handle both dict and object user types
    if hasattr(current_user, 'tenant_id'):
        return current_user.tenant_id
    return current_user.get("tenant_id", "default-tenant") if isinstance(current_user, dict) else "default-tenant"


# Request/Response Models
class AnalyticsSummary(BaseModel):
    """Quick KPIs summary response"""
    revenue_today: float = Field(..., description="Today's total revenue")
    revenue_this_month: float = Field(..., description="This month's total revenue")
    transactions_today: int = Field(..., description="Number of transactions today")
    transactions_this_month: int = Field(..., description="Number of transactions this month")
    active_customers: int = Field(..., description="Number of active customers")
    low_stock_items: int = Field(..., description="Number of items below reorder point")
    pending_receivables: float = Field(..., description="Total outstanding receivables")
    pending_payables: float = Field(..., description="Total outstanding payables")
    revenue_change_percentage: float = Field(..., description="Revenue change vs last period")
    top_selling_product: Optional[str] = Field(None, description="Best selling product name")


class SalesTrendPoint(BaseModel):
    """Single data point in sales trend"""
    date: str = Field(..., description="Date of data point")
    revenue: float = Field(..., description="Revenue for this date")
    transactions: int = Field(..., description="Number of transactions")
    average_transaction: float = Field(..., description="Average transaction value")


class SalesTrendsResponse(BaseModel):
    """Sales trends response"""
    period: str = Field(..., description="Period being analyzed")
    data: List[SalesTrendPoint] = Field(..., description="Trend data points")
    total_revenue: float = Field(..., description="Total revenue in period")
    total_transactions: int = Field(..., description="Total transactions in period")
    average_daily_revenue: float = Field(..., description="Average daily revenue")
    growth_rate: float = Field(..., description="Growth rate vs previous period")


class InventoryHealthItem(BaseModel):
    """Single inventory health status item"""
    product_id: str = Field(..., description="Product ID")
    product_name: str = Field(..., description="Product name")
    category: str = Field(..., description="Product category")
    current_stock: int = Field(..., description="Current stock quantity")
    reorder_point: int = Field(..., description="Reorder threshold")
    max_level: int = Field(..., description="Maximum stock level")
    status: str = Field(..., description="Stock status: in_stock, low_stock, out_of_stock")
    days_until_stockout: Optional[int] = Field(None, description="Estimated days until stockout")
    turnover_rate: Optional[float] = Field(None, description="Inventory turnover rate")


class InventoryHealthResponse(BaseModel):
    """Inventory health response"""
    total_products: int = Field(..., description="Total number of products")
    in_stock_count: int = Field(..., description="Products in stock")
    low_stock_count: int = Field(..., description="Products below reorder point")
    out_of_stock_count: int = Field(..., description="Products out of stock")
    health_score: float = Field(..., description="Overall inventory health score (0-100)")
    items: List[InventoryHealthItem] = Field(..., description="Detailed inventory items")
    total_inventory_value: float = Field(..., description="Total inventory value")


class EmbedUrlResponse(BaseModel):
    """Embed URL response"""
    embed_url: str = Field(..., description="Signed embed URL for iframe")
    expires_at: str = Field(..., description="Token expiration timestamp")
    dashboard_type: str = Field(..., description="Type of dashboard")


# Dashboard type mapping
DASHBOARD_IDS = {
    "sales": 1,
    "inventory": 2,
    "financial": 3,
    "customers": 4,
    "executive": 5,
}


def generate_metabase_token(
    dashboard_id: int,
    tenant_id: str,
    params: Optional[Dict[str, Any]] = None,
    expiration_minutes: int = 10
) -> str:
    """
    Generate a JWT token for Metabase embedding.

    Args:
        dashboard_id: Metabase dashboard ID
        tenant_id: Tenant ID for isolation
        params: Additional parameters for filtering
        expiration_minutes: Token expiration time in minutes

    Returns:
        JWT token string
    """
    payload = {
        "resource": {"dashboard": dashboard_id},
        "params": {
            "tenant_id": tenant_id,
            **(params or {})
        },
        "exp": int((datetime.utcnow() + timedelta(minutes=expiration_minutes)).timestamp()),
        "iat": int(datetime.utcnow().timestamp()),
    }

    # Use Metabase embedding secret key
    secret_key = settings.METABASE_EMBEDDING_KEY

    # Encode as JWT
    token = jwt.encode(payload, secret_key, algorithm="HS256")

    return token


@router.get("/summary", response_model=AnalyticsSummary)
async def get_analytics_summary(
    current_user = Depends(get_current_user),
    tenant_id: str = Depends(get_current_tenant),
    date: Optional[str] = Query(None, description="Specific date (YYYY-MM-DD)")
):
    """
    Get quick KPIs summary for the dashboard.

    Returns key metrics including revenue, transactions, customers,
    inventory status, and financial health indicators.
    """
    try:
        user_id = getattr(current_user, 'id', current_user.get('id') if hasattr(current_user, 'get') else None)
        logger.info(
            "Fetching analytics summary",
            tenant_id=tenant_id,
            user_id=user_id,
            date=date
        )

        # In production, these would be database queries
        # For now, returning mock data structure
        summary = AnalyticsSummary(
            revenue_today=45231.50,
            revenue_this_month=1245678.90,
            transactions_today=127,
            transactions_this_month=3456,
            active_customers=1248,
            low_stock_items=8,
            pending_receivables=234567.00,
            pending_payables=123456.00,
            revenue_change_percentage=20.1,
            top_selling_product="Product A"
        )

        return summary

    except Exception as e:
        logger.error("Error fetching analytics summary", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch analytics summary"
        )


@router.get("/sales/trends", response_model=SalesTrendsResponse)
async def get_sales_trends(
    period: str = Query("past30days", description="Time period for trends"),
    category: Optional[str] = Query(None, description="Filter by product category"),
    payment_method: Optional[str] = Query(None, description="Filter by payment method"),
    current_user = Depends(get_current_user),
    tenant_id: str = Depends(get_current_tenant),
):
    """
    Get sales trends over time.

    Returns daily/weekly/monthly sales data with trends,
    growth rates, and comparative analysis.
    """
    try:
        logger.info(
            "Fetching sales trends",
            tenant_id=tenant_id,
            period=period,
            category=category,
            payment_method=payment_method
        )

        # Generate mock trend data
        today = datetime.now()
        data_points = []

        for i in range(30):
            date = today - timedelta(days=i)
            data_points.append(
                SalesTrendPoint(
                    date=date.strftime("%Y-%m-%d"),
                    revenue=15000.0 + (i * 100) + (i % 7 * 500),
                    transactions=50 + (i % 7 * 5),
                    average_transaction=300.0 + (i * 5)
                )
            )

        # Reverse to get chronological order
        data_points.reverse()

        response = SalesTrendsResponse(
            period=period,
            data=data_points,
            total_revenue=sum(p.revenue for p in data_points),
            total_transactions=sum(p.transactions for p in data_points),
            average_daily_revenue=sum(p.revenue for p in data_points) / len(data_points),
            growth_rate=15.5
        )

        return response

    except Exception as e:
        logger.error("Error fetching sales trends", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch sales trends"
        )


@router.get("/inventory/health", response_model=InventoryHealthResponse)
async def get_inventory_health(
    category: Optional[str] = Query(None, description="Filter by category"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by stock status"),
    limit: int = Query(50, ge=1, le=200, description="Maximum items to return"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    current_user = Depends(get_current_user),
    tenant_id: str = Depends(get_current_tenant),
):
    """
    Get inventory health status.

    Returns inventory levels, stock status, turnover rates,
    and recommendations for reordering.
    """
    try:
        logger.info(
            "Fetching inventory health",
            tenant_id=tenant_id,
            category=category,
            status_filter=status_filter,
            limit=limit,
            offset=offset
        )

        # Mock inventory items
        items = [
            InventoryHealthItem(
                product_id="prod-001",
                product_name="Product A",
                category="Electronics",
                current_stock=150,
                reorder_point=50,
                max_level=500,
                status="in_stock",
                days_until_stockout=45,
                turnover_rate=3.5
            ),
            InventoryHealthItem(
                product_id="prod-002",
                product_name="Product B",
                category="Electronics",
                current_stock=30,
                reorder_point=50,
                max_level=200,
                status="low_stock",
                days_until_stockout=8,
                turnover_rate=2.8
            ),
            InventoryHealthItem(
                product_id="prod-003",
                product_name="Product C",
                category="Accessories",
                current_stock=0,
                reorder_point=20,
                max_level=100,
                status="out_of_stock",
                days_until_stockout=0,
                turnover_rate=1.5
            ),
        ]

        response = InventoryHealthResponse(
            total_products=150,
            in_stock_count=120,
            low_stock_count=22,
            out_of_stock_count=8,
            health_score=78.5,
            items=items,
            total_inventory_value=567890.00
        )

        return response

    except Exception as e:
        logger.error("Error fetching inventory health", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch inventory health"
        )


@router.get("/embed/{dashboard_type}", response_model=EmbedUrlResponse)
async def get_embed_url(
    dashboard_type: str,
    date_range: Optional[str] = Query("past30days", description="Date range filter"),
    category: Optional[str] = Query(None, description="Category filter"),
    current_user = Depends(get_current_user),
    tenant_id: str = Depends(get_current_tenant),
):
    """
    Get a signed embed URL for a Metabase dashboard.

    Generates a JWT-signed URL for secure iframe embedding
    with automatic tenant isolation and parameter filtering.
    """
    try:
        # Validate dashboard type
        if dashboard_type not in DASHBOARD_IDS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid dashboard type. Must be one of: {', '.join(DASHBOARD_IDS.keys())}"
            )

        logger.info(
            "Generating embed URL",
            tenant_id=tenant_id,
            dashboard_type=dashboard_type,
            user_id=current_user.get("id"),
            date_range=date_range
        )

        dashboard_id = DASHBOARD_IDS[dashboard_type]

        # Build parameters
        params = {
            "date_range": date_range,
        }

        if category:
            params["category"] = category

        # Generate JWT token
        token = generate_metabase_token(
            dashboard_id=dashboard_id,
            tenant_id=tenant_id,
            params=params,
            expiration_minutes=10
        )

        # Build embed URL
        metabase_url = settings.METABASE_URL.rstrip("/")
        embed_url = f"{metabase_url}/embed/dashboard/{token}?bordered=false&titled=true&theme=light&hide_parameters=tenant_id"

        # Calculate expiration
        expires_at = (datetime.utcnow() + timedelta(minutes=10)).isoformat()

        response = EmbedUrlResponse(
            embed_url=embed_url,
            expires_at=expires_at,
            dashboard_type=dashboard_type
        )

        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error generating embed URL", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate embed URL"
        )


@router.get("/dashboards")
async def list_available_dashboards(
    current_user = Depends(get_current_user),
    tenant_id: str = Depends(get_current_tenant),
):
    """
    List all available dashboards for the current tenant.

    Returns dashboard metadata including types, names,
    and available filter parameters.
    """
    try:
        dashboards = [
            {
                "id": "executive",
                "name": "Executive Summary",
                "description": "High-level KPIs and business overview",
                "filters": ["period"],
                "icon": "trending-up"
            },
            {
                "id": "sales",
                "name": "Sales Analytics",
                "description": "Sales trends, performance, and targets",
                "filters": ["date_range", "category", "payment_method"],
                "icon": "bar-chart"
            },
            {
                "id": "inventory",
                "name": "Inventory Analytics",
                "description": "Stock levels, turnover, and alerts",
                "filters": ["category", "stock_status"],
                "icon": "package"
            },
            {
                "id": "financial",
                "name": "Financial Analytics",
                "description": "Cash flow, expenses, and P&L",
                "filters": ["date_range", "account_id"],
                "icon": "dollar-sign"
            },
            {
                "id": "customers",
                "name": "Customer Analytics",
                "description": "Customer behavior and retention",
                "filters": ["date_range", "customer_type"],
                "icon": "users"
            }
        ]

        return {
            "dashboards": dashboards,
            "tenant_id": tenant_id
        }

    except Exception as e:
        logger.error("Error listing dashboards", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list dashboards"
        )


@router.get("/export/{report_type}")
async def export_analytics_report(
    report_type: str,
    format: str = Query("pdf", description="Export format: pdf, csv, excel"),
    date_range: Optional[str] = Query(None, description="Date range for report"),
    current_user = Depends(get_current_user),
    tenant_id: str = Depends(get_current_tenant),
):
    """
    Export analytics report in specified format.

    Supports PDF, CSV, and Excel exports for various report types.
    """
    try:
        logger.info(
            "Exporting analytics report",
            tenant_id=tenant_id,
            report_type=report_type,
            format=format
        )

        # Validate format
        if format not in ["pdf", "csv", "excel"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid format. Must be one of: pdf, csv, excel"
            )

        # In production, this would generate and return the actual file
        # For now, return a placeholder response
        return JSONResponse(
            content={
                "message": f"Report generation initiated",
                "report_type": report_type,
                "format": format,
                "download_url": f"/api/v1/analytics/download/{report_type}.{format}",
                "expires_at": (datetime.utcnow() + timedelta(hours=1)).isoformat()
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error exporting report", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to export report"
        )
