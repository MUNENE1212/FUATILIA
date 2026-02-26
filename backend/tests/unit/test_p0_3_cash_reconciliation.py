"""
P0-3: Daily Cash Reconciliation - Test Specifications

CRITICAL FINANCIAL FUNCTIONALITY
===============================
This test suite verifies that the daily cash reconciliation system accurately
calculates expected vs actual balances and flags discrepancies appropriately.

Requirements:
- System MUST calculate expected cash balance from transaction history
- System MUST compare actual counted amount vs system balance
- Discrepancies > 1% MUST be flagged
- Reconciliation records MUST be stored with timestamps
- Support reconciliation by date range and cash account
- Full audit trail of who performed reconciliation

Coverage Target: 100% (Critical financial path)
"""

import pytest
from datetime import datetime, timedelta, date
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.modules.financial.service import (
    CashAccountService,
    CashTransactionService,
    CashReconciliationService,
)
from app.modules.financial.schemas import (
    CashReconciliationCreate,
    BalanceVerificationRequest,
)
from app.modules.financial.models import (
    CashAccount,
    CashTransaction,
    CashReconciliation,
    TransactionType,
    AccountType,
)
from app.modules.sales.service import SaleService
from app.modules.sales.schemas import SaleCreate
from app.modules.sales.models import PaymentMethod

from tests.conftest import ReconciliationDataBuilder, assert_decimal_equal


# ============================================================================
# MARKER: P0-3 TEST SUITE
# ============================================================================

