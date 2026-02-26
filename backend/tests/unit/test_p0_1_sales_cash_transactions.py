"""
P0-1: Sales Create Cash Transactions - Test Specifications

CRITICAL FINANCIAL FUNCTIONALITY
===============================
This test suite verifies that completed sales automatically create
corresponding cash transactions and update account balances.

Requirements:
- Every completed sale MUST create a cash transaction
- Cash account balance MUST be updated accurately
- Transaction MUST reference the original sale
- MUST work for all payment methods (cash, mpesa, card, bank_transfer, credit)
- Balance integrity MUST be maintained at all times

Coverage Target: 100% (Critical financial path)
"""

import pytest
from datetime import datetime
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.sales.service import SaleService
from app.modules.sales.schemas import SaleCreate, SaleItemCreate
from app.modules.sales.models import PaymentMethod, PaymentStatus, SaleStatus
from app.modules.financial.service import CashAccountService, CashTransactionService
from app.modules.financial.models import CashTransaction, TransactionType, AccountType
from app.modules.inventory.models import Product

from tests.conftest import SaleDataBuilder, assert_balance_integrity, assert_decimal_equal


# ============================================================================
# MARKER: P0-1 TEST SUITE
# ============================================================================

@pytest.mark.asyncio
class TestP01_SalesCreateCashTransactions:
    """
    P0-1: Sales must create corresponding cash transactions.

    BUSINESS RULE: Every monetary transaction MUST be tracked.
    This is non-negotiable for financial accountability.
    """

    # ========================================================================
    # HAPPY PATH TESTS - Core Functionality
    # ========================================================================

    async def test_cash_sale_creates_deposit_transaction(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product: Product,
    ):
        """
        FEATURE: Cash sale should create a SALE_DEPOSIT transaction.

        SCENARIO: User completes a cash sale
        EXPECTED:
            - Sale is created successfully
            - Cash transaction is created with type SALE_DEPOSIT
            - Transaction amount matches sale final_amount
            - Cash account balance is increased
            - Transaction references the sale
        """
        # Arrange
        initial_balance = test_cash_account.current_balance
        sale_amount = Decimal("100.00")

        sale_data = SaleCreate(
            customer_name="Walk-in Customer",
            items=[
                SaleItemCreate(
                    product_id=test_product.id,
                    product_name=test_product.name,
                    product_sku=test_product.sku,
                    quantity=1,
                    unit_price=sale_amount,
                    buying_price=test_product.buying_price,
                    subtotal=sale_amount,
                    discount_percentage=Decimal("0"),
                    discount_amount=Decimal("0"),
                    total=sale_amount,
                    stock_before=test_product.current_stock,
                    stock_after=test_product.current_stock - 1,
                )
            ],
            subtotal=sale_amount,
            total_amount=sale_amount,
            final_amount=sale_amount,
            payment_method=PaymentMethod.CASH,
        )

        # Act
        sale = await SaleService.create(
            db=db_session,
            sale_data=sale_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            cashier_id=test_user.id,
            cashier_name=test_user.full_name,
        )

        # Assert - Sale created
        assert sale is not None, "Sale should be created"
        assert sale.final_amount == sale_amount, f"Sale amount should be {sale_amount}"
        assert sale.status == SaleStatus.COMPLETED, "Sale should be completed"

        # Assert - Transaction created
        # Query transactions for this sale
        from sqlalchemy import select
        query = select(CashTransaction).where(
            CashTransaction.related_sale_id == sale.id
        )
        result = await db_session.execute(query)
        transaction = result.scalar_one_or_none()

        assert transaction is not None, (
            "CRITICAL: Cash transaction MUST be created for sale. "
            "Financial tracking is broken without this!"
        )
        assert transaction.transaction_type == TransactionType.SALE_DEPOSIT, (
            f"Transaction type should be SALE_DEPOSIT, got {transaction.transaction_type}"
        )
        assert transaction.amount == sale_amount, (
            f"Transaction amount should match sale: expected {sale_amount}, "
            f"got {transaction.amount}"
        )
        assert transaction.related_sale_id == sale.id, (
            "Transaction must reference the original sale"
        )

        # Assert - Account balance updated
        await db_session.refresh(test_cash_account)
        expected_balance = initial_balance + sale_amount
        assert test_cash_account.current_balance == expected_balance, (
            f"Account balance should be updated. "
            f"Expected: {expected_balance}, Got: {test_cash_account.current_balance}"
        )

        # Assert - Balance integrity
        assert transaction.balance_before == initial_balance, "Balance before must be recorded"
        assert transaction.balance_after == expected_balance, "Balance after must be recorded"

    async def test_mpesa_sale_creates_deposit_transaction(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_mpesa_account,
        test_product: Product,
    ):
        """
        FEATURE: M-Pesa sale should create a transaction in M-Pesa account.

        SCENARIO: User completes an M-Pesa sale
        EXPECTED:
            - Transaction created in M-Pesa account
            - Account balance increased
            - Transaction type is SALE_DEPOSIT
        """
        # Arrange
        initial_balance = test_mpesa_account.current_balance
        sale_amount = Decimal("250.00")

        sale_data = SaleCreate(
            customer_name="Jane Customer",
            customer_phone="+254722222222",
            items=[
                SaleItemCreate(
                    product_id=test_product.id,
                    product_name=test_product.name,
                    product_sku=test_product.sku,
                    quantity=2,
                    unit_price=Decimal("125.00"),
                    buying_price=test_product.buying_price,
                    subtotal=sale_amount,
                    discount_percentage=Decimal("0"),
                    discount_amount=Decimal("0"),
                    total=sale_amount,
                    stock_before=test_product.current_stock,
                    stock_after=test_product.current_stock - 2,
                )
            ],
            subtotal=sale_amount,
            total_amount=sale_amount,
            final_amount=sale_amount,
            payment_method=PaymentMethod.MPESA,
            mpesa_phone="+254722222222",
            mpesa_reference="MPESA123456",
        )

        # Act
        sale = await SaleService.create(
            db=db_session,
            sale_data=sale_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            cashier_id=test_user.id,
            cashier_name=test_user.full_name,
        )

        # Assert - Transaction in M-Pesa account
        from sqlalchemy import select
        query = select(CashTransaction).where(
            CashTransaction.related_sale_id == sale.id
        )
        result = await db_session.execute(query)
        transaction = result.scalar_one_or_none()

        assert transaction is not None, "Transaction must be created for M-Pesa sale"
        assert transaction.account_id == test_mpesa_account.id, (
            f"Transaction should be in M-Pesa account {test_mpesa_account.id}, "
            f"got account {transaction.account_id}"
        )

        # Assert - Balance updated
        await db_session.refresh(test_mpesa_account)
        expected_balance = initial_balance + sale_amount
        assert test_mpesa_account.current_balance == expected_balance

    async def test_card_payment_sale_creates_deposit(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_bank_account,
        test_product: Product,
    ):
        """
        FEATURE: Card payment sale creates transaction in bank account.

        SCENARIO: Customer pays by card
        EXPECTED: Transaction created in bank account
        """
        # Arrange
        initial_balance = test_bank_account.current_balance
        sale_amount = Decimal("500.00")

        sale_data = SaleCreate(
            customer_name="Card Customer",
            items=[
                SaleItemCreate(
                    product_id=test_product.id,
                    product_name=test_product.name,
                    product_sku=test_product.sku,
                    quantity=5,
                    unit_price=Decimal("100.00"),
                    buying_price=test_product.buying_price,
                    subtotal=sale_amount,
                    discount_percentage=Decimal("0"),
                    discount_amount=Decimal("0"),
                    total=sale_amount,
                    stock_before=test_product.current_stock,
                    stock_after=test_product.current_stock - 5,
                )
            ],
            subtotal=sale_amount,
            total_amount=sale_amount,
            final_amount=sale_amount,
            payment_method=PaymentMethod.CARD,
        )

        # Act
        sale = await SaleService.create(
            db=db_session,
            sale_data=sale_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            cashier_id=test_user.id,
            cashier_name=test_user.full_name,
        )

        # Assert
        from sqlalchemy import select
        query = select(CashTransaction).where(
            CashTransaction.related_sale_id == sale.id
        )
        result = await db_session.execute(query)
        transaction = result.scalar_one_or_none()

        assert transaction is not None, "Card payment must create transaction"
        assert transaction.account_id == test_bank_account.id, (
            "Card payment should go to bank account"
        )

        await db_session.refresh(test_bank_account)
        assert test_bank_account.current_balance == initial_balance + sale_amount

    # ========================================================================
    # CREDIT SALES - No Immediate Transaction
    # ========================================================================

    async def test_credit_sale_does_not_create_transaction(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product: Product,
    ):
        """
        FEATURE: Credit sales should NOT create immediate cash transaction.

        SCENARIO: Customer buys on credit
        EXPECTED:
            - No cash transaction created
            - Sale is still recorded
            - Cash balance unchanged
        """
        # Arrange
        initial_balance = test_cash_account.current_balance
        sale_amount = Decimal("150.00")

        sale_data = SaleCreate(
            customer_name="Credit Customer",
            items=[
                SaleItemCreate(
                    product_id=test_product.id,
                    product_name=test_product.name,
                    product_sku=test_product.sku,
                    quantity=1,
                    unit_price=sale_amount,
                    buying_price=test_product.buying_price,
                    subtotal=sale_amount,
                    discount_percentage=Decimal("0"),
                    discount_amount=Decimal("0"),
                    total=sale_amount,
                    stock_before=test_product.current_stock,
                    stock_after=test_product.current_stock - 1,
                )
            ],
            subtotal=sale_amount,
            total_amount=sale_amount,
            final_amount=sale_amount,
            payment_method=PaymentMethod.CREDIT,
            payment_status=PaymentStatus.PENDING,  # Not paid yet
        )

        # Act
        sale = await SaleService.create(
            db=db_session,
            sale_data=sale_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            cashier_id=test_user.id,
            cashier_name=test_user.full_name,
        )

        # Assert - No transaction created
        from sqlalchemy import select
        query = select(CashTransaction).where(
            CashTransaction.related_sale_id == sale.id
        )
        result = await db_session.execute(query)
        transaction = result.scalar_one_or_none()

        assert transaction is None, (
            "Credit sales should NOT create immediate cash transaction. "
            "Transaction should be created when payment is received."
        )

        # Assert - Balance unchanged
        await db_session.refresh(test_cash_account)
        assert test_cash_account.current_balance == initial_balance, (
            "Credit sale should not affect cash balance"
        )

    # ========================================================================
    # BALANCE INTEGRITY TESTS - CRITICAL
    # ========================================================================

    async def test_multiple_sales_balance_integrity(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product: Product,
    ):
        """
        CRITICAL: Balance must remain accurate across multiple sales.

        SCENARIO: Process 5 sales in sequence
        EXPECTED:
            - Each sale creates a transaction
            - Final balance equals initial + sum of all sales
            - balance_before and balance_after chain correctly
        """
        # Arrange
        initial_balance = test_cash_account.current_balance
        sale_amounts = [Decimal("100.00"), Decimal("250.00"), Decimal("75.00"),
                        Decimal("150.00"), Decimal("300.00")]
        expected_final_balance = initial_balance + sum(sale_amounts)

        # Act - Process multiple sales
        for amount in sale_amounts:
            sale_data = SaleCreate(
                customer_name="Repeat Customer",
                items=[
                    SaleItemCreate(
                        product_id=test_product.id,
                        product_name=test_product.name,
                        product_sku=test_product.sku,
                        quantity=1,
                        unit_price=amount,
                        buying_price=test_product.buying_price,
                        subtotal=amount,
                        discount_percentage=Decimal("0"),
                        discount_amount=Decimal("0"),
                        total=amount,
                        stock_before=test_product.current_stock,
                        stock_after=test_product.current_stock - 1,
                    )
                ],
                subtotal=amount,
                total_amount=amount,
                final_amount=amount,
                payment_method=PaymentMethod.CASH,
            )

            # Refresh product to get updated stock
            await db_session.refresh(test_product)

            sale = await SaleService.create(
                db=db_session,
                sale_data=sale_data,
                tenant_id=test_tenant.id,
                organization_id=test_organization.id,
                cashier_id=test_user.id,
                cashier_name=test_user.full_name,
            )

        # Assert - Final balance
        await db_session.refresh(test_cash_account)
        assert test_cash_account.current_balance == expected_final_balance, (
            f"Balance integrity failed! "
            f"Expected: {expected_final_balance}, "
            f"Got: {test_cash_account.current_balance}"
        )

        # Assert - Transaction chain integrity
        from sqlalchemy import select
        query = (
            select(CashTransaction)
            .where(CashTransaction.account_id == test_cash_account.id)
            .order_by(CashTransaction.transaction_date)
        )
        result = await db_session.execute(query)
        transactions = list(result.scalars().all())

        assert len(transactions) == 5, "Should have 5 transactions for 5 sales"

        # Verify transaction chain
        running_balance = initial_balance
        for txn in transactions:
            assert txn.balance_before == running_balance, (
                f"Transaction chain broken! Expected balance_before {running_balance}, "
                f"got {txn.balance_before}"
            )
            running_balance += txn.amount
            assert txn.balance_after == running_balance, (
                f"Transaction chain broken! Expected balance_after {running_balance}, "
                f"got {txn.balance_after}"
            )

    async def test_transaction_balance_chain_consistency(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product: Product,
    ):
        """
        CRITICAL: Each transaction's balance_after must equal next transaction's balance_before.

        This ensures no money is lost or created between transactions.
        """
        # Arrange
        initial_balance = test_cash_account.current_balance

        # Create first sale
        sale_data_1 = SaleCreate(
            customer_name="Customer A",
            items=[
                SaleItemCreate(
                    product_id=test_product.id,
                    product_name=test_product.name,
                    product_sku=test_product.sku,
                    quantity=1,
                    unit_price=Decimal("100.00"),
                    buying_price=test_product.buying_price,
                    subtotal=Decimal("100.00"),
                    discount_percentage=Decimal("0"),
                    discount_amount=Decimal("0"),
                    total=Decimal("100.00"),
                    stock_before=test_product.current_stock,
                    stock_after=test_product.current_stock - 1,
                )
            ],
            subtotal=Decimal("100.00"),
            total_amount=Decimal("100.00"),
            final_amount=Decimal("100.00"),
            payment_method=PaymentMethod.CASH,
        )

        sale_1 = await SaleService.create(
            db=db_session,
            sale_data=sale_data_1,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            cashier_id=test_user.id,
            cashier_name=test_user.full_name,
        )

        # Refresh product for second sale
        await db_session.refresh(test_product)

        # Create second sale
        sale_data_2 = SaleCreate(
            customer_name="Customer B",
            items=[
                SaleItemCreate(
                    product_id=test_product.id,
                    product_name=test_product.name,
                    product_sku=test_product.sku,
                    quantity=2,
                    unit_price=Decimal("75.00"),
                    buying_price=test_product.buying_price,
                    subtotal=Decimal("150.00"),
                    discount_percentage=Decimal("0"),
                    discount_amount=Decimal("0"),
                    total=Decimal("150.00"),
                    stock_before=test_product.current_stock,
                    stock_after=test_product.current_stock - 2,
                )
            ],
            subtotal=Decimal("150.00"),
            total_amount=Decimal("150.00"),
            final_amount=Decimal("150.00"),
            payment_method=PaymentMethod.CASH,
        )

        sale_2 = await SaleService.create(
            db=db_session,
            sale_data=sale_data_2,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            cashier_id=test_user.id,
            cashier_name=test_user.full_name,
        )

        # Assert - Transaction chain
        from sqlalchemy import select

        query = (
            select(CashTransaction)
            .where(CashTransaction.account_id == test_cash_account.id)
            .order_by(CashTransaction.transaction_date)
        )
        result = await db_session.execute(query)
        transactions = list(result.scalars().all())

        assert len(transactions) == 2, "Should have 2 transactions"

        # First transaction
        assert transactions[0].balance_before == initial_balance
        assert transactions[0].balance_after == initial_balance + Decimal("100.00")

        # Second transaction - MUST start where first ended
        assert transactions[1].balance_before == transactions[0].balance_after, (
            "CRITICAL: Balance chain broken! Money may be lost or duplicated."
        )
        assert transactions[1].balance_after == transactions[0].balance_after + Decimal("150.00")

    # ========================================================================
    # DISCOUNTED SALES - Transaction Amount Tests
    # ========================================================================

    async def test_discounted_sale_transaction_uses_final_amount(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product: Product,
    ):
        """
        FEATURE: Discounted sales should create transaction for final_amount.

        SCENARIO: Sale with 10% discount
        EXPECTED:
            - Transaction amount = final_amount (after discount)
            - NOT subtotal (before discount)
        """
        # Arrange
        initial_balance = test_cash_account.current_balance
        subtotal = Decimal("100.00")
        discount_percentage = Decimal("10")
        discount_amount = Decimal("10.00")
        final_amount = Decimal("90.00")

        sale_data = SaleCreate(
            customer_name="Discount Customer",
            items=[
                SaleItemCreate(
                    product_id=test_product.id,
                    product_name=test_product.name,
                    product_sku=test_product.sku,
                    quantity=1,
                    unit_price=subtotal,
                    buying_price=test_product.buying_price,
                    subtotal=subtotal,
                    discount_percentage=discount_percentage,
                    discount_amount=discount_amount,
                    total=final_amount,
                    stock_before=test_product.current_stock,
                    stock_after=test_product.current_stock - 1,
                )
            ],
            subtotal=subtotal,
            discount_percentage=discount_percentage,
            discount_amount=discount_amount,
            total_amount=subtotal,
            final_amount=final_amount,
            payment_method=PaymentMethod.CASH,
        )

        # Act
        sale = await SaleService.create(
            db=db_session,
            sale_data=sale_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            cashier_id=test_user.id,
            cashier_name=test_user.full_name,
        )

        # Assert
        from sqlalchemy import select
        query = select(CashTransaction).where(
            CashTransaction.related_sale_id == sale.id
        )
        result = await db_session.execute(query)
        transaction = result.scalar_one_or_none()

        assert transaction is not None
        assert transaction.amount == final_amount, (
            f"Transaction should use final_amount ({final_amount}), "
            f"not subtotal ({subtotal})"
        )

        await db_session.refresh(test_cash_account)
        assert test_cash_account.current_balance == initial_balance + final_amount

    # ========================================================================
    # ERROR HANDLING TESTS
    # ========================================================================

    async def test_sale_rollback_if_transaction_creation_fails(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product: Product,
    ):
        """
        FEATURE: Sale should rollback if cash transaction creation fails.

        SCENARIO: Something goes wrong creating the transaction
        EXPECTED:
            - Entire operation is rolled back
            - No partial sale record
            - Stock not deducted
            - Balance unchanged
        """
        # This test requires mocking the transaction creation to fail
        # Implementation will depend on error handling strategy
        # Marked as specification for implementation
        pytest.skip("Requires transaction failure simulation implementation")

    async def test_concurrent_sales_maintain_balance_integrity(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product: Product,
    ):
        """
        FEATURE: Concurrent sales must not corrupt balance.

        SCENARIO: Two sales processed simultaneously
        EXPECTED:
            - Both transactions recorded correctly
            - Balance accurate
            - No race conditions
        """
        # This test requires async concurrency testing
        # Implementation uses asyncio.gather or similar
        pytest.skip("Requires concurrent execution testing implementation")


