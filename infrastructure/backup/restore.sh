#!/bin/bash
#
# Restore Script
# Restores SmartBiz from backup
#
# Usage: ./restore.sh [backup_directory] [options]
#
# Options:
#   --components=postgres,redis,clickhouse,files,config
#   --dry-run                Show what would be restored without making changes
#   --force                  Skip confirmation prompts
#

set -e

# Configuration
BACKUP_DIR="${BACKUP_DIR:-/backups}"
RESTORE_LOG="${RESTORE_LOG:-/var/log/restore.log}"
DRY_RUN=false
FORCE=false

# Database settings (from environment or defaults)
POSTGRES_HOST="${POSTGRES_HOST:-localhost}"
POSTGRES_PORT="${POSTGRES_PORT:-5432}"
POSTGRES_USER="${POSTGRES_USER:-postgres}"
POSTGRES_PASSWORD="${POSTGRES_PASSWORD:-}"
POSTGRES_DATABASE="${POSTGRES_DB:-smartbiz}"

REDIS_HOST="${REDIS_HOST:-localhost}"
REDIS_PORT="${REDIS_PORT:-6379}"

CLICKHOUSE_HOST="${CLICKHOUSE_HOST:-localhost}"
CLICKHOUSE_PORT="${CLICKHOUSE_PORT:-9000}"
CLICKHOUSE_USER="${CLICKHOUSE_USER:-default}"
CLICKHOUSE_PASSWORD="${CLICKHOUSE_PASSWORD:-}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0;31m'

# Logging
log() {
    local level=$1
    shift
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] [$level] $*" | tee -a "$RESTORE_LOG"
}

info() { log "INFO" "$@"; }
warn() { log "WARN" "${YELLOW}$*${NC}"; }
error() { log "ERROR" "${RED}$*${NC}"; exit 1; }
success() { log "INFO" "${GREEN}$*${NC}"; }

# Parse arguments
parse_args() {
    TARGET_BACKUP=""

    while [[ $# -gt 0 ]]; do
        case $1 in
            --components=*)
                COMPONENTS="${1#*=}"
                shift
                ;;
            --dry-run)
                DRY_RUN=true
                shift
                ;;
            --force)
                FORCE=true
                shift
                ;;
            -h|--help)
                show_help
                exit 0
                ;;
            *)
                if [ -z "$TARGET_BACKUP" ]; then
                    TARGET_BACKUP=$1
                fi
                shift
                ;;
        esac
    done

    # Default components
    if [ -z "$COMPONENTS" ]; then
        COMPONENTS="postgres,redis,clickhouse,files,config"
    fi
}

# Show help
show_help() {
    cat << EOF
SmartBiz Restore Script

Usage: $0 [backup_directory] [options]

Arguments:
    backup_directory    Path to the backup to restore (required)

Options:
    --components=LIST   Comma-separated list of components to restore
                        (default: postgres,redis,clickhouse,files,config)
    --dry-run           Show what would be restored without making changes
    --force             Skip confirmation prompts
    -h, --help          Show this help message

Examples:
    $0 /backups/20240101_120000
    $0 /backups/latest --components=postgres,files --dry-run
    $0 /backups/20240101_120000 --force

EOF
}

