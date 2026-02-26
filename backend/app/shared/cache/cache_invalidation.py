"""
Cache Invalidation Module

Smart cache invalidation strategies for maintaining cache consistency.
"""
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set
from uuid import UUID

from app.core.logger import get_logger

logger = get_logger(__name__)


class InvalidationStrategy(str, Enum):
    """Cache invalidation strategies."""

    IMMEDIATE = "immediate"  # Invalidate immediately on change
    LAZY = "lazy"  # Invalidate on next read
    SCHEDULED = "scheduled"  # Invalidate on schedule
    VERSIONED = "versioned"  # Use version numbers
    TAG_BASED = "tag_based"  # Tag-based invalidation


@dataclass
class InvalidationRule:
    """
    Cache invalidation rule definition.

    Defines when and how to invalidate cached data.
    """

    # Rule identification
    name: str
    description: str = ""

    # What to invalidate
    key_patterns: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)

    # When to invalidate
    strategy: InvalidationStrategy = InvalidationStrategy.IMMEDIATE
    delay_seconds: int = 0  # For delayed invalidation

    # Triggers
    entity_types: List[str] = field(default_factory=list)
    operations: List[str] = field(default_factory=list)  # create, update, delete

    # Conditions
    conditions: Dict[str, Any] = field(default_factory=dict)

    # Callbacks
    before_invalidation: Optional[Callable] = None
    after_invalidation: Optional[Callable] = None


@dataclass
class InvalidationEvent:
    """
    Cache invalidation event.

    Represents a single invalidation occurrence.
    """

    # Event details
    event_id: str
    timestamp: datetime

    # Source
    entity_type: str
    entity_id: Optional[str]
    operation: str  # create, update, delete

    # What was invalidated
    keys_invalidated: List[str] = field(default_factory=list)
    tags_invalidated: List[str] = field(default_factory=list)

    # Metadata
    triggered_by: Optional[str] = None
    rule_name: Optional[str] = None


