"""
Financial Service Layer
Business logic for cash accounts, transactions, and expenses
"""

from typing import List, Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func as sql_func
from sqlalchemy.orm import selectinload
from datetime import datetime, date
from decimal import Decimal

from app.modules.financial.models import CashAccount, CashTransaction, Expense, CashReconciliation, FinancialAuditLog, ShiftHandover
from app.modules.financial.schemas import (
    CashAccountCreate, CashAccountUpdate,
    CashTransactionCreate,
    ExpenseCreate, ExpenseUpdate,
    MoneyTransferCreate,
    CashReconciliationCreate,
    BalanceVerificationRequest,
    ShiftHandoverCreate
)
from app.core.logger import get_logger

logger = get_logger(__name__)


# ============================================================================
# CASH ACCOUNT SERVICE
# ============================================================================

class CashAccountService:
    """Service for cash account management"""

    @staticmethod
    async def create(
        db: AsyncSession,
        account_data: CashAccountCreate,
        tenant_id: int,
        created_by: int
    ) -> CashAccount:
        """Create a new cash account"""
        logger.info("creating_cash_account", name=account_data.name, tenant_id=tenant_id)

        account = CashAccount(
            **account_data.model_dump(),
            tenant_id=tenant_id,
            created_by=created_by
        )

        # Set initial balance
        account.current_balance = account.initial_balance

        # If this is the default account, unset other defaults
        if account.is_default:
            await CashAccountService._unset_other_defaults(db, tenant_id)

        db.add(account)
        await db.commit()
        await db.refresh(account)

        logger.info("cash_account_created", account_id=account.id, name=account.name)
        return account

    @staticmethod
    async def _unset_other_defaults(db: AsyncSession, tenant_id: int):
        """Unset default flag for other accounts"""
        query = (
            select(CashAccount)
            .where(and_(
                CashAccount.tenant_id == tenant_id,
                CashAccount.is_default == True
            ))
        )
        result = await db.execute(query)
        accounts = result.scalars().all()

        for account in accounts:
            account.is_default = False

        await db.commit()

    @staticmethod
    async def get_by_id(
        db: AsyncSession,
        account_id: int,
        tenant_id: int
    ) -> Optional[CashAccount]:
        """Get cash account by ID with tenant isolation"""
        query = (
            select(CashAccount)
            .where(and_(CashAccount.id == account_id, CashAccount.tenant_id == tenant_id))
            .options(selectinload(CashAccount.transactions))
        )
        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def list(
        db: AsyncSession,
        tenant_id: int,
        skip: int = 0,
        limit: int = 100,
        search: Optional[str] = None,
        account_type: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> Tuple[List[CashAccount], int]:
        """List cash accounts with filtering and pagination"""
        # Build query
        conditions = [CashAccount.tenant_id == tenant_id]

        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    CashAccount.name.ilike(search_term),
                    CashAccount.account_number.ilike(search_term)
                )
            )

        if account_type:
            conditions.append(CashAccount.account_type == account_type)

        if is_active is not None:
            conditions.append(CashAccount.is_active == is_active)

        # Count total
        count_query = select(sql_func.count()).where(and_(*conditions))
        total_result = await db.execute(count_query)
        total = total_result.scalar()

        # Fetch paginated results
        query = (
            select(CashAccount)
            .where(and_(*conditions))
            .order_by(CashAccount.name)
            .offset(skip)
            .limit(limit)
        )

        result = await db.execute(query)
        accounts = result.scalars().all()

        return list(accounts), total

    @staticmethod
    async def update(
        db: AsyncSession,
        account_id: int,
        account_data: CashAccountUpdate,
        tenant_id: int,
        updated_by: int
    ) -> Optional[CashAccount]:
        """Update cash account"""
        account = await CashAccountService.get_by_id(db, account_id, tenant_id)
        if not account:
            return None

        # Update fields
        for field, value in account_data.model_dump(exclude_unset=True).items():
            setattr(account, field, value)

        # If setting as default, unset others
        if account_data.is_default and account_data.is_default == True:
            await CashAccountService._unset_other_defaults(db, tenant_id)

        account.updated_by = updated_by
        account.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(account)

        logger.info("cash_account_updated", account_id=account.id, name=account.name)
        return account

    @staticmethod
    async def delete(
        db: AsyncSession,
        account_id: int,
        tenant_id: int
    ) -> bool:
        """Delete cash account (soft delete)"""
        account = await CashAccountService.get_by_id(db, account_id, tenant_id)
        if not account:
            return False

        # Soft delete
        account.is_active = False
        account.deleted_at = datetime.utcnow()

        await db.commit()
        logger.info("cash_account_deleted", account_id=account.id)
        return True


