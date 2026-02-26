"""
Sales Service Layer
Business logic for sales, customers, and payments
"""

from typing import List, Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func as sql_func
from sqlalchemy.orm import selectinload
from datetime import datetime
from decimal import Decimal
import json

from app.modules.sales.models import Sale, SaleItem, Customer
from app.modules.sales.schemas import (
    CustomerCreate, CustomerUpdate,
    SaleCreate, SaleUpdate,
    POSSaleCreate, RefundCreate, SaleItemCreate
)
from app.modules.inventory.models import Product
from app.core.logger import get_logger

logger = get_logger(__name__)


# ============================================================================
# CUSTOMER SERVICE
# ============================================================================

class CustomerService:
    """Service for customer management"""

    @staticmethod
    async def create(
        db: AsyncSession,
        customer_data: CustomerCreate,
        tenant_id: int,
        created_by: int
    ) -> Customer:
        """Create a new customer"""
        logger.info("creating_customer", name=customer_data.name, tenant_id=tenant_id)

        customer = Customer(
            **customer_data.model_dump(),
            tenant_id=tenant_id,
            created_by=created_by
        )

        # Calculate available credit
        customer.available_credit = customer.credit_limit - customer.current_balance

        db.add(customer)
        await db.commit()
        await db.refresh(customer)

        logger.info("customer_created", customer_id=customer.id, name=customer.name)
        return customer

    @staticmethod
    async def get_by_id(
        db: AsyncSession,
        customer_id: int,
        tenant_id: int
    ) -> Optional[Customer]:
        """Get customer by ID with tenant isolation"""
        query = (
            select(Customer)
            .where(and_(Customer.id == customer_id, Customer.tenant_id == tenant_id))
            .options(selectinload(Customer.sales))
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
        customer_type: Optional[str] = None,
        is_active: Optional[bool] = None,
        is_whitelisted: Optional[bool] = None
    ) -> Tuple[List[Customer], int]:
        """List customers with filtering and pagination"""
        # Build query
        conditions = [Customer.tenant_id == tenant_id]

        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    Customer.name.ilike(search_term),
                    Customer.code.ilike(search_term),
                    Customer.phone_number.ilike(search_term)
                )
            )

        if customer_type:
            conditions.append(Customer.customer_type == customer_type)

        if is_active is not None:
            conditions.append(Customer.is_active == is_active)

        if is_whitelisted is not None:
            conditions.append(Customer.is_whitelisted == is_whitelisted)

        # Count total
        count_query = select(sql_func.count()).where(and_(*conditions))
        total_result = await db.execute(count_query)
        total = total_result.scalar()

        # Fetch paginated results
        query = (
            select(Customer)
            .where(and_(*conditions))
            .order_by(Customer.name)
            .offset(skip)
            .limit(limit)
        )

        result = await db.execute(query)
        customers = result.scalars().all()

        return list(customers), total

    @staticmethod
    async def update(
        db: AsyncSession,
        customer_id: int,
        customer_data: CustomerUpdate,
        tenant_id: int,
        updated_by: int
    ) -> Optional[Customer]:
        """Update customer"""
        customer = await CustomerService.get_by_id(db, customer_id, tenant_id)
        if not customer:
            return None

        # Update fields
        for field, value in customer_data.model_dump(exclude_unset=True).items():
            setattr(customer, field, value)

        # Recalculate available credit
        customer.available_credit = customer.credit_limit - customer.current_balance
        customer.updated_by = updated_by
        customer.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(customer)

        logger.info("customer_updated", customer_id=customer.id, name=customer.name)
        return customer

    @staticmethod
    async def delete(
        db: AsyncSession,
        customer_id: int,
        tenant_id: int
    ) -> bool:
        """Delete customer (soft delete)"""
        customer = await CustomerService.get_by_id(db, customer_id, tenant_id)
        if not customer:
            return False

        # Soft delete
        customer.is_active = False
        customer.deleted_at = datetime.utcnow()

        await db.commit()
        logger.info("customer_deleted", customer_id=customer.id)
        return True

    @staticmethod
    async def update_credit_balance(
        db: AsyncSession,
        customer_id: int,
        amount: Decimal,
        tenant_id: int
    ) -> Optional[Customer]:
        """Update customer credit balance"""
        customer = await CustomerService.get_by_id(db, customer_id, tenant_id)
        if not customer:
            return None

        customer.current_balance += amount
        customer.available_credit = customer.credit_limit - customer.current_balance

        await db.commit()
        await db.refresh(customer)

        logger.info(
            "customer_credit_updated",
            customer_id=customer.id,
            new_balance=customer.current_balance
        )
        return customer


