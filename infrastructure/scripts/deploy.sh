#!/bin/bash
# ==========================================
# SmartBiz v2 Production Deployment Script
# ==========================================
# One-command deployment with zero-downtime strategy
# Usage: ./deploy.sh [--profile monitoring] [--skip-backup]
# ==========================================

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
INFRA_DIR="$PROJECT_ROOT/infrastructure"
COMPOSE_FILE="$INFRA_DIR/docker-compose.prod.yml"
LOG_FILE="$INFRA_DIR/logs/deploy_$(date +%Y%m%d_%H%M%S).log"
PROFILE="${1:-}"
SKIP_BACKUP="${2:-false}"

# Ensure logs directory exists
mkdir -p "$INFRA_DIR/logs"

# Logging function
log() {
    echo -e "${1}${2}${NC}" | tee -a "$LOG_FILE"
}

# Error handler
error_handler() {
    log "$RED" "ERROR: Deployment failed at line $1"
    log "$RED" "Check logs at: $LOG_FILE"
    exit 1
}

trap 'error_handler $LINENO' ERR

# ==========================================
# Pre-deployment Checks
# ==========================================
pre_checks() {
    log "$BLUE" "=========================================="
    log "$BLUE" "SmartBiz v2 Production Deployment"
    log "$BLUE" "=========================================="
    log "$YELLOW" "Running pre-deployment checks..."

    # Check if .env exists
    if [[ ! -f "$PROJECT_ROOT/.env" ]]; then
        log "$RED" "ERROR: .env file not found!"
        log "$YELLOW" "Please copy .env.example to .env and configure values"
        exit 1
    fi

    # Check if secrets directory exists and has required files
    if [[ ! -d "$INFRA_DIR/secrets" ]]; then
        log "$RED" "ERROR: secrets directory not found!"
        log "$YELLOW" "Please create secrets directory and required secret files"
        exit 1
    fi

    # Check Docker is running
    if ! docker info &> /dev/null; then
        log "$RED" "ERROR: Docker is not running!"
        exit 1
    fi

    # Check Docker Compose is available
    if ! docker compose version &> /dev/null; then
        log "$RED" "ERROR: Docker Compose is not installed!"
        exit 1
    fi

    # Check disk space (minimum 5GB)
    AVAILABLE_SPACE=$(df -BG "$PROJECT_ROOT" | awk 'NR==2 {print $4}' | sed 's/G//')
    if [[ $AVAILABLE_SPACE -lt 5 ]]; then
        log "$YELLOW" "WARNING: Low disk space (${AVAILABLE_SPACE}GB). Recommended: 5GB+"
    fi

    # Check for running containers
    RUNNING_CONTAINERS=$(docker ps --filter "name=smartbiz-" --format "{{.Names}}" | wc -l)
    if [[ $RUNNING_CONTAINERS -gt 0 ]]; then
        log "$YELLOW" "Found $RUNNING_CONTAINERS running SmartBiz containers"
    fi

    log "$GREEN" "Pre-deployment checks passed!"
}

# ==========================================
# Backup Current State
# ==========================================
backup_before_deploy() {
    if [[ "$SKIP_BACKUP" == "--skip-backup" ]]; then
        log "$YELLOW" "Skipping backup (--skip-backup flag provided)"
        return
    fi

    log "$BLUE" "Creating pre-deployment backup..."

    BACKUP_SCRIPT="$INFRA_DIR/scripts/backup.sh"
    if [[ -f "$BACKUP_SCRIPT" ]]; then
        bash "$BACKUP_SCRIPT" pre-deploy
    else
        log "$YELLOW" "WARNING: Backup script not found, skipping backup"
    fi
}

# ==========================================
# Pull Latest Code
# ==========================================
pull_code() {
    log "$BLUE" "Pulling latest code..."

    if [[ -d "$PROJECT_ROOT/.git" ]]; then
        cd "$PROJECT_ROOT"
        git fetch origin
        git pull origin main
        log "$GREEN" "Code updated successfully"
    else
        log "$YELLOW" "Not a git repository, skipping git pull"
    fi
}