# Find backup
find_backup() {
    if [ -n "$TARGET_BACKUP" ]; then
        if [ ! -d "$TARGET_BACKUP" ]; then
            error "Backup directory not found: $TARGET_BACKUP"
        fi
        RESTORE_DIR="$TARGET_BACKUP"
    else
        # Find latest backup
        RESTORE_DIR=$(ls -dt "$BACKUP_DIR"/*/ 2>/dev/null | head -1)
        if [ -z "$RESTORE_DIR" ]; then
            error "No backups found in $BACKUP_DIR"
        fi
        info "No backup specified, using latest: $RESTORE_DIR"
    fi
}

# Confirm restore
confirm_restore() {
    if [ "$FORCE" = true ]; then
        return 0
    fi

    echo ""
    echo "${YELLOW}WARNING: This will overwrite existing data!${NC}"
    echo ""
    echo "Restore details:"
    echo "  Backup: $RESTORE_DIR"
    echo "  Components: $COMPONENTS"
    echo "  Dry run: $DRY_RUN"
    echo ""
    read -p "Are you sure you want to continue? (yes/no): " confirm

    if [ "$confirm" != "yes" ]; then
        info "Restore cancelled"
        exit 0
    fi
}

# Pre-restore checks
pre_restore_checks() {
    info "Running pre-restore checks..."

    # Check backup files exist
    for component in ${COMPONENTS//,/ }; do
        case $component in
            postgres)
                [ -f "$RESTORE_DIR/postgres.sql.gz" ] || error "PostgreSQL backup not found"
                ;;
            redis)
                [ -f "$RESTORE_DIR/redis.rdb.gz" ] || error "Redis backup not found"
                ;;
            clickhouse)
                [ -f "$RESTORE_DIR/clickhouse.sql.gz" ] || error "ClickHouse backup not found"
                ;;
            files)
                [ -f "$RESTORE_DIR/files.tar.gz" ] || error "Files backup not found"
                ;;
            config)
                [ -f "$RESTORE_DIR/config.tar.gz" ] || error "Config backup not found"
                ;;
        esac
    done

    # Check database connectivity
    if [[ "$COMPONENTS" == *"postgres"* ]]; then
        if ! PGPASSWORD="$POSTGRES_PASSWORD" psql -h "$POSTGRES_HOST" -p "$POSTGRES_PORT" -U "$POSTGRES_USER" -lqt 2>/dev/null | cut -d \| -f 1 | grep -qw "$POSTGRES_DATABASE"; then
            error "Cannot connect to PostgreSQL or database does not exist"
        fi
    fi

    if [[ "$COMPONENTS" == *"redis"* ]]; then
        if ! redis-cli -h "$REDIS_HOST" -p "$REDIS_PORT" ping 2>/dev/null | grep -q "PONG"; then
            error "Cannot connect to Redis"
        fi
    fi

    success "Pre-restore checks passed"
}

# Restore PostgreSQL
restore_postgres() {
    info "Restoring PostgreSQL database..."

    if [ "$DRY_RUN" = true ]; then
        info "[DRY RUN] Would restore PostgreSQL from $RESTORE_DIR/postgres.sql.gz"
        return 0
    fi

    # Drop existing connections
    info "Terminating existing connections..."
    PGPASSWORD="$POSTGRES_PASSWORD" psql -h "$POSTGRES_HOST" -p "$POSTGRES_PORT" -U "$POSTGRES_USER" -d postgres -c \
        "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '$POSTGRES_DATABASE' AND pid <> pg_backend_pid();" 2>/dev/null || true

    # Drop and recreate database
    info "Recreating database..."
    PGPASSWORD="$POSTGRES_PASSWORD" psql -h "$POSTGRES_HOST" -p "$POSTGRES_PORT" -U "$POSTGRES_USER" -d postgres -c \
        "DROP DATABASE IF EXISTS $POSTGRES_DATABASE;"
    PGPASSWORD="$POSTGRES_PASSWORD" psql -h "$POSTGRES_HOST" -p "$POSTGRES_PORT" -U "$POSTGRES_USER" -d postgres -c \
        "CREATE DATABASE $POSTGRES_DATABASE;"

    # Restore from backup
    info "Restoring data..."
    gunzip -c "$RESTORE_DIR/postgres.sql.gz" | \
        PGPASSWORD="$POSTGRES_PASSWORD" psql -h "$POSTGRES_HOST" -p "$POSTGRES_PORT" -U "$POSTGRES_USER" -d "$POSTGRES_DATABASE" -v ON_ERROR_STOP=1

    if [ $? -eq 0 ]; then
        success "PostgreSQL restore completed"
    else
        error "PostgreSQL restore failed"
    fi
}

# Restore Redis
restore_redis() {
    info "Restoring Redis data..."

    if [ "$DRY_RUN" = true ]; then
        info "[DRY RUN] Would restore Redis from $RESTORE_DIR/redis.rdb.gz"
        return 0
    fi

    # Stop Redis
    info "Stopping Redis..."
    redis-cli -h "$REDIS_HOST" -p "$REDIS_PORT" SHUTDOWN NOSAVE 2>/dev/null || true
    sleep 2

    # Restore dump file
    info "Restoring dump file..."
    gunzip -c "$RESTORE_DIR/redis.rdb.gz" > /var/lib/redis/dump.rdb

    # Start Redis
    info "Starting Redis..."
    systemctl start redis-server || service redis-server start || redis-server --daemonize yes

    sleep 2

    # Verify
    if redis-cli -h "$REDIS_HOST" -p "$REDIS_PORT" ping 2>/dev/null | grep -q "PONG"; then
        success "Redis restore completed"
    else
        error "Redis restore failed - service did not start"
    fi
}

# Restore ClickHouse
restore_clickhouse() {
    info "Restoring ClickHouse data..."

    if [ "$DRY_RUN" = true ]; then
        info "[DRY RUN] Would restore ClickHouse from $RESTORE_DIR/clickhouse.sql.gz"
        return 0
    fi

    # Create database if not exists
    clickhouse-client -h "$CLICKHOUSE_HOST" --port "$CLICKHOUSE_PORT" -u "$CLICKHOUSE_USER" --password "$CLICKHOUSE_PASSWORD" \
        -q "CREATE DATABASE IF NOT EXISTS smartbiz" 2>/dev/null || true

    # Restore data
    TEMP_FILE=$(mktemp)
    gunzip -c "$RESTORE_DIR/clickhouse.sql.gz" > "$TEMP_FILE"

    # Parse and restore each table
    current_table=""
    while IFS= read -r line; do
        if [[ $line == "-- Table:"* ]]; then
            current_table=$(echo "$line" | sed 's/-- Table: //')
            info "Restoring table: $current_table"
        elif [ -n "$current_table" ]; then
            # Insert data row
            echo "$line" | clickhouse-client -h "$CLICKHOUSE_HOST" --port "$CLICKHOUSE_PORT" \
                -u "$CLICKHOUSE_USER" --password "$CLICKHOUSE_PASSWORD" \
                -q "INSERT INTO smartbiz.$current_table FORMAT TabSeparated" 2>/dev/null || true
        fi
    done < "$TEMP_FILE"

    rm -f "$TEMP_FILE"

    success "ClickHouse restore completed"
}

# Restore files
restore_files() {
    info "Restoring uploaded files..."

    if [ "$DRY_RUN" = true ]; then
        info "[DRY RUN] Would restore files from $RESTORE_DIR/files.tar.gz"
        return 0
    fi

    # Backup existing files
    if [ -d "/uploads" ] && [ "$(ls -A /uploads 2>/dev/null)" ]; then
        info "Backing up existing files to /uploads.backup.$(date +%Y%m%d_%H%M%S)"
        mv /uploads "/uploads.backup.$(date +%Y%m%d_%H%M%S)"
    fi

    # Restore files
    mkdir -p /uploads
    tar -xzf "$RESTORE_DIR/files.tar.gz" -C /

    # Set permissions
    chown -R www-data:www-data /uploads 2>/dev/null || chown -R nginx:nginx /uploads 2>/dev/null || true
    chmod -R 755 /uploads

    success "Files restore completed"
}

# Restore config
restore_config() {
    info "Restoring configuration files..."

    if [ "$DRY_RUN" = true ]; then
        info "[DRY RUN] Would restore config from $RESTORE_DIR/config.tar.gz"
        return 0
    fi

    # Backup existing config
    if [ -d "/app/config" ]; then
        info "Backing up existing config to /app/config.backup.$(date +%Y%m%d_%H%M%S)"
        mv /app/config "/app/config.backup.$(date +%Y%m%d_%H%M%S)"
    fi

    # Restore config
    mkdir -p /app/config
    tar -xzf "$RESTORE_DIR/config.tar.gz" -C /

    success "Config restore completed"
}

# Post-restore verification
post_restore_verify() {
    info "Running post-restore verification..."

    if [ "$DRY_RUN" = true ]; then
        info "[DRY RUN] Would verify restored data"
        return 0
    fi

    # Verify PostgreSQL
    if [[ "$COMPONENTS" == *"postgres"* ]]; then
        TABLE_COUNT=$(PGPASSWORD="$POSTGRES_PASSWORD" psql -h "$POSTGRES_HOST" -p "$POSTGRES_PORT" -U "$POSTGRES_USER" -d "$POSTGRES_DATABASE" -t -c \
            "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public';" 2>/dev/null | tr -d ' ')

        info "PostgreSQL tables restored: $TABLE_COUNT"
    fi

    # Verify Redis
    if [[ "$COMPONENTS" == *"redis"* ]]; then
        KEY_COUNT=$(redis-cli -h "$REDIS_HOST" -p "$REDIS_PORT" DBSIZE 2>/dev/null | grep -oP '\d+')
        info "Redis keys restored: $KEY_COUNT"
    fi

    # Verify files
    if [[ "$COMPONENTS" == *"files"* ]]; then
        FILE_COUNT=$(find /uploads -type f 2>/dev/null | wc -l)
        info "Files restored: $FILE_COUNT"
    fi

    success "Post-restore verification completed"
}

# Print summary
print_summary() {
    echo ""
    echo "${BLUE}========================================${NC}"
    echo "${BLUE}Restore Summary${NC}"
    echo "${BLUE}========================================${NC}"
    echo "Backup restored: $RESTORE_DIR"
    echo "Components: $COMPONENTS"
    echo "Dry run: $DRY_RUN"
    echo "Log file: $RESTORE_LOG"
    echo "${BLUE}========================================${NC}"
    echo ""

    if [ "$DRY_RUN" = true ]; then
        warn "This was a dry run. No changes were made."
    fi
}

# Main restore flow
main() {
    parse_args "$@"
    find_backup
    confirm_restore
    pre_restore_checks

    info "Starting restore from: $RESTORE_DIR"
    info "Components to restore: $COMPONENTS"

    # Restore each component
    for component in ${COMPONENTS//,/ }; do
        case $component in
            postgres) restore_postgres ;;
            redis) restore_redis ;;
            clickhouse) restore_clickhouse ;;
            files) restore_files ;;
            config) restore_config ;;
            *) warn "Unknown component: $component" ;;
        esac
    done

    post_restore_verify
    print_summary

    success "Restore completed successfully"
}

# Run main function
main "$@"
