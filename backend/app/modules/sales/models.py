"""
Sales and Customer Management Models
Multi-tenant sales transactions with payment processing
"""

from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey, Integer, Numeric, Enum as SQLEnum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from app.shared.base_model import BaseModel
from app.shared.database import Base


class SaleStatus(str, enum.Enum):
    """Sale status options"""
    COMPLETED = "completed"
    PENDING = "pending"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"
    PARTIALLY_REFUNDED = "partially_refunded"


class PaymentMethod(str, enum.Enum):
    """Payment method options"""
    CASH = "cash"
    MPESA = "mpesa"
    CARD = "card"
    BANK_TRANSFER = "bank_transfer"
    CREDIT = "credit"  # For debtors
    MIXED = "mixed"  # Split payment


class PaymentStatus(str, enum.Enum):
    """Payment status"""
    PAID = "paid"
    PARTIAL = "partial"
    PENDING = "pending"
    OVERDUE = "overdue"


class Sale(Base, BaseModel):
    """
    Sale transaction model
    Represents a complete sale with multiple items
    """

    __tablename__ = "sales"

    # Multi-tenancy
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)

    # Sale References
    sale_number = Column(String(50), unique=True, nullable=False, index=True)  # e.g., "SALE-2025-001234"
    custom_id = Column(String(50), nullable=True)  # Legacy ID from v1

    # Customer Information
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=True, index=True)
    customer_name = Column(String(255), nullable=False)  # Walk-in Customer or named customer
    customer_phone = Column(String(50), nullable=True)

    # Sale Details
    subtotal = Column(Numeric(12, 2), nullable=False, default=0)  # Before discount
    discount_percentage = Column(Numeric(5, 2), nullable=False, default=0)
    discount_amount = Column(Numeric(12, 2), nullable=False, default=0)
    tax_amount = Column(Numeric(12, 2), nullable=False, default=0)
    total_amount = Column(Numeric(12, 2), nullable=False, default=0)
    final_amount = Column(Numeric(12, 2), nullable=False, default=0)  # Amount to pay

    # Payment Information
    payment_method = Column(SQLEnum(PaymentMethod), nullable=False, default=PaymentMethod.CASH)
    payment_status = Column(SQLEnum(PaymentStatus), nullable=False, default=PaymentStatus.PAID)

    # M-Pesa Details (if applicable)
    mpesa_reference = Column(String(100), nullable=True)
    mpesa_phone = Column(String(50), nullable=True)

    # Split Payment Details (for MIXED payment method)
    split_payment_details = Column(Text, nullable=True)  # JSON: [{"method": "cash", "amount": 100}, ...]

    # Sale Status
    status = Column(SQLEnum(SaleStatus), nullable=False, default=SaleStatus.COMPLETED)

    # Staff Information
    cashier_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    cashier_name = Column(String(255), nullable=False)  # Denormalized for reporting

    # POS/Terminal Information
    terminal_id = Column(String(50), nullable=True)  # POS terminal ID
    register_name = Column(String(100), nullable=True)  # Cash register name

    # Timestamps
    sale_date = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)

    # Notes
    notes = Column(Text, nullable=True)
    internal_notes = Column(Text, nullable=True)  # Only visible to staff

    # Metadata
    extended_extended_metadata = Column(Text, nullable=True)  # JSON for extensible attributes

    # Relationships
    customer = relationship("Customer", back_populates="sales")
    items = relationship("SaleItem", back_populates="sale", cascade="all, delete-orphan")
    cashier = relationship("User", foreign_keys=[cashier_id])

    # Computed properties
    @property
    def total_items(self) -> int:
        """Get total number of items in sale"""
        return sum(item.quantity for item in self.items)

    @property
    def total_profit(self) -> float:
        """Calculate total profit from sale"""
        return sum(
            (item.unit_price - item.buying_price) * item.quantity
            for item in self.items
        )

    @property
    def is_paid(self) -> bool:
        """Check if sale is fully paid"""
        return self.payment_status == PaymentStatus.PAID

    def __repr__(self):
        return f"<Sale(id={self.id}, sale_number='{self.sale_number}', total={self.final_amount})>"