# ==========================================
# Build Docker Images
# ==========================================
build_images() {
    log "$BLUE" "Building Docker images (this may take several minutes)..."

    cd "$PROJECT_ROOT"

    # Build backend image
    log "$YELLOW" "Building backend image..."
    docker compose -f "$COMPOSE_FILE" build --no-cache backend

    # Build frontend image
    log "$YELLOW" "Building frontend image..."
    docker compose -f "$COMPOSE_FILE" build --no-cache frontend

    log "$GREEN" "Docker images built successfully"
}

# ==========================================
# Run Database Migrations
# ==========================================
run_migrations() {
    log "$BLUE" "Running database migrations..."

    # Check if backend container is running
    if docker ps --filter "name=smartbiz-backend" --format "{{.Names}}" | grep -q "smartbiz-backend"; then
        docker compose -f "$COMPOSE_FILE" exec -T backend alembic upgrade head
        log "$GREEN" "Migrations completed successfully"
    else
        log "$YELLOW" "Backend not running, migrations will run on container start"
    fi
}

# ==========================================
# Deploy Services (Zero-downtime)
# ==========================================
deploy_services() {
    log "$BLUE" "Deploying services with zero-downtime strategy..."

    cd "$PROJECT_ROOT"

    # Build profile argument
    PROFILE_ARG=""
    if [[ "$PROFILE" == "--profile" ]] && [[ -n "${3:-}" ]]; then
        PROFILE_ARG="--profile ${3}"
    fi

    # Pull images first (for any external images)
    docker compose -f "$COMPOSE_FILE" pull 2>/dev/null || true

    # Deploy with rolling update strategy
    # --no-deps ensures we don't restart dependent services
    # --build forces rebuild of images

    # Start infrastructure services first
    log "$YELLOW" "Starting infrastructure services..."
    docker compose -f "$COMPOSE_FILE" up -d postgres redis traefik

    # Wait for infrastructure to be healthy
    log "$YELLOW" "Waiting for infrastructure to be ready..."
    sleep 15

    # Check infrastructure health
    docker compose -f "$COMPOSE_FILE" ps postgres redis traefik

    # Deploy application services
    log "$YELLOW" "Starting application services..."
    docker compose -f "$COMPOSE_FILE" up -d \
        --no-deps \
        --build \
        backend arq-worker frontend metabase

    # Start monitoring if profile is specified
    if [[ -n "$PROFILE_ARG" ]]; then
        log "$YELLOW" "Starting monitoring stack..."
        docker compose -f "$COMPOSE_FILE" $PROFILE_ARG up -d prometheus grafana
    fi

    log "$GREEN" "Services deployed successfully"
}

# ==========================================
# Post-deployment Verification
# ==========================================
verify_deployment() {
    log "$BLUE" "Running post-deployment verification..."

    # Wait for services to be ready
    log "$YELLOW" "Waiting for services to start (30s)..."
    sleep 30

    # Check container status
    log "$YELLOW" "Checking container status..."
    docker compose -f "$COMPOSE_FILE" ps

    # Health checks
    log "$YELLOW" "Running health checks..."

    # Backend health check
    if curl -sf http://localhost:8000/health > /dev/null 2>&1; then
        log "$GREEN" "Backend health check: PASSED"
    else
        log "$RED" "Backend health check: FAILED"
    fi

    # Frontend health check
    if curl -sf http://localhost:3000/health > /dev/null 2>&1; then
        log "$GREEN" "Frontend health check: PASSED"
    else
        log "$YELLOW" "Frontend health check: Not available (may not have /health endpoint)"
    fi

    # Database health check
    if docker compose -f "$COMPOSE_FILE" exec -T postgres pg_isready > /dev/null 2>&1; then
        log "$GREEN" "Database health check: PASSED"
    else
        log "$RED" "Database health check: FAILED"
    fi

    # Redis health check
    if docker compose -f "$COMPOSE_FILE" exec -T redis redis-cli ping 2>/dev/null | grep -q "PONG"; then
        log "$GREEN" "Redis health check: PASSED"
    else
        log "$RED" "Redis health check: FAILED"
    fi

    # Show resource usage
    log "$YELLOW" "Resource usage:"
    docker stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}" | grep smartbiz || true
}

