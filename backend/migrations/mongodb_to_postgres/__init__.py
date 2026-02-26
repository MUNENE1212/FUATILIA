"""
MongoDB to PostgreSQL Migration Toolkit

This package provides migration scripts to transfer data from the legacy
MongoDB-based Smartbiz v1 to the new PostgreSQL-based Smartbiz v2.

Migration Order:
1. Reference Data (Phase 3A):
   - Tenants
   - Organizations
   - Users
   - Categories
   - Suppliers
   - Products
   - Customers (Debtors)

2. Transactional Data (Phase 3B):
   - Cash Accounts
   - Sales
   - Sale Items
   - Expenses
   - Cash Transactions

Usage:
    from migrations.mongodb_to_postgres import run_all
    run_all.migrate(dry_run=True)
"""

__version__ = "1.0.0"
__author__ = "Smartbiz Team"

from .config import MigrationConfig
from .connection import MongoDBConnection, PostgreSQLConnection
from .base import BaseMigrator

__all__ = [
    "MigrationConfig",
    "MongoDBConnection",
    "PostgreSQLConnection",
    "BaseMigrator",
]
