"""
Inventory Pydantic Schemas
Request and response schemas for products, categories, and suppliers
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime
from decimal import Decimal

from app.modules.inventory.models import ProductStatus


# ============================================================================
# PRODUCT SCHEMAS
# ============================================================================

class ProductBase(BaseModel):
    """Base product schema"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    sku: Optional[str] = Field(None, max_length=100)
    barcode: Optional[str] = Field(None, max_length=100)
    custom_id: str = Field(..., max_length=50)
    category_id: Optional[int] = None
    primary_supplier_id: Optional[int] = None
    buying_price: Decimal = Field(..., ge=0, decimal_places=2)
    selling_price: Decimal = Field(..., ge=0, decimal_places=2)
    wholesale_price: Optional[Decimal] = Field(None, ge=0, decimal_places=2)
    current_stock: int = Field(default=0, ge=0)
    alert_threshold: int = Field(default=10, ge=0)
    reorder_quantity: int = Field(default=0, ge=0)
    max_stock: Optional[int] = Field(None, ge=0)
    status: ProductStatus = ProductStatus.ACTIVE
    is_active: bool = True
    image_url: Optional[str] = None
    images: Optional[str] = None  # JSON string
    weight: Optional[Decimal] = Field(None, ge=0, decimal_places=2)
    length: Optional[Decimal] = Field(None, ge=0, decimal_places=2)
    width: Optional[Decimal] = Field(None, ge=0, decimal_places=2)
    height: Optional[Decimal] = Field(None, ge=0, decimal_places=2)
    supplier_prices: Optional[str] = None  # JSON string
    metadata: Optional[str] = None  # JSON string


class ProductCreate(ProductBase):
    """Schema for creating a product"""
    pass


class ProductUpdate(BaseModel):
    """Schema for updating a product (all fields optional)"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    sku: Optional[str] = Field(None, max_length=100)
    barcode: Optional[str] = Field(None, max_length=100)
    category_id: Optional[int] = None
    primary_supplier_id: Optional[int] = None
    buying_price: Optional[Decimal] = Field(None, ge=0, decimal_places=2)
    selling_price: Optional[Decimal] = Field(None, ge=0, decimal_places=2)
    wholesale_price: Optional[Decimal] = Field(None, ge=0, decimal_places=2)
    current_stock: Optional[int] = Field(None, ge=0)
    alert_threshold: Optional[int] = Field(None, ge=0)
    reorder_quantity: Optional[int] = Field(None, ge=0)
    max_stock: Optional[int] = Field(None, ge=0)
    status: Optional[ProductStatus] = None
    is_active: Optional[bool] = None
    image_url: Optional[str] = None
    images: Optional[str] = None
    weight: Optional[Decimal] = Field(None, ge=0, decimal_places=2)
    supplier_prices: Optional[str] = None
    metadata: Optional[str] = None


class ProductResponse(ProductBase):
    """Schema for product response"""
    id: int
    tenant_id: int
    created_at: datetime
    updated_at: datetime
    created_by: Optional[int] = None
    updated_by: Optional[int] = None

    # Computed properties
    is_low_stock: bool = False
    profit_margin: float = 0.0
    stock_value: float = 0.0

    # Related objects
    category: Optional["CategoryResponse"] = None
    primary_supplier: Optional["SupplierResponse"] = None

    class Config:
        from_attributes = True


class ProductListResponse(BaseModel):
    """Schema for paginated product list"""
    items: List[ProductResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# ============================================================================
# CATEGORY SCHEMAS
# ============================================================================

class CategoryBase(BaseModel):
    """Base category schema"""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    code: str = Field(..., max_length=50)
    parent_id: Optional[int] = None
    color: Optional[str] = Field(None, pattern=r'^#[0-9A-Fa-f]{6}$')  # Hex color
    icon: Optional[str] = Field(None, max_length=50)
    image_url: Optional[str] = None
    is_active: bool = True
    display_order: int = 0


class CategoryCreate(CategoryBase):
    """Schema for creating a category"""
    pass


class CategoryUpdate(BaseModel):
    """Schema for updating a category"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    parent_id: Optional[int] = None
    color: Optional[str] = Field(None, pattern=r'^#[0-9A-Fa-f]{6}$')
    icon: Optional[str] = None
    image_url: Optional[str] = None
    is_active: Optional[bool] = None
    display_order: Optional[int] = None


class CategoryResponse(CategoryBase):
    """Schema for category response"""
    id: int
    tenant_id: int
    level: int
    created_at: datetime
    updated_at: datetime
    created_by: Optional[int] = None

    # Relationships
    parent: Optional["CategoryResponse"] = None
    children: List["CategoryResponse"] = []

    class Config:
        from_attributes = True


class CategoryListResponse(BaseModel):
    """Schema for paginated category list"""
    items: List[CategoryResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# ============================================================================
# SUPPLIER SCHEMAS
# ============================================================================

class SupplierBase(BaseModel):
    """Base supplier schema"""
    name: str = Field(..., min_length=1, max_length=255)
    code: str = Field(..., max_length=50)
    custom_id: str = Field(..., max_length=50)
    contact_person: Optional[str] = Field(None, max_length=100)
    phone_number: Optional[str] = Field(None, max_length=50)
    email: Optional[str] = None
    website: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = Field(None, max_length=100)
    region: Optional[str] = Field(None, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    country: str = Field(default="Kenya", max_length=100)
    tax_id: Optional[str] = Field(None, max_length=100)
    payment_terms: Optional[str] = Field(None, max_length=100)
    credit_limit: Optional[Decimal] = Field(None, ge=0, decimal_places=2)
    lead_time_days: int = Field(default=7, ge=0)
    bank_name: Optional[str] = Field(None, max_length=100)
    bank_account: Optional[str] = Field(None, max_length=50)
    bank_branch: Optional[str] = Field(None, max_length=100)
    is_active: bool = True
    rating: int = Field(default=0, ge=0, le=5)
    notes: Optional[str] = None
    metadata: Optional[str] = None


class SupplierCreate(SupplierBase):
    """Schema for creating a supplier"""
    pass


class SupplierUpdate(BaseModel):
    """Schema for updating a supplier"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    contact_person: Optional[str] = Field(None, max_length=100)
    phone_number: Optional[str] = Field(None, max_length=50)
    email: Optional[str] = None
    is_active: Optional[bool] = None
    rating: Optional[int] = Field(None, ge=0, le=5)
    credit_limit: Optional[Decimal] = Field(None, ge=0, decimal_places=2)
    lead_time_days: Optional[int] = Field(None, ge=0)
    notes: Optional[str] = None
    metadata: Optional[str] = None


class SupplierResponse(SupplierBase):
    """Schema for supplier response"""
    id: int
    tenant_id: int
    created_at: datetime
    updated_at: datetime
    created_by: Optional[int] = None
    updated_by: Optional[int] = None

    # Relationships
    products: List[ProductResponse] = []

    class Config:
        from_attributes = True


class SupplierListResponse(BaseModel):
    """Schema for paginated supplier list"""
    items: List[SupplierResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# ============================================================================
# STOCK ADJUSTMENT SCHEMAS
# ============================================================================

class StockAdjustmentCreate(BaseModel):
    """Schema for adjusting product stock"""
    product_id: int
    quantity: int = Field(..., description="Positive to add, negative to remove")
    reason: str = Field(..., min_length=1, max_length=255)
    reference: Optional[str] = Field(None, max_length=100)


class StockAdjustmentResponse(BaseModel):
    """Response after stock adjustment"""
    product_id: int
    previous_stock: int
    new_stock: int
    adjustment: int
    message: str