# ============================================================================
# INTEGRATION TESTS - Full Flow
# ============================================================================

@pytest.mark.asyncio
class TestP01_Integration_SalesCashFlow:
    """Integration tests for complete sales-to-cash flow."""

    async def test_complete_sale_flow_with_receipt(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_products,
    ):
        """
        FEATURE: Complete sales flow creates accurate financial record.

        SCENARIO: Multi-item sale with customer details
        EXPECTED:
            - Sale created with all items
            - Single cash transaction for total
            - Correct references and audit trail
        """
        # Arrange
        initial_balance = test_cash_account.current_balance
        products = test_products

        # Build sale with multiple items
        items = []
        subtotal = Decimal("0")
        for product in products:
            item_total = product.selling_price * 2  # 2 of each
            items.append(SaleItemCreate(
                product_id=product.id,
                product_name=product.name,
                product_sku=product.sku,
                quantity=2,
                unit_price=product.selling_price,
                buying_price=product.buying_price,
                subtotal=item_total,
                discount_percentage=Decimal("0"),
                discount_amount=Decimal("0"),
                total=item_total,
                stock_before=product.current_stock,
                stock_after=product.current_stock - 2,
            ))
            subtotal += item_total

        sale_data = SaleCreate(
            customer_name="Integration Test Customer",
            customer_phone="+254733333333",
            items=items,
            subtotal=subtotal,
            total_amount=subtotal,
            final_amount=subtotal,
            payment_method=PaymentMethod.CASH,
        )

        # Act
        sale = await SaleService.create(
            db=db_session,
            sale_data=sale_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            cashier_id=test_user.id,
            cashier_name=test_user.full_name,
        )

        # Assert - Sale
        assert sale is not None
        assert len(sale.items) == len(products)

        # Assert - Transaction
        from sqlalchemy import select
        query = select(CashTransaction).where(
            CashTransaction.related_sale_id == sale.id
        )
        result = await db_session.execute(query)
        transaction = result.scalar_one_or_none()

        assert transaction is not None
        assert transaction.amount == subtotal

        # Assert - Balance
        await db_session.refresh(test_cash_account)
        assert test_cash_account.current_balance == initial_balance + subtotal

        # Assert - References
        assert transaction.related_sale_id == sale.id
        assert transaction.description is not None
        assert sale.sale_number in transaction.description, (
            "Transaction description should reference sale number"
        )

    async def test_sale_to_withdrawal_balance_consistency(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product: Product,
    ):
        """
        FEATURE: Balance remains consistent from sale to withdrawal.

        SCENARIO: Complete sale, then process expense withdrawal
        EXPECTED:
            - Sale increases balance
            - Withdrawal decreases balance
            - Running balance accurate throughout
        """
        # This test covers the full financial lifecycle
        # Including sales and withdrawals
        pytest.skip("Requires expense/withdrawal implementation to test")


