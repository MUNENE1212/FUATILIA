"""
Sales Pydantic Schemas
Request and response schemas for sales, customers, and payments
"""

from pydantic import BaseModel, Field, field_validator, ConfigDict
from typing import Optional, List, TYPE_CHECKING
from datetime import datetime
from decimal import Decimal

from app.modules.sales.models import SaleStatus, PaymentMethod, PaymentStatus

if TYPE_CHECKING:
    from app.modules.sales.schemas import SaleResponse


# ============================================================================
# CUSTOMER SCHEMAS
# ============================================================================

class CustomerBase(BaseModel):
    """Base customer schema"""
    name: str = Field(..., min_length=1, max_length=255)
    code: str = Field(..., max_length=50)
    custom_id: Optional[str] = Field(None, max_length=50)
    phone_number: Optional[str] = Field(None, max_length=50)
    email: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = Field(None, max_length=100)
    customer_type: str = Field(default="walk-in", pattern=r'^(walk-in|account|wholesale)$')
    is_whitelisted: bool = False
    credit_limit: Decimal = Field(default=0, ge=0, decimal_places=2)
    is_active: bool = True
    is_blocked: bool = False
    notes: Optional[str] = None
    metadata: Optional[str] = None


class CustomerCreate(CustomerBase):
    """Schema for creating a customer"""
    pass


