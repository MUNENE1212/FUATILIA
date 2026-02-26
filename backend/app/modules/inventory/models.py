"""
Inventory and Product Management Models
Multi-tenant product catalog with categories and suppliers
"""

from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey, Integer, Numeric, Enum as SQLEnum
from sqlalchemy.orm import relationship, backref
from datetime import datetime
import enum

from app.shared.base_model import BaseModel
from app.shared.database import Base


class ProductStatus(str, enum.Enum):
    """Product status options"""
    ACTIVE = "active"
    DISCONTINUED = "discontinued"
    OUT_OF_STOCK = "out_of_stock"
    PREORDER = "preorder"


class Product(Base, BaseModel):
    """
    Product/Item model
    Represents products in inventory with multi-tenancy support
    """

    __tablename__ = "products"

    # Multi-tenancy
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)

    # Basic Information
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    sku = Column(String(100), unique=True, nullable=True, index=True)  # Stock Keeping Unit
    barcode = Column(String(100), unique=True, nullable=True, index=True)  # UPC/EAN barcode
    custom_id = Column(String(50), nullable=False, index=True)  # Legacy ID from v1

    # Categorization
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True, index=True)
    primary_supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=True, index=True)

    # Pricing (stored as decimal for financial accuracy)
    buying_price = Column(Numeric(10, 2), nullable=False, default=0)
    selling_price = Column(Numeric(10, 2), nullable=False, default=0)
    wholesale_price = Column(Numeric(10, 2), nullable=True)  # Optional wholesale pricing

    # Stock Management
    current_stock = Column(Integer, nullable=False, default=0)
    alert_threshold = Column(Integer, nullable=False, default=10)  # Reorder point
    reorder_quantity = Column(Integer, nullable=False, default=0)  # Suggested reorder quantity
    max_stock = Column(Integer, nullable=True)  # Maximum stock capacity

    # Product Status
    status = Column(SQLEnum(ProductStatus), default=ProductStatus.ACTIVE, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)  # Quick active/inactive toggle

    # Images and Media
    image_url = Column(String(500), nullable=True)
    images = Column(Text, nullable=True)  # JSON array of multiple image URLs

    # Dimensions and Weight (for shipping)
    weight = Column(Numeric(10, 2), nullable=True)  # in kg
    length = Column(Numeric(10, 2), nullable=True)  # in cm
    width = Column(Numeric(10, 2), nullable=True)   # in cm
    height = Column(Numeric(10, 2), nullable=True)  # in cm

    # Supplier Pricing (JSON - stores historical pricing from different suppliers)
    supplier_prices = Column(Text, nullable=True)  # JSON: [{"supplier_id": 1, "price": 100, "min_order": 10}]

    # Metadata
    product_metadata = Column(Text, nullable=True)  # JSON for extensible attributes

    # Audit
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    updated_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    # Relationships
    category = relationship("Category", back_populates="products")
    primary_supplier = relationship("Supplier", back_populates="products")
    creator = relationship("User", foreign_keys=[created_by])
    updater = relationship("User", foreign_keys=[updated_by])

    # Computed properties
    @property
    def is_low_stock(self) -> bool:
        """Check if product is below alert threshold"""
        return self.current_stock <= self.alert_threshold

    @property
    def profit_margin(self) -> float:
        """Calculate profit margin percentage"""
        if self.buying_price and self.selling_price and self.buying_price > 0:
            return ((self.selling_price - self.buying_price) / self.selling_price) * 100
        return 0.0

    @property
    def stock_value(self) -> float:
        """Calculate total value of current stock"""
        return float(self.current_stock * self.buying_price)

    def __repr__(self):
        return f"<Product(id={self.id}, name='{self.name}', sku='{self.sku}', stock={self.current_stock})>"


class Category(Base, BaseModel):
    """
    Product category for organizing inventory
    Hierarchical categories supported via parent_id
    """

    __tablename__ = "categories"

    # Multi-tenancy
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)

    # Basic Information
    name = Column(String(100), nullable=False, index=True)
    description = Column(Text, nullable=True)
    code = Column(String(50), nullable=False)  # e.g., "OFFICE-SUPPLIES"

    # Hierarchy
    parent_id = Column(Integer, ForeignKey("categories.id"), nullable=True, index=True)
    level = Column(Integer, default=0, nullable=False)  # 0 = root, 1 = child, etc.

    # Display
    color = Column(String(7), nullable=True)  # Hex color code for UI
    icon = Column(String(50), nullable=True)  # Icon name
    image_url = Column(String(500), nullable=True)

    # Settings
    is_active = Column(Boolean, default=True, nullable=False)
    display_order = Column(Integer, default=0, nullable=False)  # Sort order

    # Audit
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    # Relationships
    parent = relationship("Category", remote_side="Category.id", backref=backref("children", lazy="selectin"))
    products = relationship("Product", back_populates="category")

    def __repr__(self):
        return f"<Category(id={self.id}, name='{self.name}', code='{self.code}')>"


class Supplier(Base, BaseModel):
    """
    Supplier model for product vendors
    """

    __tablename__ = "suppliers"

    # Multi-tenancy
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)

    # Basic Information
    name = Column(String(255), nullable=False, index=True)
    code = Column(String(50), nullable=False)  # e.g., "SUP-001"
    custom_id = Column(String(50), nullable=False)  # Legacy ID from v1

    # Contact Information
    contact_person = Column(String(100), nullable=True)
    phone_number = Column(String(50), nullable=True)
    email = Column(String(255), nullable=True)
    website = Column(String(255), nullable=True)

    # Address
    address = Column(Text, nullable=True)
    city = Column(String(100), nullable=True)
    region = Column(String(100), nullable=True)  # State/Province
    postal_code = Column(String(20), nullable=True)
    country = Column(String(100), default="Kenya", nullable=False)

    # Business Details
    tax_id = Column(String(100), nullable=True)  # VAT/TIN number
    payment_terms = Column(String(100), nullable=True)  # e.g., "Net 30"
    credit_limit = Column(Numeric(12, 2), nullable=True)  # Credit limit amount
    lead_time_days = Column(Integer, default=7, nullable=False)  # Average delivery time

    # Banking (for payments)
    bank_name = Column(String(100), nullable=True)
    bank_account = Column(String(50), nullable=True)
    bank_branch = Column(String(100), nullable=True)

    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    rating = Column(Integer, default=0, nullable=False)  # 1-5 star rating

    # Notes
    notes = Column(Text, nullable=True)

    # Audit
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    updated_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    # Relationships
    products = relationship("Product", back_populates="primary_supplier")
    creator = relationship("User", foreign_keys=[created_by])
    updater = relationship("User", foreign_keys=[updated_by])

    def __repr__(self):
        return f"<Supplier(id={self.id}, name='{self.name}', code='{self.code}')>"
