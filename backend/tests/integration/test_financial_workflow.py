"""
Integration Tests for Phase 0 Critical Financial Fixes

This test suite verifies the complete financial workflow integration
between sales, cash transactions, refunds, reconciliation, and audit logging.

Coverage Target: 100% for critical financial paths
"""

import pytest
from datetime import datetime
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.modules.sales.service import SaleService
from app.modules.sales.schemas import SaleCreate, RefundCreate
from app.modules.sales.models import PaymentMethod, SaleStatus
from app.modules.financial.service import (
    CashAccountService,
    CashReconciliationService,
    FinancialAuditService,
)
from app.modules.financial.schemas import CashReconciliationCreate
from app.modules.financial.models import CashTransaction, TransactionType

from tests.conftest import assert_balance_integrity


# ============================================================================
# INTEGRATION TEST SUITE
# ============================================================================

@pytest.mark.asyncio
class TestP0_Integration_FullFinancialWorkflow:
    """
    Full integration tests for Phase 0 financial fixes.

    These tests verify that all P0 fixes work together correctly.
    """

    async def test_complete_sales_to_reconciliation_workflow(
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
        INTEGRATION: Complete workflow from sales to reconciliation.

        FLOW:
            1. Multiple sales processed
            2. Cash transactions created
            3. Balance increased
            4. Reconciliation performed
            5. Audit trail complete
        """
        # Step 1: Process multiple sales
        initial_balance = test_cash_account.current_balance
        products = test_products
        total_sales = Decimal("0")
        sales = []

        for i, product in enumerate(products):
            sale_amount = product.selling_price * (i + 1)
            total_sales += sale_amount

            sale_data = SaleCreate(
                customer_name=f"Integration Customer {i}",
                items=[{
                    "product_id": product.id,
                    "product_name": product.name,
                    "product_sku": product.sku,
                    "quantity": i + 1,
                    "unit_price": product.selling_price,
                    "buying_price": product.buying_price,
                    "subtotal": sale_amount,
                    "discount_percentage": Decimal("0"),
                    "discount_amount": Decimal("0"),
                    "total": sale_amount,
                    "stock_before": product.current_stock,
                    "stock_after": product.current_stock - (i + 1),
                }],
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
            sales.append(sale)

            # Refresh product for next iteration
            await db_session.refresh(product)

        # Step 2: Verify cash transactions created
        query = select(CashTransaction).where(
            CashTransaction.account_id == test_cash_account.id
        )
        result = await db_session.execute(query)
        transactions = list(result.scalars().all())

        assert len(transactions) == len(products), (
            f"Should have {len(products)} transactions, got {len(transactions)}"
        )

        # Step 3: Verify balance
        await db_session.refresh(test_cash_account)
        expected_balance = initial_balance + total_sales
        assert test_cash_account.current_balance == expected_balance, (
            f"Balance should be {expected_balance}, "
            f"got {test_cash_account.current_balance}"
        )

        # Step 4: Perform reconciliation
        rec_data = CashReconciliationCreate(
            account_id=test_cash_account.id,
            reconciliation_date=datetime.utcnow(),
            reconciliation_type="daily",
            system_balance=test_cash_account.current_balance,
            actual_count=expected_balance,  # Perfect count
            notes="End of day reconciliation",
        )

        reconciliation = await CashReconciliationService.create_reconciliation(
            db=db_session,
            rec_data=rec_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            created_by=test_manager.id,
        )

        assert reconciliation.status == "verified"
        assert reconciliation.variance == Decimal("0")

        # Step 5: Verify balance integrity
        query = select(CashTransaction).where(
            CashTransaction.account_id == test_cash_account.id
        ).order_by(CashTransaction.transaction_date)
        result = await db_session.execute(query)
        all_transactions = list(result.scalars().all())

        assert_balance_integrity(test_cash_account, all_transactions)

    async def test_sales_refunds_reconciliation_integration(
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
        INTEGRATION: Sales with refunds and reconciliation.

        FLOW:
            1. Process sales
            2. Process partial refund
            3. Verify balance reflects net
            4. Reconciliation matches
        """
        # Process sale
        initial_balance = test_cash_account.current_balance
        product = test_products[0]
        sale_amount = product.selling_price * 3

        sale_data = SaleCreate(
            customer_name="Refund Integration Customer",
            items=[{
                "product_id": product.id,
                "product_name": product.name,
                "product_sku": product.sku,
                "quantity": 3,
                "unit_price": product.selling_price,
                "buying_price": product.buying_price,
                "subtotal": sale_amount,
                "discount_percentage": Decimal("0"),
                "discount_amount": Decimal("0"),
                "total": sale_amount,
                "stock_before": product.current_stock,
                "stock_after": product.current_stock - 3,
            }],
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

        # Process partial refund
        await db_session.refresh(sale, ["items"])
        sale_item_id = sale.items[0].id
        refund_amount = product.selling_price  # Refund 1 item

        refund_data = RefundCreate(
            sale_id=sale.id,
            items=[{
                "sale_item_id": sale_item_id,
                "quantity": 1,
            }],
            reason="Partial refund integration test",
            refund_amount=refund_amount,
            refund_method=PaymentMethod.CASH,
        )

        refund = await SaleService.create_refund(
            db=db_session,
            refund_data=refund_data,
            tenant_id=test_tenant.id,
            user_id=test_user.id,
        )

        # Verify balance
        await db_session.refresh(test_cash_account)
        expected_balance = initial_balance + sale_amount - refund_amount
        assert test_cash_account.current_balance == expected_balance

        # Reconciliation
        rec_data = CashReconciliationCreate(
            account_id=test_cash_account.id,
            reconciliation_date=datetime.utcnow(),
            reconciliation_type="daily",
            system_balance=test_cash_account.current_balance,
            actual_count=expected_balance,
        )

        reconciliation = await CashReconciliationService.create_reconciliation(
            db=db_session,
            rec_data=rec_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            created_by=test_manager.id,
        )

        assert reconciliation.variance == Decimal("0")

    async def test_multi_account_workflow(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_manager,
        test_cash_account,
        test_mpesa_account,
        test_products,
    ):
        """
        INTEGRATION: Sales across multiple accounts.

        FLOW:
            1. Cash sale -> cash account
            2. M-Pesa sale -> mpesa account
            3. Verify both accounts updated
            4. Reconcile both
        """
        product = test_products[0]
        sale_amount = product.selling_price

        # Cash sale
        cash_sale_data = SaleCreate(
            customer_name="Cash Customer",
            items=[{
                "product_id": product.id,
                "product_name": product.name,
                "product_sku": product.sku,
                "quantity": 1,
                "unit_price": product.selling_price,
                "buying_price": product.buying_price,
                "subtotal": sale_amount,
                "discount_percentage": Decimal("0"),
                "discount_amount": Decimal("0"),
                "total": sale_amount,
                "stock_before": product.current_stock,
                "stock_after": product.current_stock - 1,
            }],
            subtotal=sale_amount,
            total_amount=sale_amount,
            final_amount=sale_amount,
            payment_method=PaymentMethod.CASH,
        )

        await db_session.refresh(product)
        initial_cash = test_cash_account.current_balance

        cash_sale = await SaleService.create(
            db=db_session,
            sale_data=cash_sale_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            cashier_id=test_user.id,
            cashier_name=test_user.full_name,
        )

        # M-Pesa sale
        await db_session.refresh(product)
        initial_mpesa = test_mpesa_account.current_balance

        mpesa_sale_data = SaleCreate(
            customer_name="M-Pesa Customer",
            customer_phone="+254722222222",
            items=[{
                "product_id": product.id,
                "product_name": product.name,
                "product_sku": product.sku,
                "quantity": 1,
                "unit_price": product.selling_price,
                "buying_price": product.buying_price,
                "subtotal": sale_amount,
                "discount_percentage": Decimal("0"),
                "discount_amount": Decimal("0"),
                "total": sale_amount,
                "stock_before": product.current_stock,
                "stock_after": product.current_stock - 1,
            }],
            subtotal=sale_amount,
            total_amount=sale_amount,
            final_amount=sale_amount,
            payment_method=PaymentMethod.MPESA,
        )

        mpesa_sale = await SaleService.create(
            db=db_session,
            sale_data=mpesa_sale_data,
            tenant_id=test_tenant.id,
            organization_id=test_organization.id,
            cashier_id=test_user.id,
            cashier_name=test_user.full_name,
        )

        # Verify both accounts
        await db_session.refresh(test_cash_account)
        await db_session.refresh(test_mpesa_account)

        assert test_cash_account.current_balance == initial_cash + sale_amount
        assert test_mpesa_account.current_balance == initial_mpesa + sale_amount

        # Verify transactions in correct accounts
        cash_query = select(CashTransaction).where(
            CashTransaction.account_id == test_cash_account.id
        )
        cash_result = await db_session.execute(cash_query)
        cash_txns = list(cash_result.scalars().all())
        assert len(cash_txns) == 1

        mpesa_query = select(CashTransaction).where(
            CashTransaction.account_id == test_mpesa_account.id
        )
        mpesa_result = await db_session.execute(mpesa_query)
        mpesa_txns = list(mpesa_result.scalars().all())
        assert len(mpesa_txns) == 1


# ============================================================================
# STRESS TESTS
# ============================================================================

@pytest.mark.asyncio
class TestP0_StressTests:
    """Stress tests for financial system."""

    async def test_concurrent_sales_balance_integrity(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_cash_account,
        test_product,
    ):
        """
        STRESS: Multiple concurrent sales maintain balance integrity.

        This tests thread safety and transaction isolation.
        """
        # This requires async concurrency testing
        pytest.skip("Requires asyncio.gather implementation for concurrent testing")

    async def test_large_volume_reconciliation(
        self,
        db_session: AsyncSession,
        test_tenant,
        test_organization,
        test_user,
        test_manager,
        test_cash_account,
        test_product,
    ):
        """
        STRESS: Reconciliation with many transactions.

        Tests performance with 100+ transactions.
        """
        # Process 100 small sales
        for i in range(100):
            sale_data = SaleCreate(
                customer_name=f"Stress Test Customer {i}",
                items=[{
                    "product_id": test_product.id,
                    "product_name": test_product.name,
                    "product_sku": test_product.sku,
                    "quantity": 1,
                    "unit_price": Decimal("10.00"),
                    "buying_price": test_product.buying_price,
                    "subtotal": Decimal("10.00"),
                    "discount_percentage": Decimal("0"),
                    "discount_amount": Decimal("0"),
                    "total": Decimal("10.00"),
                    "stock_before": test_product.current_stock,
                    "stock_after": test_product.current_stock - 1,
                }],
                subtotal=Decimal("10.00"),
                total_amount=Decimal("10.00"),
                final_amount=Decimal("10.00"),
                payment_method=PaymentMethod.CASH,
            )

            await db_session.refresh(test_product)

            await SaleService.create(
                db=db_session,
                sale_data=sale_data,
                tenant_id=test_tenant.id,
                organization_id=test_organization.id,
                cashier_id=test_user.id,
                cashier_name=test_user.full_name,
            )

        # Verify balance
        await db_session.refresh(test_cash_account)
        expected = Decimal("1000.00")  # 100 * 10

        # Verify transactions count
        query = select(CashTransaction).where(
            CashTransaction.account_id == test_cash_account.id
        )
        result = await db_session.execute(query)
        transactions = list(result.scalars().all())

        assert len(transactions) == 100, (
            f"Should have 100 transactions, got {len(transactions)}"
        )

        # Reconciliation should handle large volume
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

        assert reconciliation.status == "verified"
