# SmartBiz v2 Infrastructure

Production-ready infrastructure configuration for deploying SmartBiz v2 on a VPS (2-4GB RAM).

## Architecture Overview

```
VPS (2-4GB RAM)
+-- Traefik (Reverse Proxy + SSL)         ~50MB
+-- PostgreSQL 16 (Database)              ~256MB
+-- Redis 7 (Cache + Queue)               ~64MB
+-- FastAPI Backend                       ~300MB
+-- ARQ Worker (Background Tasks)         ~150MB
+-- Next.js Frontend                      ~150MB
+-- Metabase (BI/Analytics)               ~512MB
+-- Prometheus (Metrics) [Optional]       ~100MB
+-- Grafana (Visualization) [Optional]    ~200MB
===============================================
Total (Core Services):                    ~1.4GB
Total (With Monitoring):                  ~1.8GB
```

## Directory Structure

```
infrastructure/
+-- docker-compose.prod.yml     # Production Docker Compose
+-- secrets/                    # Secret files (never commit)
    +-- db_password.txt
    +-- redis_password.txt
    +-- jwt_secret.txt
    +-- metabase_encryption_key.txt
+-- scripts/
    +-- deploy.sh               # One-command deployment
    +-- backup.sh               # Database backup script
    +-- setup-vps.sh            # Initial VPS setup
    +-- generate-secrets.sh     # Generate secret files
+-- nginx/
    +-- nginx.conf              # Nginx config (alternative to Traefik)
+-- monitoring/
    +-- prometheus.yml          # Prometheus configuration
    +-- recording_rules.yml     # Pre-computed metrics
    +-- grafana/
        +-- provisioning/
            +-- datasources/
            +-- dashboards/
+-- backups/                    # Database backups
+-- logs/                       # Deployment logs
```

## Quick Start

### 1. Initial VPS Setup (Run Once)

```bash
# SSH into your VPS as root
ssh root@your-vps-ip

# Download and run setup script
curl -fsSL https://raw.githubusercontent.com/your-repo/smartbiz-v2/main/infrastructure/scripts/setup-vps.sh | bash

# Logout and login again for Docker group changes
exit
ssh smartbiz@your-vps-ip
```

### 2. Deploy Application

```bash
# Clone repository
git clone https://github.com/your-repo/smartbiz-v2.git /opt/smartbiz
cd /opt/smartbiz

# Create environment file
cp .env.example .env
nano .env  # Configure your settings

# Generate secrets
./infrastructure/scripts/generate-secrets.sh

# Deploy
./infrastructure/scripts/deploy.sh

# Or deploy with monitoring
./infrastructure/scripts/deploy.sh --profile monitoring
```

### 3. Access Your Services

- **Frontend**: https://your-domain.com
- **API**: https://api.your-domain.com
- **Analytics**: https://analytics.your-domain.com
- **Grafana**: https://grafana.your-domain.com (if monitoring enabled)

## Configuration

### Required Environment Variables

See `.env.example` for all configuration options. Key variables:

```env
# Domain Configuration
DOMAIN=smartbiz.example.com
ACME_EMAIL=admin@smartbiz.example.com

# Database
POSTGRES_USER=smartbiz
POSTGRES_PASSWORD=<strong-password>
POSTGRES_DB=smartbiz_v2

# Redis
REDIS_PASSWORD=<strong-password>

# Security
SECRET_KEY=<generate-with-openssl>
JWT_SECRET=<generate-with-openssl>

# CORS
CORS_ORIGINS=https://your-domain.com
```

### Generate Secrets

```bash
# Generate secure random secrets
openssl rand -hex 32  # For passwords, JWT secrets
openssl rand -base64 32  # For encryption keys
```

## Docker Commands