# ============================================================================
# CASH TRANSACTION SERVICE
# ============================================================================

class CashTransactionService:
    """Service for cash transaction management"""

    @staticmethod
    async def _generate_transaction_number(
        db: AsyncSession,
        transaction_date: datetime
    ) -> str:
        """Generate unique transaction number"""
        year = transaction_date.year
        prefix = f"TXN-{year}"

        # Count transactions for this year
        count_query = select(sql_func.count()).where(
            CashTransaction.transaction_number.like(f"{prefix}%")
        )
        result = await db.execute(count_query)
        count = result.scalar() or 0

        # Generate sequential number
        transaction_number = f"{prefix}-{str(count + 1).zfill(6)}"
        return transaction_number

    @staticmethod
    async def create(
        db: AsyncSession,
        transaction_data: CashTransactionCreate,
        recorded_by: int
    ) -> CashTransaction:
        """Create a new transaction"""
        logger.info("creating_transaction", account_id=transaction_data.account_id)

        # Get account
        account = await db.get(CashAccount, transaction_data.account_id)
        if not account:
            raise ValueError("Account not found")

        # Calculate balance
        balance_before = account.current_balance

        # Get transaction type value for comparison
        from app.modules.financial.models import TransactionType
        txn_type = transaction_data.transaction_type
        txn_type_str = txn_type.value if isinstance(txn_type, TransactionType) else str(txn_type)

        # Determine if this is a deposit or withdrawal
        deposit_types = [TransactionType.DEPOSIT, TransactionType.SALE_DEPOSIT, TransactionType.OWNER_DEPOSIT]
        withdrawal_types = [TransactionType.WITHDRAWAL, TransactionType.EXPENSE_PAYMENT,
                           TransactionType.REFUND, TransactionType.SALE_CANCELLATION, TransactionType.OWNER_WITHDRAWAL]

        if txn_type in deposit_types or txn_type_str in ["deposit", "sale_deposit", "owner_deposit"]:
            balance_after = balance_before + transaction_data.amount
        elif txn_type in withdrawal_types or txn_type_str in ["withdrawal", "expense_payment", "refund", "sale_cancellation", "owner_withdrawal"]:
            balance_after = balance_before - transaction_data.amount
            if balance_after < 0:
                raise ValueError("Insufficient funds")
        elif txn_type == TransactionType.TRANSFER or txn_type_str == "transfer":
            # Transfer is handled separately
            raise ValueError("Use transfer_money for transfers")
        else:
            raise ValueError(f"Unknown transaction type: {transaction_data.transaction_type}")

        # Generate transaction number if not provided
        transaction_number = transaction_data.transaction_number
        if not transaction_number:
            transaction_date = transaction_data.transaction_date or datetime.utcnow()
            transaction_number = await CashTransactionService._generate_transaction_number(db, transaction_date)

        # Create transaction - exclude balance fields that we calculate
        transaction = CashTransaction(
            **transaction_data.model_dump(exclude={'transaction_number', 'balance_before', 'balance_after'}),
            transaction_number=transaction_number,
            balance_before=balance_before,
            balance_after=balance_after,
            recorded_by=recorded_by
        )

        # Update account balance
        account.current_balance = balance_after

        db.add(transaction)
        await db.commit()
        await db.refresh(transaction)

        logger.info(
            "transaction_created",
            transaction_id=transaction.id,
            transaction_number=transaction_number,
            amount=transaction.amount
        )
        return transaction

    @staticmethod
    async def get_by_id(
        db: AsyncSession,
        transaction_id: int
    ) -> Optional[CashTransaction]:
        """Get transaction by ID"""
        query = (
            select(CashTransaction)
            .where(CashTransaction.id == transaction_id)
            .options(selectinload(CashTransaction.account))
        )
        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def list(
        db: AsyncSession,
        account_id: Optional[int] = None,
        skip: int = 0,
        limit: int = 100,
        transaction_type: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Tuple[List[CashTransaction], int]:
        """List transactions with filtering and pagination"""
        # Build query
        conditions = []

        if account_id:
            conditions.append(CashTransaction.account_id == account_id)

        if transaction_type:
            conditions.append(CashTransaction.transaction_type == transaction_type)

        if start_date:
            conditions.append(CashTransaction.transaction_date >= start_date)

        if end_date:
            conditions.append(CashTransaction.transaction_date <= end_date)

        # Count total
        count_query = select(sql_func.count()).where(and_(*conditions)) if conditions else select(sql_func.count())
        total_result = await db.execute(count_query)
        total = total_result.scalar()

        # Fetch paginated results
        query = (
            select(CashTransaction)
            .where(and_(*conditions)) if conditions else select(CashTransaction)
        )
        query = query.options(selectinload(CashTransaction.account))
        query = query.order_by(CashTransaction.transaction_date.desc())
        query = query.offset(skip).limit(limit)

        result = await db.execute(query)
        transactions = result.scalars().all()

        return list(transactions), total


# ============================================================================
# EXPENSE SERVICE
# ============================================================================

class ExpenseService:
    """Service for expense management"""

    @staticmethod
    async def _generate_expense_number(
        db: AsyncSession,
        expense_date: datetime
    ) -> str:
        """Generate unique expense number"""
        year = expense_date.year
        prefix = f"EXP-{year}"

        # Count expenses for this year
        count_query = select(sql_func.count()).where(
            Expense.expense_number.like(f"{prefix}%")
        )
        result = await db.execute(count_query)
        count = result.scalar() or 0

        # Generate sequential number
        expense_number = f"{prefix}-{str(count + 1).zfill(6)}"
        return expense_number

    @staticmethod
    async def create(
        db: AsyncSession,
        expense_data: ExpenseCreate,
        tenant_id: int,
        organization_id: int,
        recorded_by: int
    ) -> Expense:
        """Create a new expense"""
        logger.info("creating_expense", description=expense_data.description, tenant_id=tenant_id)

        # Generate expense number
        expense_date = expense_data.expense_date or datetime.utcnow()
        expense_number = await ExpenseService._generate_expense_number(db, expense_date)

        # Calculate balance due
        balance_due = expense_data.amount - expense_data.paid_amount

        # Create expense
        expense = Expense(
            tenant_id=tenant_id,
            organization_id=organization_id,
            expense_number=expense_number,
            **expense_data.model_dump(exclude={'expense_date'}),
            expense_date=expense_date,
            balance_due=balance_due,
            recorded_by=recorded_by
        )

        db.add(expense)
        await db.commit()
        await db.refresh(expense)

        logger.info(
            "expense_created",
            expense_id=expense.id,
            expense_number=expense_number,
            amount=expense.amount
        )
        return expense

    @staticmethod
    async def get_by_id(
        db: AsyncSession,
        expense_id: int,
        tenant_id: int
    ) -> Optional[Expense]:
        """Get expense by ID with tenant isolation"""
        query = (
            select(Expense)
            .where(and_(Expense.id == expense_id, Expense.tenant_id == tenant_id))
            .options(
                selectinload(Expense.paid_from_account),
                selectinload(Expense.transactions)
            )
        )
        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def list(
        db: AsyncSession,
        tenant_id: int,
        skip: int = 0,
        limit: int = 100,
        search: Optional[str] = None,
        category: Optional[str] = None,
        payment_status: Optional[str] = None,
        vendor: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Tuple[List[Expense], int]:
        """List expenses with filtering and pagination"""
        # Build query
        conditions = [Expense.tenant_id == tenant_id]

        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    Expense.description.ilike(search_term),
                    Expense.vendor.ilike(search_term),
                    Expense.receipt_number.ilike(search_term)
                )
            )

        if category:
            conditions.append(Expense.category == category)

        if payment_status:
            conditions.append(Expense.payment_status == payment_status)

        if vendor:
            conditions.append(Expense.vendor.ilike(f"%{vendor}%"))

        if start_date:
            conditions.append(Expense.expense_date >= start_date)

        if end_date:
            conditions.append(Expense.expense_date <= end_date)

        # Count total
        count_query = select(sql_func.count()).where(and_(*conditions))
        total_result = await db.execute(count_query)
        total = total_result.scalar()

        # Fetch paginated results
        query = (
            select(Expense)
            .where(and_(*conditions))
            .options(selectinload(Expense.paid_from_account))
            .order_by(Expense.expense_date.desc())
            .offset(skip)
            .limit(limit)
        )

        result = await db.execute(query)
        expenses = result.scalars().all()

        return list(expenses), total

    @staticmethod
    async def update(
        db: AsyncSession,
        expense_id: int,
        expense_data: ExpenseUpdate,
        tenant_id: int,
        updated_by: int
    ) -> Optional[Expense]:
        """Update expense"""
        expense = await ExpenseService.get_by_id(db, expense_id, tenant_id)
        if not expense:
            return None

        # Update fields
        for field, value in expense_data.model_dump(exclude_unset=True).items():
            setattr(expense, field, value)

        # Recalculate balance due
        expense.balance_due = expense.amount - expense.paid_amount

        # Update payment status
        if expense.balance_due <= 0:
            expense.payment_status = "paid"
        elif expense.paid_amount > 0:
            expense.payment_status = "partially_paid"
        else:
            expense.payment_status = "pending"

        expense.updated_by = updated_by
        expense.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(expense)

        logger.info("expense_updated", expense_id=expense.id, description=expense.description)
        return expense

    @staticmethod
    async def record_payment(
        db: AsyncSession,
        expense_id: int,
        amount: Decimal,
        from_account_id: int,
        tenant_id: int,
        recorded_by: int
    ) -> Optional[Expense]:
        """Record payment for an expense"""
        expense = await ExpenseService.get_by_id(db, expense_id, tenant_id)
        if not expense:
            return None

        if amount > expense.balance_due:
            raise ValueError(f"Payment amount exceeds balance due. Balance due: {expense.balance_due}")

        # Create withdrawal transaction
        transaction_data = CashTransactionCreate(
            account_id=from_account_id,
            transaction_type="expense_payment",
            amount=amount,
            balance_before=0,  # Will be calculated
            balance_after=0,  # Will be calculated
            related_expense_id=expense_id,
            description=f"Payment for expense: {expense.description[:100]}"
        )

        await CashTransactionService.create(db, transaction_data, recorded_by)

        # Update expense
        expense.paid_amount += amount
        expense.balance_due = expense.amount - expense.paid_amount
        expense.paid_from_account_id = from_account_id

        if expense.balance_due <= 0:
            expense.payment_status = "paid"
        else:
            expense.payment_status = "partially_paid"

        await db.commit()
        await db.refresh(expense)

        logger.info(
            "expense_payment_recorded",
            expense_id=expense.id,
            amount=amount,
            balance_due=expense.balance_due
        )
        return expense


