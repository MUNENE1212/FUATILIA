"""
Regression Test: Category Children Relationship Async Loading

Bug: MissingGreenlet error when accessing Category.children in async context
Root Cause: The children relationship used lazy loading (default lazy="select") which
            triggers synchronous database access in an async context during Pydantic
            schema validation.
Fix: Changed the relationship to use lazy="selectin" for eager loading in the model
     and added selectinload(Category.children) in the service layer queries.
Date: 2026-02-27

This test ensures that:
1. Category.children can be accessed without MissingGreenlet errors
2. The relationship properly loads child categories
3. Pydantic schema validation works correctly in async context
"""

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.inventory.models import Category
from app.modules.inventory.schemas import CategoryResponse, CategoryListResponse
from app.modules.inventory.service import CategoryService
from app.modules.tenant.models import Tenant


# ============================================================================
# REGRESSION TEST SUITE
# ============================================================================

@pytest.mark.asyncio
class TestCategoryChildrenAsyncRelationship:
    """
    Tests for Category.children relationship in async context.

    These tests verify that the MissingGreenlet bug has been fixed.
    """

    # ========================================================================
    # HELPER METHODS
    # ========================================================================

    async def _create_tenant(self, db_session: AsyncSession) -> Tenant:
        """Create a test tenant."""
        tenant = Tenant(
            name="Test Business",
            slug="test-business-async",
            domain="test-async.smartbiz.local",
            plan="premium",
            max_users=10,
            max_storage_gb=100,
        )
        db_session.add(tenant)
        await db_session.commit()
        await db_session.refresh(tenant)
        return tenant

    async def _create_parent_category(
        self, db_session: AsyncSession, tenant: Tenant
    ) -> Category:
        """Create a parent category."""
        category = Category(
            tenant_id=tenant.id,
            name="Electronics",
            code="ELEC-ASYNC",
            description="Electronic devices",
            level=0,
            created_by=1,
        )
        db_session.add(category)
        await db_session.commit()
        await db_session.refresh(category)
        return category

    async def _create_child_categories(
        self, db_session: AsyncSession, tenant: Tenant, parent: Category
    ) -> list[Category]:
        """Create child categories under parent."""
        children = []
        for name, code in [("Phones", "PHONE-ASYNC"), ("Laptops", "LAPTOP-ASYNC")]:
            child = Category(
                tenant_id=tenant.id,
                name=name,
                code=code,
                description=f"{name} category",
                parent_id=parent.id,
                level=1,
                created_by=1,
            )
            db_session.add(child)
            children.append(child)

        await db_session.commit()
        for child in children:
            await db_session.refresh(child)
        return children

    # ========================================================================
    # REGRESSION TESTS
    # ========================================================================

    async def test_access_children_without_missinggreenlet_REGRESSION(
        self,
        db_session: AsyncSession,
    ):
        """
        REGRESSION TEST: Verify children relationship can be accessed in async context.

        Before fix: This would raise MissingGreenlet error
        After fix: children should be accessible as an empty or populated list
        """
        # Setup
        tenant = await self._create_tenant(db_session)
        parent = await self._create_parent_category(db_session, tenant)
        await self._create_child_categories(db_session, tenant, parent)

        # Query the parent category with eager loading
        query = (
            select(Category)
            .where(Category.id == parent.id)
            .options(selectinload(Category.children))
        )
        result = await db_session.execute(query)
        category = result.scalar_one()

        # Access children - this used to raise MissingGreenlet
        children = category.children

        # Verify children are loaded correctly
        assert children is not None
        assert len(children) == 2
        child_names = {c.name for c in children}
        assert child_names == {"Phones", "Laptops"}

    async def test_pydantic_schema_validation_with_children_REGRESSION(
        self,
        db_session: AsyncSession,
    ):
        """
        REGRESSION TEST: Verify Pydantic schema validation works with children.

        Before fix: Pydantic validation would trigger MissingGreenlet when
                    accessing category.children during serialization
        After fix: Schema validation should complete successfully
        """
        # Setup
        tenant = await self._create_tenant(db_session)
        parent = await self._create_parent_category(db_session, tenant)
        await self._create_child_categories(db_session, tenant, parent)

        # Query with eager loading (as done in service)
        query = (
            select(Category)
            .where(Category.id == parent.id)
            .options(selectinload(Category.children))
        )
        result = await db_session.execute(query)
        category = result.scalar_one()

        # This Pydantic validation accesses .children - used to fail
        response = CategoryResponse.model_validate(category)

        # Verify response structure
        assert response.id == parent.id
        assert response.name == "Electronics"
        assert response.children is not None
        assert len(response.children) == 2

    async def test_category_service_list_with_children_REGRESSION(
        self,
        db_session: AsyncSession,
    ):
        """
        REGRESSION TEST: Verify CategoryService.list() works with children loading.

        Before fix: Service would fail to load children causing MissingGreenlet
        After fix: Service should properly load categories with children
        """
        # Setup
        tenant = await self._create_tenant(db_session)
        parent = await self._create_parent_category(db_session, tenant)
        await self._create_child_categories(db_session, tenant, parent)

        # Use the actual service method
        categories, total = await CategoryService.list(
            db=db_session,
            tenant_id=tenant.id,
            skip=0,
            limit=100
        )

        assert total >= 1

        # Find the parent category
        parent_cat = next((c for c in categories if c.id == parent.id), None)
        assert parent_cat is not None

        # Access children - should not raise MissingGreenlet
        children = parent_cat.children
        assert children is not None
        assert len(children) == 2

    async def test_category_list_response_schema_REGRESSION(
        self,
        db_session: AsyncSession,
    ):
        """
        REGRESSION TEST: Verify CategoryListResponse schema works in async context.

        This simulates the exact scenario that caused the original bug:
        returning CategoryListResponse from a FastAPI endpoint.
        """
        # Setup
        tenant = await self._create_tenant(db_session)
        parent = await self._create_parent_category(db_session, tenant)
        await self._create_child_categories(db_session, tenant, parent)

        # Get categories using service (as the router does)
        categories, total = await CategoryService.list(
            db=db_session,
            tenant_id=tenant.id,
            skip=0,
            limit=100
        )

        # Build the response (as the router does)
        response = CategoryListResponse(
            items=categories,
            total=total,
            page=1,
            page_size=100,
            total_pages=1
        )

        # Verify the response can be serialized
        assert response.total >= 1
        assert len(response.items) >= 1

        # Verify parent category has children in response
        parent_item = next((i for i in response.items if i.id == parent.id), None)
        if parent_item:
            assert len(parent_item.children) == 2

    async def test_empty_children_list_REGRESSION(
        self,
        db_session: AsyncSession,
    ):
        """
        REGRESSION TEST: Verify categories without children work correctly.

        Before fix: Even accessing empty children would trigger lazy load
        After fix: Empty children list should be accessible without errors
        """
        # Setup
        tenant = await self._create_tenant(db_session)

        # Create a category without children
        category = Category(
            tenant_id=tenant.id,
            name="Root Category",
            code="ROOT-ASYNC",
            description="Category with no children",
            level=0,
            created_by=1,
        )
        db_session.add(category)
        await db_session.commit()
        await db_session.refresh(category)

        # Query with eager loading
        query = (
            select(Category)
            .where(Category.id == category.id)
            .options(selectinload(Category.children))
        )
        result = await db_session.execute(query)
        cat = result.scalar_one()

        # Access children - should be empty list, not raise error
        children = cat.children
        assert children is not None
        assert len(children) == 0

        # Pydantic validation should also work
        response = CategoryResponse.model_validate(cat)
        assert response.children == []
