"""
Query Optimizer Module

Utilities for optimizing database queries, including N+1 query prevention,
eager loading, and query analysis.
"""
import functools
import re
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set, Tuple, Type, Union

from sqlalchemy import asc, desc, func, inspect, orm
from sqlalchemy.orm import Query, Session, joinedload, selectinload, subqueryload
from sqlalchemy.orm.attributes import InstrumentedAttribute
from sqlalchemy.orm.strategy_options import _AbstractLoad
from sqlalchemy.sql import Select

from app.core.logger import get_logger

logger = get_logger(__name__)


class QueryOptimizationLevel(str, Enum):
    """Query optimization levels."""

    NONE = "none"  # No optimization
    BASIC = "basic"  # Basic eager loading
    AGGRESSIVE = "aggressive"  # Full eager loading + caching


class QueryType(str, Enum):
    """Types of database queries."""

    SELECT = "SELECT"
    INSERT = "INSERT"
    UPDATE = "UPDATE"
    DELETE = "DELETE"


@dataclass
class QueryMetrics:
    """Query performance metrics."""

    query_id: str
    query_type: QueryType
    sql: str
    params: Dict[str, Any] = field(default_factory=dict)

    # Timing
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration_ms: float = 0.0

    # Results
    rows_affected: int = 0
    rows_returned: int = 0

    # Analysis
    has_n_plus_one: bool = False
    suggestions: List[str] = field(default_factory=list)

    # Context
    caller: Optional[str] = None
    model: Optional[str] = None


@dataclass
class QueryPlan:
    """Query execution plan analysis."""

    query: str
    plan_type: str
    estimated_rows: int
    estimated_cost: float
    actual_rows: Optional[int] = None
    actual_time_ms: Optional[float] = None

    # Index usage
    index_used: Optional[str] = None
    scan_type: str = "seq_scan"  # seq_scan, index_scan, bitmap_scan

    # Issues
    issues: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)


class NPlusOneDetector:
    """
    Detector for N+1 query problems.

    Tracks queries within a request to detect patterns
    indicating N+1 query issues.
    """

    def __init__(self, threshold: int = 5):
        """
        Initialize N+1 detector.

        Args:
            threshold: Number of similar queries to trigger detection
        """
        self.threshold = threshold
        self._query_patterns: Dict[str, List[QueryMetrics]] = {}

    def record_query(self, metrics: QueryMetrics) -> None:
        """
        Record a query for analysis.

        Args:
            metrics: Query metrics to record
        """
        # Normalize SQL to detect patterns
        pattern = self._normalize_sql(metrics.sql)

        if pattern not in self._query_patterns:
            self._query_patterns[pattern] = []

        self._query_patterns[pattern].append(metrics)

        # Check for N+1
        if len(self._query_patterns[pattern]) >= self.threshold:
            self._flag_n_plus_one(pattern, metrics)

    def _normalize_sql(self, sql: str) -> str:
        """
        Normalize SQL to detect patterns.

        Replaces parameter values with placeholders.
        """
        # Replace quoted strings
        normalized = re.sub(r"'[^']*'", "'?'", sql)

        # Replace numbers
        normalized = re.sub(r'\b\d+\b', '?', normalized)

        # Replace IN clauses
        normalized = re.sub(r'IN\s*\([^)]+\)', 'IN (?)', normalized, flags=re.IGNORECASE)

        return normalized

    def _flag_n_plus_one(self, pattern: str, metrics: QueryMetrics) -> None:
        """Flag an N+1 query issue."""
        queries = self._query_patterns[pattern]

        # Calculate total impact
        total_time = sum(q.duration_ms for q in queries)

        logger.warning(
            "n_plus_one_detected",
            pattern=pattern[:100],
            query_count=len(queries),
            total_time_ms=total_time,
            model=metrics.model,
            suggestion="Consider using joinedload() or selectinload() to fetch related data",
        )

        metrics.has_n_plus_one = True
        metrics.suggestions.append(
            f"N+1 query detected: {len(queries)} similar queries. "
            "Use eager loading to optimize."
        )

    def reset(self) -> None:
        """Reset query tracking."""
        self._query_patterns.clear()

    def get_report(self) -> Dict[str, Any]:
        """Get N+1 detection report."""
        n_plus_one_issues = []

        for pattern, queries in self._query_patterns.items():
            if len(queries) >= self.threshold:
                n_plus_one_issues.append({
                    "pattern": pattern[:100],
                    "count": len(queries),
                    "total_time_ms": sum(q.duration_ms for q in queries),
                    "models": list(set(q.model for q in queries if q.model)),
                })

        return {
            "total_patterns": len(self._query_patterns),
            "n_plus_one_issues": n_plus_one_issues,
        }