class SaleItem(Base, BaseModel):
    """
    Sale line item model
    Individual products within a sale
    """

    __tablename__ = "sale_items"

    # Foreign Keys
    sale_id = Column(Integer, ForeignKey("sales.id"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)

    # Product Details (denormalized for historical accuracy)
    product_name = Column(String(255), nullable=False)
    product_sku = Column(String(100), nullable=True)
    custom_id = Column(String(50), nullable=True)

    # Quantity and Pricing
    quantity = Column(Integer, nullable=False, default=1)
    unit_price = Column(Numeric(10, 2), nullable=False)  # Selling price at time of sale
    buying_price = Column(Numeric(10, 2), nullable=False)  # Cost price at time of sale
    discount_percentage = Column(Numeric(5, 2), nullable=False, default=0)
    discount_amount = Column(Numeric(10, 2), nullable=False, default=0)
    subtotal = Column(Numeric(12, 2), nullable=False)  # quantity * unit_price
    total = Column(Numeric(12, 2), nullable=False)  # subtotal - discount

    # Stock impact
    stock_before = Column(Integer, nullable=False)  # Stock level before sale
    stock_after = Column(Integer, nullable=False)  # Stock level after sale

    # Relationships
    sale = relationship("Sale", back_populates="items")
    product = relationship("Product")

    @property
    def profit(self) -> float:
        """Calculate profit for this line item"""
        return float((self.unit_price - self.buying_price) * self.quantity)

    def __repr__(self):
        return f"<SaleItem(id={self.id}, product='{self.product_name}', qty={self.quantity})>"


class Customer(Base, BaseModel):
    """
    Customer model (formerly Debtors)
    Handles both walk-in and account customers
    """

    __tablename__ = "customers"

    # Multi-tenancy
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)

    # Basic Information
    name = Column(String(255), nullable=False, index=True)
    code = Column(String(50), unique=True, nullable=False, index=True)  # e.g., "CUST-001"
    custom_id = Column(String(50), nullable=True)  # Legacy ID from v1

    # Contact Information
    phone_number = Column(String(50), nullable=True, index=True)
    email = Column(String(255), nullable=True)
    address = Column(Text, nullable=True)
    city = Column(String(100), nullable=True)

    # Customer Type
    customer_type = Column(String(50), nullable=False, default="walk-in")  # walk-in, account, wholesale

    # Credit Account (for debtors)
    is_whitelisted = Column(Boolean, default=False, nullable=False)  # Approved for credit
    credit_limit = Column(Numeric(12, 2), nullable=False, default=0)
    current_balance = Column(Numeric(12, 2), nullable=False, default=0)  # Amount owed
    available_credit = Column(Numeric(12, 2), nullable=False, default=0)  # credit_limit - current_balance

    # Customer Status
    is_active = Column(Boolean, default=True, nullable=False)
    is_blocked = Column(Boolean, default=False, nullable=False)  # Blocked from new credit purchases

    # Metadata
    notes = Column(Text, nullable=True)
    extended_extended_metadata = Column(Text, nullable=True)  # JSON for extensible attributes

    # Audit
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    updated_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    # Relationships
    sales = relationship("Sale", back_populates="customer")
    creator = relationship("User", foreign_keys=[created_by])
    updater = relationship("User", foreign_keys=[updated_by])

    @property
    def total_purchases(self) -> float:
        """Calculate total lifetime purchases (to be implemented with aggregation)"""
        # This would typically use a database aggregation or materialized view
        return 0.0

    @property
    def credit_utilization(self) -> float:
        """Calculate credit utilization percentage"""
        if self.credit_limit and self.credit_limit > 0:
            return (self.current_balance / self.credit_limit) * 100
        return 0.0

    def __repr__(self):
        return f"<Customer(id={self.id}, name='{self.name}', code='{self.code}', balance={self.current_balance})>"
