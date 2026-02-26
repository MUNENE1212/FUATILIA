# SmartBiz Deployment Guide

## Overview

This guide covers deploying SmartBiz v2 to production environments, including cloud providers (AWS, GCP, Azure) and on-premise installations.

## Prerequisites

### System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| CPU | 2 cores | 4+ cores |
| RAM | 4 GB | 8+ GB |
| Storage | 50 GB SSD | 100+ GB SSD |
| Network | 100 Mbps | 1 Gbps |

### Software Requirements

- Docker 24.0+
- Docker Compose 2.20+
- Kubernetes 1.28+ (for K8s deployment)
- PostgreSQL 15+
- Redis 7+
- Node.js 20+ (for frontend builds)

## Environment Configuration

### Required Environment Variables

```bash
# Application
APP_NAME=SmartBiz
APP_VERSION=2.0.0
ENVIRONMENT=production
DEBUG=false
SECRET_KEY=<generate-secure-key>

# Database
DATABASE_URL=postgresql://user:password@host:5432/smartbiz
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=10

# Redis
REDIS_URL=redis://host:6379/0

# ClickHouse (Analytics)
CLICKHOUSE_HOST=clickhouse
CLICKHOUSE_PORT=9000
CLICKHOUSE_USER=default
CLICKHOUSE_PASSWORD=<password>

# Security
JWT_SECRET_KEY=<generate-secure-key>
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=60
JWT_REFRESH_TOKEN_EXPIRE_DAYS=7

# Encryption
ENCRYPTION_MASTER_KEY=<base64-encoded-key>

# External Services
PAYMENT_GATEWAY_URL=https://payments.example.com
EMAIL_SERVICE_URL=https://email.example.com
SMS_SERVICE_URL=https://sms.example.com

# Storage
AWS_ACCESS_KEY_ID=<access-key>
AWS_SECRET_ACCESS_KEY=<secret-key>
AWS_S3_BUCKET=smartbiz-uploads
AWS_REGION=us-east-1

# Monitoring
SENTRY_DSN=https://xxx@sentry.io/xxx
PROMETHEUS_ENABLED=true

# Notifications
NOTIFICATION_WEBHOOK=https://hooks.slack.com/services/xxx
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USER=noreply@example.com
SMTP_PASSWORD=<password>
```

## Docker Compose Deployment

### 1. Prepare Environment

```bash
# Clone repository
git clone https://github.com/smartbiz/smartbiz-v2.git
cd smartbiz-v2

# Copy environment file
cp .env.example .env

# Edit environment variables
nano .env
```

### 2. Build and Start Services

```bash
# Build images
docker-compose -f docker-compose.prod.yml build

# Start services
docker-compose -f docker-compose.prod.yml up -d

# Check status
docker-compose -f docker-compose.prod.yml ps
```

### 3. Initialize Database

```bash
# Run migrations
docker-compose -f docker-compose.prod.yml exec backend alembic upgrade head

# Create admin user
docker-compose -f docker-compose.prod.yml exec backend python -m app.scripts.create_admin
```

### 4. Verify Deployment

```bash
# Check health
curl https://your-domain.com/health

# Check API
curl https://your-domain.com/api/v1/health
```

## Kubernetes Deployment

### 1. Create Namespace

```bash
kubectl create namespace smartbiz
```

### 2. Create Secrets

```bash
kubectl create secret generic smartbiz-secrets \
  --from-literal=database-url='postgresql://...' \
  --from-literal=redis-url='redis://...' \
  --from-literal=jwt-secret='...' \
  --from-literal=encryption-key='...' \
  -n smartbiz
```

### 3. Deploy Using Helm

```bash
# Add Helm repository
helm repo add smartbiz https://helm.smartbiz.com
helm repo update

# Deploy
helm install smartbiz smartbiz/smartbiz \
  -f values-production.yaml \
  -n smartbiz
```

### 4. Configure Ingress

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: smartbiz-ingress
  namespace: smartbiz
  annotations:
    kubernetes.io/ingress.class: nginx
    cert-manager.io/cluster-issuer: letsencrypt-prod
spec:
  tls:
    - hosts:
        - api.smartbiz.com
        - app.smartbiz.com
      secretName: smartbiz-tls
  rules:
    - host: api.smartbiz.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: backend
                port:
                  number: 8000
    - host: app.smartbiz.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: frontend
                port:
                  number: 3000
```

### 5. Apply Configuration

```bash
kubectl apply -f ingress.yaml
```

## Database Setup

### PostgreSQL Configuration

```sql
-- Create database
CREATE DATABASE smartbiz;