# ============================================================================
# MONEY TRANSFER SERVICE
# ============================================================================

class MoneyTransferService:
    """Service for transferring money between accounts"""

    @staticmethod
    async def transfer(
        db: AsyncSession,
        transfer_data: MoneyTransferCreate,
        recorded_by: int
    ) -> Tuple[CashTransaction, CashTransaction]:
        """Transfer money from one account to another"""
        logger.info(
            "transferring_money",
            from_account=transfer_data.from_account_id,
            to_account=transfer_data.to_account_id,
            amount=transfer_data.amount
        )

        # Verify accounts exist and belong to same tenant
        from_account = await db.get(CashAccount, transfer_data.from_account_id)
        to_account = await db.get(CashAccount, transfer_data.to_account_id)

        if not from_account or not to_account:
            raise ValueError("One or both accounts not found")

        if from_account.tenant_id != to_account.tenant_id:
            raise ValueError("Cannot transfer between accounts of different tenants")

        # Check sufficient funds
        if from_account.current_balance < transfer_data.amount:
            raise ValueError(
                f"Insufficient funds in source account. "
                f"Available: {from_account.current_balance}, Required: {transfer_data.amount}"
            )

        transaction_date = transfer_data.transaction_date or datetime.utcnow()

        # Create withdrawal transaction
        withdrawal_data = CashTransactionCreate(
            account_id=transfer_data.from_account_id,
            transaction_type="withdrawal",
            amount=transfer_data.amount,
            balance_before=from_account.current_balance,
            balance_after=from_account.current_balance - transfer_data.amount,
            transfer_to_account_id=transfer_data.to_account_id,
            description=transfer_data.description,
            reference_number=transfer_data.reference_number,
            notes=transfer_data.notes,
            transaction_date=transaction_date
        )

        withdrawal = await CashTransactionService.create(db, withdrawal_data, recorded_by)

        # Create deposit transaction
        deposit_data = CashTransactionCreate(
            account_id=transfer_data.to_account_id,
            transaction_type="deposit",
            amount=transfer_data.amount,
            balance_before=to_account.current_balance,
            balance_after=to_account.current_balance + transfer_data.amount,
            description=transfer_data.description,
            reference_number=transfer_data.reference_number,
            notes=transfer_data.notes,
            transaction_date=transaction_date
        )

        deposit = await CashTransactionService.create(db, deposit_data, recorded_by)

        await db.commit()

        logger.info(
            "money_transferred",
            from_account=from_account.id,
            to_account=to_account.id,
            amount=transfer_data.amount
        )

        return withdrawal, deposit