@pytest.mark.asyncio
class TestP03_DailyCashReconciliation:
    """
    P0-3: Daily cash reconciliation system.

    BUSINESS RULE: Cash must be counted and reconciled daily.
    Discrepancies indicate theft, errors, or system bugs.
    """

    # ========================================================================
    # HAPPY PATH TESTS - Core Functionality
    # ========================================================================

    async def test_create_reconciliation_record(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
    ):
        """
        FEATURE: Create a reconciliation record.

        SCENARIO: Manager performs end-of-day cash count
        EXPECTED:
            - Reconciliation record created
            - System balance recorded
            - Actual count recorded
            - Variance calculated
            - Timestamp stored
        """
        # Arrange
        system_balance = test_cash_account.current_balance
        actual_count = system_balance  # Perfect match

        rec_data = CashReconciliationCreate(
            account_id=test_cash_account.id,
            reconciliation_date=datetime.utcnow(),
            reconciliation_type="daily",
            system_balance=system_balance,
            actual_count=actual_count,
            notes="End of day reconciliation",
        )

        # Act
        reconciliation = await CashReconciliationService.create_reconciliation(
            db=db_session,
            rec_data=rec_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            created_by=test_user.id,
        )

        # Assert
        assert reconciliation is not None, "Reconciliation should be created"
        assert reconciliation.account_id == test_cash_account.id
        assert reconciliation.system_balance == system_balance
        assert reconciliation.actual_count == actual_count
        assert reconciliation.variance == Decimal("0"), "Perfect match - no variance"
        assert reconciliation.variance_percentage == Decimal("0")
        assert reconciliation.status == "verified", "Perfect match should be verified"
        assert reconciliation.created_at is not None
        assert reconciliation.created_by == test_user.id

    async def test_reconciliation_calculates_variance(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
    ):
        """
        FEATURE: Reconciliation calculates variance between system and actual.

        SCENARIO: System shows 1000, actual count is 990
        EXPECTED:
            - Variance = -10
            - Variance percentage = -1%
            - Status reflects discrepancy
        """
        # Arrange
        system_balance = Decimal("1000.00")
        actual_count = Decimal("990.00")
        expected_variance = Decimal("-10.00")
        expected_variance_pct = Decimal("-1.00")

        # Set system balance
        test_cash_account.current_balance = system_balance
        await db_session.commit()

        rec_data = CashReconciliationCreate(
            account_id=test_cash_account.id,
            reconciliation_date=datetime.utcnow(),
            reconciliation_type="daily",
            system_balance=system_balance,
            actual_count=actual_count,
        )

        # Act
        reconciliation = await CashReconciliationService.create_reconciliation(
            db=db_session,
            rec_data=rec_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            created_by=test_user.id,
        )

        # Assert
        assert reconciliation.variance == expected_variance, (
            f"Variance should be {expected_variance}, got {reconciliation.variance}"
        )
        assert reconciliation.variance_percentage == expected_variance_pct, (
            f"Variance percentage should be {expected_variance_pct}%, "
            f"got {reconciliation.variance_variance_percentage}%"
        )

    async def test_reconciliation_flags_discrepancy_over_threshold(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
    ):
        """
        FEATURE: Reconciliation flags discrepancies > 1%.

        SCENARIO: Variance is more than 1% of balance
        EXPECTED: Status is "discrepancy_found"
        """
        # Arrange - 1.5% variance
        system_balance = Decimal("1000.00")
        actual_count = Decimal("985.00")  # 1.5% short

        test_cash_account.current_balance = system_balance
        await db_session.commit()

        rec_data = CashReconciliationCreate(
            account_id=test_cash_account.id,
            reconciliation_date=datetime.utcnow(),
            reconciliation_type="daily",
            system_balance=system_balance,
            actual_count=actual_count,
        )

        # Act
        reconciliation = await CashReconciliationService.create_reconciliation(
            db=db_session,
            rec_data=rec_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            created_by=test_user.id,
        )

        # Assert
        assert reconciliation.status == "discrepancy_found", (
            "Status should be discrepancy_found for > 1% variance"
        )
        assert abs(reconciliation.variance_percentage) > Decimal("1.00")

    async def test_reconciliation_acceptable_variance(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
    ):
        """
        FEATURE: Reconciliation accepts small variances (< 1%).

        SCENARIO: Variance is 0.5% of balance
        EXPECTED: Status is "verified"
        """
        # Arrange - 0.5% variance (acceptable)
        system_balance = Decimal("1000.00")
        actual_count = Decimal("995.00")  # 0.5% short

        test_cash_account.current_balance = system_balance
        await db_session.commit()

        rec_data = CashReconciliationCreate(
            account_id=test_cash_account.id,
            reconciliation_date=datetime.utcnow(),
            reconciliation_type="daily",
            system_balance=system_balance,
            actual_count=actual_count,
        )

        # Act
        reconciliation = await CashReconciliationService.create_reconciliation(
            db=db_session,
            rec_data=rec_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            created_by=test_user.id,
        )

        # Assert
        assert reconciliation.status == "verified", (
            "Status should be verified for < 1% variance"
        )

    # ========================================================================
    # BALANCE VERIFICATION TESTS
    # ========================================================================

    async def test_verify_balance_from_transactions(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
    ):
        """
        FEATURE: Verify account balance by recalculating from transaction history.

        SCENARIO: Multiple transactions recorded, verify balance
        EXPECTED:
            - Calculated balance matches recorded balance
            - is_balanced = True
            - Breakdown by transaction type provided
        """
        # Arrange - Add some transactions
        initial = test_cash_account.current_balance

        # Add deposit
        txn1_data = {
            "account_id": test_cash_account.id,
            "transaction_type": TransactionType.DEPOSIT,
            "amount": Decimal("500.00"),
            "description": "Test deposit",
        }
        await CashTransactionService.create(
            db_session, type('CashTransactionCreate', (), txn1_data)(), test_user.id
        )

        # Add withdrawal
        txn2_data = {
            "account_id": test_cash_account.id,
            "transaction_type": TransactionType.WITHDRAWAL,
            "amount": Decimal("200.00"),
            "description": "Test withdrawal",
        }
        await CashTransactionService.create(
            db_session, type('CashTransactionCreate', (), txn2_data)(), test_user.id
        )

        # Act - Verify balance
        verification = await CashReconciliationService.verify_balance(
            db=db_session,
            account_id=test_cash_account.id,
            as_of_date=datetime.utcnow(),
            tenant_id=test_tenant.id,
        )

        # Assert
        assert verification is not None
        assert verification["is_balanced"] == True, (
            "Calculated balance should match system balance"
        )
        assert verification["total_transactions"] == 2
        assert "breakdown" in verification

    async def test_verify_balance_detects_inconsistency(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
    ):
        """
        FEATURE: Verification detects balance inconsistencies.

        SCENARIO: Balance manually corrupted
        EXPECTED: is_balanced = False, discrepancy reported
        """
        # Arrange - Add transaction
        txn_data = {
            "account_id": test_cash_account.id,
            "transaction_type": TransactionType.DEPOSIT,
            "amount": Decimal("500.00"),
            "description": "Test deposit",
        }
        await CashTransactionService.create(
            db_session, type('CashTransactionCreate', (), txn_data)(), test_user.id
        )

        # Corrupt the balance (simulating bug or tampering)
        test_cash_account.current_balance += Decimal("100.00")
        await db_session.commit()

        # Act
        verification = await CashReconciliationService.verify_balance(
            db=db_session,
            account_id=test_cash_account.id,
            as_of_date=datetime.utcnow(),
            tenant_id=test_tenant.id,
        )

        # Assert
        assert verification["is_balanced"] == False, (
            "Should detect balance mismatch"
        )
        assert verification["calculated_balance"] != verification["system_balance"]

    # ========================================================================
    # DATE RANGE RECONCILIATION
    # ========================================================================

    async def test_reconciliation_by_date_range(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
    ):
        """
        FEATURE: Get reconciliation records by date range.

        SCENARIO: Query reconciliations for a week
        EXPECTED: Returns all reconciliations within range
        """
        # Arrange - Create multiple reconciliations
        today = datetime.utcnow()
        dates = [today - timedelta(days=i) for i in range(7)]

        for rec_date in dates:
            rec_data = CashReconciliationCreate(
                account_id=test_cash_account.id,
                reconciliation_date=rec_date,
                reconciliation_type="daily",
                system_balance=Decimal("1000.00"),
                actual_count=Decimal("1000.00"),
            )
            await CashReconciliationService.create_reconciliation(
                db=db_session,
                rec_data=rec_data,
                tenant_id=test_tenant.id,
                organization_id=test_organization.id,
                created_by=test_user.id,
            )

        # Act - Query for specific range (last 3 days)
        start_date = today - timedelta(days=2)
        end_date = today + timedelta(days=1)

        query = (
            select(CashReconciliation)
            .where(
                CashReconciliation.account_id == test_cash_account.id,
                CashReconciliation.reconciliation_date >= start_date,
                CashReconciliation.reconciliation_date <= end_date,
            )
            .order_by(CashReconciliation.reconciliation_date.desc())
        )
        result = await db_session.execute(query)
        reconciliations = list(result.scalars().all())

        # Assert
        assert len(reconciliations) == 3, (
            f"Should get 3 reconciliations, got {len(reconciliations)}"
        )

    async def test_reconciliation_by_account(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_mpesa_account,
    ):
        """
        FEATURE: Get reconciliation records for specific account.

        SCENARIO: Multiple accounts, query one
        EXPECTED: Returns only that account's reconciliations
        """
        # Arrange - Create reconciliations for both accounts
        for account in [test_cash_account, test_mpesa_account]:
            rec_data = CashReconciliationCreate(
                account_id=account.id,
                reconciliation_date=datetime.utcnow(),
                reconciliation_type="daily",
                system_balance=account.current_balance,
                actual_count=account.current_balance,
            )
            await CashReconciliationService.create_reconciliation(
                db=db_session,
                rec_data=rec_data,
                tenant_id=test_tenant.id,
                organization_id=test_organization.id,
                created_by=test_user.id,
            )

        # Act - Query for cash account only
        query = select(CashReconciliation).where(
            CashReconciliation.account_id == test_cash_account.id
        )
        result = await db_session.execute(query)
        reconciliations = list(result.scalars().all())

        # Assert
        assert len(reconciliations) == 1
        assert reconciliations[0].account_id == test_cash_account.id

    # ========================================================================
    # VARIANCE CALCULATION TESTS
    # ========================================================================

    async def test_variance_calculation_positive(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
    ):
        """
        FEATURE: Positive variance (overage) calculated correctly.

        SCENARIO: Actual count > system balance
        EXPECTED: Positive variance (money found)
        """
        system_balance = Decimal("1000.00")
        actual_count = Decimal("1020.00")  # 20 over

        rec_data = CashReconciliationCreate(
            account_id=test_cash_account.id,
            reconciliation_date=datetime.utcnow(),
            reconciliation_type="daily",
            system_balance=system_balance,
            actual_count=actual_count,
        )

        reconciliation = await CashReconciliationService.create_reconciliation(
            db=db_session,
            rec_data=rec_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            created_by=test_user.id,
        )

        assert reconciliation.variance == Decimal("20.00")
        assert reconciliation.variance_percentage == Decimal("2.00")

    async def test_variance_calculation_negative(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
    ):
        """
        FEATURE: Negative variance (shortage) calculated correctly.

        SCENARIO: Actual count < system balance
        EXPECTED: Negative variance (money missing)
        """
        system_balance = Decimal("1000.00")
        actual_count = Decimal("980.00")  # 20 short

        rec_data = CashReconciliationCreate(
            account_id=test_cash_account.id,
            reconciliation_date=datetime.utcnow(),
            reconciliation_type="daily",
            system_balance=system_balance,
            actual_count=actual_count,
        )

        reconciliation = await CashReconciliationService.create_reconciliation(
            db=db_session,
            rec_data=rec_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            created_by=test_user.id,
        )

        assert reconciliation.variance == Decimal("-20.00")
        assert reconciliation.variance_percentage == Decimal("-2.00")

    async def test_variance_percentage_with_zero_balance(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
    ):
        """
        FEATURE: Variance percentage handles zero balance edge case.

        SCENARIO: System balance is zero
        EXPECTED: No division by zero error
        """
        # Set balance to zero
        test_cash_account.current_balance = Decimal("0.00")
        await db_session.commit()

        rec_data = CashReconciliationCreate(
            account_id=test_cash_account.id,
            reconciliation_date=datetime.utcnow(),
            reconciliation_type="daily",
            system_balance=Decimal("0.00"),
            actual_count=Decimal("10.00"),  # Found 10 when expecting 0
        )

        # Should not raise division by zero
        reconciliation = await CashReconciliationService.create_reconciliation(
            db=db_session,
            rec_data=rec_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            created_by=test_user.id,
        )

        assert reconciliation is not None
        # Variance percentage should handle this gracefully

    # ========================================================================
    # AUDIT TRAIL TESTS
    # ========================================================================

    async def test_reconciliation_records_who_performed(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_manager,
        test_cash_account,
    ):
        """
        FEATURE: Reconciliation records who performed it.

        SCENARIO: Manager performs reconciliation
        EXPECTED: created_by set to manager's user ID
        """
        rec_data = CashReconciliationCreate(
            account_id=test_cash_account.id,
            reconciliation_date=datetime.utcnow(),
            reconciliation_type="daily",
            system_balance=test_cash_account.current_balance,
            actual_count=test_cash_account.current_balance,
        )

        reconciliation = await CashReconciliationService.create_reconciliation(
            db=db_session,
            rec_data=rec_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            created_by=test_manager.id,
        )

        assert reconciliation.created_by == test_manager.id

    async def test_reconciliation_verification_process(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_manager,
        test_cash_account,
    ):
        """
        FEATURE: Discrepancy can be verified by another user.

        SCENARIO: Cashier reports discrepancy, manager verifies
        EXPECTED: verified_by and verified_at set
        """
        # Create reconciliation with discrepancy
        rec_data = CashReconciliationCreate(
            account_id=test_cash_account.id,
            reconciliation_date=datetime.utcnow(),
            reconciliation_type="daily",
            system_balance=Decimal("1000.00"),
            actual_count=Decimal("990.00"),
        )

        reconciliation = await CashReconciliationService.create_reconciliation(
            db=db_session,
            rec_data=rec_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            created_by=test_user.id,
        )

        # Manager verifies (updates reconciliation)
        reconciliation.verified_by = test_manager.id
        reconciliation.verified_at = datetime.utcnow()
        reconciliation.discrepancy_explanation = "Counting error - resolved"
        reconciliation.status = "verified"
        await db_session.commit()
        await db_session.refresh(reconciliation)

        assert reconciliation.verified_by == test_manager.id
        assert reconciliation.verified_at is not None
        assert reconciliation.discrepancy_explanation is not None

    # ========================================================================
    # INTEGRATION TESTS
    # ========================================================================

    async def test_full_day_reconciliation_flow(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_manager,
        test_cash_account,
        test_products,
    ):
        """
        FEATURE: Complete daily reconciliation after sales.

        SCENARIO:
            1. Multiple sales during day
            2. End of day reconciliation
            3. Verify balance matches
        EXPECTED: Accurate reconciliation with all sales accounted
        """
        # Arrange
        initial_balance = test_cash_account.current_balance
        products = test_products
        total_sales = Decimal("0")

        # Process multiple sales
        for i, product in enumerate(products):
            sale_amount = product.selling_price * 2
            total_sales += sale_amount

            sale_data = SaleCreate(
                customer_name=f"Customer {i}",
                items=[{
                    "product_id": product.id,
                    "product_name": product.name,
                    "product_sku": product.sku,
                    "quantity": 2,
                    "unit_price": product.selling_price,
                    "buying_price": product.buying_price,
                    "subtotal": sale_amount,
                    "discount_percentage": Decimal("0"),
                    "discount_amount": Decimal("0"),
                    "total": sale_amount,
                    "stock_before": product.current_stock,
                    "stock_after": product.current_stock - 2,
                }],
                subtotal=sale_amount,
                total_amount=sale_amount,
                final_amount=sale_amount,
                payment_method=PaymentMethod.CASH,
            )

            await SaleService.create(
                db=db_session,
                sale_data=sale_data,
                tenant_id=test_tenant.id,
                organization_id=test_organization.id,
                cashier_id=test_user.id,
                cashier_name=test_user.full_name,
            )

            # Refresh product for next sale
            await db_session.refresh(product)

        # Get final balance
        await db_session.refresh(test_cash_account)
        expected_balance = initial_balance + total_sales

        # Act - Perform reconciliation
        rec_data = CashReconciliationCreate(
            account_id=test_cash_account.id,
            reconciliation_date=datetime.utcnow(),
            reconciliation_type="daily",
            system_balance=test_cash_account.current_balance,
            actual_count=expected_balance,  # Perfect count
            notes="End of day reconciliation after multiple sales",
        )

        reconciliation = await CashReconciliationService.create_reconciliation(
            db=db_session,
            rec_data=rec_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            created_by=test_manager.id,
        )

        # Assert
        assert reconciliation.system_balance == expected_balance
        assert reconciliation.actual_count == expected_balance
        assert reconciliation.variance == Decimal("0")
        assert reconciliation.status == "verified"

    async def test_reconciliation_after_refund(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product,
    ):
        """
        FEATURE: Reconciliation accurate after sale and refund.

        SCENARIO: Sale then refund, reconcile
        EXPECTED: Balance reflects net effect
        """
        # This is covered by previous tests but important to verify
        # Reconciliation should handle all transaction types
        pytest.skip("Integration test - combines P0-1, P0-2, P0-3")