class CacheInvalidator:
    """
    Smart cache invalidation manager.

    Manages cache invalidation rules and triggers.
    """

    def __init__(self, cache_backend=None):
        """
        Initialize cache invalidator.

        Args:
            cache_backend: Cache backend to use for invalidation
        """
        self.cache = cache_backend
        self._rules: Dict[str, InvalidationRule] = {}
        self._tag_index: Dict[str, Set[str]] = {}  # tag -> set of keys
        self._entity_index: Dict[str, Set[str]] = {}  # entity_type:id -> set of keys
        self._invalidation_log: List[InvalidationEvent] = []
        self._max_log_size = 10000

    def register_rule(self, rule: InvalidationRule) -> None:
        """
        Register an invalidation rule.

        Args:
            rule: Invalidation rule to register
        """
        self._rules[rule.name] = rule
        logger.info(
            "cache_rule_registered",
            rule_name=rule.name,
            strategy=rule.strategy.value,
            patterns=rule.key_patterns,
        )

    def unregister_rule(self, rule_name: str) -> bool:
        """
        Unregister an invalidation rule.

        Args:
            rule_name: Name of rule to remove

        Returns:
            True if rule was removed
        """
        if rule_name in self._rules:
            del self._rules[rule_name]
            return True
        return False

    def index_key(
        self,
        key: str,
        tags: Optional[List[str]] = None,
        entity_type: Optional[str] = None,
        entity_id: Optional[str] = None,
    ) -> None:
        """
        Index a cache key for invalidation tracking.

        Args:
            key: Cache key to index
            tags: Tags associated with the key
            entity_type: Entity type associated with the key
            entity_id: Entity ID associated with the key
        """
        # Index by tags
        if tags:
            for tag in tags:
                if tag not in self._tag_index:
                    self._tag_index[tag] = set()
                self._tag_index[tag].add(key)

        # Index by entity
        if entity_type and entity_id:
            entity_key = f"{entity_type}:{entity_id}"
            if entity_key not in self._entity_index:
                self._entity_index[entity_key] = set()
            self._entity_index[entity_key].add(key)

    def deindex_key(self, key: str) -> None:
        """
        Remove a key from all indexes.

        Args:
            key: Cache key to remove
        """
        # Remove from tag index
        for tag_keys in self._tag_index.values():
            tag_keys.discard(key)

        # Remove from entity index
        for entity_keys in self._entity_index.values():
            entity_keys.discard(key)

    def invalidate_on_change(
        self,
        entity_type: str,
        entity_id: Optional[str],
        operation: str,
        changes: Optional[Dict[str, Any]] = None,
    ) -> List[str]:
        """
        Invalidate cache based on entity changes.

        Args:
            entity_type: Type of entity that changed
            entity_id: ID of changed entity
            operation: Operation performed (create, update, delete)
            changes: Dictionary of changes

        Returns:
            List of invalidated keys
        """
        all_invalidated: Set[str] = set()

        # Find matching rules
        for rule in self._rules.values():
            if not self._rule_matches(rule, entity_type, operation, changes):
                continue

            # Get keys to invalidate
            keys_to_invalidate = self._get_keys_for_rule(rule, entity_type, entity_id)

            # Execute invalidation
            if rule.strategy == InvalidationStrategy.IMMEDIATE:
                invalidated = self._invalidate_keys(keys_to_invalidate)
                all_invalidated.update(invalidated)

                # Call callbacks
                if rule.before_invalidation:
                    rule.before_invalidation(keys_to_invalidate)
                if rule.after_invalidation:
                    rule.after_invalidation(invalidated)

        # Log invalidation
        if all_invalidated:
            self._log_invalidation(
                entity_type=entity_type,
                entity_id=entity_id,
                operation=operation,
                keys=list(all_invalidated),
            )

        return list(all_invalidated)

    def invalidate_by_tags(self, tags: List[str]) -> List[str]:
        """
        Invalidate all keys with given tags.

        Args:
            tags: Tags to invalidate

        Returns:
            List of invalidated keys
        """
        all_keys: Set[str] = set()

        for tag in tags:
            if tag in self._tag_index:
                all_keys.update(self._tag_index[tag])

        return self._invalidate_keys(list(all_keys))

    def invalidate_by_pattern(self, pattern: str) -> List[str]:
        """
        Invalidate keys matching a pattern.

        Args:
            pattern: Key pattern (supports wildcards)

        Returns:
            List of invalidated keys
        """
        if self.cache:
            return self.cache.clear_pattern(pattern)
        return []

    def invalidate_by_entity(
        self,
        entity_type: str,
        entity_id: str,
    ) -> List[str]:
        """
        Invalidate all keys for a specific entity.

        Args:
            entity_type: Type of entity
            entity_id: Entity ID

        Returns:
            List of invalidated keys
        """
        entity_key = f"{entity_type}:{entity_id}"

        if entity_key in self._entity_index:
            return self._invalidate_keys(list(self._entity_index[entity_key]))

        return []

    def get_invalidation_history(
        self,
        entity_type: Optional[str] = None,
        limit: int = 100,
    ) -> List[InvalidationEvent]:
        """
        Get invalidation history.

        Args:
            entity_type: Filter by entity type
            limit: Maximum number of events to return

        Returns:
            List of invalidation events
        """
        events = self._invalidation_log

        if entity_type:
            events = [e for e in events if e.entity_type == entity_type]

        return events[-limit:]

    def _rule_matches(
        self,
        rule: InvalidationRule,
        entity_type: str,
        operation: str,
        changes: Optional[Dict[str, Any]],
    ) -> bool:
        """Check if a rule matches the given conditions."""
        # Check entity type
        if rule.entity_types and entity_type not in rule.entity_types:
            return False

        # Check operation
        if rule.operations and operation not in rule.operations:
            return False

        # Check conditions
        if rule.conditions:
            for key, expected_value in rule.conditions.items():
                if changes is None or changes.get(key) != expected_value:
                    return False

        return True

    def _get_keys_for_rule(
        self,
        rule: InvalidationRule,
        entity_type: str,
        entity_id: Optional[str],
    ) -> List[str]:
        """Get keys to invalidate for a rule."""
        keys: Set[str] = set()

        # Get keys by patterns
        if rule.key_patterns:
            for pattern in rule.key_patterns:
                # Replace placeholders
                filled_pattern = pattern.replace("{entity_type}", entity_type)
                if entity_id:
                    filled_pattern = filled_pattern.replace("{entity_id}", entity_id)

                # Match pattern against indexes
                keys.update(self._match_pattern(filled_pattern))

        # Get keys by tags
        for tag in rule.tags:
            if tag in self._tag_index:
                keys.update(self._tag_index[tag])

        return list(keys)

    def _match_pattern(self, pattern: str) -> List[str]:
        """Match a pattern against cached keys."""
        # Convert glob pattern to regex
        regex_pattern = pattern.replace("*", ".*").replace("?", ".")
        regex = re.compile(f"^{regex_pattern}$")

        # Check all indexed keys
        all_keys = set()
        for tag_keys in self._tag_index.values():
            all_keys.update(tag_keys)
        for entity_keys in self._entity_index.values():
            all_keys.update(entity_keys)

        return [key for key in all_keys if regex.match(key)]

    def _invalidate_keys(self, keys: List[str]) -> List[str]:
        """Invalidate a list of keys."""
        invalidated = []

        for key in keys:
            try:
                if self.cache:
                    if self.cache.delete(key):
                        invalidated.append(key)

                # Remove from indexes
                self.deindex_key(key)

            except Exception as e:
                logger.error("cache_invalidation_error", key=key, error=str(e))

        if invalidated:
            logger.info(
                "keys_invalidated",
                count=len(invalidated),
                keys=invalidated[:10],  # Log first 10 keys
            )

        return invalidated

    def _log_invalidation(
        self,
        entity_type: str,
        entity_id: Optional[str],
        operation: str,
        keys: List[str],
        rule_name: Optional[str] = None,
    ) -> None:
        """Log an invalidation event."""
        import uuid

        event = InvalidationEvent(
            event_id=str(uuid.uuid4()),
            timestamp=datetime.utcnow(),
            entity_type=entity_type,
            entity_id=entity_id,
            operation=operation,
            keys_invalidated=keys,
            rule_name=rule_name,
        )

        self._invalidation_log.append(event)

        # Trim log if too large
        if len(self._invalidation_log) > self._max_log_size:
            self._invalidation_log = self._invalidation_log[-self._max_log_size :]