# ============================================================================
# RECONCILIATION SERVICE
# ============================================================================

class CashReconciliationService:
    """Service for cash reconciliation"""

    @staticmethod
    async def create(
        db: AsyncSession,
        reconciliation_data: CashReconciliationCreate,
        tenant_id: int,
        organization_id: int,
        created_by: int
    ) -> CashReconciliation:
        """Alias for create_reconciliation for test compatibility"""
        return await CashReconciliationService.create_reconciliation(
            db=db,
            rec_data=reconciliation_data,
            tenant_id=tenant_id,
            organization_id=organization_id,
            created_by=created_by
        )

    @staticmethod
    async def create_reconciliation(
        db: AsyncSession,
        rec_data: CashReconciliationCreate,
        tenant_id: int,
        organization_id: int,
        created_by: int
    ) -> CashReconciliation:
        """Create a new reconciliation record"""
        logger.info(
            "creating_reconciliation",
            account_id=rec_data.account_id,
            date=rec_data.reconciliation_date
        )

        # Calculate variance
        variance = rec_data.actual_count - rec_data.system_balance
        variance_percentage = Decimal('0')
        if rec_data.system_balance != 0:
            variance_percentage = (variance / rec_data.system_balance) * Decimal('100')

        # Determine status
        status = "verified"
        if abs(variance) > Decimal('1.00'):  # More than KES 1 variance
            status = "discrepancy_found"
        elif abs(variance_percentage) > Decimal('0.01'):  # More than 0.01% variance
            status = "discrepancy_found"
        else:
            status = "verified"

        # Create reconciliation
        reconciliation = CashReconciliation(
            tenant_id=tenant_id,
            organization_id=organization_id,
            account_id=rec_data.account_id,
            reconciliation_date=rec_data.reconciliation_date,
            reconciliation_type=rec_data.reconciliation_type,
            system_balance=rec_data.system_balance,
            actual_count=rec_data.actual_count,
            variance=variance,
            variance_percentage=variance_percentage,
            status=status,
            notes=rec_data.notes,
            created_by=created_by
        )

        db.add(reconciliation)
        await db.commit()
        await db.refresh(reconciliation)

        # Log if discrepancy found
        if status == "discrepancy_found":
            logger.warning(
                "reconciliation_discrepancy",
                account_id=rec_data.account_id,
                variance=float(variance),
                variance_percentage=float(variance_percentage)
            )

        return reconciliation

    @staticmethod
    async def verify_balance(
        db: AsyncSession,
        account_id: int,
        as_of_date: datetime,
        tenant_id: int
    ) -> dict:
        """Verify account balance by recalculating from transactions"""

        # Get account
        account = await CashAccountService.get_by_id(db, account_id, tenant_id)
        if not account:
            raise ValueError("Account not found")

        # Get all transactions up to this date
        start_of_time = datetime.min.replace(tzinfo=as_of_date.tzinfo)

        query = (
            select(CashTransaction)
            .where(and_(
                CashTransaction.account_id == account_id,
                CashTransaction.transaction_date <= as_of_date
            ))
            .order_by(CashTransaction.transaction_date)
        )

        result = await db.execute(query)
        transactions = result.scalars().all()

        # Calculate balance
        calculated_balance = Decimal('0')
        for txn in transactions:
            if txn.transaction_type in ["deposit", "sale_deposit"]:
                calculated_balance += txn.amount
            elif txn.transaction_type in ["withdrawal", "expense_payment", "refund", "sale_cancellation"]:
                calculated_balance -= txn.amount

        # Get breakdown by transaction type
        breakdown = {}
        for txn in transactions:
            ttype = txn.transaction_type
            if ttype not in breakdown:
                breakdown[ttype] = {"count": 0, "total": Decimal('0')}
            breakdown[ttype]["count"] += 1
            breakdown[ttype]["total"] += txn.amount

        # Format breakdown
        breakdown_formatted = {
            k: {"count": v["count"], "total": float(v["total"])}
            for k, v in breakdown.items()
        }

        # Check if balances match
        is_balanced = abs(calculated_balance - account.current_balance) < Decimal('0.01')

        last_txn_date = transactions[-1].transaction_date if transactions else None

        return {
            "account_id": account.id,
            "account_name": account.name,
            "system_balance": account.current_balance,
            "calculated_balance": calculated_balance,
            "last_transaction_date": last_txn_date,
            "total_transactions": len(transactions),
            "is_balanced": is_balanced,
            "breakdown": breakdown_formatted
        }


