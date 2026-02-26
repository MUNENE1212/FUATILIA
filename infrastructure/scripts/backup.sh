#!/bin/bash
# ==========================================
# SmartBiz v2 Database Backup Script
# ==========================================
# Automated PostgreSQL backup with rotation
# Usage: ./backup.sh [reason]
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
BACKUP_DIR="${BACKUP_DIR:-$INFRA_DIR/backups}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
DATE_ONLY=$(date +%Y%m%d)
REASON="${1:-scheduled}"

# Load environment variables
if [[ -f "$PROJECT_ROOT/.env" ]]; then
    set -a
    source "$PROJECT_ROOT/.env"
    set +a
fi

# Database configuration from environment or defaults
DB_HOST="${POSTGRES_HOST:-postgres}"
DB_PORT="${POSTGRES_PORT:-5432}"
DB_NAME="${POSTGRES_DB:-smartbiz_v2}"
DB_USER="${POSTGRES_USER:-smartbiz}"
DB_PASSWORD="${POSTGRES_PASSWORD:-password}"

# Backup retention settings
KEEP_DAILY=${KEEP_DAILY:-7}      # Keep last 7 daily backups
KEEP_WEEKLY=${KEEP_WEEKLY:-4}    # Keep last 4 weekly backups
KEEP_MONTHLY=${KEEP_MONTHLY:-3}  # Keep last 3 monthly backups

# ==========================================
# Functions
# ==========================================

log() {
    echo -e "${1}${2}${NC}"
}

create_backup_dir() {
    mkdir -p "$BACKUP_DIR"/{daily,weekly,monthly}
    mkdir -p "$BACKUP_DIR"/logs
}

# ==========================================
# PostgreSQL Backup
# ==========================================
backup_postgres() {
    log "$BLUE" "Starting PostgreSQL backup..."

    local BACKUP_FILE="$BACKUP_DIR/daily/${DB_NAME}_${TIMESTAMP}.sql.gz"
    local LOG_FILE="$BACKUP_DIR/logs/backup_${TIMESTAMP}.log"

    log "$YELLOW" "Backup file: $BACKUP_FILE"

    # Check if running inside Docker or directly
    if docker ps --filter "name=smartbiz-postgres" --format "{{.Names}}" | grep -q "smartbiz-postgres"; then
        log "$YELLOW" "Backing up from Docker container..."

        # Backup using docker exec
        docker exec smartbiz-postgres pg_dump \
            -U "$DB_USER" \
            -d "$DB_NAME" \
            --format=plain \
            --no-owner \
            --no-privileges \
            2>> "$LOG_FILE" | gzip > "$BACKUP_FILE"

    elif command -v pg_dump &> /dev/null; then
        log "$YELLOW" "Backing up using local pg_dump..."

        # Backup using local pg_dump
        PGPASSWORD="$DB_PASSWORD" pg_dump \
            -h "$DB_HOST" \
            -p "$DB_PORT" \
            -U "$DB_USER" \
            -d "$DB_NAME" \
            --format=plain \
            --no-owner \
            --no-privileges \
            2>> "$LOG_FILE" | gzip > "$BACKUP_FILE"

    else
        log "$RED" "ERROR: Neither Docker container nor pg_dump available!"
        return 1
    fi

    # Verify backup
    if [[ -f "$BACKUP_FILE" ]] && [[ -s "$BACKUP_FILE" ]]; then
        local SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
        log "$GREEN" "PostgreSQL backup completed: $SIZE"

        # Add to manifest
        echo "${TIMESTAMP},${BACKUP_FILE},${SIZE},${REASON}" >> "$BACKUP_DIR/manifest.csv"
    else
        log "$RED" "ERROR: Backup file is empty or missing!"
        return 1
    fi
}

# ==========================================
# Redis Backup
# ==========================================
backup_redis() {
    log "$BLUE" "Starting Redis backup..."

    local REDIS_BACKUP="$BACKUP_DIR/daily/redis_${TIMESTAMP}.rdb"

    if docker ps --filter "name=smartbiz-redis" --format "{{.Names}}" | grep -q "smartbiz-redis"; then
        # Trigger Redis BGSAVE
        docker exec smartbiz-redis redis-cli BGSAVE

        # Wait for save to complete
        sleep 5

        # Copy RDB file
        docker cp smartbiz-redis:/data/dump.rdb "$REDIS_BACKUP"

        if [[ -f "$REDIS_BACKUP" ]]; then
            local SIZE=$(du -h "$REDIS_BACKUP" | cut -f1)
            log "$GREEN" "Redis backup completed: $SIZE"
        fi
    else
        log "$YELLOW" "Redis container not found, skipping Redis backup"
    fi
}

