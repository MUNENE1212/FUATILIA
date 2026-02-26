"""
Inventory Service Layer
Business logic for products, categories, and suppliers
"""

from typing import List, Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func as sql_func
from sqlalchemy.orm import selectinload
from datetime import datetime
from decimal import Decimal

from app.modules.inventory.models import Product, Category, Supplier
from app.modules.inventory.schemas import (
    ProductCreate, ProductUpdate,
    CategoryCreate, CategoryUpdate,
    SupplierCreate, SupplierUpdate,
    StockAdjustmentCreate
)
from app.core.logger import get_logger

logger = get_logger(__name__)


# ============================================================================
# PRODUCT SERVICE
# ============================================================================

class ProductService:
    """Service for product management"""

    @staticmethod
    async def create(
        db: AsyncSession,
        product_data: ProductCreate,
        tenant_id: int,
        created_by: int
    ) -> Product:
        """Create a new product"""
        logger.info("creating_product", name=product_data.name, tenant_id=tenant_id)

        product = Product(
            **product_data.model_dump(),
            tenant_id=tenant_id,
            created_by=created_by
        )

        db.add(product)
        await db.commit()
        await db.refresh(product)

        logger.info("product_created", product_id=product.id, name=product.name)
        return product

    @staticmethod
    async def get_by_id(
        db: AsyncSession,
        product_id: int,
        tenant_id: int
    ) -> Optional[Product]:
        """Get product by ID with tenant isolation"""
        query = (
            select(Product)
            .where(and_(Product.id == product_id, Product.tenant_id == tenant_id))
            .options(selectinload(Product.category), selectinload(Product.primary_supplier))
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
        category_id: Optional[int] = None,
        supplier_id: Optional[int] = None,
        is_active: Optional[bool] = None,
        low_stock_only: bool = False
    ) -> Tuple[List[Product], int]:
        """List products with filtering and pagination"""
        # Build query
        conditions = [Product.tenant_id == tenant_id]

        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    Product.name.ilike(search_term),
                    Product.sku.ilike(search_term),
                    Product.custom_id.ilike(search_term)
                )
            )

        if category_id:
            conditions.append(Product.category_id == category_id)

        if supplier_id:
            conditions.append(Product.primary_supplier_id == supplier_id)

        if is_active is not None:
            conditions.append(Product.is_active == is_active)

        if low_stock_only:
            conditions.append(Product.current_stock <= Product.alert_threshold)

        # Count total
        count_query = select(sql_func.count()).where(and_(*conditions))
        total_result = await db.execute(count_query)
        total = total_result.scalar()

        # Fetch paginated results
        query = (
            select(Product)
            .where(and_(*conditions))
            .options(selectinload(Product.category), selectinload(Product.primary_supplier))
            .order_by(Product.name)
            .offset(skip)
            .limit(limit)
        )

        result = await db.execute(query)
        products = result.scalars().all()

        return list(products), total

    @staticmethod
    async def update(
        db: AsyncSession,
        product_id: int,
        product_data: ProductUpdate,
        tenant_id: int,
        updated_by: int
    ) -> Optional[Product]:
        """Update product"""
        product = await ProductService.get_by_id(db, product_id, tenant_id)
        if not product:
            return None

        # Update fields
        for field, value in product_data.model_dump(exclude_unset=True).items():
            setattr(product, field, value)

        product.updated_by = updated_by
        product.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(product)

        logger.info("product_updated", product_id=product.id, name=product.name)
        return product

    @staticmethod
    async def delete(
        db: AsyncSession,
        product_id: int,
        tenant_id: int
    ) -> bool:
        """Delete product (soft delete)"""
        product = await ProductService.get_by_id(db, product_id, tenant_id)
        if not product:
            return False

        # Soft delete
        product.is_active = False
        product.deleted_at = datetime.utcnow()

        await db.commit()
        logger.info("product_deleted", product_id=product.id)
        return True

    @staticmethod
    async def adjust_stock(
        db: AsyncSession,
        adjustment: StockAdjustmentCreate,
        tenant_id: int,
        user_id: int
    ) -> Tuple[Product, int, int]:
        """Adjust product stock"""
        product = await ProductService.get_by_id(db, adjustment.product_id, tenant_id)
        if not product:
            raise ValueError("Product not found")

        previous_stock = product.current_stock
        new_stock = previous_stock + adjustment.quantity

        if new_stock < 0:
            raise ValueError(f"Insufficient stock. Current: {previous_stock}, Adjustment: {adjustment.quantity}")

        product.current_stock = new_stock
        product.updated_by = user_id
        product.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(product)

        logger.info(
            "stock_adjusted",
            product_id=product.id,
            previous=previous_stock,
            new=new_stock,
            adjustment=adjustment.quantity,
            reason=adjustment.reason
        )

        return product, previous_stock, new_stock


# ============================================================================
# CATEGORY SERVICE
# ============================================================================

