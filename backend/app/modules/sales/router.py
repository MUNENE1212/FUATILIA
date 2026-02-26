"""
Sales API Router
RESTful endpoints for sales, customers, and payments
"""

from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.database import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.sales.schemas import (
    CustomerCreate, CustomerUpdate, CustomerResponse, CustomerListResponse,
    SaleCreate, SaleUpdate, SaleResponse, SaleListResponse,
    POSSaleCreate, POSSaleResponse, RefundCreate, RefundResponse
)
from app.modules.sales.service import CustomerService, SaleService
from app.core.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)


# ============================================================================
# CUSTOMER ENDPOINTS
# ============================================================================

@router.post("/customers", response_model=CustomerResponse, status_code=201)
async def create_customer(
    customer_data: CustomerCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new customer"""
    logger.info("create_customer_endpoint", user_id=current_user.id)

    customer = await CustomerService.create(
        db=db,
        customer_data=customer_data,
        tenant_id=current_user.tenant_id,
        created_by=current_user.id
    )

    return customer


@router.get("/customers/{customer_id}", response_model=CustomerResponse)
async def get_customer(
    customer_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get customer by ID"""
    customer = await CustomerService.get_by_id(
        db=db,
        customer_id=customer_id,
        tenant_id=current_user.tenant_id
    )

    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    return customer


@router.get("/customers", response_model=CustomerListResponse)
async def list_customers(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    search: Optional[str] = None,
    customer_type: Optional[str] = None,
    is_active: Optional[bool] = None,
    is_whitelisted: Optional[bool] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List customers with filtering and pagination"""
    customers, total = await CustomerService.list(
        db=db,
        tenant_id=current_user.tenant_id,
        skip=skip,
        limit=limit,
        search=search,
        customer_type=customer_type,
        is_active=is_active,
        is_whitelisted=is_whitelisted
    )

    total_pages = (total + limit - 1) // limit

    return CustomerListResponse(
        items=customers,
        total=total,
        page=skip // limit + 1,
        page_size=limit,
        total_pages=total_pages
    )


@router.patch("/customers/{customer_id}", response_model=CustomerResponse)
async def update_customer(
    customer_id: int,
    customer_data: CustomerUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update customer"""
    customer = await CustomerService.update(
        db=db,
        customer_id=customer_id,
        customer_data=customer_data,
        tenant_id=current_user.tenant_id,
        updated_by=current_user.id
    )

    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    return customer


@router.delete("/customers/{customer_id}", status_code=204)
async def delete_customer(
    customer_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete customer (soft delete)"""
    success = await CustomerService.delete(
        db=db,
        customer_id=customer_id,
        tenant_id=current_user.tenant_id
    )

    if not success:
        raise HTTPException(status_code=404, detail="Customer not found")

    return None


# ============================================================================
# SALES ENDPOINTS
# ============================================================================

@router.post("/sales", response_model=SaleResponse, status_code=201)
async def create_sale(
    sale_data: SaleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new sale with items"""
    logger.info("create_sale_endpoint", user_id=current_user.id)

    try:
        sale = await SaleService.create(
            db=db,
            sale_data=sale_data,
            tenant_id=current_user.tenant_id,
            organization_id=current_user.organization_id,
            cashier_id=current_user.id,
            cashier_name=current_user.full_name
        )
        return sale
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/sales/{sale_id}", response_model=SaleResponse)
async def get_sale(
    sale_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get sale by ID"""
    sale = await SaleService.get_by_id(
        db=db,
        sale_id=sale_id,
        tenant_id=current_user.tenant_id
    )

    if not sale:
        raise HTTPException(status_code=404, detail="Sale not found")

    return sale


@router.get("/sales", response_model=SaleListResponse)
async def list_sales(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    search: Optional[str] = None,
    customer_id: Optional[int] = None,
    status: Optional[str] = None,
    payment_method: Optional[str] = None,
    payment_status: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List sales with filtering and pagination"""
    sales, total = await SaleService.list(
        db=db,
        tenant_id=current_user.tenant_id,
        skip=skip,
        limit=limit,
        search=search,
        customer_id=customer_id,
        status=status,
        payment_method=payment_method,
        payment_status=payment_status,
        start_date=start_date,
        end_date=end_date
    )

    total_pages = (total + limit - 1) // limit

    return SaleListResponse(
        items=sales,
        total=total,
        page=skip // limit + 1,
        page_size=limit,
        total_pages=total_pages
    )


@router.patch("/sales/{sale_id}", response_model=SaleResponse)
async def update_sale(
    sale_id: int,
    sale_data: SaleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update sale (limited fields)"""
    sale = await SaleService.update(
        db=db,
        sale_id=sale_id,
        sale_data=sale_data,
        tenant_id=current_user.tenant_id,
        updated_by=current_user.id
    )

    if not sale:
        raise HTTPException(status_code=404, detail="Sale not found")

    return sale


@router.delete("/sales/{sale_id}/cancel", response_model=SaleResponse)
async def cancel_sale(
    sale_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Cancel a sale and restore stock"""
    logger.info("cancel_sale_endpoint", sale_id=sale_id, user_id=current_user.id)

    try:
        sale = await SaleService.cancel(
            db=db,
            sale_id=sale_id,
            tenant_id=current_user.tenant_id,
            user_id=current_user.id
        )

        if not sale:
            raise HTTPException(status_code=404, detail="Sale not found")

        return sale
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================================
# POS (POINT OF SALE) ENDPOINTS
# ============================================================================

@router.post("/sales/pos", response_model=POSSaleResponse, status_code=201)
async def create_pos_sale(
    pos_data: POSSaleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a quick POS sale"""
    logger.info("create_pos_sale_endpoint", user_id=current_user.id)

    try:
        sale = await SaleService.create_pos_sale(
            db=db,
            pos_data=pos_data,
            tenant_id=current_user.tenant_id,
            organization_id=current_user.organization_id,
            cashier_id=current_user.id,
            cashier_name=current_user.full_name
        )

        return POSSaleResponse(
            **sale.__dict__,
            receipt_number=sale.sale_number,
            change_due=None,
            message="Sale created successfully"
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================================
# REFUND ENDPOINTS
# ============================================================================

@router.post("/sales/refund", response_model=RefundResponse, status_code=201)
async def create_refund(
    refund_data: RefundCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a refund"""
    logger.info("create_refund_endpoint", user_id=current_user.id)

    try:
        refund_sale = await SaleService.create_refund(
            db=db,
            refund_data=refund_data,
            tenant_id=current_user.tenant_id,
            user_id=current_user.id
        )

        # Extract refunded items details
        refunded_items = []
        for item in refund_data.items:
            refunded_items.append({
                "sale_item_id": item["sale_item_id"],
                "quantity_refunded": item["quantity"]
            })

        return RefundResponse(
            refund_id=refund_sale.id,
            original_sale_id=refund_data.sale_id,
            refund_amount=refund_data.refund_amount,
            refunded_items=refunded_items,
            message="Refund processed successfully"
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================================
# ANALYTICS ENDPOINTS
# ============================================================================

@router.get("/sales/summary/daily")
async def get_daily_sales_summary(
    date: datetime = Query(..., description="Date for summary (YYYY-MM-DD)"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get daily sales summary"""
    summary = await SaleService.get_daily_summary(
        db=db,
        tenant_id=current_user.tenant_id,
        sale_date=date
    )

    return summary
