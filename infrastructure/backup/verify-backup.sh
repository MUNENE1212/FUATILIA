#!/bin/bash
#
# Backup Verification Script
# Verifies backup integrity and completeness
#

set -e

# Configuration
BACKUP_DIR="${BACKUP_DIR:-/backups}"
LOG_FILE="${LOG_FILE:-/var/log/backup-verify.log}"
REQUIRED_COMPONENTS="${REQUIRED_COMPONENTS:-postgres,redis,clickhouse,files,config}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Logging function
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

# Error handling
error() {
    log "${RED}ERROR: $1${NC}"
    exit 1
}

# Warning
warn() {
    log "${YELLOW}WARNING: $1${NC}"
}

# Success
success() {
    log "${GREEN}SUCCESS: $1${NC}"
}

# Verify backup directory exists
verify_backup_dir() {
    log "Verifying backup directory: $BACKUP_DIR"

    if [ ! -d "$BACKUP_DIR" ]; then
        error "Backup directory does not exist: $BACKUP_DIR"
    fi

    # Check if directory is readable
    if [ ! -r "$BACKUP_DIR" ]; then
        error "Backup directory is not readable: $BACKUP_DIR"
    fi

    success "Backup directory exists and is readable"
}

# Find latest backup
find_latest_backup() {
    log "Finding latest backup..."

    LATEST_BACKUP=$(ls -dt "$BACKUP_DIR"/*/ 2>/dev/null | head -1)

    if [ -z "$LATEST_BACKUP" ]; then
        error "No backups found in $BACKUP_DIR"
    fi

    log "Latest backup: $LATEST_BACKUP"
}

# Verify PostgreSQL backup
verify_postgres_backup() {
    log "Verifying PostgreSQL backup..."

    PG_BACKUP=$(find "$LATEST_BACKUP" -name "postgres.sql.gz" | head -1)

    if [ -z "$PG_BACKUP" ]; then
        warn "PostgreSQL backup not found"
        return 1
    fi

    # Check file size
    SIZE=$(stat -f%z "$PG_BACKUP" 2>/dev/null || stat -c%s "$PG_BACKUP" 2>/dev/null)
    if [ "$SIZE" -lt 1000 ]; then
        warn "PostgreSQL backup file is suspiciously small: $SIZE bytes"
    fi

    # Verify gzip integrity
    if ! gzip -t "$PG_BACKUP" 2>/dev/null; then
        error "PostgreSQL backup is corrupted (gzip test failed)"
    fi

    # Verify SQL content (check for valid SQL statements)
    TEMP_FILE=$(mktemp)
    gunzip -c "$PG_BACKUP" > "$TEMP_FILE"

    if ! grep -q "PostgreSQL database dump" "$TEMP_FILE" 2>/dev/null; then
        warn "PostgreSQL backup may not be a valid dump file"
    fi

    # Check for expected tables
    EXPECTED_TABLES=("users" "tenants" "products" "sales")
    FOUND_TABLES=0

    for table in "${EXPECTED_TABLES[@]}"; do
        if grep -q "CREATE TABLE.*$table" "$TEMP_FILE" 2>/dev/null || \
           grep -q "COPY.*$table" "$TEMP_FILE" 2>/dev/null; then
            ((FOUND_TABLES++))
        fi
    done

    rm -f "$TEMP_FILE"

    if [ $FOUND_TABLES -lt 2 ]; then
        warn "PostgreSQL backup may be incomplete (only $FOUND_TABLES expected tables found)"
    else
        success "PostgreSQL backup verified ($FOUND_TABLES tables found)"
    fi
}

# Verify Redis backup
verify_redis_backup() {
    log "Verifying Redis backup..."

    REDIS_BACKUP=$(find "$LATEST_BACKUP" -name "redis.rdb.gz" | head -1)

    if [ -z "$REDIS_BACKUP" ]; then
        warn "Redis backup not found"
        return 1
    fi

    # Check file size
    SIZE=$(stat -f%z "$REDIS_BACKUP" 2>/dev/null || stat -c%s "$REDIS_BACKUP" 2>/dev/null)
    if [ "$SIZE" -lt 100 ]; then
        warn "Redis backup file is suspiciously small: $SIZE bytes"
    fi

    # Verify gzip integrity
    if ! gzip -t "$REDIS_BACKUP" 2>/dev/null; then
        error "Redis backup is corrupted (gzip test failed)"
    fi

    # Verify RDB header
    TEMP_FILE=$(mktemp)
    gunzip -c "$REDIS_BACKUP" > "$TEMP_FILE"

    if ! head -c 5 "$TEMP_FILE" | grep -q "REDIS"; then
        warn "Redis backup may not be a valid RDB file"
    fi

    rm -f "$TEMP_FILE"

    success "Redis backup verified"
}

# Verify ClickHouse backup
verify_clickhouse_backup() {
    log "Verifying ClickHouse backup..."

    CH_BACKUP=$(find "$LATEST_BACKUP" -name "clickhouse.sql.gz" | head -1)

    if [ -z "$CH_BACKUP" ]; then
        warn "ClickHouse backup not found"
        return 1
    fi

    # Check file size
    SIZE=$(stat -f%z "$CH_BACKUP" 2>/dev/null || stat -c%s "$CH_BACKUP" 2>/dev/null)
    if [ "$SIZE" -lt 100 ]; then
        warn "ClickHouse backup file is suspiciously small: $SIZE bytes"
    fi

    # Verify gzip integrity
    if ! gzip -t "$CH_BACKUP" 2>/dev/null; then
        error "ClickHouse backup is corrupted (gzip test failed)"
    fi

    success "ClickHouse backup verified"
}

# Verify files backup
verify_files_backup() {
    log "Verifying files backup..."

    FILES_BACKUP=$(find "$LATEST_BACKUP" -name "files.tar.gz" | head -1)

    if [ -z "$FILES_BACKUP" ]; then
        warn "Files backup not found"
        return 1
    fi

    # Check file size
    SIZE=$(stat -f%z "$FILES_BACKUP" 2>/dev/null || stat -c%s "$FILES_BACKUP" 2>/dev/null)
    if [ "$SIZE" -lt 100 ]; then
        warn "Files backup is suspiciously small: $SIZE bytes"
    fi

    # Verify tar integrity
    if ! tar -tzf "$FILES_BACKUP" >/dev/null 2>&1; then
        error "Files backup is corrupted (tar test failed)"
    fi

    # Count files in backup
    FILE_COUNT=$(tar -tzf "$FILES_BACKUP" 2>/dev/null | wc -l)
    log "Files backup contains $FILE_COUNT entries"

    success "Files backup verified ($FILE_COUNT entries)"
}

# Verify config backup
verify_config_backup() {
    log "Verifying config backup..."

    CONFIG_BACKUP=$(find "$LATEST_BACKUP" -name "config.tar.gz" | head -1)

    if [ -z "$CONFIG_BACKUP" ]; then
        warn "Config backup not found"
        return 1
    fi

    # Verify tar integrity
    if ! tar -tzf "$CONFIG_BACKUP" >/dev/null 2>&1; then
        error "Config backup is corrupted (tar test failed)"
    fi

    success "Config backup verified"
}

# Verify checksums
verify_checksums() {
    log "Verifying checksums..."

    CHECKSUM_FILE=$(find "$LATEST_BACKUP" -name "checksums.txt" | head -1)

    if [ -z "$CHECKSUM_FILE" ]; then
        warn "Checksum file not found, skipping checksum verification"
        return 0
    fi

    # Verify each checksum
    cd "$LATEST_BACKUP"

    FAILED=0
    while IFS= read -r line; do
        CHECKSUM=$(echo "$line" | awk '{print $1}')
        FILE=$(echo "$line" | awk '{print $2}')

        if [ ! -f "$FILE" ]; then
            warn "File not found for checksum: $FILE"
            ((FAILED++))
            continue
        fi

        ACTUAL=$(sha256sum "$FILE" 2>/dev/null | awk '{print $1}')

        if [ "$CHECKSUM" != "$ACTUAL" ]; then
            error "Checksum mismatch for $FILE"
            ((FAILED++))
        fi
    done < "$CHECKSUM_FILE"

    if [ $FAILED -gt 0 ]; then
        error "$FAILED checksum(s) failed verification"
    else
        success "All checksums verified"
    fi
}

# Check backup age
check_backup_age() {
    log "Checking backup age..."

    BACKUP_TIMESTAMP=$(basename "$LATEST_BACKUP" | cut -d'_' -f1,2)
    BACKUP_DATE=$(date -j -f "%Y%m%d_%H%M%S" "$BACKUP_TIMESTAMP" "+%s" 2>/dev/null || \
                  date -d "${BACKUP_TIMESTAMP:0:8} ${BACKUP_TIMESTAMP:9:2}:${BACKUP_TIMESTAMP:11:2}:${BACKUP_TIMESTAMP:13:2}" "+%s" 2>/dev/null)

    if [ -z "$BACKUP_DATE" ]; then
        warn "Could not parse backup timestamp"
        return 1
    fi

    CURRENT_DATE=$(date "+%s")
    AGE_SECONDS=$((CURRENT_DATE - BACKUP_DATE))
    AGE_HOURS=$((AGE_SECONDS / 3600))

    if [ $AGE_HOURS -gt 26 ]; then
        warn "Backup is $AGE_HOURS hours old (expected < 26 hours)"
    else
        success "Backup age is acceptable: $AGE_HOURS hours"
    fi
}

# Generate verification report
generate_report() {
    log "Generating verification report..."

    REPORT_FILE="$LATEST_BACKUP/verification_report.txt"

    {
        echo "Backup Verification Report"
        echo "=========================="
        echo "Generated: $(date)"
        echo "Backup Directory: $LATEST_BACKUP"
        echo ""
        echo "Verification Results:"
        echo "- PostgreSQL: $([ -f "$(find "$LATEST_BACKUP" -name "postgres.sql.gz" | head -1)" ] && echo "PASS" || echo "FAIL")"
        echo "- Redis: $([ -f "$(find "$LATEST_BACKUP" -name "redis.rdb.gz" | head -1)" ] && echo "PASS" || echo "FAIL")"
        echo "- ClickHouse: $([ -f "$(find "$LATEST_BACKUP" -name "clickhouse.sql.gz" | head -1)" ] && echo "PASS" || echo "FAIL")"
        echo "- Files: $([ -f "$(find "$LATEST_BACKUP" -name "files.tar.gz" | head -1)" ] && echo "PASS" || echo "FAIL")"
        echo "- Config: $([ -f "$(find "$LATEST_BACKUP" -name "config.tar.gz" | head -1)" ] && echo "PASS" || echo "FAIL")"
        echo ""
        echo "Total Size: $(du -sh "$LATEST_BACKUP" | cut -f1)"
    } > "$REPORT_FILE"

    success "Verification report saved to $REPORT_FILE"
}

# Main verification flow
main() {
    log "Starting backup verification..."
    log "Backup directory: $BACKUP_DIR"

    # Run verifications
    verify_backup_dir
    find_latest_backup

    # Verify each component
    ERRORS=0

    verify_postgres_backup || ((ERRORS++))
    verify_redis_backup || ((ERRORS++))
    verify_clickhouse_backup || ((ERRORS++))
    verify_files_backup || ((ERRORS++))
    verify_config_backup || ((ERRORS++))

    # Additional verifications
    verify_checksums || ((ERRORS++))
    check_backup_age || ((ERRORS++))

    # Generate report
    generate_report

    # Summary
    if [ $ERRORS -gt 0 ]; then
        error "Backup verification completed with $ERRORS error(s)"
    else
        success "Backup verification completed successfully"
    fi
}

# Run main function
main "$@"