# ==========================================
# Backup Rotation
# ==========================================
rotate_backups() {
    log "$BLUE" "Rotating old backups..."

    # Daily rotation - keep last N days
    find "$BACKUP_DIR/daily" -name "*.sql.gz" -type f -mtime +$KEEP_DAILY -delete 2>/dev/null || true
    find "$BACKUP_DIR/daily" -name "*.rdb" -type f -mtime +$KEEP_DAILY -delete 2>/dev/null || true

    # Weekly rotation - keep last N weeks (copy to weekly)
    if [[ $(date +%u) -eq 7 ]]; then  # Sunday
        log "$YELLOW" "Creating weekly backup..."
        local LATEST_DAILY=$(ls -t "$BACKUP_DIR/daily"/*.sql.gz 2>/dev/null | head -1)
        if [[ -n "$LATEST_DAILY" ]]; then
            cp "$LATEST_DAILY" "$BACKUP_DIR/weekly/"
        fi

        # Remove old weekly backups
        find "$BACKUP_DIR/weekly" -name "*.sql.gz" -type f -mtime +$((KEEP_WEEKLY * 7)) -delete 2>/dev/null || true
    fi

    # Monthly rotation - keep last N months (copy to monthly)
    if [[ $(date +%d) -eq 01 ]]; then  # First day of month
        log "$YELLOW" "Creating monthly backup..."
        local LATEST_DAILY=$(ls -t "$BACKUP_DIR/daily"/*.sql.gz 2>/dev/null | head -1)
        if [[ -n "$LATEST_DAILY" ]]; then
            cp "$LATEST_DAILY" "$BACKUP_DIR/monthly/"
        fi

        # Remove old monthly backups
        find "$BACKUP_DIR/monthly" -name "*.sql.gz" -type f -mtime +$((KEEP_MONTHLY * 30)) -delete 2>/dev/null || true
    fi

    # Clean old log files
    find "$BACKUP_DIR/logs" -name "*.log" -type f -mtime +30 -delete 2>/dev/null || true

    log "$GREEN" "Backup rotation completed"
}

# ==========================================
# Offsite Backup (Optional)
# ==========================================
offsite_backup() {
    if [[ -z "${BACKUP_S3_BUCKET:-}" ]]; then
        log "$YELLOW" "No S3 bucket configured, skipping offsite backup"
        return
    fi

    log "$BLUE" "Uploading backup to S3..."

    local LATEST_BACKUP=$(ls -t "$BACKUP_DIR/daily"/*.sql.gz 2>/dev/null | head -1)

    if [[ -n "$LATEST_BACKUP" ]]; then
        if command -v aws &> /dev/null; then
            aws s3 cp "$LATEST_BACKUP" "s3://${BACKUP_S3_BUCKET}/postgres/${DATE_ONLY}/" \
                --storage-class STANDARD_IA \
                --only-show-errors

            log "$GREEN" "Offsite backup uploaded to S3"
        else
            log "$YELLOW" "AWS CLI not found, skipping S3 upload"
        fi
    fi
}

# ==========================================
# Backup Verification
# ==========================================
verify_backup() {
    log "$BLUE" "Verifying backup integrity..."

    local LATEST_BACKUP=$(ls -t "$BACKUP_DIR/daily"/*.sql.gz 2>/dev/null | head -1)

    if [[ -z "$LATEST_BACKUP" ]]; then
        log "$RED" "No backup files found!"
        return 1
    fi

    # Test gzip integrity
    if gzip -t "$LATEST_BACKUP" 2>/dev/null; then
        log "$GREEN" "Backup integrity check: PASSED"
    else
        log "$RED" "Backup integrity check: FAILED"
        return 1
    fi

    # Check backup is not empty
    local SIZE=$(stat -f%z "$LATEST_BACKUP" 2>/dev/null || stat -c%s "$LATEST_BACKUP" 2>/dev/null)
    if [[ $SIZE -lt 1000 ]]; then
        log "$YELLOW" "WARNING: Backup file is suspiciously small ($SIZE bytes)"
    fi
}

# ==========================================
# Backup Summary
# ==========================================
backup_summary() {
    log "$BLUE" "=========================================="
    log "$GREEN" "Backup Summary"
    log "$BLUE" "=========================================="

    echo ""
    log "$YELLOW" "Backup directory: $BACKUP_DIR"
    echo ""

    log "$YELLOW" "Daily backups:    $(ls -1 "$BACKUP_DIR/daily"/*.sql.gz 2>/dev/null | wc -l) files"
    log "$YELLOW" "Weekly backups:   $(ls -1 "$BACKUP_DIR/weekly"/*.sql.gz 2>/dev/null | wc -l) files"
    log "$YELLOW" "Monthly backups:  $(ls -1 "$BACKUP_DIR/monthly"/*.sql.gz 2>/dev/null | wc -l) files"

    echo ""
    log "$YELLOW" "Disk usage:"
    du -sh "$BACKUP_DIR" 2>/dev/null || echo "Unable to calculate"

    echo ""
    log "$YELLOW" "Latest backups:"
    ls -lht "$BACKUP_DIR/daily" 2>/dev/null | head -5 || echo "No backups found"
}

# ==========================================
# Restore Function
# ==========================================
restore() {
    local BACKUP_FILE="${1:-}"

    if [[ -z "$BACKUP_FILE" ]]; then
        log "$RED" "Usage: $0 restore <backup_file>"
        log "$YELLOW" "Available backups:"
        ls -lt "$BACKUP_DIR/daily"/*.sql.gz 2>/dev/null | head -10
        return 1
    fi

    if [[ ! -f "$BACKUP_FILE" ]]; then
        log "$RED" "Backup file not found: $BACKUP_FILE"
        return 1
    fi

    log "$RED" "WARNING: This will REPLACE the current database!"
    read -p "Are you sure you want to restore? (yes/no): " confirm

    if [[ "$confirm" != "yes" ]]; then
        log "$YELLOW" "Restore cancelled"
        return 0
    fi

    log "$BLUE" "Restoring database from: $BACKUP_FILE"

    # Decompress and restore
    if docker ps --filter "name=smartbiz-postgres" --format "{{.Names}}" | grep -q "smartbiz-postgres"; then
        gunzip -c "$BACKUP_FILE" | docker exec -i smartbiz-postgres psql -U "$DB_USER" -d "$DB_NAME"
        log "$GREEN" "Database restored successfully"
    else
        gunzip -c "$BACKUP_FILE" | PGPASSWORD="$DB_PASSWORD" psql -h "$DB_HOST" -U "$DB_USER" -d "$DB_NAME"
        log "$GREEN" "Database restored successfully"
    fi
}

# ==========================================
# Main Execution
# ==========================================
main() {
    log "$BLUE" "Starting backup at $(date)"
    log "$BLUE" "Reason: $REASON"

    create_backup_dir
    backup_postgres
    backup_redis
    rotate_backups
    verify_backup
    offsite_backup
    backup_summary

    log "$GREEN" "Backup completed at $(date)"
}

# Handle command line arguments
case "${1:-}" in
    restore)
        restore "${2:-}"
        ;;
    --help|-h)
        echo "Usage: $0 [COMMAND] [OPTIONS]"
        echo ""
        echo "Commands:"
        echo "  (none)        Run backup (default)"
        echo "  restore FILE  Restore from backup file"
        echo "  --help        Show this help message"
        echo ""
        echo "Environment variables:"
        echo "  BACKUP_DIR      Backup directory (default: ./backups)"
        echo "  KEEP_DAILY      Daily backups to keep (default: 7)"
        echo "  KEEP_WEEKLY     Weekly backups to keep (default: 4)"
        echo "  KEEP_MONTHLY    Monthly backups to keep (default: 3)"
        echo "  BACKUP_S3_BUCKET S3 bucket for offsite backup (optional)"
        echo ""
        echo "Examples:"
        echo "  $0                        # Standard backup"
        echo "  $0 pre-deploy             # Backup before deployment"
        echo "  $0 restore /path/to/backup.sql.gz  # Restore database"
        ;;
    *)
        main "$@"
        ;;
esac
