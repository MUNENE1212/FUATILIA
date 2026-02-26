"""
Inventory API Router
RESTful endpoints for products, categories, and suppliers
"""

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.database import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.inventory.models import Product
from app.modules.inventory.schemas import (
    ProductCreate, ProductUpdate, ProductResponse, ProductListResponse,
    CategoryCreate, CategoryUpdate, CategoryResponse, CategoryListResponse,
    SupplierCreate, SupplierUpdate, SupplierResponse, SupplierListResponse,
    StockAdjustmentCreate, StockAdjustmentResponse
)
from app.modules.inventory.service import ProductService, CategoryService, SupplierService
from app.core.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)


# ============================================================================
# PRODUCTS ENDPOINTS
# ============================================================================

@router.post("/products", response_model=ProductResponse, status_code=201)
async def create_product(
    product_data: ProductCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new product"""
    logger.info("create_product_endpoint", user_id=current_user.id)

    product = await ProductService.create(
        db=db,
        product_data=product_data,
        tenant_id=current_user.tenant_id,
        created_by=current_user.id
    )

    return product


@router.get("/products/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get product by ID"""
    product = await ProductService.get_by_id(
        db=db,
        product_id=product_id,
        tenant_id=current_user.tenant_id
    )

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    return product


@router.get("/products", response_model=ProductListResponse)
async def list_products(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    search: Optional[str] = None,
    category_id: Optional[int] = None,
    supplier_id: Optional[int] = None,
    is_active: Optional[bool] = None,
    low_stock_only: bool = False,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List products with filtering and pagination"""
    products, total = await ProductService.list(
        db=db,
        tenant_id=current_user.tenant_id,
        skip=skip,
        limit=limit,
        search=search,
        category_id=category_id,
        supplier_id=supplier_id,
        is_active=is_active,
        low_stock_only=low_stock_only
    )

    total_pages = (total + limit - 1) // limit

    return ProductListResponse(
        items=products,
        total=total,
        page=skip // limit + 1,
        page_size=limit,
        total_pages=total_pages
    )


@router.patch("/products/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int,
    product_data: ProductUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update product"""
    product = await ProductService.update(
        db=db,
        product_id=product_id,
        product_data=product_data,
        tenant_id=current_user.tenant_id,
        updated_by=current_user.id
    )

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    return product


@router.delete("/products/{product_id}", status_code=204)
async def delete_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete product (soft delete)"""
    success = await ProductService.delete(
        db=db,
        product_id=product_id,
        tenant_id=current_user.tenant_id
    )

    if not success:
        raise HTTPException(status_code=404, detail="Product not found")

    return None


@router.post("/products/{product_id}/stock", response_model=StockAdjustmentResponse)
async def adjust_stock(
    product_id: int,
    adjustment: StockAdjustmentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Adjust product stock"""
    try:
        # Override product_id from URL
        adjustment.product_id = product_id

        product, previous_stock, new_stock = await ProductService.adjust_stock(
            db=db,
            adjustment=adjustment,
            tenant_id=current_user.tenant_id,
            user_id=current_user.id
        )

        return StockAdjustmentResponse(
            product_id=product.id,
            previous_stock=previous_stock,
            new_stock=new_stock,
            adjustment=adjustment.quantity,
            message=f"Stock adjusted successfully from {previous_stock} to {new_stock}"
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================================
# CATEGORIES ENDPOINTS
# ============================================================================

@router.post("/categories", response_model=CategoryResponse, status_code=201)
async def create_category(
    category_data: CategoryCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new category"""
    category = await CategoryService.create(
        db=db,
        category_data=category_data,
        tenant_id=current_user.tenant_id,
        created_by=current_user.id
    )

    return category


@router.get("/categories", response_model=CategoryListResponse)
async def list_categories(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    parent_id: Optional[int] = None,
    is_active: Optional[bool] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List categories with filtering"""
    categories, total = await CategoryService.list(
        db=db,
        tenant_id=current_user.tenant_id,
        skip=skip,
        limit=limit,
        parent_id=parent_id,
        is_active=is_active
    )

    total_pages = (total + limit - 1) // limit

    return CategoryListResponse(
        items=categories,
        total=total,
        page=skip // limit + 1,
        page_size=limit,
        total_pages=total_pages
    )


@router.patch("/categories/{category_id}", response_model=CategoryResponse)
async def update_category(
    category_id: int,
    category_data: CategoryUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update category"""
    category = await CategoryService.update(
        db=db,
        category_id=category_id,
        category_data=category_data,
        tenant_id=current_user.tenant_id
    )

    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    return category


@router.delete("/categories/{category_id}", status_code=204)
async def delete_category(
    category_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete category"""
    success = await CategoryService.delete(
        db=db,
        category_id=category_id,
        tenant_id=current_user.tenant_id
    )

    if not success:
        raise HTTPException(status_code=404, detail="Category not found")

    return None


# ============================================================================
# SUPPLIERS ENDPOINTS
# ============================================================================

@router.post("/suppliers", response_model=SupplierResponse, status_code=201)
async def create_supplier(
    supplier_data: SupplierCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new supplier"""
    supplier = await SupplierService.create(
        db=db,
        supplier_data=supplier_data,
        tenant_id=current_user.tenant_id,
        created_by=current_user.id
    )

    return supplier


@router.get("/suppliers", response_model=SupplierListResponse)
async def list_suppliers(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    search: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List suppliers with filtering"""
    suppliers, total = await SupplierService.list(
        db=db,
        tenant_id=current_user.tenant_id,
        skip=skip,
        limit=limit,
        search=search,
        is_active=is_active
    )

    total_pages = (total + limit - 1) // limit

    return SupplierListResponse(
        items=suppliers,
        total=total,
        page=skip // limit + 1,
        page_size=limit,
        total_pages=total_pages
    )


@router.patch("/suppliers/{supplier_id}", response_model=SupplierResponse)
async def update_supplier(
    supplier_id: int,
    supplier_data: SupplierUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update supplier"""
    supplier = await SupplierService.update(
        db=db,
        supplier_id=supplier_id,
        supplier_data=supplier_data,
        tenant_id=current_user.tenant_id,
        updated_by=current_user.id
    )

    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")

    return supplier


@router.delete("/suppliers/{supplier_id}", status_code=204)
async def delete_supplier(
    supplier_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete supplier"""
    success = await SupplierService.delete(
        db=db,
        supplier_id=supplier_id,
        tenant_id=current_user.tenant_id
    )

    if not success:
        raise HTTPException(status_code=404, detail="Supplier not found")

    return None