class CategoryService:
    """Service for category management"""

    @staticmethod
    async def create(
        db: AsyncSession,
        category_data: CategoryCreate,
        tenant_id: int,
        created_by: int
    ) -> Category:
        """Create a new category"""
        logger.info("creating_category", name=category_data.name, tenant_id=tenant_id)

        category = Category(
            **category_data.model_dump(),
            tenant_id=tenant_id,
            created_by=created_by
        )

        # Set level based on parent
        if category.parent_id:
            parent = await CategoryService.get_by_id(db, category.parent_id, tenant_id)
            if parent:
                category.level = parent.level + 1

        db.add(category)
        await db.commit()
        await db.refresh(category)

        logger.info("category_created", category_id=category.id, name=category.name)
        return category

    @staticmethod
    async def get_by_id(
        db: AsyncSession,
        category_id: int,
        tenant_id: int
    ) -> Optional[Category]:
        """Get category by ID with tenant isolation"""
        query = select(Category).where(
            and_(Category.id == category_id, Category.tenant_id == tenant_id)
        )
        result = await db.execute(query)
        return result.scalar_one_or_none()

    @staticmethod
    async def list(
        db: AsyncSession,
        tenant_id: int,
        skip: int = 0,
        limit: int = 100,
        parent_id: Optional[int] = None,
        is_active: Optional[bool] = None
    ) -> Tuple[List[Category], int]:
        """List categories with filtering"""
        conditions = [Category.tenant_id == tenant_id]

        if parent_id is not None:
            conditions.append(Category.parent_id == parent_id)

        if is_active is not None:
            conditions.append(Category.is_active == is_active)

        # Count
        count_query = select(sql_func.count()).where(and_(*conditions))
        total_result = await db.execute(count_query)
        total = total_result.scalar()

        # Fetch
        query = (
            select(Category)
            .where(and_(*conditions))
            .options(selectinload(Category.children))
            .order_by(Category.display_order, Category.name)
            .offset(skip)
            .limit(limit)
        )

        result = await db.execute(query)
        categories = result.scalars().all()

        return list(categories), total

    @staticmethod
    async def update(
        db: AsyncSession,
        category_id: int,
        category_data: CategoryUpdate,
        tenant_id: int
    ) -> Optional[Category]:
        """Update category"""
        category = await CategoryService.get_by_id(db, category_id, tenant_id)
        if not category:
            return None

        for field, value in category_data.model_dump(exclude_unset=True).items():
            setattr(category, field, value)

        category.updated_at = datetime.utcnow()
        await db.commit()
        await db.refresh(category)

        return category

    @staticmethod
    async def delete(
        db: AsyncSession,
        category_id: int,
        tenant_id: int
    ) -> bool:
        """Delete category"""
        category = await CategoryService.get_by_id(db, category_id, tenant_id)
        if not category:
            return False

        category.deleted_at = datetime.utcnow()
        await db.commit()
        return True


# ============================================================================
# SUPPLIER SERVICE
# ============================================================================

class SupplierService:
    """Service for supplier management"""

    @staticmethod
    async def create(
        db: AsyncSession,
        supplier_data: SupplierCreate,
        tenant_id: int,
        created_by: int
    ) -> Supplier:
        """Create a new supplier"""
        logger.info("creating_supplier", name=supplier_data.name, tenant_id=tenant_id)

        supplier = Supplier(
            **supplier_data.model_dump(),
            tenant_id=tenant_id,
            created_by=created_by
        )

        db.add(supplier)
        await db.commit()
        await db.refresh(supplier)

        logger.info("supplier_created", supplier_id=supplier.id, name=supplier.name)
        return supplier

    @staticmethod
    async def get_by_id(
        db: AsyncSession,
        supplier_id: int,
        tenant_id: int
    ) -> Optional[Supplier]:
        """Get supplier by ID with tenant isolation"""
        query = select(Supplier).where(
            and_(Supplier.id == supplier_id, Supplier.tenant_id == tenant_id)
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
        is_active: Optional[bool] = None
    ) -> Tuple[List[Supplier], int]:
        """List suppliers with filtering"""
        conditions = [Supplier.tenant_id == tenant_id]

        if search:
            search_term = f"%{search}%"
            conditions.append(
                or_(
                    Supplier.name.ilike(search_term),
                    Supplier.contact_person.ilike(search_term),
                    Supplier.phone_number.ilike(search_term)
                )
            )

        if is_active is not None:
            conditions.append(Supplier.is_active == is_active)

        # Count
        count_query = select(sql_func.count()).where(and_(*conditions))
        total_result = await db.execute(count_query)
        total = total_result.scalar()

        # Fetch
        query = (
            select(Supplier)
            .where(and_(*conditions))
            .order_by(Supplier.name)
            .offset(skip)
            .limit(limit)
        )

        result = await db.execute(query)
        suppliers = result.scalars().all()

        return list(suppliers), total

    @staticmethod
    async def update(
        db: AsyncSession,
        supplier_id: int,
        supplier_data: SupplierUpdate,
        tenant_id: int,
        updated_by: int
    ) -> Optional[Supplier]:
        """Update supplier"""
        supplier = await SupplierService.get_by_id(db, supplier_id, tenant_id)
        if not supplier:
            return None

        for field, value in supplier_data.model_dump(exclude_unset=True).items():
            setattr(supplier, field, value)

        supplier.updated_by = updated_by
        supplier.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(supplier)

        return supplier

    @staticmethod
    async def delete(
        db: AsyncSession,
        supplier_id: int,
        tenant_id: int
    ) -> bool:
        """Delete supplier"""
        supplier = await SupplierService.get_by_id(db, supplier_id, tenant_id)
        if not supplier:
            return False

        supplier.is_active = False
        supplier.deleted_at = datetime.utcnow()

        await db.commit()
        return True