-- Create user
CREATE USER smartbiz WITH ENCRYPTED PASSWORD 'secure-password';

-- Grant privileges
GRANT ALL PRIVILEGES ON DATABASE smartbiz TO smartbiz;

-- Enable extensions
\c smartbiz
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
```

### Connection Pooling (PgBouncer)

```ini
[databases]
smartbiz = host=postgres port=5432 dbname=smartbiz

[pgbouncer]
listen_addr = 0.0.0.0
listen_port = 6432
auth_type = md5
auth_file = /etc/pgbouncer/userlist.txt
pool_mode = transaction
max_client_conn = 1000
default_pool_size = 25
```

## SSL/TLS Configuration

### Using Let's Encrypt

```bash
# Install certbot
apt-get install certbot python3-certbot-nginx

# Obtain certificate
certbot --nginx -d api.smartbiz.com -d app.smartbiz.com

# Auto-renewal
certbot renew --dry-run
```

### Manual Certificate

```nginx
server {
    listen 443 ssl http2;
    server_name api.smartbiz.com;

    ssl_certificate /etc/ssl/certs/smartbiz.crt;
    ssl_certificate_key /etc/ssl/private/smartbiz.key;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
}
```

## Monitoring Setup

### Prometheus Configuration

```yaml
# prometheus.yml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  - job_name: 'smartbiz-backend'
    static_configs:
      - targets: ['backend:8000']
    metrics_path: /metrics

  - job_name: 'postgres'
    static_configs:
      - targets: ['postgres-exporter:9187']

  - job_name: 'redis'
    static_configs:
      - targets: ['redis-exporter:9121']
```

### Grafana Dashboards

Import the following dashboards:
- SmartBiz Overview (ID: xxxxx)
- API Performance (ID: xxxxx)
- Database Metrics (ID: xxxxx)

## Backup Configuration

### Automated Backups

```bash
# Add to crontab
0 2 * * * /opt/smartbiz/scripts/backup.sh >> /var/log/backup.log 2>&1
```

### Backup Verification

```bash
# Verify last backup
/opt/smartbiz/scripts/verify-backup.sh
```

## Scaling

### Horizontal Scaling

```bash
# Scale backend replicas
kubectl scale deployment backend --replicas=5 -n smartbiz

# Scale frontend replicas
kubectl scale deployment frontend --replicas=3 -n smartbiz
```

### Vertical Scaling

Update resource limits in deployment:

```yaml
resources:
  requests:
    memory: "1Gi"
    cpu: "500m"
  limits:
    memory: "2Gi"
    cpu: "1000m"
```

## Troubleshooting

### Common Issues

#### Database Connection Errors

```bash
# Check database connectivity
docker-compose exec backend python -c "from app.db.database import engine; print(engine.url)"

# Check connection pool
docker-compose exec backend python -c "from app.db.database import engine; print(engine.pool.status())"
```

#### High Memory Usage

```bash
# Check memory usage
docker stats

# Clear Redis cache
redis-cli FLUSHALL
```

#### Slow API Responses

```bash
# Check slow queries
docker-compose exec postgres psql -c "SELECT * FROM pg_stat_statements ORDER BY total_time DESC LIMIT 10;"

# Check API logs
docker-compose logs backend | grep "slow_request"
```

### Health Checks

```bash
# Backend health
curl https://api.smartbiz.com/health/deep

# Database health
docker-compose exec postgres pg_isready

# Redis health
docker-compose exec redis redis-cli ping
```

## Rollback Procedures

### Application Rollback

```bash
# Kubernetes
kubectl rollout undo deployment/backend -n smartbiz

# Docker Compose
docker-compose -f docker-compose.prod.yml down
git checkout <previous-version>
docker-compose -f docker-compose.prod.yml up -d
```

### Database Rollback

```bash
# Rollback migration
docker-compose exec backend alembic downgrade -1

# Restore from backup
./infrastructure/backup/restore.sh /backups/20240101_020000
```

## Post-Deployment Checklist

- [ ] All services running and healthy
- [ ] SSL certificates valid
- [ ] Database migrations applied
- [ ] Admin user created
- [ ] Monitoring dashboards configured
- [ ] Alerts configured and tested
- [ ] Backup schedule configured
- [ ] Log aggregation working
- [ ] Performance baseline established
- [ ] Security scan completed
- [ ] Load testing completed

## Support

For deployment support:
- Documentation: https://docs.smartbiz.com/deployment
- Support: deploy@smartbiz.com
- Emergency: +1-xxx-xxx-xxxx