```bash
# Start all services
docker compose -f infrastructure/docker-compose.prod.yml up -d

# View logs
docker compose -f infrastructure/docker-compose.prod.yml logs -f [service]

# Restart a service
docker compose -f infrastructure/docker-compose.prod.yml restart [service]

# Stop all services
docker compose -f infrastructure/docker-compose.prod.yml down

# Update and redeploy
./infrastructure/scripts/deploy.sh

# Rollback to previous version
./infrastructure/scripts/deploy.sh --rollback
```

## Backup & Restore

### Create Backup

```bash
# Manual backup
./infrastructure/scripts/backup.sh manual

# Pre-deployment backup (automatic)
./infrastructure/scripts/deploy.sh
```

### Restore from Backup

```bash
# List available backups
./infrastructure/scripts/backup.sh restore

# Restore specific backup
./infrastructure/scripts/backup.sh restore /path/to/backup.sql.gz
```

### Backup Schedule (Recommended)

Add to crontab:

```cron
# Daily backup at 2 AM
0 2 * * * /opt/smartbiz/infrastructure/scripts/backup.sh daily

# Weekly backup on Sunday at 3 AM
0 3 * * 0 /opt/smartbiz/infrastructure/scripts/backup.sh weekly
```

## Monitoring

### Enable Monitoring Stack

```bash
# Deploy with monitoring
./infrastructure/scripts/deploy.sh --profile monitoring
```

### Access Grafana

1. Navigate to https://grafana.your-domain.com
2. Login with admin credentials (from .env)
3. Dashboards are auto-provisioned

### Key Metrics to Monitor

- Container memory usage (should be under limits)
- CPU usage per service
- Request latency (p50, p95, p99)
- Error rate (5xx responses)
- Database connections
- Redis memory usage

## Troubleshooting

### Container won't start

```bash
# Check logs
docker compose -f infrastructure/docker-compose.prod.yml logs [service]

# Check container status
docker compose -f infrastructure/docker-compose.prod.yml ps

# Restart service
docker compose -f infrastructure/docker-compose.prod.yml restart [service]
```

### High Memory Usage

```bash
# Check container stats
docker stats

# Reduce worker counts in .env
UVICORN_WORKERS=1

# Reduce Redis memory
REDIS_MAX_MEMORY=32mb
```

### Database Connection Issues

```bash
# Check PostgreSQL logs
docker compose -f infrastructure/docker-compose.prod.yml logs postgres

# Verify connection
docker compose -f infrastructure/docker-compose.prod.yml exec postgres psql -U smartbiz -d smartbiz_v2
```

### SSL Certificate Issues

```bash
# Check Traefik logs
docker compose -f infrastructure/docker-compose.prod.yml logs traefik

# Force certificate renewal (Traefik handles automatically)
docker compose -f infrastructure/docker-compose.prod.yml restart traefik
```

## Security Checklist

- [ ] Firewall configured (UFW)
- [ ] SSH key-based authentication only
- [ ] Fail2ban installed and running
- [ ] Secrets generated and stored securely
- [ ] SSL certificates configured (Let's Encrypt)
- [ ] Regular backups scheduled
- [ ] Monitoring configured
- [ ] Rate limiting enabled
- [ ] Security headers configured
- [ ] Non-root container users

## Resource Limits

Each service has memory limits configured to prevent OOM issues:

| Service      | Limit  | Reserved |
|-------------|--------|----------|
| PostgreSQL  | 320MB  | 128MB    |
| Redis       | 80MB   | 32MB     |
| Backend     | 350MB  | 200MB    |
| ARQ Worker  | 200MB  | 100MB    |
| Frontend    | 200MB  | 100MB    |
| Metabase    | 600MB  | 300MB    |
| Prometheus  | 150MB  | 64MB     |
| Grafana     | 256MB  | 128MB    |
| Traefik     | 64MB   | 32MB     |

## Support

For issues or questions, check the logs first:

```bash
# All service logs
docker compose -f infrastructure/docker-compose.prod.yml logs

# Deployment logs
ls -la infrastructure/logs/
```