# ============================================================================
# AUDIT SERVICE
# ============================================================================

class FinancialAuditService:
    """Service for unified financial audit logging"""

    @staticmethod
    async def log_event(
        db: AsyncSession,
        event_type: str,
        tenant_id: int,
        organization_id: int,
        amount: Optional[Decimal] = None,
        related_sale_id: Optional[int] = None,
        related_expense_id: Optional[int] = None,
        related_transaction_id: Optional[int] = None,
        related_account_id: Optional[int] = None,
        user_id: Optional[int] = None,
        user_name: Optional[str] = None,
        terminal_id: Optional[str] = None,
        description: Optional[str] = None,
        metadata: Optional[dict] = None
    ) -> FinancialAuditLog:
        """Log a financial event to the unified audit log"""

        audit_log = FinancialAuditLog(
            tenant_id=tenant_id,
            organization_id=organization_id,
            event_type=event_type,
            amount=amount,
            related_sale_id=related_sale_id,
            related_expense_id=related_expense_id,
            related_transaction_id=related_transaction_id,
            related_account_id=related_account_id,
            user_id=user_id,
            user_name=user_name,
            terminal_id=terminal_id,
            event_date=datetime.utcnow(),
            description=description,
            metadata=metadata or {}
        )

        db.add(audit_log)
        await db.commit()

        logger.info(
            "financial_audit_logged",
            event_type=event_type,
            amount=float(amount) if amount else 0
        )

        return audit_log

    @staticmethod
    async def get_audit_trail(
        db: AsyncSession,
        tenant_id: int,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        event_type: Optional[str] = None,
        account_id: Optional[int] = None,
        user_id: Optional[int] = None,
        skip: int = 0,
        limit: int = 100
    ) -> Tuple[List[FinancialAuditLog], int]:
        """Get audit trail with filtering"""

        conditions = [FinancialAuditLog.tenant_id == tenant_id]

        if start_date:
            conditions.append(FinancialAuditLog.event_date >= start_date)
        if end_date:
            conditions.append(FinancialAuditLog.event_date <= end_date)
        if event_type:
            conditions.append(FinancialAuditLog.event_type == event_type)
        if account_id:
            conditions.append(FinancialAuditLog.related_account_id == account_id)
        if user_id:
            conditions.append(FinancialAuditLog.user_id == user_id)

        count_query = select(sql_func.count()).where(and_(*conditions))
        total_result = await db.execute(count_query)
        total = total_result.scalar()

        query = (
            select(FinancialAuditLog)
            .where(and_(*conditions))
            .order_by(FinancialAuditLog.event_date.desc())
            .offset(skip)
            .limit(limit)
        )

        result = await db.execute(query)
        logs = result.scalars().all()

        return list(logs), total


