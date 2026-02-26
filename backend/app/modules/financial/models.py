"""
Financial Management Models
Cash accounts and expense tracking with multi-tenancy
"""

from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey, Integer, Numeric, Enum as SQLEnum, BigInteger, Date, JSON, Float
from sqlalchemy.orm import relationship
from datetime import datetime, date
import enum

from app.shared.base_model import BaseModel
from app.shared.database import Base


class AccountType(str, enum.Enum):
    """Cash account types"""
    CASH_BOX = "cash_box"  # Physical cash drawer/box
    BANK_ACCOUNT = "bank_account"  # Bank account
    MOBILE_MONEY = "mobile_money"  # M-Pesa, etc.
    PETTY_CASH = "petty_cash"  # Small cash fund
    SAVINGS = "savings"  # Savings account


class TransactionType(str, enum.Enum):
    """Cash transaction types"""
    DEPOSIT = "deposit"  # Money in
    WITHDRAWAL = "withdrawal"  # Money out
    TRANSFER = "transfer"  # Between accounts
    SALE_DEPOSIT = "sale_deposit"  # From sales
    EXPENSE_PAYMENT = "expense_payment"  # For expenses
    REFUND = "refund"  # Money returned
    SALE_CANCELLATION = "sale_cancellation"  # Sale cancelled
    OWNER_WITHDRAWAL = "owner_withdrawal"  # Owner taking money out
    OWNER_DEPOSIT = "owner_deposit"  # Owner putting money in


class ExpenseCategory(str, enum.Enum):
    """Expense categories"""
    RENT = "rent"
    UTILITIES = "utilities"
    SALARIES = "salaries"
    SUPPLIES = "supplies"
    MARKETING = "marketing"
    TRANSPORT = "transport"
    MAINTENANCE = "maintenance"
    INSURANCE = "insurance"
    TAXES = "taxes"
    OTHER = "other"


class ExpenseStatus(str, enum.Enum):
    """Expense payment status"""
    PENDING = "pending"
    PAID = "paid"
    PARTIALLY_PAID = "partially_paid"
    CANCELLED = "cancelled"


class CashAccount(Base, BaseModel):
    """
    Cash account model
    Represents different money holding accounts (cash box, bank, M-Pesa, etc.)
    """

    __tablename__ = "cash_accounts"

    # Multi-tenancy
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)

    # Account Details
    name = Column(String(100), nullable=False, index=True)
    account_type = Column(SQLEnum(AccountType), nullable=False, default=AccountType.CASH_BOX)
    account_number = Column(String(100), nullable=True)  # Bank account number
    custom_id = Column(String(50), nullable=True)  # Legacy ID from v1

    # Description and Notes
    description = Column(Text, nullable=True)

    # Financial Details
    currency = Column(String(3), nullable=False, default="KES")  # ISO 4217 currency code
    initial_balance = Column(Numeric(12, 2), nullable=False, default=0)
    current_balance = Column(Numeric(12, 2), nullable=False, default=0)

    # Bank Details (if applicable)
    bank_name = Column(String(100), nullable=True)
    bank_branch = Column(String(100), nullable=True)
    swift_code = Column(String(20), nullable=True)

    # Mobile Money Details (if applicable)
    mobile_money_provider = Column(String(50), nullable=True)  # e.g., "M-Pesa", "Airtel Money"
    mobile_money_number = Column(String(50), nullable=True)
    mobile_money_account_name = Column(String(255), nullable=True)

    # Account Status
    is_active = Column(Boolean, default=True, nullable=False)
    is_default = Column(Boolean, default=False, nullable=False)  # Default account for deposits

    # Account Limits
    daily_limit = Column(Numeric(12, 2), nullable=True)  # Maximum transaction amount per day
    requires_approval = Column(Boolean, default=False, nullable=False)  # Requires approval for withdrawals

    # Staff Assignment
    custodian_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Person responsible for account

    # Notes
    notes = Column(Text, nullable=True)

    # Audit
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    updated_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    # Relationships
    custodian = relationship("User", foreign_keys=[custodian_id])
    transactions = relationship("CashTransaction", foreign_keys="CashTransaction.account_id", back_populates="account", cascade="all, delete-orphan")

    @property
    def account_type_display(self) -> str:
        """Get human-readable account type"""
        return self.account_type.value.replace("_", " ").title()

    def __repr__(self):
        return f"<CashAccount(id={self.id}, name='{self.name}', type={self.account_type}, balance={self.current_balance})>"


