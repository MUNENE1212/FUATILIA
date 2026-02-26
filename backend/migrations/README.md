# MongoDB to PostgreSQL Migration Toolkit

This toolkit provides scripts to migrate data from Smartbiz v1 (MongoDB) to Smartbiz v2 (PostgreSQL).

## Overview

The migration process transfers all data from the legacy MongoDB database to the new PostgreSQL schema while:

- Preserving all data integrity
- Maintaining relationships between entities
- Converting MongoDB ObjectIds to PostgreSQL integer IDs
- Creating proper multi-tenant structure for v2

## Prerequisites

### System Requirements

- Python 3.9 or higher
- MongoDB tools (mongodump, mongoexport) for backup
- PostgreSQL client (psql) for rollback operations
- Network access to both MongoDB and PostgreSQL databases

### Python Dependencies

```bash
pip install pymongo motor sqlalchemy asyncpg psycopg2-binary
```

### Database Requirements

1. **PostgreSQL Database**: Must be set up with v2 schema
   - Run Alembic migrations to create tables
   - Ensure roles and permissions are configured

2. **MongoDB Database**: Source database with v1 data
   - Ensure database is accessible
   - Recommended: Create backup before migration

## Directory Structure

```
migrations/
├── mongodb_to_postgres/
│   ├── __init__.py           # Package initialization
│   ├── config.py             # Migration configuration
│   ├── connection.py         # Database connections
│   ├── base.py               # Base migrator class
│   ├── migrate_tenants.py    # Tenant migration
│   ├── migrate_organizations.py  # Organization migration
│   ├── migrate_users.py      # User migration
│   ├── migrate_categories.py # Category migration
│   ├── migrate_products.py   # Product migration
│   ├── migrate_customers.py  # Customer migration
│   ├── migrate_sales.py      # Sales migration
│   ├── migrate_transactions.py   # Cash transactions
│   ├── migrate_expenses.py   # Expenses migration
│   ├── migrate_cash_accounts.py  # Cash accounts migration
│   ├── run_all.py            # Orchestration script
│   └── validate.py           # Data validation
├── scripts/
│   ├── backup_mongodb.sh     # Backup before migration
│   ├── run_migration.sh      # Execute migration
│   └── rollback.sh           # Rollback if needed
└── README.md                 # This documentation
```

## Migration Order

### Phase 3A: Reference Data

These must be migrated first as other entities depend on them:

1. **Tenants** - Creates default tenant for v1 data
2. **Organizations** - Creates default organization
3. **Users** - Migrates user accounts with password hashes
4. **Categories** - Product categories from v1
5. **Products** - Items with pricing and stock
6. **Customers** - Customer/debtor records

### Phase 3B: Transactional Data

These depend on reference data:

1. **Cash Accounts** - Financial accounts
2. **Sales** - Sale transactions with line items
3. **Expenses** - Expense records
4. **Cash Transactions** - Money movements

## Configuration

### Environment Variables

Create a `.env` file or export these variables:

```bash
# MongoDB Configuration
MONGODB_URL="mongodb://user:password@host:27017"
MONGODB_DB_NAME="smartbiz"

# PostgreSQL Configuration
POSTGRES_HOST="localhost"
POSTGRES_PORT="5432"
POSTGRES_DB="smartbiz"
POSTGRES_USER="postgres"
POSTGRES_PASSWORD="your_password"

# Migration Settings
MIGRATION_BATCH_SIZE=1000
MIGRATION_DRY_RUN=true
MIGRATION_CONTINUE_ON_ERROR=true
MIGRATION_LOG_LEVEL=INFO
```

### Configuration File

You can also use the `MigrationConfig` class directly:

```python
from migrations.mongodb_to_postgres import MigrationConfig

config = MigrationConfig(
    mongodb_url="mongodb://...",
    postgres_host="localhost",
    batch_size=500,
    dry_run=True,
)
```

## Usage

### Step 1: Backup MongoDB

Always create a backup before migration:

```bash
cd backend/migrations/scripts

# Basic backup
./backup_mongodb.sh

# With options
./backup_mongodb.sh -d smartbiz -o /path/to/backups
```

### Step 2: Dry Run

Test the migration without making changes:

```bash
# Using the shell script
./run_migration.sh --dry-run

# Or using Python directly
cd backend
python -m migrations.mongodb_to_postgres.run_all
```

Review the output to verify:
- All connections work
- Data counts are correct
- No unexpected errors

### Step 3: Live Migration

Execute the actual migration:

```bash
# Using the shell script
./run_migration.sh --live

# Or using Python directly
python -m migrations.mongodb_to_postgres.run_all --live
```

