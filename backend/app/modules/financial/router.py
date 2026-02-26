"""
Financial API Router
RESTful endpoints for cash accounts, transactions, and expenses
"""

from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.database import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.financial.schemas import (
    CashAccountCreate, CashAccountUpdate, CashAccountResponse, CashAccountListResponse,
    CashTransactionResponse, CashTransactionListResponse,
    ExpenseCreate, ExpenseUpdate, ExpenseResponse, ExpenseListResponse,
    MoneyTransferCreate, MoneyTransferResponse,
    CashSummaryResponse,
    CashReconciliationCreate, CashReconciliationResponse,
    BalanceVerificationRequest, BalanceVerificationResponse,
    FinancialAuditLogResponse,
    ShiftHandoverCreate, ShiftHandoverResponse
)
from app.modules.financial.service import (
    CashAccountService, CashTransactionService,
    ExpenseService, MoneyTransferService,
    CashReconciliationService, FinancialAuditService,
    OwnerTransactionService, ShiftHandoverService
)
from app.core.logger import get_logger

router = APIRouter()
logger = get_logger(__name__)


# ============================================================================
# CASH ACCOUNT ENDPOINTS
# ============================================================================

@router.post("/accounts", response_model=CashAccountResponse, status_code=201)
async def create_cash_account(
    account_data: CashAccountCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new cash account"""
    logger.info("create_cash_account_endpoint", user_id=current_user.id)

    account = await CashAccountService.create(
        db=db,
        account_data=account_data,
        tenant_id=current_user.tenant_id,
        created_by=current_user.id
    )

    return account


@router.get("/accounts/{account_id}", response_model=CashAccountResponse)
async def get_cash_account(
    account_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get cash account by ID"""
    account = await CashAccountService.get_by_id(
        db=db,
        account_id=account_id,
        tenant_id=current_user.tenant_id
    )

    if not account:
        raise HTTPException(status_code=404, detail="Cash account not found")

    return account


@router.get("/accounts", response_model=CashAccountListResponse)
async def list_cash_accounts(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    search: Optional[str] = None,
    account_type: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List cash accounts with filtering and pagination"""
    accounts, total = await CashAccountService.list(
        db=db,
        tenant_id=current_user.tenant_id,
        skip=skip,
        limit=limit,
        search=search,
        account_type=account_type,
        is_active=is_active
    )

    total_pages = (total + limit - 1) // limit

    return CashAccountListResponse(
        items=accounts,
        total=total,
        page=skip // limit + 1,
        page_size=limit,
        total_pages=total_pages
    )


@router.patch("/accounts/{account_id}", response_model=CashAccountResponse)
async def update_cash_account(
    account_id: int,
    account_data: CashAccountUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update cash account"""
    account = await CashAccountService.update(
        db=db,
        account_id=account_id,
        account_data=account_data,
        tenant_id=current_user.tenant_id,
        updated_by=current_user.id
    )

    if not account:
        raise HTTPException(status_code=404, detail="Cash account not found")

    return account


@router.delete("/accounts/{account_id}", status_code=204)
async def delete_cash_account(
    account_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete cash account (soft delete)"""
    success = await CashAccountService.delete(
        db=db,
        account_id=account_id,
        tenant_id=current_user.tenant_id
    )

    if not success:
        raise HTTPException(status_code=404, detail="Cash account not found")

    return None


# ============================================================================
# CASH TRANSACTION ENDPOINTS
# ============================================================================

@router.get("/transactions", response_model=CashTransactionListResponse)
async def list_transactions(
    account_id: Optional[int] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    transaction_type: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List cash transactions with filtering and pagination"""
    transactions, total = await CashTransactionService.list(
        db=db,
        account_id=account_id,
        skip=skip,
        limit=limit,
        transaction_type=transaction_type,
        start_date=start_date,
        end_date=end_date
    )

    total_pages = (total + limit - 1) // limit

    return CashTransactionListResponse(
        items=transactions,
        total=total,
        page=skip // limit + 1,
        page_size=limit,
        total_pages=total_pages
    )


@router.get("/transactions/{transaction_id}", response_model=CashTransactionResponse)
async def get_transaction(
    transaction_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get transaction by ID"""
    transaction = await CashTransactionService.get_by_id(
        db=db,
        transaction_id=transaction_id
    )

    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")

    return transaction


# ============================================================================
# EXPENSE ENDPOINTS
# ============================================================================

@router.post("/expenses", response_model=ExpenseResponse, status_code=201)
async def create_expense(
    expense_data: ExpenseCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new expense"""
    logger.info("create_expense_endpoint", user_id=current_user.id)

    expense = await ExpenseService.create(
        db=db,
        expense_data=expense_data,
        tenant_id=current_user.tenant_id,
        organization_id=current_user.organization_id,
        recorded_by=current_user.id
    )

    return expense


@router.get("/expenses/{expense_id}", response_model=ExpenseResponse)
async def get_expense(
    expense_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get expense by ID"""
    expense = await ExpenseService.get_by_id(
        db=db,
        expense_id=expense_id,
        tenant_id=current_user.tenant_id
    )

    if not expense:
        raise HTTPException(status_code=404, detail="Expense not found")

    return expense


@router.get("/expenses", response_model=ExpenseListResponse)
async def list_expenses(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    search: Optional[str] = None,
    category: Optional[str] = None,
    payment_status: Optional[str] = None,
    vendor: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List expenses with filtering and pagination"""
    expenses, total = await ExpenseService.list(
        db=db,
        tenant_id=current_user.tenant_id,
        skip=skip,
        limit=limit,
        search=search,
        category=category,
        payment_status=payment_status,
        vendor=vendor,
        start_date=start_date,
        end_date=end_date
    )

    total_pages = (total + limit - 1) // limit

    return ExpenseListResponse(
        items=expenses,
        total=total,
        page=skip // limit + 1,
        page_size=limit,
        total_pages=total_pages
    )


@router.patch("/expenses/{expense_id}", response_model=ExpenseResponse)
async def update_expense(
    expense_id: int,
    expense_data: ExpenseUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update expense"""
    expense = await ExpenseService.update(
        db=db,
        expense_id=expense_id,
        expense_data=expense_data,
        tenant_id=current_user.tenant_id,
        updated_by=current_user.id
    )

    if not expense:
        raise HTTPException(status_code=404, detail="Expense not found")

    return expense


@router.post("/expenses/{expense_id}/pay", response_model=ExpenseResponse)
async def record_expense_payment(
    expense_id: int,
    amount: float = Query(..., gt=0),
    from_account_id: int = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Record payment for an expense"""
    logger.info("record_expense_payment_endpoint", expense_id=expense_id, amount=amount)

    try:
        from decimal import Decimal
        expense = await ExpenseService.record_payment(
            db=db,
            expense_id=expense_id,
            amount=Decimal(str(amount)),
            from_account_id=from_account_id,
            tenant_id=current_user.tenant_id,
            recorded_by=current_user.id
        )

        if not expense:
            raise HTTPException(status_code=404, detail="Expense not found")

        return expense
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================================
# MONEY TRANSFER ENDPOINTS
# ============================================================================

@router.post("/transfers", response_model=MoneyTransferResponse, status_code=201)
async def transfer_money(
    transfer_data: MoneyTransferCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Transfer money between accounts"""
    logger.info("transfer_money_endpoint", user_id=current_user.id)

    try:
        withdrawal, deposit = await MoneyTransferService.transfer(
            db=db,
            transfer_data=transfer_data,
            recorded_by=current_user.id
        )

        return MoneyTransferResponse(
            transfer_id=withdrawal.id,
            from_transaction_id=withdrawal.id,
            to_transaction_id=deposit.id,
            amount=transfer_data.amount,
            from_account_balance=withdrawal.balance_after,
            to_account_balance=deposit.balance_after,
            message="Transfer completed successfully"
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================================
# SUMMARY ENDPOINTS
# ============================================================================

@router.get("/summary", response_model=CashSummaryResponse)
async def get_cash_summary(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get cash summary across all accounts"""
    from decimal import Decimal

    accounts, _ = await CashAccountService.list(
        db=db,
        tenant_id=current_user.tenant_id,
        skip=0,
        limit=1000
    )

    # Calculate totals by account type
    total_cash = Decimal('0')
    total_bank = Decimal('0')
    total_mobile_money = Decimal('0')

    account_balances = []
    for account in accounts:
        if account.account_type == "cash_box":
            total_cash += account.current_balance
        elif account.account_type == "bank_account":
            total_bank += account.current_balance
        elif account.account_type == "mobile_money":
            total_mobile_money += account.current_balance

        account_balances.append({
            "account_id": account.id,
            "account_name": account.name,
            "account_type": account.account_type,
            "current_balance": account.current_balance,
            "currency": account.currency,
            "total_deposits": Decimal('0'),  # Would need aggregation
            "total_withdrawals": Decimal('0'),  # Would need aggregation
            "net_change": Decimal('0'),
            "transaction_count": 0  # Would need aggregation
        })

    grand_total = total_cash + total_bank + total_mobile_money

    return CashSummaryResponse(
        total_cash=total_cash,
        total_bank=total_bank,
        total_mobile_money=total_mobile_money,
        grand_total=grand_total,
        currency="KES",
        accounts=account_balances
    )


# ============================================================================
# RECONCILIATION ENDPOINTS
# ============================================================================

@router.post("/reconcile", response_model=CashReconciliationResponse, status_code=201)
async def create_reconciliation(
    rec_data: CashReconciliationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a reconciliation record"""
    logger.info("create_reconciliation_endpoint", user_id=current_user.id)

    reconciliation = await CashReconciliationService.create_reconciliation(
        db=db,
        rec_data=rec_data,
        tenant_id=current_user.tenant_id,
        organization_id=current_user.organization_id,
        created_by=current_user.id
    )

    return reconciliation


@router.post("/verify-balance", response_model=BalanceVerificationResponse)
async def verify_balance(
    request: BalanceVerificationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Verify account balance by recalculating from transactions"""
    logger.info("verify_balance_endpoint", account_id=request.account_id)

    try:
        verification = await CashReconciliationService.verify_balance(
            db=db,
            account_id=request.account_id,
            as_of_date=request.as_of_date,
            tenant_id=current_user.tenant_id
        )
        return verification
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/reconciliations")
async def list_reconciliations(
    account_id: Optional[int] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    status: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List reconciliation records"""
    from sqlalchemy import select, and_, func as sql_func
    from app.modules.financial.models import CashReconciliation

    conditions = [CashReconciliation.tenant_id == current_user.tenant_id]

    if account_id:
        conditions.append(CashReconciliation.account_id == account_id)
    if start_date:
        conditions.append(CashReconciliation.reconciliation_date >= start_date)
    if end_date:
        conditions.append(CashReconciliation.reconciliation_date <= end_date)
    if status:
        conditions.append(CashReconciliation.status == status)

    count_query = select(sql_func.count()).where(and_(*conditions))
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    query = (
        select(CashReconciliation)
        .where(and_(*conditions))
        .order_by(CashReconciliation.reconciliation_date.desc())
        .offset(skip)
        .limit(limit)
    )

    result = await db.execute(query)
    reconciliations = result.scalars().all()

    return {"total": total, "items": list(reconciliations)}


# ============================================================================
# AUDIT TRAIL ENDPOINTS
# ============================================================================

@router.get("/audit-trail")
async def get_audit_trail(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    event_type: Optional[str] = None,
    account_id: Optional[int] = None,
    user_id: Optional[int] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get unified audit trail"""
    logs, total = await FinancialAuditService.get_audit_trail(
        db=db,
        tenant_id=current_user.tenant_id,
        start_date=start_date,
        end_date=end_date,
        event_type=event_type,
        account_id=account_id,
        user_id=user_id,
        skip=skip,
        limit=limit
    )

    return {
        "total": total,
        "items": logs,
        "filters": {
            "start_date": start_date,
            "end_date": end_date,
            "event_type": event_type,
            "account_id": account_id,
            "user_id": user_id
        }
    }


# ============================================================================
# OWNER TRANSACTION ENDPOINTS
# ============================================================================

@router.post("/owner/withdrawal", response_model=CashTransactionResponse, status_code=201)
async def owner_withdrawal(
    account_id: int = Query(...),
    amount: float = Query(..., gt=0),
    reason: str = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Record owner withdrawal"""
    logger.info("owner_withdrawal_endpoint", user_id=current_user.id, amount=amount)

    try:
        from decimal import Decimal
        transaction = await OwnerTransactionService.owner_withdrawal(
            db=db,
            account_id=account_id,
            amount=Decimal(str(amount)),
            reason=reason,
            tenant_id=current_user.tenant_id,
            user_id=current_user.id
        )
        return transaction
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/owner/deposit", response_model=CashTransactionResponse, status_code=201)
async def owner_deposit(
    account_id: int = Query(...),
    amount: float = Query(..., gt=0),
    reason: str = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Record owner deposit/investment"""
    logger.info("owner_deposit_endpoint", user_id=current_user.id, amount=amount)

    try:
        from decimal import Decimal
        transaction = await OwnerTransactionService.owner_deposit(
            db=db,
            account_id=account_id,
            amount=Decimal(str(amount)),
            reason=reason,
            tenant_id=current_user.tenant_id,
            user_id=current_user.id
        )
        return transaction
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ============================================================================
# SHIFT HANDOVER ENDPOINTS
# ============================================================================

@router.post("/shift-handover", response_model=ShiftHandoverResponse, status_code=201)
async def create_shift_handover(
    handover_data: ShiftHandoverCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create shift handover record"""
    logger.info("create_shift_handover_endpoint", user_id=current_user.id)

    handover = await ShiftHandoverService.create_handover(
        db=db,
        account_id=handover_data.account_id,
        shift_date=handover_data.shift_date,
        shift_type=handover_data.shift_type,
        from_user_id=handover_data.from_user_id,
        to_user_id=handover_data.to_user_id,
        expected_float=handover_data.expected_float,
        actual_counted=handover_data.actual_counted,
        sales_total=handover_data.sales_total,
        tenant_id=current_user.tenant_id,
        organization_id=current_user.organization_id,
        terminal_id=handover_data.terminal_id,
        notes=handover_data.notes
    )

    return handover


# ============================================================================
# VARIANCE REPORTING ENDPOINTS
# ============================================================================

@router.get("/reports/variance")
async def variance_report(
    account_id: int = Query(...),
    start_date: datetime = Query(...),
    end_date: datetime = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Generate variance report for a period"""
    logger.info("variance_report_endpoint", account_id=account_id)

    from sqlalchemy import select, and_
    from app.modules.financial.models import CashReconciliation

    # Get reconciliations for period
    query = (
        select(CashReconciliation)
        .where(and_(
            CashReconciliation.tenant_id == current_user.tenant_id,
            CashReconciliation.account_id == account_id,
            CashReconciliation.reconciliation_date >= start_date,
            CashReconciliation.reconciliation_date <= end_date
        ))
        .order_by(CashReconciliation.reconciliation_date)
    )

    result = await db.execute(query)
    reconciliations = result.scalars().all()

    # Calculate statistics
    total_reconciliations = len(reconciliations)
    discrepancies = [r for r in reconciliations if r.status == "discrepancy_found"]
    from decimal import Decimal
    total_variance = sum(abs(r.variance) for r in discrepancies)
    avg_variance = total_variance / len(discrepancies) if discrepancies else Decimal('0')

    return {
        "account_id": account_id,
        "period": {"start": start_date, "end": end_date},
        "total_reconciliations": total_reconciliations,
        "discrepancies_found": len(discrepancies),
        "discrepancy_rate": f"{(len(discrepancies) / total_reconciliations * 100):.2f}%" if total_reconciliations > 0 else "0%",
        "total_variance": float(total_variance),
        "average_variance": float(avg_variance),
        "reconciliations": [
            {
                "date": r.reconciliation_date,
                "variance": float(r.variance),
                "variance_pct": float(r.variance_percentage),
                "status": r.status
            }
            for r in reconciliations
        ]
    }