class CashTransaction(Base, BaseModel):
    """
    Cash transaction model
    Records all money movements in and out of accounts
    """

    __tablename__ = "cash_transactions"

    # Foreign Keys
    account_id = Column(Integer, ForeignKey("cash_accounts.id"), nullable=False, index=True)

    # Transaction Reference
    transaction_number = Column(String(50), unique=True, nullable=False, index=True)  # e.g., "TXN-2025-001234"
    reference_number = Column(String(100), nullable=True)  # Check number, receipt number, etc.

    # Transaction Details
    transaction_type = Column(SQLEnum(TransactionType), nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    balance_before = Column(Numeric(12, 2), nullable=False)
    balance_after = Column(Numeric(12, 2), nullable=False)

    # Related Records
    related_sale_id = Column(Integer, ForeignKey("sales.id"), nullable=True)
    related_expense_id = Column(Integer, ForeignKey("expenses.id"), nullable=True)
    transfer_to_account_id = Column(Integer, ForeignKey("cash_accounts.id"), nullable=True)  # For transfers

    # Description
    description = Column(Text, nullable=False)
    notes = Column(Text, nullable=True)

    # Transaction Date
    transaction_date = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)

    # Staff Information
    recorded_by = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Attachments (receipts, invoices)
    receipt_url = Column(String(500), nullable=True)

    # Metadata
    extended_extended_metadata = Column(Text, nullable=True)  # JSON for extensible attributes

    # Relationships
    account = relationship("CashAccount", foreign_keys=[account_id])
    related_sale = relationship("Sale", foreign_keys=[related_sale_id])
    related_expense = relationship("Expense", foreign_keys=[related_expense_id])
    recorder = relationship("User", foreign_keys=[recorded_by])

    def __repr__(self):
        return f"<CashTransaction(id={self.id}, type={self.transaction_type}, amount={self.amount})>"


class Expense(Base, BaseModel):
    """
    Expense model
    Tracks business expenses with payment tracking
    """

    __tablename__ = "expenses"

    # Multi-tenancy
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False, index=True)

    # Expense Reference
    expense_number = Column(String(50), unique=True, nullable=False, index=True)  # e.g., "EXP-2025-001234"
    receipt_number = Column(String(100), nullable=True, index=True)  # Vendor receipt/invoice number
    custom_id = Column(String(50), nullable=True)  # Legacy ID from v1

    # Expense Details
    description = Column(Text, nullable=False)
    category = Column(SQLEnum(ExpenseCategory), nullable=False, default=ExpenseCategory.OTHER)
    amount = Column(Numeric(12, 2), nullable=False)

    # Vendor Information
    vendor = Column(String(255), nullable=True)  # Vendor/supplier name
    vendor_phone = Column(String(50), nullable=True)
    vendor_email = Column(String(255), nullable=True)

    # Payment Information
    payment_method = Column(String(50), nullable=True)  # cash, bank_transfer, mobile_money
    payment_status = Column(SQLEnum(ExpenseStatus), nullable=False, default=ExpenseStatus.PENDING)
    paid_amount = Column(Numeric(12, 2), nullable=False, default=0)
    balance_due = Column(Numeric(12, 2), nullable=False, default=0)

    # Account used for payment
    paid_from_account_id = Column(Integer, ForeignKey("cash_accounts.id"), nullable=True)

    # Expense Dates
    expense_date = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    due_date = Column(DateTime, nullable=True)  # When payment is due

    # Staff Information
    recorded_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    approved_by = Column(Integer, ForeignKey("users.id"), nullable=True)

    # Supporting Documents
    receipt_url = Column(String(500), nullable=True)  # Uploaded receipt/image
    attachments = Column(Text, nullable=True)  # JSON array of attachment URLs

    # Notes
    notes = Column(Text, nullable=True)
    internal_notes = Column(Text, nullable=True)  # Only visible to staff

    # Metadata
    extended_extended_metadata = Column(Text, nullable=True)  # JSON for extensible attributes

    # Relationships
    paid_from_account = relationship("CashAccount", foreign_keys=[paid_from_account_id])
    transactions = relationship("CashTransaction", foreign_keys=[CashTransaction.related_expense_id])
    recorder = relationship("User", foreign_keys=[recorded_by])
    approver = relationship("User", foreign_keys=[approved_by])

    @property
    def is_fully_paid(self) -> bool:
        """Check if expense is fully paid"""
        return self.payment_status == ExpenseStatus.PAID

    @property
    def payment_percentage(self) -> float:
        """Calculate payment percentage"""
        if self.amount and self.amount > 0:
            return (self.paid_amount / self.amount) * 100
        return 0.0

    def __repr__(self):
        return f"<Expense(id={self.id}, description='{self.description[:30]}...', amount={self.amount})>"


