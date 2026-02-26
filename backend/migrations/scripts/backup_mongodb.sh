#!/bin/bash
#
# MongoDB Backup Script
# Creates a backup of the MongoDB database before migration
#
# Usage: ./backup_mongodb.sh [options]
#
# Options:
#   -d, --database    Database name (default: from MONGODB_DB_NAME env or "smartbiz")
#   -o, --output      Output directory (default: ./backups)
#   -h, --help        Show this help message
#

set -e

# Default values
DATABASE="${MONGODB_DB_NAME:-smartbiz}"
OUTPUT_DIR="./backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_NAME="mongodb_${DATABASE}_${TIMESTAMP}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Print colored message
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Show help
show_help() {
    cat << EOF
MongoDB Backup Script

Creates a backup of the MongoDB database before migration.

Usage: $0 [options]

Options:
    -d, --database    Database name (default: from MONGODB_DB_NAME env or "smartbiz")
    -o, --output      Output directory (default: ./backups)
    -u, --url         MongoDB connection URL (default: from MONGODB_URL env)
    -c, --compress    Compress the backup (default: yes)
    -h, --help        Show this help message

Examples:
    # Basic backup with defaults
    $0

    # Backup specific database
    $0 -d mydb -o /path/to/backups

    # Backup with connection string
    $0 -u "mongodb://user:pass@host:27017" -d smartbiz

Environment Variables:
    MONGODB_URL       MongoDB connection string
    MONGODB_DB_NAME   Database name

EOF
    exit 0
}

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -d|--database)
            DATABASE="$2"
            shift 2
            ;;
        -o|--output)
            OUTPUT_DIR="$2"
            shift 2
            ;;
        -u|--url)
            MONGODB_URL="$2"
            shift 2
            ;;
        -c|--compress)
            COMPRESS="yes"
            shift
            ;;
        -h|--help)
            show_help
            ;;
        *)
            log_error "Unknown option: $1"
            show_help
            ;;
    esac
done

# Check for mongodump
if ! command -v mongodump &> /dev/null; then
    log_error "mongodump is not installed. Please install MongoDB tools."
    exit 1
fi

# Create output directory
mkdir -p "$OUTPUT_DIR"

log_info "Starting MongoDB backup..."
log_info "Database: $DATABASE"
log_info "Output: $OUTPUT_DIR/$BACKUP_NAME"

# Build mongodump command
DUMP_CMD="mongodump"

if [ -n "$MONGODB_URL" ]; then
    DUMP_CMD="$DUMP_CMD --uri \"$MONGODB_URL\""
else
    log_warn "MONGODB_URL not set. Using default localhost connection."
fi

DUMP_CMD="$DUMP_CMD --db $DATABASE"
DUMP_CMD="$DUMP_CMD --out $OUTPUT_DIR/$BACKUP_NAME"

# Execute backup
log_info "Running: $DUMP_CMD"
eval "$DUMP_CMD"

# Check if backup succeeded
if [ $? -eq 0 ]; then
    log_info "Backup completed successfully!"

    # Get backup size
    BACKUP_SIZE=$(du -sh "$OUTPUT_DIR/$BACKUP_NAME" | cut -f1)
    log_info "Backup size: $BACKUP_SIZE"

    # Optionally compress
    if [ "$COMPRESS" != "no" ]; then
        log_info "Compressing backup..."
        tar -czf "$OUTPUT_DIR/${BACKUP_NAME}.tar.gz" -C "$OUTPUT_DIR" "$BACKUP_NAME"
        COMPRESSED_SIZE=$(du -sh "$OUTPUT_DIR/${BACKUP_NAME}.tar.gz" | cut -f1)
        log_info "Compressed size: $COMPRESSED_SIZE"

        # Remove uncompressed backup
        rm -rf "$OUTPUT_DIR/$BACKUP_NAME"
        log_info "Backup saved to: $OUTPUT_DIR/${BACKUP_NAME}.tar.gz"
    else
        log_info "Backup saved to: $OUTPUT_DIR/$BACKUP_NAME"
    fi

    # Create backup manifest
    cat > "$OUTPUT_DIR/${BACKUP_NAME}_manifest.json" << EOF
{
    "timestamp": "$(date -Iseconds)",
    "database": "$DATABASE",
    "backup_file": "${BACKUP_NAME}.tar.gz",
    "backup_size": "$COMPRESSED_SIZE",
    "mongodb_host": "$(echo $MONGODB_URL | sed 's/.*@//' | cut -d'/' -f1 || echo 'localhost:27017')"
}
EOF

    log_info "Manifest saved to: $OUTPUT_DIR/${BACKUP_NAME}_manifest.json"

else
    log_error "Backup failed!"
    exit 1
fi

log_info "Backup complete. You can now safely proceed with migration."