# ============================================================================
# OWNER TRANSACTION SERVICE
# ============================================================================

class OwnerTransactionService:
    """Service for owner withdrawals and deposits"""

    @staticmethod
    async def owner_withdrawal(
        db: AsyncSession,
        account_id: int,
        amount: Decimal,
        reason: str,
        tenant_id: int,
        user_id: int
    ) -> CashTransaction:
        """Record owner withdrawal"""

        if amount <= 0:
            raise ValueError("Withdrawal amount must be positive")

        # Get account
        account = await CashAccountService.get_by_id(db, account_id, tenant_id)
        if not account:
            raise ValueError("Account not found")

        # Check sufficient funds
        if account.current_balance < amount:
            raise ValueError(
                f"Insufficient funds. Available: {account.current_balance}, Required: {amount}"
            )

        # Create withdrawal transaction
        transaction_data = CashTransactionCreate(
            account_id=account_id,
            transaction_type="owner_withdrawal",
            amount=amount,
            balance_before=account.current_balance,
            balance_after=account.current_balance - amount,
            description=f"Owner withdrawal: {reason}",
            notes=reason
        )

        transaction = await CashTransactionService.create(db, transaction_data, user_id)

        # Log audit
        await FinancialAuditService.log_event(
            db=db,
            event_type="owner_withdrawal",
            tenant_id=tenant_id,
            organization_id=account.organization_id,
            amount=amount,
            related_account_id=account_id,
            related_transaction_id=transaction.id,
            user_id=user_id,
            description=f"Owner withdrew {amount} - {reason}",
            metadata={"reason": reason}
        )

        return transaction

    @staticmethod
    async def owner_deposit(
        db: AsyncSession,
        account_id: int,
        amount: Decimal,
        reason: str,
        tenant_id: int,
        user_id: int
    ) -> CashTransaction:
        """Record owner deposit/investment"""

        if amount <= 0:
            raise ValueError("Deposit amount must be positive")

        # Get account
        account = await CashAccountService.get_by_id(db, account_id, tenant_id)
        if not account:
            raise ValueError("Account not found")

        # Create deposit transaction
        transaction_data = CashTransactionCreate(
            account_id=account_id,
            transaction_type="owner_deposit",
            amount=amount,
            balance_before=account.current_balance,
            balance_after=account.current_balance + amount,
            description=f"Owner deposit: {reason}",
            notes=reason
        )

        transaction = await CashTransactionService.create(db, transaction_data, user_id)

        # Log audit
        await FinancialAuditService.log_event(
            db=db,
            event_type="owner_deposit",
            tenant_id=tenant_id,
            organization_id=account.organization_id,
            amount=amount,
            related_account_id=account_id,
            related_transaction_id=transaction.id,
            user_id=user_id,
            description=f"Owner deposited {amount} - {reason}",
            metadata={"reason": reason}
        )

        return transaction


