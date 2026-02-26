# SmartBiz Migration Guide

## Overview

This guide covers migrating to SmartBiz v2 from previous versions or other business systems.

## Migration Paths

| From | To | Difficulty | Estimated Time |
|------|-----|------------|----------------|
| SmartBiz v1 | v2 | Medium | 2-4 hours |
| Generic POS | v2 | High | 4-8 hours |
| Custom System | v2 | High | 8-24 hours |

## Pre-Migration Checklist

- [ ] Backup all existing data
- [ ] Document current system configuration
- [ ] Identify custom integrations
- [ ] Plan migration window
- [ ] Notify stakeholders
- [ ] Prepare rollback plan

## Data Migration

### From SmartBiz v1

#### 1. Export v1 Data

```bash
# Connect to v1 database
psql -h v1-host -U postgres -d smartbiz_v1

# Export data
\copy (SELECT * FROM users) TO '/tmp/users.csv' CSV HEADER;
\copy (SELECT * FROM products) TO '/tmp/products.csv' CSV HEADER;
\copy (SELECT * FROM sales) TO '/tmp/sales.csv' CSV HEADER;
\copy (SELECT * FROM sale_items) TO '/tmp/sale_items.csv' CSV HEADER;
\copy (SELECT * FROM customers) TO '/tmp/customers.csv' CSV HEADER;
```

#### 2. Run Migration Script

```bash
cd /opt/smartbiz/backend
python -m app.scripts.migrate_from_v1 \
  --users /tmp/users.csv \
  --products /tmp/products.csv \
  --sales /tmp/sales.csv \
  --items /tmp/sale_items.csv \
  --customers /tmp/customers.csv
```

#### 3. Verify Migration

```bash
# Check record counts
python -m app.scripts.verify_migration
```

### From Generic Systems

#### Data Mapping

| Source Field | SmartBiz Field | Notes |
|--------------|----------------|-------|
| product_id | sku | Auto-generate UUID |
| product_name | name | Required |
| price | price | Decimal format |
| qty | stock_quantity | Integer |
| category | category_id | Create if not exists |

#### Migration Script Template

```python
# custom_migration.py

import csv
from app.models import Product, Category
from app.db.database import SessionLocal

def migrate_products(csv_path: str):
    """Migrate products from CSV."""
    db = SessionLocal()

    with open(csv_path) as f:
        reader = csv.DictReader(f)

        for row in reader:
            # Map fields
            product = Product(
                sku=row['product_id'],
                name=row['product_name'],
                price=float(row['price']),
                stock_quantity=int(row['qty']),
                # ... additional mappings
            )
            db.add(product)

    db.commit()
    db.close()

if __name__ == '__main__':
    migrate_products('/path/to/products.csv')
```

## Schema Migration

### Database Migrations

```bash
# View pending migrations
alembic current
alembic history

# Apply migrations
alembic upgrade head

# Rollback if needed
alembic downgrade -1
```

### Custom Migrations

Create a new migration:

```bash
alembic revision -m "add_custom_field"
```

Edit the migration file:

```python
def upgrade():
    op.add_column('products', sa.Column('custom_field', sa.String(100)))

def downgrade():
    op.drop_column('products', 'custom_field')
```

## Configuration Migration

### Environment Variables

| v1 Variable | v2 Variable |
|-------------|-------------|
| DB_HOST | DATABASE_URL |
| SECRET | SECRET_KEY |
| REDIS_HOST | REDIS_URL |

### Settings File Migration

```python
# v1 settings.json
{
  "database": {
    "host": "localhost",
    "port": 5432
  }
}

# v2 .env
DATABASE_URL=postgresql://localhost:5432/smartbiz
```

## API Migration

### Endpoint Changes

| v1 Endpoint | v2 Endpoint | Changes |
|-------------|-------------|---------|
| /api/users | /api/v1/users | Added version prefix |
| /api/login | /api/v1/auth/login | Restructured auth |
| /api/products | /api/v1/inventory/products | Added namespace |

### Authentication Changes

v1 used simple token auth:
```bash
curl -H "X-API-Token: xxx" /api/products
```

v2 uses JWT:
```bash
curl -H "Authorization: Bearer xxx" /api/v1/inventory/products
```

### Response Format Changes

v1 response:
```json
{
  "data": [...],
  "success": true
}
```

v2 response:
```json
{
  "items": [...],
  "total": 100,
  "page": 1
}
```

## Data Transformation

### Date Format Conversion

```python
from datetime import datetime

def convert_date(old_format: str) -> datetime:
    """Convert v1 date format to v2."""
    # v1: "01/15/2024 10:30:00"
    # v2: ISO 8601
    return datetime.strptime(old_format, "%m/%d/%Y %H:%M:%S")
```

### Currency Conversion

```python
def convert_currency(amount: float, from_currency: str) -> float:
    """Convert to base currency."""
    rates = {"USD": 1.0, "EUR": 1.1, "GBP": 1.27}
    return amount * rates.get(from_currency, 1.0)
```

## Post-Migration Steps

### 1. Data Validation

```bash
# Run validation script
python -m app.scripts.validate_migration

# Check data integrity
python -m app.scripts.check_integrity
```

### 2. Update Integrations

- Update webhook URLs
- Migrate API keys
- Update callback endpoints
- Test integrations

### 3. User Communication

- Notify users of new features
- Provide updated documentation
- Offer training sessions
- Collect feedback

## Rollback Procedures

### Full Rollback

```bash
# Stop v2
docker-compose -f docker-compose.prod.yml down

# Restore v1 database
pg_restore -d smartbiz_v1 /backups/pre_migration.dump

# Start v1
docker-compose -f docker-compose.v1.yml up -d
```

### Partial Rollback

```bash
# Rollback specific migration
alembic downgrade <revision>

# Restore specific tables
pg_restore -d smartbiz -t products /backups/pre_migration.dump
```

## Migration Timeline Template

| Phase | Duration | Tasks |
|-------|----------|-------|
| Preparation | 1-2 days | Backup, document, plan |
| Test Migration | 1 day | Test with sample data |
| Production Migration | 2-4 hours | Execute migration |
| Validation | 1-2 hours | Verify data integrity |
| Go-Live | 1 hour | Switch traffic |
| Monitoring | 24-48 hours | Monitor for issues |

## Common Issues

### Issue: Character Encoding

```
Error: UnicodeDecodeError: 'utf-8' codec can't decode
```

Solution:
```python
with open(file_path, encoding='latin-1') as f:
    reader = csv.DictReader(f)
```

### Issue: Foreign Key Violations

```
Error: insert or update on table "sales" violates foreign key constraint
```

Solution:
```python
# Migrate in correct order
migrate_users()
migrate_products()
migrate_customers()
migrate_sales()  # Last, after dependencies
```

### Issue: Duplicate Records

```
Error: duplicate key value violates unique constraint
```

Solution:
```python
# Use upsert pattern
from sqlalchemy.dialects.postgresql import insert

stmt = insert(Product).values(**data)
stmt = stmt.on_conflict_do_update(
    index_elements=['sku'],
    set_=dict(name=data['name'])
)
```

## Support

For migration assistance:
- Migration Guide: https://docs.smartbiz.com/migration
- Migration Scripts: https://github.com/smartbiz/migration-tools
- Support: migration@smartbiz.com