class CashReconciliation(Base, BaseModel):
    """Daily cash reconciliation records"""
    __tablename__ = "cash_reconciliations"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)

    # Account info
    account_id = Column(Integer, ForeignKey("cash_accounts.id"), nullable=False, index=True)
    account = relationship("CashAccount", backref="reconciliations")

    # Reconciliation details
    reconciliation_date = Column(DateTime, nullable=False, index=True)
    reconciliation_type = Column(String(50))  # daily, shift, period

    # Amounts
    system_balance = Column(Numeric(15, 2), nullable=False)  # What system says
    actual_count = Column(Numeric(15, 2), nullable=False)    # What was counted
    variance = Column(Numeric(15, 2), default=0)             # Difference
    variance_percentage = Column(Numeric(5, 2), default=0)   # % variance

    # Status
    status = Column(String(50), default="pending")  # pending, verified, discrepancy_found
    verified_by = Column(Integer, ForeignKey("users.id"))
    verified_at = Column(DateTime)

    # Notes
    notes = Column(Text)
    discrepancy_explanation = Column(Text)

    # Audit
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    def __repr__(self):
        return f"<CashReconciliation(date={self.reconciliation_date}, variance={self.variance})>"


class FinancialAuditLog(Base, BaseModel):
    """Unified audit log for all money movements"""
    __tablename__ = "financial_audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)

    # What happened
    event_type = Column(String(100), nullable=False, index=True)
    # sale, refund, expense, transfer, reconciliation, etc.

    # Money details
    amount = Column(Numeric(15, 2))
    currency = Column(String(10), default="KES")

    # Related entities
    related_sale_id = Column(Integer, ForeignKey("sales.id"))
    related_expense_id = Column(Integer, ForeignKey("expenses.id"))
    related_transaction_id = Column(Integer, ForeignKey("cash_transactions.id"))
    related_account_id = Column(Integer, ForeignKey("cash_accounts.id"))

    # Who, when, where
    user_id = Column(Integer, ForeignKey("users.id"))
    user_name = Column(String(255))
    terminal_id = Column(String(100))
    ip_address = Column(String(50))

    # Event details
    event_date = Column(DateTime, nullable=False, index=True)
    description = Column(Text)
    event_metadata = Column(JSON)  # Store additional context

    # Audit
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    def __repr__(self):
        return f"<FinancialAuditLog(event={self.event_type}, amount={self.amount})>"


class ShiftHandover(Base, BaseModel):
    """Shift handover records"""
    __tablename__ = "shift_handovers"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)

    # Account info
    account_id = Column(Integer, ForeignKey("cash_accounts.id"), nullable=False)

    # Shift details
    shift_date = Column(Date, nullable=False, index=True)
    shift_type = Column(String(50))  # morning, afternoon, night
    terminal_id = Column(String(100))

    # People
    from_user_id = Column(Integer, ForeignKey("users.id"))
    from_user_name = Column(String(255))
    to_user_id = Column(Integer, ForeignKey("users.id"))
    to_user_name = Column(String(255))

    # Money
    expected_float = Column(Numeric(15, 2))  # Starting float
    actual_float = Column(Numeric(15, 2))    # Actual handed over
    sales_total = Column(Numeric(15, 2))     # Total sales during shift
    expected_total = Column(Numeric(15, 2))  # Should be in drawer
    actual_counted = Column(Numeric(15, 2))  # Actually counted
    variance = Column(Numeric(15, 2), default=0)

    # Status
    status = Column(String(50), default="pending")  # pending, accepted, disputed
    notes = Column(Text)

    # Timestamps
    shift_start = Column(DateTime)
    shift_end = Column(DateTime)
    handed_over_at = Column(DateTime)
    accepted_at = Column(DateTime)

    # Audit
    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<ShiftHandover(date={self.shift_date}, variance={self.variance})>"

