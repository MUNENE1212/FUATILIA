#!/bin/bash
#
# Migration Runner Script
# Executes the MongoDB to PostgreSQL migration
#
# Usage: ./run_migration.sh [options]
#
# Options:
#   --dry-run         Run in dry-run mode (default)
#   --live            Run actual migration
#   --batch-size N    Number of records per batch (default: 1000)
#   --skip-validation Skip post-migration validation
#   --help            Show this help message
#

set -e

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
PROJECT_ROOT="$(cd "$BACKEND_DIR/.." && pwd)"

# Default values
DRY_RUN="true"
BATCH_SIZE=1000
SKIP_VALIDATION="false"
LOG_LEVEL="INFO"
LOG_FILE=""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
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

log_step() {
    echo -e "${BLUE}[STEP]${NC} $1"
}

# Show help
show_help() {
    cat << EOF
MongoDB to PostgreSQL Migration Runner

Executes the complete migration process.

Usage: $0 [options]

Options:
    --dry-run             Run in dry-run mode (no actual changes) [default]
    --live                Run actual migration (writes to PostgreSQL)
    --batch-size N        Number of records per batch (default: 1000)
    --skip-validation     Skip post-migration validation
    --log-level LEVEL     Logging level: DEBUG, INFO, WARNING, ERROR (default: INFO)
    --log-file PATH       Write logs to file
    --env-file PATH       Load environment variables from file
    -h, --help            Show this help message

Examples:
    # Dry run (safe, no changes)
    $0 --dry-run

    # Live migration
    $0 --live

    # Live migration with larger batch size
    $0 --live --batch-size 5000

    # With custom log file
    $0 --live --log-file /var/log/migration.log

Environment Variables:
    MONGODB_URL           MongoDB connection string (required)
    MONGODB_DB_NAME       MongoDB database name (default: smartbiz)
    POSTGRES_HOST         PostgreSQL host (default: localhost)
    POSTGRES_PORT         PostgreSQL port (default: 5432)
    POSTGRES_DB           PostgreSQL database name (required)
    POSTGRES_USER         PostgreSQL user (required)
    POSTGRES_PASSWORD     PostgreSQL password (required)

Prerequisites:
    1. PostgreSQL database must be set up with v2 schema
    2. MongoDB must be accessible
    3. Python 3.9+ with required packages installed

EOF
    exit 0
}

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --dry-run)
            DRY_RUN="true"
            shift
            ;;
        --live)
            DRY_RUN="false"
            shift
            ;;
        --batch-size)
            BATCH_SIZE="$2"
            shift 2
            ;;
        --skip-validation)
            SKIP_VALIDATION="true"
            shift
            ;;
        --log-level)
            LOG_LEVEL="$2"
            shift 2
            ;;
        --log-file)
            LOG_FILE="$2"
            shift 2
            ;;
        --env-file)
            ENV_FILE="$2"
            shift 2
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

# Load environment file if specified
if [ -n "$ENV_FILE" ]; then
    if [ -f "$ENV_FILE" ]; then
        log_info "Loading environment from: $ENV_FILE"
        set -a
        source "$ENV_FILE"
        set +a
    else
        log_error "Environment file not found: $ENV_FILE"
        exit 1
    fi
fi

# Check for required environment variables
check_env() {
    local missing=()

    if [ -z "$MONGODB_URL" ]; then
        missing+=("MONGODB_URL")
    fi

    if [ -z "$POSTGRES_HOST" ]; then
        missing+=("POSTGRES_HOST")
    fi

    if [ -z "$POSTGRES_DB" ]; then
        missing+=("POSTGRES_DB")
    fi

    if [ -z "$POSTGRES_USER" ]; then
        missing+=("POSTGRES_USER")
    fi

    if [ ${#missing[@]} -gt 0 ]; then
        log_error "Missing required environment variables:"
        for var in "${missing[@]}"; do
            echo "  - $var"
        done
        echo ""
        echo "Please set these variables or use --env-file option."
        exit 1
    fi
}

# Check Python and dependencies
check_python() {
    log_step "Checking Python environment..."

    if ! command -v python3 &> /dev/null; then
        log_error "Python 3 is not installed"
        exit 1
    fi

    # Check for required packages
    python3 -c "import pymongo" 2>/dev/null || {
        log_error "pymongo is not installed. Run: pip install pymongo"
        exit 1
    }

    python3 -c "import motor" 2>/dev/null || {
        log_error "motor is not installed. Run: pip install motor"
        exit 1
    }

    python3 -c "import sqlalchemy" 2>/dev/null || {
        log_error "sqlalchemy is not installed. Run: pip install sqlalchemy"
        exit 1
    }

    log_info "Python environment OK"
}

# Run migration
run_migration() {
    cd "$BACKEND_DIR"

    # Build command
    CMD="python3 -m migrations.mongodb_to_postgres.run_all"
    CMD="$CMD --batch-size $BATCH_SIZE"
    CMD="$CMD --log-level $LOG_LEVEL"

    if [ "$DRY_RUN" = "true" ]; then
        # Default is dry-run, no flag needed
        CMD="$CMD"
    else
        CMD="$CMD --live"
    fi

    if [ "$SKIP_VALIDATION" = "true" ]; then
        CMD="$CMD --skip-validation"
    fi

    if [ -n "$LOG_FILE" ]; then
        CMD="$CMD --log-file $LOG_FILE"
    fi

    log_step "Running migration..."
    log_info "Command: $CMD"
    echo ""

    eval "$CMD"
    EXIT_CODE=$?

    if [ $EXIT_CODE -eq 0 ]; then
        log_info "Migration completed successfully!"
    else
        log_error "Migration failed with exit code: $EXIT_CODE"
    fi

    return $EXIT_CODE
}

# Main
main() {
    echo ""
    echo "=========================================="
    echo "  MongoDB to PostgreSQL Migration Tool"
    echo "=========================================="
    echo ""

    # Check environment
    check_env

    # Check Python
    check_python

    # Show configuration
    log_info "Configuration:"
    echo "  Dry Run: $DRY_RUN"
    echo "  Batch Size: $BATCH_SIZE"
    echo "  Skip Validation: $SKIP_VALIDATION"
    echo "  Log Level: $LOG_LEVEL"
    echo ""

    if [ "$DRY_RUN" = "false" ]; then
        log_warn "You are running a LIVE migration!"
        log_warn "This will modify the PostgreSQL database."
        echo ""
        read -p "Are you sure you want to continue? (yes/no): " CONFIRM

        if [ "$CONFIRM" != "yes" ]; then
            log_info "Migration cancelled."
            exit 0
        fi
    fi

    # Run migration
    run_migration
}

main "$@"