# ============================================================================
# SHIFT HANDOVER SERVICE
# ============================================================================

class ShiftHandoverService:
    """Service for shift handovers"""

    @staticmethod
    async def create_handover(
        db: AsyncSession,
        account_id: int,
        shift_date: date,
        shift_type: str,
        from_user_id: int,
        to_user_id: int,
        expected_float: Decimal,
        actual_counted: Decimal,
        sales_total: Decimal,
        tenant_id: int,
        organization_id: int,
        terminal_id: Optional[str] = None,
        notes: Optional[str] = None
    ) -> ShiftHandover:
        """Create shift handover record"""

        # Calculate expected total
        expected_total = expected_float + sales_total
        variance = actual_counted - expected_total

        # Get user names
        from app.modules.auth.models import User
        from_user = await db.get(User, from_user_id)
        to_user = await db.get(User, to_user_id)

        handover = ShiftHandover(
            tenant_id=tenant_id,
            organization_id=organization_id,
            account_id=account_id,
            shift_date=shift_date,
            shift_type=shift_type,
            terminal_id=terminal_id,
            from_user_id=from_user_id,
            from_user_name=from_user.full_name if from_user else "Unknown",
            to_user_id=to_user_id,
            to_user_name=to_user.full_name if to_user else "Unknown",
            expected_float=expected_float,
            actual_float=actual_counted,
            sales_total=sales_total,
            expected_total=expected_total,
            actual_counted=actual_counted,
            variance=variance,
            status="pending" if abs(variance) > Decimal('1.00') else "accepted",
            notes=notes,
            handed_over_at=datetime.utcnow()
        )

        db.add(handover)
        await db.commit()
        await db.refresh(handover)

        # Log audit
        await FinancialAuditService.log_event(
            db=db,
            event_type="shift_handover",
            tenant_id=tenant_id,
            organization_id=organization_id,
            amount=actual_counted,
            related_account_id=account_id,
            user_id=from_user_id,
            description=f"Shift handover: {from_user.full_name if from_user else 'Unknown'} → {to_user.full_name if to_user else 'Unknown'}",
            metadata={
                "shift_type": shift_type,
                "variance": float(variance),
                "terminal": terminal_id
            }
        )

        return handover