# ============================================================================
# SALE SERVICE
# ============================================================================

class SaleService:
    """Service for sale management"""

    @staticmethod
    async def _get_cash_account_for_payment(
        db: AsyncSession,
        tenant_id: int,
        payment_method
    ) -> Optional:
        """Get appropriate cash account for payment method"""
        from app.modules.financial.models import CashAccount, AccountType

        # Convert payment_method to string for comparison
        payment_method_str = payment_method.value if hasattr(payment_method, 'value') else str(payment_method)
        payment_method_str = payment_method_str.lower()

        # Map payment methods to account types
        account_type_map = {
            "cash": AccountType.CASH_BOX,
            "mpesa": AccountType.MOBILE_MONEY,
            "card": AccountType.BANK_ACCOUNT,
            "bank_transfer": AccountType.BANK_ACCOUNT
        }

        account_type = account_type_map.get(payment_method_str, AccountType.CASH_BOX)

        # Get default account for this type
        from sqlalchemy import select, and_
        query = (
            select(CashAccount)
            .where(and_(
                CashAccount.tenant_id == tenant_id,
                CashAccount.account_type == account_type,
                CashAccount.is_active == True
            ))
            .order_by(CashAccount.is_default.desc())
            .limit(1)
        )

        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def _generate_sale_number(
        db: AsyncSession,
        tenant_id: int,
        sale_date: datetime
    ) -> str:
        """Generate unique sale number (e.g., SALE-2026-000001)"""
        year = sale_date.year
        prefix = f"SALE-{year}"

        # Count sales for this year
        count_query = select(sql_func.count()).where(
            and_(
                Sale.tenant_id == tenant_id,
                Sale.sale_number.like(f"{prefix}%")
            )
        )
        result = await db.execute(count_query)
        count = result.scalar() or 0

        # Generate sequential number
        sale_number = f"{prefix}-{str(count + 1).zfill(6)}"
        return sale_number

    @staticmethod
    async def create(
        db: AsyncSession,
        sale_data: SaleCreate,
        tenant_id: int,
        organization_id: int,
        cashier_id: int,
        cashier_name: str
    ) -> Sale:
        """Create a new sale with items"""
        logger.info("creating_sale", tenant_id=tenant_id, customer=sale_data.customer_name)

        # Generate sale number
        sale_date = sale_data.sale_date or datetime.utcnow()
        sale_number = await SaleService._generate_sale_number(db, tenant_id, sale_date)

        # Create sale
        sale = Sale(
            tenant_id=tenant_id,
            organization_id=organization_id,
            sale_number=sale_number,
            cashier_id=cashier_id,
            cashier_name=cashier_name,
            sale_date=sale_date,
            **sale_data.model_dump(exclude={'items', 'sale_date'})
        )

        db.add(sale)
        await db.flush()  # Get sale ID

        # Create sale items and adjust stock
        total_profit = Decimal('0')
        for item_data in sale_data.items:
            # Get product for stock deduction
            product = await db.get(Product, item_data.product_id)
            if not product:
                raise ValueError(f"Product {item_data.product_id} not found")

            # Check stock
            if product.current_stock < item_data.quantity:
                raise ValueError(
                    f"Insufficient stock for {product.name}. "
                    f"Available: {product.current_stock}, Required: {item_data.quantity}"
                )

            # Create sale item
            sale_item = SaleItem(
                sale_id=sale.id,
                **item_data.model_dump()
            )
            db.add(sale_item)

            # Deduct stock
            product.current_stock -= item_data.quantity
            product.updated_at = datetime.utcnow()

            # Calculate profit
            item_profit = (item_data.unit_price - item_data.buying_price) * item_data.quantity
            total_profit += item_profit

        await db.commit()
        await db.refresh(sale)

        # Create deposit transaction if payment is received
        payment_method_str = sale.payment_method.value if hasattr(sale.payment_method, 'value') else str(sale.payment_method)
        if payment_method_str.lower() in ["cash", "mpesa", "card", "bank_transfer"]:
            from app.modules.financial.service import CashTransactionService
            from app.modules.financial.schemas import CashTransactionCreate
            from app.modules.financial.models import TransactionType

            # Get appropriate account
            account = await SaleService._get_cash_account_for_payment(
                db, tenant_id, sale.payment_method
            )

            # Skip transaction creation for zero-value sales
            if account and sale.final_amount > 0:
                # Create deposit transaction
                transaction_data = CashTransactionCreate(
                    account_id=account.id,
                    transaction_type=TransactionType.SALE_DEPOSIT,
                    amount=sale.final_amount,
                    description=f"Sale {sale.sale_number} - {sale.customer_name}",
                    related_sale_id=sale.id,
                    balance_before=account.current_balance,
                    balance_after=account.current_balance + sale.final_amount,
                    reference_number=sale.sale_number
                )

                await CashTransactionService.create(
                    db, transaction_data, cashier_id
                )

                logger.info(
                    "sale_payment_recorded",
                    sale_id=sale.id,
                    account_id=account.id,
                    amount=sale.final_amount
                )
            else:
                logger.warning(
                    "no_cash_account_found_for_payment",
                    sale_id=sale.id,
                    payment_method=sale.payment_method
                )

        logger.info(
            "sale_created",
            sale_id=sale.id,
            sale_number=sale_number,
            total_amount=sale.final_amount,
            profit=total_profit
        )
        return sale

    @staticmethod
    async def get_by_id(
        db: AsyncSession,
        sale_id: int,
        tenant_id: int
    ) -> Optional[Sale]:
        """Get sale by ID with tenant isolation"""
        query = (
            select(Sale)
            .where(and_(Sale.id == sale_id, Sale.tenant_id == tenant_id))
            .options(
                selectinload(Sale.customer),
                selectinload(Sale.items)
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
        customer_id: Optional[int] = None,
        status: Optional[str] = None,
        payment_method: Optional[str] = None,
        payment_status: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> Tuple[List[Sale], int]:
        """List sales with filtering and pagination"""
        # Build query
        conditions = [Sale.tenant_id == tenant_id]

        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    Sale.sale_number.ilike(search_term),
                    Sale.customer_name.ilike(search_term)
                )
            )

        if customer_id:
            conditions.append(Sale.customer_id == customer_id)

        if status:
            conditions.append(Sale.status == status)

        if payment_method:
            conditions.append(Sale.payment_method == payment_method)

        if payment_status:
            conditions.append(Sale.payment_status == payment_status)

        if start_date:
            conditions.append(Sale.sale_date >= start_date)

        if end_date:
            conditions.append(Sale.sale_date <= end_date)

        # Count total
        count_query = select(sql_func.count()).where(and_(*conditions))
        total_result = await db.execute(count_query)
        total = total_result.scalar()

        # Fetch paginated results
        query = (
            select(Sale)
            .where(and_(*conditions))
            .options(
                selectinload(Sale.customer),
                selectinload(Sale.items)
            )
            .order_by(Sale.sale_date.desc())
            .offset(skip)
            .limit(limit)
        )

        result = await db.execute(query)
        sales = result.scalars().all()

        return list(sales), total

    @staticmethod
    async def update(
        db: AsyncSession,
        sale_id: int,
        sale_data: SaleUpdate,
        tenant_id: int,
        updated_by: int
    ) -> Optional[Sale]:
        """Update sale (limited fields)"""
        sale = await SaleService.get_by_id(db, sale_id, tenant_id)
        if not sale:
            return None

        # Update fields
        for field, value in sale_data.model_dump(exclude_unset=True).items():
            setattr(sale, field, value)

        sale.updated_by = updated_by
        sale.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(sale)

        logger.info("sale_updated", sale_id=sale.id, sale_number=sale.sale_number)
        return sale

    @staticmethod
    async def cancel(
        db: AsyncSession,
        sale_id: int,
        tenant_id: int,
        user_id: int
    ) -> Optional[Sale]:
        """Cancel a sale and restore stock"""
        sale = await SaleService.get_by_id(db, sale_id, tenant_id)
        if not sale:
            return None

        if sale.status == "cancelled":
            raise ValueError("Sale is already cancelled")

        # Restore stock for each item
        for item in sale.items:
            product = await db.get(Product, item.product_id)
            if product:
                product.current_stock += item.quantity
                product.updated_at = datetime.utcnow()

        # Update sale status
        sale.status = "cancelled"
        sale.updated_by = user_id
        sale.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(sale)

        # If payment was already received, create reversal transaction
        if sale.payment_method in ["cash", "mpesa", "card", "bank_transfer"]:
            from app.modules.financial.service import CashTransactionService
            from app.modules.financial.schemas import CashTransactionCreate

            account = await SaleService._get_cash_account_for_payment(
                db, tenant_id, sale.payment_method
            )

            if account:
                # Create reversal transaction (withdrawal)
                transaction_data = CashTransactionCreate(
                    account_id=account.id,
                    transaction_type="sale_cancellation",
                    amount=sale.final_amount,
                    description=f"Cancelled sale {sale.sale_number}",
                    related_sale_id=sale.id,
                    balance_before=account.current_balance,
                    balance_after=account.current_balance - sale.final_amount,
                    reference_number=sale.sale_number
                )

                await CashTransactionService.create(
                    db, transaction_data, user_id
                )

                logger.info(
                    "sale_cancellation_reversal",
                    sale_id=sale.id,
                    account_id=account.id,
                    amount=sale.final_amount
                )

        logger.info("sale_cancelled", sale_id=sale.id, sale_number=sale.sale_number)
        return sale

    @staticmethod
    async def create_pos_sale(
        db: AsyncSession,
        pos_data: POSSaleCreate,
        tenant_id: int,
        organization_id: int,
        cashier_id: int,
        cashier_name: str
    ) -> Sale:
        """Create a quick POS sale"""
        logger.info("creating_pos_sale", tenant_id=tenant_id)

        # Fetch products and build sale items
        sale_items = []
        for pos_item in pos_data.items:
            product = await db.get(Product, pos_item["product_id"])
            if not product:
                raise ValueError(f"Product {pos_item['product_id']} not found")

            # Check stock
            if product.current_stock < pos_item["quantity"]:
                raise ValueError(
                    f"Insufficient stock for {product.name}. "
                    f"Available: {product.current_stock}, Required: {pos_item['quantity']}"
                )

            # Use provided price or product price
            unit_price = Decimal(str(pos_item.get("unit_price", product.selling_price)))

            # Calculate line item totals
            quantity = pos_item["quantity"]
            subtotal = unit_price * quantity
            discount_amount = subtotal * (pos_data.discount_percentage / 100)
            total = subtotal - discount_amount

            sale_item_data = {
                "product_id": product.id,
                "product_name": product.name,
                "product_sku": product.sku,
                "quantity": quantity,
                "unit_price": unit_price,
                "buying_price": product.buying_price,
                "discount_percentage": pos_data.discount_percentage,
                "discount_amount": discount_amount,
                "subtotal": subtotal,
                "total": total,
                "stock_before": product.current_stock,
                "stock_after": product.current_stock - quantity
            }
            sale_items.append(SaleItemCreate(**sale_item_data))

        # Calculate totals
        subtotal = sum(item.subtotal for item in sale_items)
        total_discount = sum(item.discount_amount for item in sale_items)
        total_amount = subtotal - total_discount

        # Create sale
        sale_data = SaleCreate(
            customer_id=pos_data.customer_id,
            customer_name=pos_data.customer_name,
            customer_phone=pos_data.customer_phone,
            items=sale_items,
            subtotal=subtotal,
            discount_percentage=pos_data.discount_percentage,
            discount_amount=total_discount,
            total_amount=total_amount,
            final_amount=total_amount,
            payment_method=pos_data.payment_method,
            mpesa_phone=pos_data.mpesa_phone,
            notes=pos_data.notes,
            terminal_id=pos_data.terminal_id,
            register_name=pos_data.register_name
        )

        return await SaleService.create(
            db=db,
            sale_data=sale_data,
            tenant_id=tenant_id,
            organization_id=organization_id,
            cashier_id=cashier_id,
            cashier_name=cashier_name
        )

    @staticmethod
    async def create_refund(
        db: AsyncSession,
        refund_data: RefundCreate,
        tenant_id: int,
        user_id: int
    ) -> Sale:
        """Create a refund sale"""
        logger.info("creating_refund", sale_id=refund_data.sale_id)

        # Get original sale
        original_sale = await SaleService.get_by_id(db, refund_data.sale_id, tenant_id)
        if not original_sale:
            raise ValueError("Original sale not found")

        if original_sale.status == "refunded":
            raise ValueError("Sale is already refunded")

        # Restore stock for refunded items
        refunded_items = []
        for refund_item in refund_data.items:
            sale_item = next(
                (item for item in original_sale.items if item.id == refund_item["sale_item_id"]),
                None
            )
            if not sale_item:
                raise ValueError(f"Sale item {refund_item['sale_item_id']} not found")

            if refund_item["quantity"] > sale_item.quantity:
                raise ValueError(
                    f"Cannot refund more than original quantity. "
                    f"Original: {sale_item.quantity}, Refund: {refund_item['quantity']}"
                )

            # Restore stock
            product = await db.get(Product, sale_item.product_id)
            if product:
                product.current_stock += refund_item["quantity"]
                product.updated_at = datetime.utcnow()

            refunded_items.append({
                "sale_item_id": sale_item.id,
                "product_name": sale_item.product_name,
                "quantity_refunded": refund_item["quantity"],
                "amount_refunded": sale_item.unit_price * refund_item["quantity"]
            })

        # Create refund sale (negative sale)
        sale_date = datetime.utcnow()
        refund_number = f"REFUND-{sale_date.year}-{str(original_sale.id).zfill(6)}"

        refund_sale = Sale(
            tenant_id=tenant_id,
            organization_id=original_sale.organization_id,
            sale_number=refund_number,
            customer_id=original_sale.customer_id,
            customer_name=original_sale.customer_name,
            subtotal=-refund_data.refund_amount,
            total_amount=-refund_data.refund_amount,
            final_amount=-refund_data.refund_amount,
            payment_method=refund_data.refund_method,
            status="refunded",
            cashier_id=user_id,
            cashier_name="System",
            sale_date=sale_date,
            notes=f"Refund for sale {original_sale.sale_number}. Reason: {refund_data.reason}"
        )

        db.add(refund_sale)

        # Update original sale status
        if refund_data.refund_amount >= original_sale.final_amount:
            original_sale.status = "refunded"
        else:
            original_sale.status = "partially_refunded"

        original_sale.updated_by = user_id
        original_sale.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(refund_sale)

        # Create withdrawal transaction for refund
        refund_method_str = refund_data.refund_method.value if hasattr(refund_data.refund_method, 'value') else str(refund_data.refund_method)
        if refund_method_str.lower() in ["cash", "mpesa", "card", "bank_transfer"]:
            from app.modules.financial.service import CashTransactionService
            from app.modules.financial.schemas import CashTransactionCreate
            from app.modules.financial.models import TransactionType

            # Get account to withdraw from
            account = await SaleService._get_cash_account_for_payment(
                db, tenant_id, refund_data.refund_method
            )

            if account:
                # Create withdrawal transaction
                transaction_data = CashTransactionCreate(
                    account_id=account.id,
                    transaction_type=TransactionType.REFUND,
                    amount=refund_data.refund_amount,
                    description=f"Refund for sale {original_sale.sale_number}",
                    related_sale_id=refund_sale.id,
                    balance_before=account.current_balance,
                    balance_after=account.current_balance - refund_data.refund_amount,
                    reference_number=refund_number
                )

                await CashTransactionService.create(
                    db, transaction_data, user_id
                )

                logger.info(
                    "refund_payment_recorded",
                    refund_id=refund_sale.id,
                    account_id=account.id,
                    amount=refund_data.refund_amount
                )

        logger.info(
            "refund_created",
            refund_id=refund_sale.id,
            original_sale_id=original_sale.id,
            refund_amount=refund_data.refund_amount
        )

        return refund_sale

    @staticmethod
    async def get_daily_summary(
        db: AsyncSession,
        tenant_id: int,
        sale_date: datetime
    ) -> dict:
        """Get daily sales summary"""
        start_of_day = sale_date.replace(hour=0, minute=0, second=0, microsecond=0)
        end_of_day = sale_date.replace(hour=23, minute=59, second=59, microsecond=999999)

        query = (
            select(
                sql_func.count(Sale.id).label('total_sales'),
                sql_func.sum(Sale.final_amount).label('total_revenue'),
                sql_func.sum(Sale.subtotal).label('subtotal')
            )
            .where(
                and_(
                    Sale.tenant_id == tenant_id,
                    Sale.sale_date >= start_of_day,
                    Sale.sale_date <= end_of_day,
                    Sale.status == "completed"
                )
            )
        )

        result = await db.execute(query)
        row = result.one()

        return {
            "date": sale_date.date(),
            "total_sales": row.total_sales or 0,
            "total_revenue": float(row.total_revenue or 0),
            "subtotal": float(row.subtotal or 0)
        }