### Step 4: Validation

After migration, validation runs automatically. Check the output for:

- Count matches between MongoDB and PostgreSQL
- Sum validation for financial data
- Any data integrity issues

### Programmatic Usage

```python
import asyncio
from migrations.mongodb_to_postgres import (
    MigrationConfig,
    MigrationOrchestrator,
)

async def run_migration():
    config = MigrationConfig(
        dry_run=False,
        batch_size=1000,
    )

    orchestrator = MigrationOrchestrator(config)
    result = await orchestrator.run_all()

    print(f"Migrated {result['total_migrated']} records")
    return result

# Run
asyncio.run(run_migration())
```

## Validation

The validation script compares:

- **Record counts** between MongoDB and PostgreSQL
- **Sum totals** for financial data (sales, expenses, balances)
- **Data integrity** for relationships

### Manual Validation

```python
from migrations.mongodb_to_postgres import validate_migration

result = await validate_migration(config, mongo_conn, postgres_conn)
print(result)
```

## Rollback

If something goes wrong, use the rollback script:

```bash
# Preview rollback (safe)
./rollback.sh --tenant-id 1 --dry-run

# Rollback specific tenant
./rollback.sh --tenant-id 1 --live

# Rollback everything (DANGEROUS!)
./rollback.sh --all --live
```

**Warning**: Rollback permanently deletes data from PostgreSQL!

## ID Mapping

The migration creates a mapping file (`migration_id_mapping.json`) that tracks the relationship between MongoDB ObjectIds and PostgreSQL integer IDs. This file is:

- Saved after successful migration
- Loaded on subsequent runs (for resuming)
- Used for validation and troubleshooting

### Mapping Structure

```json
{
  "users": {
    "507f1f77bcf86cd799439011": 1,
    "507f1f77bcf86cd799439012": 2
  },
  "products": {
    "507f1f77bcf86cd799439021": 1
  }
}
```

## Troubleshooting

### Common Issues

#### Connection Errors

```
Error: Failed to connect to MongoDB
```

- Check `MONGODB_URL` is correct
- Verify network connectivity
- Check firewall rules

#### Missing Dependencies

```
ModuleNotFoundError: No module named 'motor'
```

Install required packages:
```bash
pip install motor pymongo sqlalchemy asyncpg
```

#### Foreign Key Errors

```
Error: insert or update on table "sales" violates foreign key constraint
```

This indicates missing reference data. Ensure migrations run in the correct order:
1. Tenants first
2. Organizations next
3. Users before other entities

#### Batch Size Too Large

```
Error: out of memory
```

Reduce batch size:
```bash
./run_migration.sh --live --batch-size 500
```

### Logs

Enable debug logging for detailed output:

```bash
./run_migration.sh --log-level DEBUG --log-file migration.log
```

### Resume Migration

If migration fails mid-way:

1. Check `migration_id_mapping.json` for progress
2. Fix the issue
3. Run migration again (it will skip already migrated records)

## Data Transformations

### Users

| MongoDB Field | PostgreSQL Field | Notes |
|---------------|------------------|-------|
| `id_number` | `email` | Converted to email format |
| `full_name` | `first_name`, `last_name` | Split into two fields |
| `role` | `roles` | Linked via role table |
| `password` | `password_hash` | Preserved hash |

### Products

| MongoDB Field | PostgreSQL Field | Notes |
|---------------|------------------|-------|
| `custom_id` | `sku`, `custom_id` | Used for both |
| `category` | `category_id` | Linked via category table |
| `buying_price` | `buying_price` | Direct copy |
| `selling_price` | `selling_price` | Direct copy |

### Sales

| MongoDB Field | PostgreSQL Field | Notes |
|---------------|------------------|-------|
| `items` | `sale_items` | Split into separate table |
| `processed_by` | `cashier_id` | Linked via user table |
| `payment_method` | `payment_method` | Enum mapped |

## Security Considerations

1. **Password Hashes**: Preserved from v1, users keep same passwords
2. **Connection Strings**: Use environment variables, never hardcode
3. **Backup Encryption**: Consider encrypting MongoDB backups
4. **Access Control**: Limit migration script access to production databases

## Performance Tips

1. **Batch Size**: 1000 is optimal for most cases
2. **Network**: Run migration close to databases
3. **Indexes**: Ensure PostgreSQL indexes exist before migration
4. **Parallel Runs**: Not supported - run migrations sequentially

## Support

For issues or questions:

1. Check logs for detailed error messages
2. Review validation output
3. Consult this documentation
4. Check the project's issue tracker

## License

Part of the Smartbiz project. See main LICENSE file for details.
