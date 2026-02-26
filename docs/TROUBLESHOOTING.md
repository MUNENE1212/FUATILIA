# SmartBiz Troubleshooting Guide

## Overview

This guide helps you diagnose and resolve common issues with SmartBiz v2.

## Quick Diagnostics

### System Health Check

```bash
# Check overall system health
curl https://api.smartbiz.com/health/deep

# Check database connectivity
curl https://api.smartbiz.com/health/components/database

# Check Redis connectivity
curl https://api.smartbiz.com/health/components/redis
```

### Service Status

```bash
# Docker Compose
docker-compose ps
docker-compose logs --tail=100 backend

# Kubernetes
kubectl get pods -n smartbiz
kubectl logs -f deployment/backend -n smartbiz
```

## Common Issues

### Authentication Issues

#### Problem: Login Fails with "Invalid credentials"

**Symptoms:**
- Users cannot log in
- Error message: "Invalid email or password"

**Possible Causes:**
1. Incorrect password
2. User account deactivated
3. Tenant mismatch

**Solutions:**
```bash
# Check user exists
docker-compose exec backend python -c "
from app.db.database import SessionLocal
from app.models import User
db = SessionLocal()
user = db.query(User).filter(User.email == 'user@example.com').first()
print(f'Active: {user.is_active}, Tenant: {user.tenant_id}')
"

# Reset password
docker-compose exec backend python -m app.scripts.reset_password user@example.com
```

#### Problem: JWT Token Expired

**Symptoms:**
- API returns 401 Unauthorized
- Error: "Token has expired"

**Solution:**
```bash
# Refresh the token
curl -X POST https://api.smartbiz.com/api/v1/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token": "your-refresh-token"}'
```

#### Problem: MFA Locked Out

**Symptoms:**
- Cannot complete login
- MFA verification fails

**Solution:**
```bash
# Admin: Disable MFA for user
docker-compose exec backend python -m app.scripts.disable_mfa user@example.com

# Admin: Generate backup codes
docker-compose exec backend python -m app.scripts.generate_backup_codes user@example.com
```

### Database Issues

#### Problem: Database Connection Errors

**Symptoms:**
- Error: "Could not connect to database"
- Intermittent connection failures

**Diagnostics:**
```bash
# Check database is running
docker-compose exec postgres pg_isready

# Check connection pool
docker-compose exec backend python -c "
from app.db.database import async_engine
print(f'Pool size: {async_engine.pool.size()}')
print(f'Checked out: {async_engine.pool.checkedout()}')
"
```

**Solutions:**
```bash
# Increase pool size (in .env)
DATABASE_POOL_SIZE=30
DATABASE_MAX_OVERFLOW=20

# Restart backend
docker-compose restart backend
```

#### Problem: Slow Queries

**Symptoms:**
- API responses are slow
- Timeout errors

**Diagnostics:**
```bash
# Find slow queries
docker-compose exec postgres psql -c "
SELECT query, mean_exec_time, calls
FROM pg_stat_statements
ORDER BY mean_exec_time DESC
LIMIT 10;
"
```

**Solutions:**
```sql
-- Add missing index
CREATE INDEX idx_sales_created_at ON sales(created_at);

-- Analyze table
ANALYZE sales;
```

#### Problem: Deadlocks

**Symptoms:**
- Error: "deadlock detected"
- Transactions failing

**Diagnostics:**
```bash
# Check for deadlocks
docker-compose exec postgres psql -c "
SELECT * FROM pg_stat_database WHERE deadlocks > 0;
"
```

**Solutions:**
- Review transaction ordering
- Reduce transaction scope
- Add proper locking

### Redis Issues

#### Problem: Redis Connection Refused

**Symptoms:**
- Error: "Connection refused"
- Caching not working

**Diagnostics:**
```bash
# Check Redis is running
docker-compose exec redis redis-cli ping

# Check Redis info
docker-compose exec redis redis-cli info
```

**Solutions:**
```bash
# Restart Redis
docker-compose restart redis

# Clear cache if corrupted
docker-compose exec redis redis-cli FLUSHALL
```

#### Problem: Redis Memory Full

**Symptoms:**
- Error: "OOM command not allowed"
- Eviction warnings

**Diagnostics:**
```bash
# Check memory usage
docker-compose exec redis redis-cli INFO memory
```

**Solutions:**
```bash
# Increase max memory
# In redis.conf:
maxmemory 2gb

# Or clear old data
docker-compose exec redis redis-cli --scan --pattern "cache:*" | xargs redis-cli DEL
```

### Performance Issues

#### Problem: Slow API Response

**Symptoms:**
- Response times > 2 seconds
- Timeouts

**Diagnostics:**
```bash
# Check response times
curl -w "Time: %{time_total}s\n" https://api.smartbiz.com/api/v1/products

# Check backend metrics
curl https://api.smartbiz.com/metrics | grep http_request_duration
```

**Solutions:**
1. Enable caching
2. Add database indexes
3. Scale horizontally
4. Optimize queries

#### Problem: High Memory Usage

**Symptoms:**
- Out of memory errors
- Container killed

**Diagnostics:**
```bash
# Check memory usage
docker stats

# Check process memory
docker-compose exec backend python -c "
import psutil
print(f'Memory: {psutil.Process().memory_info().rss / 1024 / 1024} MB')
"
```

**Solutions:**
```yaml
# Increase memory limits in docker-compose.yml
services:
  backend:
    deploy:
      resources:
        limits:
          memory: 2G
```

