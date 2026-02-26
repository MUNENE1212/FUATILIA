#!/bin/bash
#
# Rollback Script
# Provides rollback capabilities after migration
#
# Usage: ./rollback.sh [options]
#
# Options:
#   --tenant-id N     Rollback specific tenant (by ID)
#   --all             Rollback all migrated data
#   --dry-run         Show what would be deleted without deleting
#   --force           Skip confirmation prompt
#   -h, --help        Show this help message
#

set -e

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

# Default values
TENANT_ID=""
ROLLBACK_ALL="false"
DRY_RUN="true"
FORCE="false"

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
Migration Rollback Script

Rolls back migrated data from PostgreSQL.

WARNING: This script DELETES data. Use with caution!

Usage: $0 [options]

Options:
    --tenant-id N     Rollback specific tenant (by ID)
    --all             Rollback all migrated data
    --dry-run         Show what would be deleted without deleting [default]
    --live            Actually perform the rollback
    --force           Skip confirmation prompt
    -h, --help        Show this help message

Examples:
    # Preview rollback (safe)
    $0 --tenant-id 1 --dry-run

    # Rollback specific tenant
    $0 --tenant-id 1 --live

    # Rollback everything (DANGEROUS)
    $0 --all --live

Environment Variables:
    POSTGRES_HOST         PostgreSQL host (default: localhost)
    POSTGRES_PORT         PostgreSQL port (default: 5432)
    POSTGRES_DB           PostgreSQL database name (required)
    POSTGRES_USER         PostgreSQL user (required)
    POSTGRES_PASSWORD     PostgreSQL password (required)

EOF
    exit 0
}

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --tenant-id)
            TENANT_ID="$2"
            shift 2
            ;;
        --all)
            ROLLBACK_ALL="true"
            shift
            ;;
        --dry-run)
            DRY_RUN="true"
            shift
            ;;
        --live)
            DRY_RUN="false"
            shift
            ;;
        --force)
            FORCE="true"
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

# Validate options
if [ -z "$TENANT_ID" ] && [ "$ROLLBACK_ALL" = "false" ]; then
    log_error "Must specify either --tenant-id or --all"
    exit 1
fi

# Build psql connection string
PSQL_OPTS="-h ${POSTGRES_HOST:-localhost} -p ${POSTGRES_PORT:-5432} -U ${POSTGRES_USER:-postgres} -d ${POSTGRES_DB:-smartbiz}"

# Export password for psql
export PGPASSWORD="${POSTGRES_PASSWORD:-}"

# Check database connection
check_connection() {
    log_step "Checking database connection..."
    if ! psql $PSQL_OPTS -c "SELECT 1" > /dev/null 2>&1; then
        log_error "Cannot connect to PostgreSQL database"
        exit 1
    fi
    log_info "Database connection OK"
}

# Get counts before rollback
get_counts() {
    local tenant_clause=""
    if [ -n "$TENANT_ID" ]; then
        tenant_clause="WHERE tenant_id = $TENANT_ID"
    fi

    echo ""
    log_info "Current data counts:"
    echo ""

    tables=("users" "products" "categories" "customers" "sales" "expenses" "cash_accounts" "cash_transactions")

    for table in "${tables[@]}"; do
        if [ -n "$tenant_clause" ]; then
            count=$(psql $PSQL_OPTS -t -c "SELECT COUNT(*) FROM $table $tenant_clause" 2>/dev/null | tr -d ' ')
        else
            count=$(psql $PSQL_OPTS -t -c "SELECT COUNT(*) FROM $table" 2>/dev/null | tr -d ' ')
        fi
        printf "  %-20s %s\n" "$table:" "$count"
    done

    echo ""
}