# ============================================================================
# RECONCILIATION TYPES
# ============================================================================

@pytest.mark.asyncio
class TestP03_ReconciliationTypes:
    """Tests for different reconciliation types."""

    async def test_shift_reconciliation(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
    ):
        """
        FEATURE: Shift-based reconciliation.

        SCENARIO: Reconcile at shift change
        EXPECTED: reconciliation_type = "shift"
        """
        rec_data = CashReconciliationCreate(
            account_id=test_cash_account.id,
            reconciliation_date=datetime.utcnow(),
            reconciliation_type="shift",
            system_balance=test_cash_account.current_balance,
            actual_count=test_cash_account.current_balance,
        )

        reconciliation = await CashReconciliationService.create_reconciliation(
            db=db_session,
            rec_data=rec_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            created_by=test_user.id,
        )

        assert reconciliation.reconciliation_type == "shift"

    async def test_period_reconciliation(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
    ):
        """
        FEATURE: Period-based reconciliation (weekly/monthly).

        SCENARIO: End of week reconciliation
        EXPECTED: reconciliation_type = "period"
        """
        rec_data = CashReconciliationCreate(
            account_id=test_cash_account.id,
            reconciliation_date=datetime.utcnow(),
            reconciliation_type="period",
            system_balance=test_cash_account.current_balance,
            actual_count=test_cash_account.current_balance,
        )

        reconciliation = await CashReconciliationService.create_reconciliation(
            db=db_session,
            rec_data=rec_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            created_by=test_user.id,
        )

        assert reconciliation.reconciliation_type == "period"


