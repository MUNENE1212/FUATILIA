"""
Test Configuration and Fixtures
Provides shared test fixtures, database setup, and utilities
"""

import asyncio
from datetime import datetime
from decimal import Decimal
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.shared.database import Base
from app.modules.auth.models import User, Role, Permission
from app.modules.tenant.models import Tenant, Organization
from app.modules.inventory.models import Product, Category, Supplier
from app.modules.sales.models import Sale, SaleItem, Customer, PaymentMethod, PaymentStatus, SaleStatus
from app.modules.financial.models import (
    CashAccount, CashTransaction, CashReconciliation,
    FinancialAuditLog, AccountType, TransactionType, Expense
)


# ============================================================================
# TEST DATABASE CONFIGURATION
# ============================================================================

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
    echo=False,
)

TestingSessionLocal = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


# ============================================================================
# DATABASE FIXTURES
# ============================================================================

@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Create a fresh database session for each test.
    All changes are rolled back after the test.
    """
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with TestingSessionLocal() as session:
        yield session

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


# ============================================================================
# TENANT AND ORGANIZATION FIXTURES
# ============================================================================

@pytest_asyncio.fixture
async def test_tenant(db_session: AsyncSession) -> Tenant:
    """Create a test tenant."""
    tenant = Tenant(
        name="Test Business",
        slug="test-business",
        domain="test.smartbiz.local",
        plan="premium",
        max_users=10,
        max_storage_gb=100,
    )
    db_session.add(tenant)
    await db_session.commit()
    await db_session.refresh(tenant)
    return tenant


@pytest_asyncio.fixture
async def test_organization(db_session: AsyncSession, test_tenant: Tenant) -> Organization:
    """Create a test organization."""
    org = Organization(
        tenant_id=test_tenant.id,
        name="Main Branch",
        code="MAIN-001",
        address="123 Test Street",
        currency="KES",
        timezone="Africa/Nairobi",
    )
    db_session.add(org)
    await db_session.commit()
    await db_session.refresh(org)
    return org


# ============================================================================
# USER FIXTURES
# ============================================================================

@pytest_asyncio.fixture
async def test_user(db_session: AsyncSession, test_tenant: Tenant) -> User:
    """Create a test user."""
    user = User(
        tenant_id=test_tenant.id,
        email="test@smartbiz.local",
        first_name="Test",
        last_name="User",
        password_hash="$2b$12$test_hashed_password",
        is_superuser=False,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def test_manager(db_session: AsyncSession, test_tenant: Tenant) -> User:
    """Create a test manager user."""
    user = User(
        tenant_id=test_tenant.id,
        email="manager@smartbiz.local",
        first_name="Test",
        last_name="Manager",
        password_hash="$2b$12$test_hashed_password",
        is_superuser=False,
        is_verified=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


# ============================================================================
# CASH ACCOUNT FIXTURES
# ============================================================================

@pytest_asyncio.fixture
async def test_cash_account(db_session: AsyncSession, test_tenant: Tenant) -> CashAccount:
    """Create a test cash account (cash box)."""
    account = CashAccount(
        tenant_id=test_tenant.id,
        name="Main Cash Box",
        account_type=AccountType.CASH_BOX,
        currency="KES",
        initial_balance=Decimal("1000.00"),
        current_balance=Decimal("1000.00"),
        is_active=True,
        is_default=True,
    )
    db_session.add(account)
    await db_session.commit()
    await db_session.refresh(account)
    return account


@pytest_asyncio.fixture
async def test_mpesa_account(db_session: AsyncSession, test_tenant: Tenant) -> CashAccount:
    """Create a test M-Pesa account."""
    account = CashAccount(
        tenant_id=test_tenant.id,
        name="M-Pesa Till",
        account_type=AccountType.MOBILE_MONEY,
        currency="KES",
        mobile_money_provider="M-Pesa",
        mobile_money_number="0712345678",
        initial_balance=Decimal("5000.00"),
        current_balance=Decimal("5000.00"),
        is_active=True,
        is_default=False,
    )
    db_session.add(account)
    await db_session.commit()
    await db_session.refresh(account)
    return account


@pytest_asyncio.fixture
async def test_bank_account(db_session: AsyncSession, test_tenant: Tenant) -> CashAccount:
    """Create a test bank account."""
    account = CashAccount(
        tenant_id=test_tenant.id,
        name="Business Bank Account",
        account_type=AccountType.BANK_ACCOUNT,
        currency="KES",
        bank_name="Equity Bank",
        bank_branch="Nairobi CBD",
        account_number="1234567890",
        initial_balance=Decimal("100000.00"),
        current_balance=Decimal("100000.00"),
        is_active=True,
        is_default=False,
    )
    db_session.add(account)
    await db_session.commit()
    await db_session.refresh(account)
    return account


# ============================================================================
# PRODUCT FIXTURES
# ============================================================================

@pytest_asyncio.fixture
async def test_product(db_session: AsyncSession, test_tenant: Tenant) -> Product:
    """Create a test product."""
    product = Product(
        tenant_id=test_tenant.id,
        name="Test Product",
        sku="TEST-001",
        barcode="1234567890128",
        custom_id="TP001",
        description="A product for testing",
        buying_price=Decimal("80.00"),
        selling_price=Decimal("100.00"),
        current_stock=100,
        alert_threshold=10,
        reorder_quantity=20,
        is_active=True,
    )
    db_session.add(product)
    await db_session.commit()
    await db_session.refresh(product)
    return product


@pytest_asyncio.fixture
async def test_products(db_session: AsyncSession, test_tenant: Tenant) -> list[Product]:
    """Create multiple test products."""
    products = []
    for i in range(3):
        product = Product(
            tenant_id=test_tenant.id,
            name=f"Test Product {i + 1}",
            sku=f"TEST-{i + 1:03d}",
            custom_id=f"TP{i + 1:03d}",
            description=f"Test product number {i + 1}",
            buying_price=Decimal(f"{(i + 1) * 50}.00"),
            selling_price=Decimal(f"{(i + 1) * 75}.00"),
            current_stock=50,
            alert_threshold=5,
            reorder_quantity=10,
            is_active=True,
        )
        db_session.add(product)
        products.append(product)

    await db_session.commit()
    for product in products:
        await db_session.refresh(product)
    return products


# ============================================================================
# CUSTOMER FIXTURES
# ============================================================================

@pytest_asyncio.fixture
async def test_customer(db_session: AsyncSession, test_tenant: Tenant) -> Customer:
    """Create a test customer."""
    customer = Customer(
        tenant_id=test_tenant.id,
        name="John Doe",
        code="CUST-001",
        phone_number="+254712345678",
        email="john@example.com",
        customer_type="walk-in",
        is_active=True,
    )
    db_session.add(customer)
    await db_session.commit()
    await db_session.refresh(customer)
    return customer


# ============================================================================
# SALE FIXTURES
# ============================================================================

@pytest_asyncio.fixture
async def test_sale(
    db_session: AsyncSession,
    test_tenant: Tenant,
    test_organization: Organization,
    test_user: User,
    test_product: Product,
) -> Sale:
    """Create a completed test sale."""
    sale = Sale(
        tenant_id=test_tenant.id,
        organization_id=test_organization.id,
        sale_number="SALE-2026-000001",
        customer_name="Walk-in Customer",
        subtotal=Decimal("100.00"),
        discount_percentage=Decimal("0"),
        discount_amount=Decimal("0"),
        tax_amount=Decimal("0"),
        total_amount=Decimal("100.00"),
        final_amount=Decimal("100.00"),
        payment_method=PaymentMethod.CASH,
        payment_status=PaymentStatus.PAID,
        status=SaleStatus.COMPLETED,
        cashier_id=test_user.id,
        cashier_name=test_user.full_name,
        sale_date=datetime.utcnow(),
    )
    db_session.add(sale)
    await db_session.flush()

    sale_item = SaleItem(
        sale_id=sale.id,
        product_id=test_product.id,
        product_name=test_product.name,
        product_sku=test_product.sku,
        quantity=1,
        unit_price=Decimal("100.00"),
        buying_price=Decimal("80.00"),
        discount_percentage=Decimal("0"),
        discount_amount=Decimal("0"),
        subtotal=Decimal("100.00"),
        total=Decimal("100.00"),
        stock_before=100,
        stock_after=99,
    )
    db_session.add(sale_item)

    await db_session.commit()
    await db_session.refresh(sale)
    return sale


# ============================================================================
# ASSERTION HELPERS
# ============================================================================

def assert_decimal_equal(actual: Decimal, expected: Decimal, tolerance: Decimal = Decimal("0.01")):
    """Assert two decimals are equal within tolerance."""
    diff = abs(actual - expected)
    assert diff <= tolerance, f"Expected {expected}, got {actual} (diff: {diff})"


def assert_balance_integrity(account: CashAccount, transactions: list[CashTransaction]):
    """
    Verify that account balance matches transaction history.
    This is a CRITICAL financial integrity check.
    """
    calculated_balance = account.initial_balance

    for txn in sorted(transactions, key=lambda t: t.transaction_date):
        if txn.transaction_type in [TransactionType.DEPOSIT, TransactionType.SALE_DEPOSIT, TransactionType.OWNER_DEPOSIT]:
            calculated_balance += txn.amount
        elif txn.transaction_type in [TransactionType.WITHDRAWAL, TransactionType.EXPENSE_PAYMENT,
                                       TransactionType.REFUND, TransactionType.SALE_CANCELLATION,
                                       TransactionType.OWNER_WITHDRAWAL]:
            calculated_balance -= txn.amount

    assert account.current_balance == calculated_balance, (
        f"Balance integrity violation! "
        f"Account balance: {account.current_balance}, "
        f"Calculated balance: {calculated_balance}"
    )


# ============================================================================
# TEST DATA BUILDERS
# ============================================================================

class SaleDataBuilder:
    """Builder for creating sale test data."""

    def __init__(self):
        self.customer_name = "Walk-in Customer"
        self.payment_method = PaymentMethod.CASH
        self.items = []
        self.discount_percentage = Decimal("0")
        self.subtotal = Decimal("0")

    def with_customer(self, name: str, phone: str = None) -> "SaleDataBuilder":
        self.customer_name = name
        self.customer_phone = phone
        return self

    def with_payment_method(self, method: PaymentMethod) -> "SaleDataBuilder":
        self.payment_method = method
        return self

    def add_item(self, product: Product, quantity: int = 1, unit_price: Decimal = None) -> "SaleDataBuilder":
        price = unit_price or product.selling_price
        self.items.append({
            "product_id": product.id,
            "product_name": product.name,
            "product_sku": product.sku,
            "quantity": quantity,
            "unit_price": price,
            "buying_price": product.buying_price,
            "stock_before": product.current_stock,
            "stock_after": product.current_stock - quantity,
            "subtotal": price * quantity,
            "discount_percentage": Decimal("0"),
            "discount_amount": Decimal("0"),
            "total": price * quantity,
        })
        self.subtotal += price * quantity
        return self

    def with_discount(self, percentage: Decimal) -> "SaleDataBuilder":
        self.discount_percentage = percentage
        return self

    def build(self) -> dict:
        discount_amount = self.subtotal * (self.discount_percentage / 100)
        total = self.subtotal - discount_amount

        return {
            "customer_name": self.customer_name,
            "payment_method": self.payment_method,
            "items": self.items,
            "subtotal": self.subtotal,
            "discount_percentage": self.discount_percentage,
            "discount_amount": discount_amount,
            "tax_amount": Decimal("0"),
            "total_amount": self.subtotal,
            "final_amount": total,
            "payment_status": PaymentStatus.PAID,
            "status": SaleStatus.COMPLETED,
        }


class ReconciliationDataBuilder:
    """Builder for creating reconciliation test data."""

    def __init__(self):
        self.account_id = None
        self.system_balance = Decimal("0")
        self.actual_count = Decimal("0")
        self.reconciliation_type = "daily"

    def for_account(self, account: CashAccount) -> "ReconciliationDataBuilder":
        self.account_id = account.id
        self.system_balance = account.current_balance
        return self

    def with_actual_count(self, actual: Decimal) -> "ReconciliationDataBuilder":
        self.actual_count = actual
        return self

    def with_variance(self, variance: Decimal) -> "ReconciliationDataBuilder":
        self.actual_count = self.system_balance + variance
        return self

    def build(self) -> dict:
        return {
            "account_id": self.account_id,
            "system_balance": self.system_balance,
            "actual_count": self.actual_count,
            "reconciliation_type": self.reconciliation_type,
            "reconciliation_date": datetime.utcnow(),
        }
