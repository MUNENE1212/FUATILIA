"""
Financial Pydantic Schemas
Request and response schemas for cash accounts and expenses
"""

from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, TYPE_CHECKING
from datetime import datetime, date
from decimal import Decimal

from app.modules.financial.models import AccountType, TransactionType, ExpenseCategory, ExpenseStatus


# ============================================================================
# CASH ACCOUNT SCHEMAS
# ============================================================================

class CashAccountBase(BaseModel):
    """Base cash account schema"""
    name: str = Field(..., min_length=1, max_length=100)
    account_type: AccountType
    account_number: Optional[str] = Field(None, max_length=100)
    custom_id: Optional[str] = Field(None, max_length=50)
    description: Optional[str] = None
    currency: str = Field(default="KES", min_length=3, max_length=3)
    initial_balance: Decimal = Field(default=0, ge=0, decimal_places=2)
    current_balance: Decimal = Field(default=0, ge=0, decimal_places=2)
    bank_name: Optional[str] = Field(None, max_length=100)
    bank_branch: Optional[str] = Field(None, max_length=100)
    swift_code: Optional[str] = Field(None, max_length=20)
    mobile_money_provider: Optional[str] = Field(None, max_length=50)
    mobile_money_number: Optional[str] = Field(None, max_length=50)
    mobile_money_account_name: Optional[str] = Field(None, max_length=255)
    is_active: bool = True
    is_default: bool = False
    daily_limit: Optional[Decimal] = Field(None, ge=0, decimal_places=2)
    requires_approval: bool = False
    custodian_id: Optional[int] = None
    notes: Optional[str] = None


class CashAccountCreate(CashAccountBase):
    """Schema for creating a cash account"""
    pass