#### Problem: High CPU Usage

**Symptoms:**
- Slow responses
- 100% CPU usage

**Diagnostics:**
```bash
# Check CPU usage
top -p $(pgrep -f uvicorn)

# Profile Python
docker-compose exec backend python -m cProfile -o profile.stats app/main.py
```

**Solutions:**
1. Scale horizontally
2. Optimize code
3. Add caching

### Deployment Issues

#### Problem: Migration Fails

**Symptoms:**
- Error during `alembic upgrade head`
- Database schema mismatch

**Diagnostics:**
```bash
# Check current migration
docker-compose exec backend alembic current

# Check migration history
docker-compose exec backend alembic history
```

**Solutions:**
```bash
# Rollback and retry
docker-compose exec backend alembic downgrade -1
docker-compose exec backend alembic upgrade head

# Mark migration as complete (caution)
docker-compose exec backend alembic stamp head
```

#### Problem: Container Won't Start

**Symptoms:**
- Container exits immediately
- Restart loop

**Diagnostics:**
```bash
# Check logs
docker-compose logs backend

# Check exit code
docker inspect backend | grep -A 5 "State"
```

**Solutions:**
```bash
# Check configuration
docker-compose config

# Rebuild container
docker-compose build --no-cache backend
docker-compose up -d backend
```

### Network Issues

#### Problem: CORS Errors

**Symptoms:**
- Browser blocks API requests
- Error: "CORS policy blocked"

**Solutions:**
```bash
# Update CORS settings in .env
BACKEND_CORS_ORIGINS=["https://app.smartbiz.com","https://admin.smartbiz.com"]

# Restart backend
docker-compose restart backend
```

#### Problem: SSL Certificate Errors

**Symptoms:**
- Browser shows security warning
- Error: "Certificate invalid"

**Solutions:**
```bash
# Renew Let's Encrypt certificate
certbot renew --force-renewal

# Check certificate
openssl s_client -connect api.smartbiz.com:443 -servername api.smartbiz.com
```

### Data Issues

#### Problem: Data Inconsistency

**Symptoms:**
- Wrong totals
- Missing records

**Diagnostics:**
```sql
-- Check data integrity
SELECT
  s.id,
  s.total_amount,
  SUM(si.quantity * si.unit_price) as calculated_total
FROM sales s
JOIN sale_items si ON si.sale_id = s.id
GROUP BY s.id
HAVING s.total_amount != SUM(si.quantity * si.unit_price);
```

**Solutions:**
```sql
-- Recalculate totals
UPDATE sales s
SET total_amount = subquery.calculated_total
FROM (
  SELECT sale_id, SUM(quantity * unit_price) as calculated_total
  FROM sale_items
  GROUP BY sale_id
) subquery
WHERE s.id = subquery.sale_id;
```

#### Problem: Missing Audit Logs

**Symptoms:**
- Events not logged
- Audit trail incomplete

**Solutions:**
```bash
# Check audit logging is enabled
docker-compose exec backend python -c "
from app.shared.security import default_audit_logger
print(f'Enabled: {default_audit_logger.enabled}')
"

# Verify logger
docker-compose exec backend python -c "
from app.shared.security import log_audit_event, AuditEventType
log_audit_event(AuditEventType.SYSTEM_STARTUP, description='Test')
"
```

## Error Code Reference

| Code | Error | Cause | Solution |
|------|-------|-------|----------|
| AUTH001 | Invalid token | Token expired or malformed | Refresh token |
| AUTH002 | MFA required | MFA enabled but not provided | Complete MFA |
| AUTH003 | Account locked | Too many failed attempts | Wait or admin unlock |
| DB001 | Connection failed | Database unavailable | Check database |
| DB002 | Query timeout | Slow query | Optimize query |
| DB003 | Constraint violation | Duplicate/invalid data | Fix data |
| API001 | Rate limited | Too many requests | Slow down |
| API002 | Invalid request | Bad input | Fix request |
| API003 | Not found | Resource missing | Check ID |

## Log Analysis

### Finding Errors

```bash
# Recent errors
docker-compose logs backend | grep -i error | tail -50

# Errors by type
docker-compose logs backend | grep "ERROR:" | cut -d'"' -f2 | sort | uniq -c

# Stack traces
docker-compose logs backend | grep -A 20 "Traceback"
```

### Performance Logs

```bash
# Slow requests
docker-compose logs backend | grep "slow_request"

# Query times
docker-compose logs backend | grep "query_time"
```

## Getting Help

### Information to Gather

Before contacting support, gather:

1. Error messages (exact text)
2. Stack traces
3. Timestamp of issue
4. Steps to reproduce
5. Environment (prod/staging/dev)
6. Recent changes

### Support Channels

| Channel | Use Case |
|---------|----------|
| Documentation | https://docs.smartbiz.com |
| Community Forum | https://community.smartbiz.com |
| Support Email | support@smartbiz.com |
| Emergency | +1-xxx-xxx-xxxx |

### Creating a Support Ticket

Include:
- Description of issue
- Error messages
- Logs (last 100 lines)
- Steps to reproduce
- Impact level

## Prevention

### Monitoring Setup

1. Configure alerts for:
   - Error rate > 1%
   - Response time > 2s
   - Database connections > 80%
   - Memory usage > 80%

2. Regular health checks
3. Log aggregation
4. Automated backups

### Best Practices

1. Keep software updated
2. Monitor resource usage
3. Regular backups
4. Test disaster recovery
5. Document configurations

---

Last updated: 2024-01-15