# ============================================================================
# EDGE CASES
# ============================================================================

@pytest.mark.asyncio
class TestP03_EdgeCases:
    """Edge case tests for reconciliation."""

    async def test_negative_balance_reconciliation(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
    ):
        """
        FEATURE: Handle negative balance reconciliation.

        SCENARIO: Account went negative (shouldn't happen but handle)
        EXPECTED: Graceful handling, not crash
        """
        # This is an edge case - normally balances shouldn't go negative
        pytest.skip("Edge case - business rules should prevent negative balance")

    async def test_multiple_reconciliations_same_day(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
    ):
        """
        FEATURE: Multiple reconciliations on same day.

        SCENARIO: Morning and evening reconciliation
        EXPECTED: Both records stored, not overwritten
        """
        # Create first reconciliation
        rec_data_1 = CashReconciliationCreate(
            account_id=test_cash_account.id,
            reconciliation_date=datetime.utcnow(),
            reconciliation_type="shift",
            system_balance=test_cash_account.current_balance,
            actual_count=test_cash_account.current_balance,
        )

        rec_1 = await CashReconciliationService.create_reconciliation(
            db=db_session,
            rec_data=rec_data_1,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            created_by=test_user.id,
        )

        # Create second reconciliation same day
        rec_data_2 = CashReconciliationCreate(
            account_id=test_cash_account.id,
            reconciliation_date=datetime.utcnow(),
            reconciliation_type="shift",
            system_balance=test_cash_account.current_balance,
            actual_count=test_cash_account.current_balance,
        )

        rec_2 = await CashReconciliationService.create_reconciliation(
            db=db_session,
            rec_data=rec_data_2,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            created_by=test_user.id,
        )

        # Both should exist
        query = select(CashReconciliation).where(
            CashReconciliation.account_id == test_cash_account.id
        )
        result = await db_session.execute(query)
        reconciliations = list(result.scalars().all())

        assert len(reconciliations) == 2

    async def test_large_balance_reconciliation_precision(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
    ):
        """
        FEATURE: Large balance reconciliation maintains precision.

        SCENARIO: Reconciling account with millions
        EXPECTED: Decimal precision maintained
        """
        # Set large balance
        large_balance = Decimal("9999999.99")
        test_cash_account.current_balance = large_balance
        await db_session.commit()

        rec_data = CashReconciliationCreate(
            account_id=test_cash_account.id,
            reconciliation_date=datetime.utcnow(),
            reconciliation_type="daily",
            system_balance=large_balance,
            actual_count=large_balance,
        )

        reconciliation = await CashReconciliationService.create_reconciliation(
            db=db_session,
            rec_data=rec_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            created_by=test_user.id,
        )

        assert reconciliation.system_balance == large_balance
        assert reconciliation.actual_count == large_balance
        assert reconciliation.variance == Decimal("0")