class CashAccountUpdate(BaseModel):
    """Schema for updating a cash account"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    current_balance: Optional[Decimal] = Field(None, ge=0, decimal_places=2)
    bank_name: Optional[str] = Field(None, max_length=100)
    bank_branch: Optional[str] = Field(None, max_length=100)
    swift_code: Optional[str] = Field(None, max_length=20)
    mobile_money_number: Optional[str] = Field(None, max_length=50)
    is_active: Optional[bool] = None
    is_default: Optional[bool] = None
    daily_limit: Optional[Decimal] = Field(None, ge=0, decimal_places=2)
    requires_approval: Optional[bool] = None
    custodian_id: Optional[int] = None
    notes: Optional[str] = None


class CashAccountResponse(CashAccountBase):
    """Schema for cash account response"""
    id: int
    tenant_id: int
    created_at: datetime
    updated_at: datetime
    created_by: Optional[int] = None
    updated_by: Optional[int] = None

    # Computed property
    account_type_display: str = ""

    model_config = ConfigDict(from_attributes=True)


class CashAccountListResponse(BaseModel):
    """Schema for paginated cash account list"""
    items: List[CashAccountResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# ============================================================================
# CASH TRANSACTION SCHEMAS
# ============================================================================

class CashTransactionBase(BaseModel):
    """Base cash transaction schema"""
    account_id: int
    transaction_number: Optional[str] = Field(None, max_length=50)
    reference_number: Optional[str] = Field(None, max_length=100)
    transaction_type: TransactionType
    amount: Decimal = Field(..., gt=0, decimal_places=2)
    balance_before: Decimal = Field(..., decimal_places=2)
    balance_after: Decimal = Field(..., decimal_places=2)
    related_sale_id: Optional[int] = None
    related_expense_id: Optional[int] = None
    transfer_to_account_id: Optional[int] = None
    description: str = Field(..., min_length=1, max_length=500)
    notes: Optional[str] = None
    transaction_date: Optional[datetime] = None
    receipt_url: Optional[str] = None
    metadata: Optional[str] = None


class CashTransactionCreate(CashTransactionBase):
    """Schema for creating a transaction"""
    pass


class CashTransactionResponse(CashTransactionBase):
    """Schema for transaction response"""
    id: int
    created_at: datetime
    recorded_by: int

    # Relationships - removed circular references
    account: CashAccountResponse = None
    # related_sale: Optional["SaleResponse"] = None
    related_expense: Optional["ExpenseResponse"] = None

    model_config = ConfigDict(from_attributes=True)


class CashTransactionListResponse(BaseModel):
    """Schema for paginated transaction list"""
    items: List[CashTransactionResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# ============================================================================
# EXPENSE SCHEMAS
# ============================================================================

class ExpenseBase(BaseModel):
    """Base expense schema"""
    expense_number: Optional[str] = Field(None, max_length=50)
    receipt_number: Optional[str] = Field(None, max_length=100)
    custom_id: Optional[str] = Field(None, max_length=50)
    description: str = Field(..., min_length=1)
    category: ExpenseCategory
    amount: Decimal = Field(..., gt=0, decimal_places=2)
    vendor: Optional[str] = Field(None, max_length=255)
    vendor_phone: Optional[str] = Field(None, max_length=50)
    vendor_email: Optional[str] = None
    payment_method: Optional[str] = Field(None, max_length=50)
    payment_status: ExpenseStatus = ExpenseStatus.PENDING
    paid_amount: Decimal = Field(default=0, ge=0, decimal_places=2)
    balance_due: Decimal = Field(default=0, ge=0, decimal_places=2)
    paid_from_account_id: Optional[int] = None
    expense_date: Optional[datetime] = None
    due_date: Optional[datetime] = None
    notes: Optional[str] = None
    internal_notes: Optional[str] = None
    receipt_url: Optional[str] = None
    attachments: Optional[str] = None  # JSON string
    metadata: Optional[str] = None


class ExpenseCreate(ExpenseBase):
    """Schema for creating an expense"""
    pass


class ExpenseUpdate(BaseModel):
    """Schema for updating an expense"""
    description: Optional[str] = Field(None, min_length=1)
    category: Optional[ExpenseCategory] = None
    amount: Optional[Decimal] = Field(None, gt=0, decimal_places=2)
    vendor: Optional[str] = Field(None, max_length=255)
    payment_status: Optional[ExpenseStatus] = None
    paid_amount: Optional[Decimal] = Field(None, ge=0, decimal_places=2)
    paid_from_account_id: Optional[int] = None
    due_date: Optional[datetime] = None
    notes: Optional[str] = None
    internal_notes: Optional[str] = None
    receipt_url: Optional[str] = None


class ExpenseResponse(ExpenseBase):
    """Schema for expense response"""
    id: int
    tenant_id: int
    organization_id: int
    created_at: datetime
    updated_at: datetime
    recorded_by: int
    approved_by: Optional[int] = None

    # Computed properties
    is_fully_paid: bool = False
    payment_percentage: float = 0.0

    # Relationships - removed circular references
    paid_from_account: Optional[CashAccountResponse] = None
    transactions: List[CashTransactionResponse] = []
    # recorder: Optional["UserResponse"] = None
    # approver: Optional["UserResponse"] = None

    model_config = ConfigDict(from_attributes=True)


class ExpenseListResponse(BaseModel):
    """Schema for paginated expense list"""
    items: List[ExpenseResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


# ============================================================================
# MONEY TRANSFER SCHEMAS
# ============================================================================

class MoneyTransferCreate(BaseModel):
    """Schema for transferring money between accounts"""
    from_account_id: int
    to_account_id: int
    amount: Decimal = Field(..., gt=0, decimal_places=2)
    description: str = Field(..., min_length=1, max_length=500)
    reference_number: Optional[str] = Field(None, max_length=100)
    transaction_date: Optional[datetime] = None
    notes: Optional[str] = None


class MoneyTransferResponse(BaseModel):
    """Response after money transfer"""
    transfer_id: int
    from_transaction_id: int
    to_transaction_id: int
    amount: Decimal
    from_account_balance: Decimal
    to_account_balance: Decimal
    message: str


# ============================================================================
# ACCOUNT BALANCE SCHEMAS
# ============================================================================

class AccountBalanceResponse(BaseModel):
    """Schema for account balance summary"""
    account_id: int
    account_name: str
    account_type: AccountType
    current_balance: Decimal
    currency: str
    total_deposits: Decimal
    total_withdrawals: Decimal
    net_change: Decimal
    transaction_count: int


class CashSummaryResponse(BaseModel):
    """Schema for cash summary across all accounts"""
    total_cash: Decimal
    total_bank: Decimal
    total_mobile_money: Decimal
    grand_total: Decimal
    currency: str
    accounts: List[AccountBalanceResponse]


# ============================================================================
# RECONCILIATION SCHEMAS
# ============================================================================

class CashReconciliationCreate(BaseModel):
    """Schema for creating reconciliation"""
    account_id: int
    reconciliation_date: datetime
    reconciliation_type: str = "daily"
    system_balance: Decimal
    actual_count: Decimal
    notes: Optional[str] = None


class CashReconciliationResponse(BaseModel):
    """Schema for reconciliation response"""
    id: int
    account_id: int
    reconciliation_date: datetime
    reconciliation_type: str
    system_balance: Decimal
    actual_count: Decimal
    variance: Decimal
    variance_percentage: Decimal
    status: str
    notes: Optional[str]
    discrepancy_explanation: Optional[str]
    verified_by: Optional[int]
    verified_at: Optional[datetime]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class BalanceVerificationRequest(BaseModel):
    """Schema for balance verification"""
    account_id: int
    as_of_date: datetime


class BalanceVerificationResponse(BaseModel):
    """Schema for balance verification"""
    account_id: int
    account_name: str
    system_balance: Decimal
    calculated_balance: Decimal
    last_transaction_date: Optional[datetime]
    total_transactions: int
    is_balanced: bool
    breakdown: dict


# ============================================================================
# AUDIT LOG SCHEMAS
# ============================================================================

class FinancialAuditLogResponse(BaseModel):
    """Schema for audit log response"""
    id: int
    event_type: str
    amount: Optional[Decimal]
    currency: str
    related_sale_id: Optional[int]
    related_expense_id: Optional[int]
    related_transaction_id: Optional[int]
    related_account_id: Optional[int]
    user_id: Optional[int]
    user_name: Optional[str]
    terminal_id: Optional[str]
    event_date: datetime
    description: Optional[str]
    event_metadata: Optional[dict]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# SHIFT HANDOVER SCHEMAS
# ============================================================================

class ShiftHandoverCreate(BaseModel):
    """Schema for creating shift handover"""
    account_id: int
    shift_date: date
    shift_type: str = "morning"
    from_user_id: int
    to_user_id: int
    expected_float: Decimal
    actual_counted: Decimal
    sales_total: Decimal
    terminal_id: Optional[str] = None
    notes: Optional[str] = None


class ShiftHandoverResponse(BaseModel):
    """Schema for shift handover response"""
    id: int
    account_id: int
    shift_date: date
    shift_type: str
    from_user_id: Optional[int]
    from_user_name: Optional[str]
    to_user_id: Optional[int]
    to_user_name: Optional[str]
    expected_float: Optional[Decimal]
    actual_float: Optional[Decimal]
    sales_total: Optional[Decimal]
    expected_total: Optional[Decimal]
    actual_counted: Optional[Decimal]
    variance: Optional[Decimal]
    status: str
    notes: Optional[str]
    shift_start: Optional[datetime]
    shift_end: Optional[datetime]
    handed_over_at: Optional[datetime]
    accepted_at: Optional[datetime]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

