"""
P0-2: Refunds Create Withdrawals - Test Specifications

CRITICAL FINANCIAL FUNCTIONALITY
===============================
This test suite verifies that refund operations automatically create
corresponding withdrawal transactions and accurately decrease cash balances.

Requirements:
- Every refund MUST create a withdrawal transaction
- Cash account balance MUST decrease by refund amount
- Withdrawal MUST reference both original sale and refund record
- MUST work for all refund methods (cash, mpesa, card, bank_transfer)
- Balance integrity MUST be maintained - no money created or lost
- Cannot refund more than original sale amount
- Insufficient funds must be handled gracefully

Coverage Target: 100% (Critical financial path)
"""

import pytest
from datetime import datetime
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.modules.sales.service import SaleService
from app.modules.sales.schemas import SaleCreate, SaleUpdate, RefundCreate
from app.modules.sales.models import Sale, SaleItem, PaymentMethod, PaymentStatus, SaleStatus
from app.modules.financial.service import CashTransactionService
from app.modules.financial.models import CashTransaction, TransactionType
from app.modules.inventory.models import Product

from tests.conftest import assert_balance_integrity, assert_decimal_equal


# ============================================================================
# MARKER: P0-2 TEST SUITE
# ============================================================================

@pytest.mark.asyncio
class TestP02_RefundsCreateWithdrawals:
    """
    P0-2: Refunds must create corresponding withdrawal transactions.

    BUSINESS RULE: Money leaving the business MUST be tracked.
    Refunds reduce cash and must be recorded as withdrawals.
    """

    # ========================================================================
    # HAPPY PATH TESTS - Core Functionality
    # ========================================================================

    async def test_full_refund_creates_withdrawal_transaction(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product: Product,
    ):
        """
        FEATURE: Full refund creates withdrawal transaction.

        SCENARIO: Customer returns all items for full refund
        EXPECTED:
            - Refund sale record created
            - Withdrawal transaction created with type REFUND
            - Transaction amount equals refund amount
            - Cash account balance decreased
            - Transaction references original and refund sales
        """
        # Arrange - First create a completed sale
        initial_balance = test_cash_account.current_balance
        sale_amount = Decimal("100.00")

        # Create initial sale
        sale_data = SaleCreate(
            customer_name="Refund Test Customer",
            items=[
                {
                    "product_id": test_product.id,
                    "product_name": test_product.name,
                    "product_sku": test_product.sku,
                    "quantity": 1,
                    "unit_price": sale_amount,
                    "buying_price": test_product.buying_price,
                    "subtotal": sale_amount,
                    "discount_percentage": Decimal("0"),
                    "discount_amount": Decimal("0"),
                    "total": sale_amount,
                    "stock_before": test_product.current_stock,
                    "stock_after": test_product.current_stock - 1,
                }
            ],
            subtotal=sale_amount,
            total_amount=sale_amount,
            final_amount=sale_amount,
            payment_method=PaymentMethod.CASH,
        )

        original_sale = await SaleService.create(
            db=db_session,
            sale_data=sale_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            cashier_id=test_user.id,
            cashier_name=test_user.full_name,
        )

        # Get balance after sale
        await db_session.refresh(test_cash_account)
        balance_after_sale = test_cash_account.current_balance

        # Get the sale item ID
        await db_session.refresh(original_sale, ["items"])
        sale_item_id = original_sale.items[0].id

        # Act - Process full refund
        refund_data = RefundCreate(
            sale_id=original_sale.id,
            items=[{
                "sale_item_id": sale_item_id,
                "quantity": 1,
            }],
            reason="Customer changed mind",
            refund_amount=sale_amount,
            refund_method=PaymentMethod.CASH,
        )

        refund_sale = await SaleService.create_refund(
            db=db_session,
            refund_data=refund_data,
            tenant_id=test_tenant.id,
            user_id=test_user.id,
        )

        # Assert - Refund sale created
        assert refund_sale is not None, "Refund sale should be created"
        assert refund_sale.status == SaleStatus.REFUNDED, "Refund status should be refunded"
        assert refund_sale.final_amount == -sale_amount, (
            "Refund sale should have negative amount"
        )

        # Assert - Withdrawal transaction created
        query = select(CashTransaction).where(
            CashTransaction.related_sale_id == refund_sale.id
        )
        result = await db_session.execute(query)
        withdrawal = result.scalar_one_or_none()

        assert withdrawal is not None, (
            "CRITICAL: Withdrawal transaction MUST be created for refund. "
            "Money leaving business is untracked!"
        )
        assert withdrawal.transaction_type == TransactionType.REFUND, (
            f"Transaction type should be REFUND, got {withdrawal.transaction_type}"
        )
        assert withdrawal.amount == sale_amount, (
            f"Withdrawal amount should equal refund amount: "
            f"expected {sale_amount}, got {withdrawal.amount}"
        )

        # Assert - Balance decreased
        await db_session.refresh(test_cash_account)
        expected_balance = balance_after_sale - sale_amount
        assert test_cash_account.current_balance == expected_balance, (
            f"Cash balance should decrease by refund amount. "
            f"Expected: {expected_balance}, Got: {test_cash_account.current_balance}"
        )

        # Assert - Balance chain integrity
        assert withdrawal.balance_before == balance_after_sale
        assert withdrawal.balance_after == expected_balance

    async def test_partial_refund_creates_withdrawal(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product: Product,
    ):
        """
        FEATURE: Partial refund creates withdrawal for partial amount.

        SCENARIO: Customer returns 1 of 2 items
        EXPECTED:
            - Withdrawal for partial amount
            - Original sale marked as PARTIALLY_REFUNDED
        """
        # Arrange - Create sale with 2 items
        unit_price = Decimal("50.00")
        total_amount = Decimal("100.00")

        sale_data = SaleCreate(
            customer_name="Partial Refund Customer",
            items=[
                {
                    "product_id": test_product.id,
                    "product_name": test_product.name,
                    "product_sku": test_product.sku,
                    "quantity": 2,
                    "unit_price": unit_price,
                    "buying_price": test_product.buying_price,
                    "subtotal": total_amount,
                    "discount_percentage": Decimal("0"),
                    "discount_amount": Decimal("0"),
                    "total": total_amount,
                    "stock_before": test_product.current_stock,
                    "stock_after": test_product.current_stock - 2,
                }
            ],
            subtotal=total_amount,
            total_amount=total_amount,
            final_amount=total_amount,
            payment_method=PaymentMethod.CASH,
        )

        original_sale = await SaleService.create(
            db=db_session,
            sale_data=sale_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            cashier_id=test_user.id,
            cashier_name=test_user.full_name,
        )

        await db_session.refresh(test_cash_account)
        balance_after_sale = test_cash_account.current_balance

        # Get the sale item
        await db_session.refresh(original_sale, ["items"])
        sale_item_id = original_sale.items[0].id

        # Act - Partial refund (1 of 2 items)
        partial_refund_amount = unit_price  # Just 1 item
        refund_data = RefundCreate(
            sale_id=original_sale.id,
            items=[{
                "sale_item_id": sale_item_id,
                "quantity": 1,  # Only 1 item refunded
            }],
            reason="Defective item",
            refund_amount=partial_refund_amount,
            refund_method=PaymentMethod.CASH,
        )

        refund_sale = await SaleService.create_refund(
            db=db_session,
            refund_data=refund_data,
            tenant_id=test_tenant.id,
            user_id=test_user.id,
        )

        # Assert - Original sale status
        await db_session.refresh(original_sale)
        assert original_sale.status == SaleStatus.PARTIALLY_REFUNDED, (
            "Original sale should be marked as partially refunded"
        )

        # Assert - Withdrawal created
        query = select(CashTransaction).where(
            CashTransaction.related_sale_id == refund_sale.id
        )
        result = await db_session.execute(query)
        withdrawal = result.scalar_one_or_none()

        assert withdrawal is not None, "Partial refund must create withdrawal"
        assert withdrawal.amount == partial_refund_amount, (
            f"Withdrawal should be for partial amount. "
            f"Expected {partial_refund_amount}, got {withdrawal.amount}"
        )

        # Assert - Balance decreased by partial amount
        await db_session.refresh(test_cash_account)
        expected_balance = balance_after_sale - partial_refund_amount
        assert test_cash_account.current_balance == expected_balance

    async def test_mpesa_refund_withdraws_from_mpesa_account(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_mpesa_account,
        test_product: Product,
    ):
        """
        FEATURE: M-Pesa refund creates withdrawal from M-Pesa account.

        SCENARIO: Original sale was M-Pesa, refund should be from M-Pesa
        EXPECTED:
            - Withdrawal from M-Pesa account
            - Not from cash box
        """
        # Arrange - Create M-Pesa sale
        sale_amount = Decimal("150.00")

        sale_data = SaleCreate(
            customer_name="M-Pesa Customer",
            customer_phone="+254722222222",
            items=[
                {
                    "product_id": test_product.id,
                    "product_name": test_product.name,
                    "product_sku": test_product.sku,
                    "quantity": 1,
                    "unit_price": sale_amount,
                    "buying_price": test_product.buying_price,
                    "subtotal": sale_amount,
                    "discount_percentage": Decimal("0"),
                    "discount_amount": Decimal("0"),
                    "total": sale_amount,
                    "stock_before": test_product.current_stock,
                    "stock_after": test_product.current_stock - 1,
                }
            ],
            subtotal=sale_amount,
            total_amount=sale_amount,
            final_amount=sale_amount,
            payment_method=PaymentMethod.MPESA,
            mpesa_phone="+254722222222",
        )

        original_sale = await SaleService.create(
            db=db_session,
            sale_data=sale_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            cashier_id=test_user.id,
            cashier_name=test_user.full_name,
        )

        await db_session.refresh(test_mpesa_account)
        balance_after_sale = test_mpesa_account.current_balance

        # Get sale item
        await db_session.refresh(original_sale, ["items"])
        sale_item_id = original_sale.items[0].id

        # Act - M-Pesa refund
        refund_data = RefundCreate(
            sale_id=original_sale.id,
            items=[{
                "sale_item_id": sale_item_id,
                "quantity": 1,
            }],
            reason="Return to M-Pesa",
            refund_amount=sale_amount,
            refund_method=PaymentMethod.MPESA,
        )

        refund_sale = await SaleService.create_refund(
            db=db_session,
            refund_data=refund_data,
            tenant_id=test_tenant.id,
            user_id=test_user.id,
        )

        # Assert - Withdrawal from M-Pesa account
        query = select(CashTransaction).where(
            CashTransaction.related_sale_id == refund_sale.id
        )
        result = await db_session.execute(query)
        withdrawal = result.scalar_one_or_none()

        assert withdrawal is not None
        assert withdrawal.account_id == test_mpesa_account.id, (
            f"M-Pesa refund should withdraw from M-Pesa account. "
            f"Expected account {test_mpesa_account.id}, got {withdrawal.account_id}"
        )

        # Assert - M-Pesa balance decreased
        await db_session.refresh(test_mpesa_account)
        expected_balance = balance_after_sale - sale_amount
        assert test_mpesa_account.current_balance == expected_balance

    # ========================================================================
    # BALANCE INTEGRITY TESTS - CRITICAL
    # ========================================================================

    async def test_refund_maintains_balance_integrity(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product: Product,
    ):
        """
        CRITICAL: Balance must remain accurate after sale and refund.

        SCENARIO: Process sale, then refund
        EXPECTED: Balance returns to original (plus any net activity)
        """
        # Arrange
        initial_balance = test_cash_account.current_balance
        sale_amount = Decimal("200.00")

        # Create sale
        sale_data = SaleCreate(
            customer_name="Integrity Test Customer",
            items=[
                {
                    "product_id": test_product.id,
                    "product_name": test_product.name,
                    "product_sku": test_product.sku,
                    "quantity": 2,
                    "unit_price": Decimal("100.00"),
                    "buying_price": test_product.buying_price,
                    "subtotal": sale_amount,
                    "discount_percentage": Decimal("0"),
                    "discount_amount": Decimal("0"),
                    "total": sale_amount,
                    "stock_before": test_product.current_stock,
                    "stock_after": test_product.current_stock - 2,
                }
            ],
            subtotal=sale_amount,
            total_amount=sale_amount,
            final_amount=sale_amount,
            payment_method=PaymentMethod.CASH,
        )

        sale = await SaleService.create(
            db=db_session,
            sale_data=sale_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            cashier_id=test_user.id,
            cashier_name=test_user.full_name,
        )

        # Get sale item
        await db_session.refresh(sale, ["items"])
        sale_item_id = sale.items[0].id

        # Process full refund
        refund_data = RefundCreate(
            sale_id=sale.id,
            items=[{
                "sale_item_id": sale_item_id,
                "quantity": 2,
            }],
            reason="Complete return",
            refund_amount=sale_amount,
            refund_method=PaymentMethod.CASH,
        )

        refund = await SaleService.create_refund(
            db=db_session,
            refund_data=refund_data,
            tenant_id=test_tenant.id,
            user_id=test_user.id,
        )

        # Assert - Balance returns to original
        await db_session.refresh(test_cash_account)
        assert test_cash_account.current_balance == initial_balance, (
            f"After full refund, balance should return to original. "
            f"Expected: {initial_balance}, Got: {test_cash_account.current_balance}"
        )

        # Assert - All transactions for this account
        query = select(CashTransaction).where(
            CashTransaction.account_id == test_cash_account.id
        ).order_by(CashTransaction.transaction_date)
        result = await db_session.execute(query)
        transactions = list(result.scalars().all())

        # Verify balance integrity
        assert_balance_integrity(test_cash_account, transactions)

    async def test_multiple_partial_refunds_balance_chain(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product: Product,
    ):
        """
        CRITICAL: Multiple refunds maintain correct balance chain.

        SCENARIO: Sale of 3 items, refund 1 at a time
        EXPECTED: Each refund correctly decreases balance
        """
        # Arrange - Sale with 3 items
        unit_price = Decimal("100.00")
        total_amount = Decimal("300.00")

        sale_data = SaleCreate(
            customer_name="Multi-Refund Customer",
            items=[
                {
                    "product_id": test_product.id,
                    "product_name": test_product.name,
                    "product_sku": test_product.sku,
                    "quantity": 3,
                    "unit_price": unit_price,
                    "buying_price": test_product.buying_price,
                    "subtotal": total_amount,
                    "discount_percentage": Decimal("0"),
                    "discount_amount": Decimal("0"),
                    "total": total_amount,
                    "stock_before": test_product.current_stock,
                    "stock_after": test_product.current_stock - 3,
                }
            ],
            subtotal=total_amount,
            total_amount=total_amount,
            final_amount=total_amount,
            payment_method=PaymentMethod.CASH,
        )

        sale = await SaleService.create(
            db=db_session,
            sale_data=sale_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            cashier_id=test_user.id,
            cashier_name=test_user.full_name,
        )

        await db_session.refresh(test_cash_account)
        balance_after_sale = test_cash_account.current_balance

        # Get sale item
        await db_session.refresh(sale, ["items"])
        sale_item_id = sale.items[0].id

        # Process 3 partial refunds
        expected_balance = balance_after_sale
        for i in range(3):
            refund_data = RefundCreate(
                sale_id=sale.id,
                items=[{
                    "sale_item_id": sale_item_id,
                    "quantity": 1,
                }],
                reason=f"Partial refund {i + 1}",
                refund_amount=unit_price,
                refund_method=PaymentMethod.CASH,
            )

            # Need to refresh to get updated quantities
            await db_session.refresh(sale, ["items"])

            refund = await SaleService.create_refund(
                db=db_session,
                refund_data=refund_data,
                tenant_id=test_tenant.id,
                user_id=test_user.id,
            )

            expected_balance -= unit_price

            # Verify balance after each refund
            await db_session.refresh(test_cash_account)
            assert test_cash_account.current_balance == expected_balance, (
                f"Balance incorrect after refund {i + 1}"
            )

    # ========================================================================
    # VALIDATION AND ERROR TESTS
    # ========================================================================

    async def test_cannot_refund_more_than_original(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product: Product,
    ):
        """
        FEATURE: Cannot refund more than original sale amount.

        SCENARIO: Attempt to refund more than sale
        EXPECTED: Error raised, no refund processed
        """
        # Arrange
        sale_amount = Decimal("100.00")

        sale_data = SaleCreate(
            customer_name="Over-Refund Test",
            items=[
                {
                    "product_id": test_product.id,
                    "product_name": test_product.name,
                    "product_sku": test_product.sku,
                    "quantity": 1,
                    "unit_price": sale_amount,
                    "buying_price": test_product.buying_price,
                    "subtotal": sale_amount,
                    "discount_percentage": Decimal("0"),
                    "discount_amount": Decimal("0"),
                    "total": sale_amount,
                    "stock_before": test_product.current_stock,
                    "stock_after": test_product.current_stock - 1,
                }
            ],
            subtotal=sale_amount,
            total_amount=sale_amount,
            final_amount=sale_amount,
            payment_method=PaymentMethod.CASH,
        )

        sale = await SaleService.create(
            db=db_session,
            sale_data=sale_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            cashier_id=test_user.id,
            cashier_name=test_user.full_name,
        )

        await db_session.refresh(sale, ["items"])
        sale_item_id = sale.items[0].id

        # Act & Assert - Attempt to refund more
        refund_data = RefundCreate(
            sale_id=sale.id,
            items=[{
                "sale_item_id": sale_item_id,
                "quantity": 1,
            }],
            reason="Attempting over-refund",
            refund_amount=Decimal("150.00"),  # More than original
            refund_method=PaymentMethod.CASH,
        )

        with pytest.raises(ValueError) as exc_info:
            await SaleService.create_refund(
                db=db_session,
                refund_data=refund_data,
                tenant_id=test_tenant.id,
                user_id=test_user.id,
            )

        assert "cannot refund more" in str(exc_info.value).lower() or \
               "exceeds" in str(exc_info.value).lower()

    async def test_cannot_refund_already_refunded_sale(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product: Product,
    ):
        """
        FEATURE: Cannot refund an already fully refunded sale.

        SCENARIO: Attempt to refund a refunded sale
        EXPECTED: Error raised
        """
        # Arrange - Create and fully refund sale
        sale_amount = Decimal("100.00")

        sale_data = SaleCreate(
            customer_name="Double Refund Test",
            items=[
                {
                    "product_id": test_product.id,
                    "product_name": test_product.name,
                    "product_sku": test_product.sku,
                    "quantity": 1,
                    "unit_price": sale_amount,
                    "buying_price": test_product.buying_price,
                    "subtotal": sale_amount,
                    "discount_percentage": Decimal("0"),
                    "discount_amount": Decimal("0"),
                    "total": sale_amount,
                    "stock_before": test_product.current_stock,
                    "stock_after": test_product.current_stock - 1,
                }
            ],
            subtotal=sale_amount,
            total_amount=sale_amount,
            final_amount=sale_amount,
            payment_method=PaymentMethod.CASH,
        )

        sale = await SaleService.create(
            db=db_session,
            sale_data=sale_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            cashier_id=test_user.id,
            cashier_name=test_user.full_name,
        )

        await db_session.refresh(sale, ["items"])
        sale_item_id = sale.items[0].id

        # First refund
        refund_data = RefundCreate(
            sale_id=sale.id,
            items=[{
                "sale_item_id": sale_item_id,
                "quantity": 1,
            }],
            reason="First refund",
            refund_amount=sale_amount,
            refund_method=PaymentMethod.CASH,
        )

        await SaleService.create_refund(
            db=db_session,
            refund_data=refund_data,
            tenant_id=test_tenant.id,
            user_id=test_user.id,
        )

        # Act & Assert - Attempt second refund
        with pytest.raises(ValueError) as exc_info:
            await SaleService.create_refund(
                db=db_session,
                refund_data=refund_data,
                tenant_id=test_tenant.id,
                user_id=test_user.id,
            )

        assert "already refunded" in str(exc_info.value).lower()

    async def test_refund_insufficient_funds(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product: Product,
    ):
        """
        FEATURE: Refund fails if insufficient funds in account.

        SCENARIO: Account has less than refund amount
        EXPECTED:
            - Error raised
            - Balance unchanged
            - No partial refund
        """
        # Arrange - Create sale first
        sale_amount = Decimal("100.00")

        sale_data = SaleCreate(
            customer_name="Insufficient Funds Test",
            items=[
                {
                    "product_id": test_product.id,
                    "product_name": test_product.name,
                    "product_sku": test_product.sku,
                    "quantity": 1,
                    "unit_price": sale_amount,
                    "buying_price": test_product.buying_price,
                    "subtotal": sale_amount,
                    "discount_percentage": Decimal("0"),
                    "discount_amount": Decimal("0"),
                    "total": sale_amount,
                    "stock_before": test_product.current_stock,
                    "stock_after": test_product.current_stock - 1,
                }
            ],
            subtotal=sale_amount,
            total_amount=sale_amount,
            final_amount=sale_amount,
            payment_method=PaymentMethod.CASH,
        )

        sale = await SaleService.create(
            db=db_session,
            sale_data=sale_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            cashier_id=test_user.id,
            cashier_name=test_user.full_name,
        )

        # Manually drain the account (simulating other withdrawals)
        test_cash_account.current_balance = Decimal("10.00")
        await db_session.commit()

        await db_session.refresh(sale, ["items"])
        sale_item_id = sale.items[0].id

        # Act & Assert - Attempt refund with insufficient funds
        refund_data = RefundCreate(
            sale_id=sale.id,
            items=[{
                "sale_item_id": sale_item_id,
                "quantity": 1,
            }],
            reason="Insufficient funds test",
            refund_amount=sale_amount,
            refund_method=PaymentMethod.CASH,
        )

        with pytest.raises(ValueError) as exc_info:
            await SaleService.create_refund(
                db=db_session,
                refund_data=refund_data,
                tenant_id=test_tenant.id,
                user_id=test_user.id,
            )

        assert "insufficient" in str(exc_info.value).lower()

        # Verify balance unchanged
        await db_session.refresh(test_cash_account)
        assert test_cash_account.current_balance == Decimal("10.00")

    # ========================================================================
    # STOCK RESTORATION TESTS
    # ========================================================================

    async def test_refund_restores_stock(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product: Product,
    ):
        """
        FEATURE: Refund restores inventory stock.

        SCENARIO: Refund processed
        EXPECTED: Stock returned to original level
        """
        # Arrange
        original_stock = test_product.current_stock
        sale_quantity = 2
        sale_amount = Decimal("200.00")

        sale_data = SaleCreate(
            customer_name="Stock Restore Test",
            items=[
                {
                    "product_id": test_product.id,
                    "product_name": test_product.name,
                    "product_sku": test_product.sku,
                    "quantity": sale_quantity,
                    "unit_price": Decimal("100.00"),
                    "buying_price": test_product.buying_price,
                    "subtotal": sale_amount,
                    "discount_percentage": Decimal("0"),
                    "discount_amount": Decimal("0"),
                    "total": sale_amount,
                    "stock_before": original_stock,
                    "stock_after": original_stock - sale_quantity,
                }
            ],
            subtotal=sale_amount,
            total_amount=sale_amount,
            final_amount=sale_amount,
            payment_method=PaymentMethod.CASH,
        )

        sale = await SaleService.create(
            db=db_session,
            sale_data=sale_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            cashier_id=test_user.id,
            cashier_name=test_user.full_name,
        )

        # Verify stock decreased
        await db_session.refresh(test_product)
        assert test_product.current_stock == original_stock - sale_quantity

        # Get sale item
        await db_session.refresh(sale, ["items"])
        sale_item_id = sale.items[0].id

        # Act - Refund
        refund_data = RefundCreate(
            sale_id=sale.id,
            items=[{
                "sale_item_id": sale_item_id,
                "quantity": sale_quantity,
            }],
            reason="Stock restore test",
            refund_amount=sale_amount,
            refund_method=PaymentMethod.CASH,
        )

        await SaleService.create_refund(
            db=db_session,
            refund_data=refund_data,
            tenant_id=test_tenant.id,
            user_id=test_user.id,
        )

        # Assert - Stock restored
        await db_session.refresh(test_product)
        assert test_product.current_stock == original_stock, (
            f"Stock should be restored to original. "
            f"Expected: {original_stock}, Got: {test_product.current_stock}"
        )

    # ========================================================================
    # INTEGRATION TESTS
    # ========================================================================

    async def test_complete_refund_flow_with_audit_trail(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product: Product,
    ):
        """
        FEATURE: Complete refund flow creates full audit trail.

        SCENARIO: Process sale then refund
        EXPECTED:
            - Sale creates deposit transaction
            - Refund creates withdrawal transaction
            - Both reference correct sales
            - Balance returns to original
        """
        # Arrange
        initial_balance = test_cash_account.current_balance
        sale_amount = Decimal("150.00")

        # Create sale
        sale_data = SaleCreate(
            customer_name="Full Flow Customer",
            items=[
                {
                    "product_id": test_product.id,
                    "product_name": test_product.name,
                    "product_sku": test_product.sku,
                    "quantity": 1,
                    "unit_price": sale_amount,
                    "buying_price": test_product.buying_price,
                    "subtotal": sale_amount,
                    "discount_percentage": Decimal("0"),
                    "discount_amount": Decimal("0"),
                    "total": sale_amount,
                    "stock_before": test_product.current_stock,
                    "stock_after": test_product.current_stock - 1,
                }
            ],
            subtotal=sale_amount,
            total_amount=sale_amount,
            final_amount=sale_amount,
            payment_method=PaymentMethod.CASH,
        )

        sale = await SaleService.create(
            db=db_session,
            sale_data=sale_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            cashier_id=test_user.id,
            cashier_name=test_user.full_name,
        )

        await db_session.refresh(sale, ["items"])
        sale_item_id = sale.items[0].id

        # Process refund
        refund_data = RefundCreate(
            sale_id=sale.id,
            items=[{
                "sale_item_id": sale_item_id,
                "quantity": 1,
            }],
            reason="Complete flow test",
            refund_amount=sale_amount,
            refund_method=PaymentMethod.CASH,
        )

        refund = await SaleService.create_refund(
            db=db_session,
            refund_data=refund_data,
            tenant_id=test_tenant.id,
            user_id=test_user.id,
        )

        # Assert - All transactions created
        query = select(CashTransaction).where(
            CashTransaction.account_id == test_cash_account.id
        ).order_by(CashTransaction.transaction_date)
        result = await db_session.execute(query)
        transactions = list(result.scalars().all())

        assert len(transactions) == 2, "Should have 2 transactions (deposit + withdrawal)"

        # First transaction - deposit from sale
        deposit = transactions[0]
        assert deposit.transaction_type == TransactionType.SALE_DEPOSIT
        assert deposit.amount == sale_amount
        assert deposit.related_sale_id == sale.id

        # Second transaction - withdrawal for refund
        withdrawal = transactions[1]
        assert withdrawal.transaction_type == TransactionType.REFUND
        assert withdrawal.amount == sale_amount
        assert withdrawal.related_sale_id == refund.id

        # Balance returns to original
        await db_session.refresh(test_cash_account)
        assert test_cash_account.current_balance == initial_balance


# ============================================================================
# EDGE CASES
# ============================================================================

@pytest.mark.asyncio
class TestP02_EdgeCases:
    """Edge case tests for refunds."""

    async def test_refund_zero_amount(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product: Product,
    ):
        """
        FEATURE: Zero amount refund handling.

        SCENARIO: Refund with zero amount
        EXPECTED: No withdrawal created or handled gracefully
        """
        # This tests edge case of zero-value refund
        pytest.skip("Edge case - zero refund amount handling needs business decision")

    async def test_refund_different_payment_method_than_original(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_mpesa_account,
        test_product: Product,
    ):
        """
        FEATURE: Refund to different payment method.

        SCENARIO: Sale was cash, refund to M-Pesa
        EXPECTED:
            - Withdrawal from M-Pesa account (not cash box)
            - Or business rule prevents this
        """
        # This tests payment method mismatch handling
        pytest.skip("Payment method change on refund needs business decision")

    async def test_concurrent_refunds_same_sale(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product: Product,
    ):
        """
        FEATURE: Concurrent refund requests handled correctly.

        SCENARIO: Two refund requests for same sale at same time
        EXPECTED: Only one succeeds, or proper locking
        """
        # This tests concurrency handling
        pytest.skip("Requires concurrent execution testing implementation")