# Rollback functions
rollback_tenant() {
    local tid=$1

    log_step "Rolling back tenant ID: $tid"

    # Tables with tenant_id, ordered by dependencies
    local tables=(
        "sale_items si JOIN sales s ON si.sale_id = s.id"
        "cash_transactions ca JOIN cash_accounts c ON ca.account_id = c.id"
        "sales"
        "expenses"
        "cash_accounts"
        "customers"
        "products"
        "categories"
        "suppliers"
        "users"
        "organizations"
    )

    for table_expr in "${tables[@]}"; do
        if [[ "$table_expr" == *" JOIN "* ]]; then
            # Handle joined tables
            table_name=$(echo "$table_expr" | cut -d' ' -f1)
            join_clause=$(echo "$table_expr" | cut -d' ' -f3-)

            if [ "$DRY_RUN" = "true" ]; then
                cmd="SELECT COUNT(*) FROM $table_expr WHERE s.tenant_id = $tid"
            else
                cmd="DELETE FROM $table_name USING $join_clause WHERE s.tenant_id = $tid"
            fi
        else
            if [ "$DRY_RUN" = "true" ]; then
                cmd="SELECT COUNT(*) FROM $table_expr WHERE tenant_id = $tid"
            else
                cmd="DELETE FROM $table_expr WHERE tenant_id = $tid"
            fi
        fi

        if [ "$DRY_RUN" = "true" ]; then
            count=$(psql $PSQL_OPTS -t -c "$cmd" 2>/dev/null | tr -d ' ')
            log_info "[DRY RUN] Would delete $count records from $table_expr"
        else
            psql $PSQL_OPTS -c "$cmd" > /dev/null 2>&1
            log_info "Deleted records from $table_expr"
        fi
    done

    # Finally delete the tenant
    if [ "$DRY_RUN" = "true" ]; then
        log_info "[DRY RUN] Would delete tenant with ID: $tid"
    else
        psql $PSQL_OPTS -c "DELETE FROM tenants WHERE id = $tid" > /dev/null 2>&1
        log_info "Deleted tenant with ID: $tid"
    fi
}

rollback_all() {
    log_step "Rolling back ALL migrated data..."
    log_warn "This will DELETE ALL data from the following tables!"

    local tables=(
        "sale_items"
        "sales"
        "cash_transactions"
        "expenses"
        "cash_accounts"
        "customers"
        "products"
        "categories"
        "suppliers"
        "users"
        "user_roles"
        "user_organizations"
        "organizations"
        "tenants"
    )

    echo ""
    for table in "${tables[@]}"; do
        echo "  - $table"
    done
    echo ""

    if [ "$DRY_RUN" = "true" ]; then
        log_info "[DRY RUN] Would truncate all above tables"
    else
        for table in "${tables[@]}"; do
            psql $PSQL_OPTS -c "TRUNCATE TABLE $table CASCADE" > /dev/null 2>&1
            log_info "Truncated: $table"
        done
    fi
}

# Main
main() {
    echo ""
    echo "=========================================="
    echo "  Migration Rollback Tool"
    echo "=========================================="
    echo ""

    # Check connection
    check_connection

    # Show current counts
    get_counts

    # Show configuration
    log_info "Rollback Configuration:"
    echo "  Mode: $( [ "$DRY_RUN" = "true" ] && echo "DRY RUN (no changes)" || echo "LIVE (will delete data)" )"
    if [ -n "$TENANT_ID" ]; then
        echo "  Tenant ID: $TENANT_ID"
    else
        echo "  Scope: ALL DATA"
    fi
    echo ""

    if [ "$DRY_RUN" = "false" ]; then
        log_warn "WARNING: You are about to DELETE data!"
        log_warn "This action cannot be undone!"
        echo ""

        if [ "$FORCE" = "false" ]; then
            read -p "Type 'DELETE' to confirm: " CONFIRM

            if [ "$CONFIRM" != "DELETE" ]; then
                log_info "Rollback cancelled."
                exit 0
            fi
        fi
    fi

    # Execute rollback
    if [ -n "$TENANT_ID" ]; then
        rollback_tenant "$TENANT_ID"
    else
        rollback_all
    fi

    echo ""

    if [ "$DRY_RUN" = "true" ]; then
        log_info "Dry run complete. Run with --live to actually perform rollback."
    else
        log_info "Rollback complete!"
        get_counts
    fi
}

main "$@"