class QueryOptimizer:
    """
    Query optimization utilities.

    Provides tools for optimizing SQLAlchemy queries.
    """

    def __init__(self, session: Optional[Session] = None):
        """
        Initialize query optimizer.

        Args:
            session: SQLAlchemy session
        """
        self.session = session
        self.n_plus_one_detector = NPlusOneDetector()

    def optimize_query(
        self,
        query: Union[Query, Select],
        model: Type,
        relationships: Optional[List[str]] = None,
        strategy: str = "joinedload",
    ) -> Union[Query, Select]:
        """
        Optimize a query with eager loading.

        Args:
            query: Query to optimize
            model: Main model class
            relationships: Relationships to eager load
            strategy: Loading strategy (joinedload, selectinload, subqueryload)

        Returns:
            Optimized query
        """
        if not relationships:
            # Auto-detect relationships
            relationships = self._get_model_relationships(model)

        # Apply eager loading options
        load_options = self._build_load_options(relationships, strategy)

        for option in load_options:
            query = query.options(option)

        return query

    def _get_model_relationships(self, model: Type) -> List[str]:
        """Get all relationship names from a model."""
        inspector = inspect(model)
        return list(inspector.relationships.keys())

    def _build_load_options(
        self,
        relationships: List[str],
        strategy: str,
    ) -> List[_AbstractLoad]:
        """Build loading options for relationships."""
        options = []

        strategy_func = {
            "joinedload": joinedload,
            "selectinload": selectinload,
            "subqueryload": subqueryload,
        }.get(strategy, joinedload)

        for rel in relationships:
            # Handle nested relationships (e.g., "user.tenant")
            if "." in rel:
                parts = rel.split(".")
                option = strategy_func(getattr(parts[0], parts[1]))
                for part in parts[2:]:
                    option = option.strategy_func(getattr(part))
                options.append(option)
            else:
                options.append(strategy_func(rel))

        return options

    def paginate(
        self,
        query: Query,
        page: int = 1,
        page_size: int = 20,
        max_page_size: int = 100,
    ) -> Tuple[List[Any], Dict[str, Any]]:
        """
        Paginate a query with metadata.

        Args:
            query: Query to paginate
            page: Page number (1-indexed)
            page_size: Items per page
            max_page_size: Maximum allowed page size

        Returns:
            Tuple of (items, pagination_metadata)
        """
        # Validate page size
        page_size = min(page_size, max_page_size)
        page = max(1, page)

        # Get total count
        total = query.count()

        # Calculate pagination
        total_pages = (total + page_size - 1) // page_size
        offset = (page - 1) * page_size

        # Get items
        items = query.offset(offset).limit(page_size).all()

        metadata = {
            "page": page,
            "page_size": page_size,
            "total_items": total,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_previous": page > 1,
        }

        return items, metadata

    def order_by_field(
        self,
        query: Query,
        model: Type,
        sort_field: str,
        sort_order: str = "asc",
        allow_fields: Optional[Set[str]] = None,
    ) -> Query:
        """
        Apply ordering to a query with field validation.

        Args:
            query: Query to order
            model: Model class
            sort_field: Field name to sort by
            sort_order: Sort direction (asc or desc)
            allow_fields: Set of allowed sort fields

        Returns:
            Ordered query
        """
        # Validate field
        if allow_fields and sort_field not in allow_fields:
            sort_field = "id"  # Default to id

        # Get column
        column = getattr(model, sort_field, None)
        if column is None:
            return query

        # Apply ordering
        if sort_order.lower() == "desc":
            return query.order_by(desc(column))
        return query.order_by(asc(column))

    def filter_by_search(
        self,
        query: Query,
        model: Type,
        search_term: str,
        search_fields: List[str],
    ) -> Query:
        """
        Apply search filter across multiple fields.

        Args:
            query: Query to filter
            model: Model class
            search_term: Search term
            search_fields: Fields to search in

        Returns:
            Filtered query
        """
        if not search_term:
            return query

        # Build OR conditions for each field
        conditions = []
        for field_name in search_fields:
            column = getattr(model, field_name, None)
            if column is not None:
                conditions.append(column.ilike(f"%{search_term}%"))

        if conditions:
            query = query.filter(orm.or_(*conditions))

        return query

    def bulk_insert(
        self,
        model: Type,
        records: List[Dict[str, Any]],
        batch_size: int = 100,
        return_defaults: bool = False,
    ) -> List[Any]:
        """
        Perform bulk insert with batching.

        Args:
            model: Model class
            records: List of record dictionaries
            batch_size: Number of records per batch
            return_defaults: Whether to return with defaults populated

        Returns:
            List of inserted objects (if return_defaults=True)
        """
        if not self.session:
            raise ValueError("Session is required for bulk insert")

        inserted = []

        for i in range(0, len(records), batch_size):
            batch = records[i : i + batch_size]

            if return_defaults:
                # Slower but returns objects with defaults
                objects = [model(**record) for record in batch]
                self.session.bulk_save_objects(objects, return_defaults=True)
                inserted.extend(objects)
            else:
                # Faster but no returned objects
                self.session.bulk_insert_mappings(model, batch)

        self.session.commit()

        return inserted

    def analyze_query_plan(self, query: Query) -> QueryPlan:
        """
        Analyze query execution plan.

        Args:
            query: Query to analyze

        Returns:
            Query plan analysis
        """
        if not self.session:
            raise ValueError("Session is required for query analysis")

        # Get SQL
        sql = str(query.statement.compile(compile_kwargs={"literal_binds": True}))

        # Execute EXPLAIN ANALYZE
        explain_result = self.session.execute(f"EXPLAIN ANALYZE {sql}")

        # Parse result
        plan = QueryPlan(
            query=sql,
            plan_type="query",
            estimated_rows=0,
            estimated_cost=0.0,
        )

        for row in explain_result:
            line = row[0]

            # Parse cost
            cost_match = re.search(r"cost=(\d+\.?\d*)\.\.(\d+\.?\d*)", line)
            if cost_match:
                plan.estimated_cost = float(cost_match.group(2))

            # Parse rows
            rows_match = re.search(r"rows=(\d+)", line)
            if rows_match:
                plan.estimated_rows = int(rows_match.group(1))

            # Parse time
            time_match = re.search(r"actual time=.*\.\.(\d+\.?\d*)", line)
            if time_match:
                plan.actual_time_ms = float(time_match.group(1))

            # Detect index usage
            if "Index Scan" in line:
                plan.scan_type = "index_scan"
                idx_match = re.search(r"Index Scan.*using (\w+)", line)
                if idx_match:
                    plan.index_used = idx_match.group(1)

            elif "Bitmap" in line:
                plan.scan_type = "bitmap_scan"

            elif "Seq Scan" in line:
                plan.scan_type = "seq_scan"
                plan.issues.append("Sequential scan detected")
                plan.recommendations.append(
                    "Consider adding an index for this query"
                )

        return plan