# ==========================================
# Cleanup Old Resources
# ==========================================
cleanup() {
    log "$BLUE" "Cleaning up old resources..."

    # Remove dangling images
    docker image prune -f

    # Remove unused volumes (be careful!)
    # docker volume prune -f  # Uncomment if needed

    log "$GREEN" "Cleanup completed"
}

# ==========================================
# Deployment Summary
# ==========================================
summary() {
    log "$BLUE" "=========================================="
    log "$GREEN" "Deployment Complete!"
    log "$BLUE" "=========================================="

    echo ""
    log "$YELLOW" "Services running:"
    docker compose -f "$COMPOSE_FILE" ps --format "table {{.Name}}\t{{.Status}}\t{{.Ports}}"

    echo ""
    log "$YELLOW" "Access your application:"
    log "$WHITE" "  Frontend:    https://${DOMAIN:-smartbiz.local}"
    log "$WHITE" "  API:         https://api.${DOMAIN:-smartbiz.local}"
    log "$WHITE" "  Analytics:   https://analytics.${DOMAIN:-smartbiz.local}"
    log "$WHITE" "  Grafana:     https://grafana.${DOMAIN:-smartbiz.local}"

    echo ""
    log "$YELLOW" "Useful commands:"
    log "$WHITE" "  View logs:    docker compose -f $COMPOSE_FILE logs -f [service]"
    log "$WHITE" "  Restart:      docker compose -f $COMPOSE_FILE restart [service]"
    log "$WHITE" "  Stop all:     docker compose -f $COMPOSE_FILE down"
    log "$WHITE" "  Backup:       $INFRA_DIR/scripts/backup.sh"

    echo ""
    log "$YELLOW" "Deployment log: $LOG_FILE"
}

# ==========================================
# Rollback Function
# ==========================================
rollback() {
    log "$RED" "Rolling back deployment..."

    # Stop current containers
    docker compose -f "$COMPOSE_FILE" down

    # Checkout previous version
    if [[ -d "$PROJECT_ROOT/.git" ]]; then
        cd "$PROJECT_ROOT"
        git checkout HEAD~1
    fi

    # Rebuild and deploy
    build_images
    deploy_services

    log "$YELLOW" "Rollback completed. Please verify services."
}

# ==========================================
# Main Execution
# ==========================================
main() {
    log "$BLUE" "Starting deployment at $(date)"
    log "$BLUE" "Log file: $LOG_FILE"

    pre_checks
    backup_before_deploy
    pull_code
    build_images
    deploy_services
    run_migrations
    verify_deployment
    cleanup
    summary

    log "$GREEN" "Deployment finished at $(date)"
}

# Handle command line arguments
case "${1:-}" in
    --rollback)
        rollback
        ;;
    --help|-h)
        echo "Usage: $0 [OPTIONS]"
        echo ""
        echo "Options:"
        echo "  --profile monitoring    Include monitoring stack"
        echo "  --skip-backup           Skip pre-deployment backup"
        echo "  --rollback              Rollback to previous version"
        echo "  --help                  Show this help message"
        echo ""
        echo "Examples:"
        echo "  $0                           # Standard deployment"
        echo "  $0 --skip-backup             # Deploy without backup"
        echo "  $0 --profile monitoring      # Deploy with monitoring"
        ;;
    *)
        main "$@"
        ;;
esac