# Common invalidation rules
def create_common_rules() -> List[InvalidationRule]:
    """Create common invalidation rules."""
    return [
        # User-related invalidation
        InvalidationRule(
            name="user_update",
            description="Invalidate user cache on update",
            key_patterns=["user:{entity_id}:*", "users:*"],
            entity_types=["user"],
            operations=["update", "delete"],
        ),
        # Product-related invalidation
        InvalidationRule(
            name="product_update",
            description="Invalidate product cache on change",
            key_patterns=["product:{entity_id}:*", "products:*", "inventory:*"],
            entity_types=["product"],
            operations=["create", "update", "delete"],
        ),
        # Sales-related invalidation
        InvalidationRule(
            name="sale_create",
            description="Invalidate sales and analytics cache on new sale",
            key_patterns=["sales:*", "analytics:*", "dashboard:*"],
            entity_types=["sale"],
            operations=["create", "void"],
        ),
        # Inventory-related invalidation
        InvalidationRule(
            name="inventory_update",
            description="Invalidate inventory cache on stock change",
            key_patterns=["inventory:{entity_id}", "inventory:*", "products:*"],
            entity_types=["inventory"],
            operations=["update"],
        ),
        # Tenant-related invalidation
        InvalidationRule(
            name="tenant_update",
            description="Invalidate tenant cache on update",
            key_patterns=["tenant:{entity_id}:*", "tenants:*"],
            entity_types=["tenant"],
            operations=["update", "delete"],
        ),
    ]


# Default invalidator instance
default_invalidator = CacheInvalidator()

# Register common rules
for rule in create_common_rules():
    default_invalidator.register_rule(rule)


__all__ = [
    "CacheInvalidator",
    "InvalidationEvent",
    "InvalidationRule",
    "InvalidationStrategy",
    "create_common_rules",
    "default_invalidator",
]