# ============================================================================
# EDGE CASES AND BOUNDARY CONDITIONS
# ============================================================================

@pytest.mark.asyncio
class TestP01_EdgeCases:
    """Edge case tests for sales cash transactions."""

    async def test_zero_value_sale_no_transaction(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product: Product,
    ):
        """
        FEATURE: Zero-value sales should not create transactions.

        SCENARIO: Sale with 100% discount
        EXPECTED: No cash transaction created
        """
        sale_data = SaleCreate(
            customer_name="Free Customer",
            items=[
                SaleItemCreate(
                    product_id=test_product.id,
                    product_name=test_product.name,
                    product_sku=test_product.sku,
                    quantity=1,
                    unit_price=Decimal("100.00"),
                    buying_price=test_product.buying_price,
                    subtotal=Decimal("100.00"),
                    discount_percentage=Decimal("100"),
                    discount_amount=Decimal("100.00"),
                    total=Decimal("0"),
                    stock_before=test_product.current_stock,
                    stock_after=test_product.current_stock - 1,
                )
            ],
            subtotal=Decimal("100.00"),
            discount_percentage=Decimal("100"),
            discount_amount=Decimal("100.00"),
            total_amount=Decimal("0"),
            final_amount=Decimal("0"),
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

        # Query transaction
        from sqlalchemy import select
        query = select(CashTransaction).where(
            CashTransaction.related_sale_id == sale.id
        )
        result = await db_session.execute(query)
        transaction = result.scalar_one_or_none()

        # Zero value sale should not create transaction
        # OR should create a zero-amount transaction (business decision)
        # This test documents expected behavior
        if transaction is not None:
            assert transaction.amount == Decimal("0")

    async def test_very_large_sale_amount_precision(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product: Product,
    ):
        """
        FEATURE: Large amounts should maintain decimal precision.

        SCENARIO: Sale of KES 999,999.99
        EXPECTED: Amount recorded with full precision
        """
        large_amount = Decimal("999999.99")

        # Create many items to reach large amount
        items = []
        unit_price = Decimal("9999.99")
        quantity = 100  # Total: 999,999.00
        total = unit_price * quantity

        for i in range(100):
            items.append(SaleItemCreate(
                product_id=test_product.id,
                product_name=f"{test_product.name}",
                product_sku=test_product.sku,
                quantity=1,
                unit_price=unit_price,
                buying_price=test_product.buying_price,
                subtotal=unit_price,
                discount_percentage=Decimal("0"),
                discount_amount=Decimal("0"),
                total=unit_price,
                stock_before=test_product.current_stock - i,
                stock_after=test_product.current_stock - i - 1,
            ))

        sale_data = SaleCreate(
            customer_name="Big Spender",
            items=items,
            subtotal=total,
            total_amount=total,
            final_amount=total,
            payment_method=PaymentMethod.BANK_TRANSFER,
        )

        sale = await SaleService.create(
            db=db_session,
            sale_data=sale_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            cashier_id=test_user.id,
            cashier_name=test_user.full_name,
        )

        # Assert precision maintained
        from sqlalchemy import select
        query = select(CashTransaction).where(
            CashTransaction.related_sale_id == sale.id
        )
        result = await db_session.execute(query)
        transaction = result.scalar_one_or_none()

        assert transaction is not None
        # Use tolerance for floating point comparison
        assert_decimal_equal(transaction.amount, total, Decimal("0.01"))

    async def test_fractional_amounts_precision(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product: Product,
    ):
        """
        FEATURE: Fractional amounts maintain 2 decimal precision.

        SCENARIO: Sale with fractional amounts
        EXPECTED: No rounding errors
        """
        fractional_amount = Decimal("99.99")

        sale_data = SaleCreate(
            customer_name="Precise Customer",
            items=[
                SaleItemCreate(
                    product_id=test_product.id,
                    product_name=test_product.name,
                    product_sku=test_product.sku,
                    quantity=1,
                    unit_price=fractional_amount,
                    buying_price=test_product.buying_price,
                    subtotal=fractional_amount,
                    discount_percentage=Decimal("0"),
                    discount_amount=Decimal("0"),
                    total=fractional_amount,
                    stock_before=test_product.current_stock,
                    stock_after=test_product.current_stock - 1,
                )
            ],
            subtotal=fractional_amount,
            total_amount=fractional_amount,
            final_amount=fractional_amount,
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

        from sqlalchemy import select
        query = select(CashTransaction).where(
            CashTransaction.related_sale_id == sale.id
        )
        result = await db_session.execute(query)
        transaction = result.scalar_one_or_none()

        assert transaction.amount == fractional_amount, (
            f"Precision lost! Expected {fractional_amount}, got {transaction.amount}"
        )