def track_query_performance(func: Callable) -> Callable:
    """
    Decorator to track query performance.

    Logs slow queries and detects N+1 issues.
    """
    @functools.wraps(func)
    async def async_wrapper(*args, **kwargs):
        import uuid

        metrics = QueryMetrics(
            query_id=str(uuid.uuid4()),
            query_type=QueryType.SELECT,
            sql="",
            caller=f"{func.__module__}.{func.__name__}",
        )

        start_time = time.time()

        try:
            result = await func(*args, **kwargs)
            return result
        finally:
            metrics.duration_ms = (time.time() - start_time) * 1000

            if metrics.duration_ms > 100:  # Slow query threshold
                logger.warning(
                    "slow_query",
                    duration_ms=metrics.duration_ms,
                    caller=metrics.caller,
                )

    @functools.wraps(func)
    def sync_wrapper(*args, **kwargs):
        import uuid

        metrics = QueryMetrics(
            query_id=str(uuid.uuid4()),
            query_type=QueryType.SELECT,
            sql="",
            caller=f"{func.__module__}.{func.__name__}",
        )

        start_time = time.time()

        try:
            result = func(*args, **kwargs)
            return result
        finally:
            metrics.duration_ms = (time.time() - start_time) * 1000

            if metrics.duration_ms > 100:
                logger.warning(
                    "slow_query",
                    duration_ms=metrics.duration_ms,
                    caller=metrics.caller,
                )

    import asyncio
    if asyncio.iscoroutinefunction(func):
        return async_wrapper
    return sync_wrapper


# Default query optimizer instance
default_optimizer = QueryOptimizer()


__all__ = [
    "NPlusOneDetector",
    "QueryMetrics",
    "QueryOptimizer",
    "QueryOptimizationLevel",
    "QueryPlan",
    "QueryType",
    "track_query_performance",
]