class CustomerUpdate(BaseModel):
    """Schema for updating a customer"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    phone_number: Optional[str] = Field(None, max_length=50)
    email: Optional[str] = None
    address: Optional[str] = None
    customer_type: Optional[str] = Field(None, pattern=r'^(walk-in|account|wholesale)$')
    is_whitelisted: Optional[bool] = None
    credit_limit: Optional[Decimal] = Field(None, ge=0, decimal_places=2)
    is_active: Optional[bool] = None
    is_blocked: Optional[bool] = None
    notes: Optional[str] = None
    metadata: Optional[str] = None


class CustomerResponse(CustomerBase):
    """Schema for customer response"""
    id: int
    tenant_id: int
    current_balance: Decimal
    available_credit: Decimal
    created_at: datetime
    updated_at: datetime
    created_by: Optional[int] = None
    updated_by: Optional[int] = None

    # Computed properties
    total_purchases: float = 0.0
    credit_utilization: float = 0.0

    # Relationships - removed circular reference
    # sales: List["SaleResponse"] = []

    model_config = ConfigDict(from_attributes=True)


class CustomerListResponse(BaseModel):
    """Schema for paginated customer list"""
    items: List[CustomerResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# ============================================================================
# SALE ITEM SCHEMAS
# ============================================================================

class SaleItemBase(BaseModel):
    """Base sale item schema"""
    product_id: int
    product_name: str = Field(..., max_length=255)
    product_sku: Optional[str] = Field(None, max_length=100)
    custom_id: Optional[str] = Field(None, max_length=50)
    quantity: int = Field(..., gt=0)
    unit_price: Decimal = Field(..., ge=0, decimal_places=2)
    buying_price: Decimal = Field(..., ge=0, decimal_places=2)
    discount_percentage: Decimal = Field(default=0, ge=0, le=100, decimal_places=2)
    discount_amount: Decimal = Field(default=0, ge=0, decimal_places=2)
    subtotal: Decimal = Field(..., ge=0, decimal_places=2)
    total: Decimal = Field(..., ge=0, decimal_places=2)
    stock_before: int = Field(..., ge=0)
    stock_after: int = Field(..., ge=0)


class SaleItemCreate(SaleItemBase):
    """Schema for creating a sale item"""
    @field_validator('total')
    def calculate_total(cls, v, info):
        """Validate total matches subtotal - discount"""
        data = info.data
        if 'subtotal' in data and 'discount_amount' in data:
            expected = data['subtotal'] - data['discount_amount']
            if v != expected:
                raise ValueError(f'Total must equal subtotal ({data["subtotal"]}) minus discount_amount ({data["discount_amount"]})')
        return v


class SaleItemResponse(SaleItemBase):
    """Schema for sale item response"""
    id: int
    sale_id: int
    created_at: datetime

    # Computed properties
    profit: float = 0.0

    # Relationships - removed circular reference
    # product: Optional["ProductResponse"] = None

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# SALE SCHEMAS
# ============================================================================

class SaleBase(BaseModel):
    """Base sale schema"""
    customer_id: Optional[int] = None
    customer_name: str = Field(..., max_length=255)
    customer_phone: Optional[str] = Field(None, max_length=50)
    subtotal: Decimal = Field(..., ge=0, decimal_places=2)
    discount_percentage: Decimal = Field(default=0, ge=0, le=100, decimal_places=2)
    discount_amount: Decimal = Field(default=0, ge=0, decimal_places=2)
    tax_amount: Decimal = Field(default=0, ge=0, decimal_places=2)
    total_amount: Decimal = Field(..., ge=0, decimal_places=2)
    final_amount: Decimal = Field(..., ge=0, decimal_places=2)
    payment_method: PaymentMethod
    payment_status: PaymentStatus = PaymentStatus.PAID
    mpesa_reference: Optional[str] = Field(None, max_length=100)
    mpesa_phone: Optional[str] = Field(None, max_length=50)
    split_payment_details: Optional[str] = None  # JSON string
    status: SaleStatus = SaleStatus.COMPLETED
    terminal_id: Optional[str] = Field(None, max_length=50)
    register_name: Optional[str] = Field(None, max_length=100)
    notes: Optional[str] = None
    internal_notes: Optional[str] = None
    metadata: Optional[str] = None


class SaleCreate(SaleBase):
    """Schema for creating a sale"""
    items: List[SaleItemCreate] = Field(..., min_length=1)
    sale_date: Optional[datetime] = None

    @field_validator('items')
    def validate_items(cls, v):
        """Validate sale has at least one item"""
        if not v or len(v) == 0:
            raise ValueError('Sale must have at least one item')
        return v


class SaleUpdate(BaseModel):
    """Schema for updating a sale (limited fields)"""
    discount_percentage: Optional[Decimal] = Field(None, ge=0, le=100, decimal_places=2)
    discount_amount: Optional[Decimal] = Field(None, ge=0, decimal_places=2)
    payment_status: Optional[PaymentStatus] = None
    status: Optional[SaleStatus] = None
    notes: Optional[str] = None
    internal_notes: Optional[str] = None


class SaleResponse(SaleBase):
    """Schema for sale response"""
    id: int
    tenant_id: int
    organization_id: int
    sale_number: str
    custom_id: Optional[str] = None
    cashier_id: int
    cashier_name: str
    sale_date: datetime
    created_at: datetime
    updated_at: datetime

    # Computed properties
    total_items: int = 0
    total_profit: float = 0.0
    is_paid: bool = True

    # Relationships - removed circular reference
    # customer: Optional[CustomerResponse] = None
    items: List[SaleItemResponse] = []

    model_config = ConfigDict(from_attributes=True)


class SaleListResponse(BaseModel):
    """Schema for paginated sale list"""
    items: List[SaleResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# ============================================================================
# POS (POINT OF SALE) SCHEMAS
# ============================================================================

class POSSaleCreate(BaseModel):
    """Schema for quick POS sale creation"""
    customer_name: str = Field(default="Walk-in Customer", max_length=255)
    customer_phone: Optional[str] = Field(None, max_length=50)
    customer_id: Optional[int] = None
    payment_method: PaymentMethod = PaymentMethod.CASH
    mpesa_phone: Optional[str] = Field(None, max_length=50)
    discount_percentage: Decimal = Field(default=0, ge=0, le=100, decimal_places=2)
    notes: Optional[str] = None
    terminal_id: Optional[str] = Field(None, max_length=50)
    register_name: Optional[str] = Field(None, max_length=100)

    # Items - simplified for POS
    items: List[dict] = Field(..., min_length=1)
    """
    Each item should have:
    {
        "product_id": int,
        "quantity": int,
        "unit_price": decimal (optional, will use product price if not provided)
    }
    """

    @field_validator('items')
    def validate_pos_items(cls, v):
        """Validate POS items"""
        if not v or len(v) == 0:
            raise ValueError('Sale must have at least one item')
        for item in v:
            if 'product_id' not in item or 'quantity' not in item:
                raise ValueError('Each item must have product_id and quantity')
            if item['quantity'] <= 0:
                raise ValueError('Quantity must be greater than 0')
        return v


class POSSaleResponse(SaleResponse):
    """Response after POS sale creation"""
    receipt_number: str
    change_due: Optional[Decimal] = None
    message: str


# ============================================================================
# REFUND SCHEMAS
# ============================================================================

class RefundCreate(BaseModel):
    """Schema for creating a refund"""
    sale_id: int
    items: List[dict] = Field(..., min_length=1)
    """
    Items to refund:
    [
        {
            "sale_item_id": int,
            "quantity": int (quantity to refund, must be <= original quantity)
        }
    ]
    """
    reason: str = Field(..., min_length=1, max_length=500)
    refund_amount: Decimal = Field(..., ge=0, decimal_places=2)
    refund_method: PaymentMethod

    @field_validator('items')
    def validate_refund_items(cls, v):
        """Validate refund items"""
        for item in v:
            if 'sale_item_id' not in item or 'quantity' not in item:
                raise ValueError('Each item must have sale_item_id and quantity')
            if item['quantity'] <= 0:
                raise ValueError('Quantity must be greater than 0')
        return v


class RefundResponse(BaseModel):
    """Response after refund"""
    refund_id: int
    original_sale_id: int
    refund_amount: Decimal
    refunded_items: List[dict]
    message: str
