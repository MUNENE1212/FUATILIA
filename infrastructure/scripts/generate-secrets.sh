#!/bin/bash
# ==========================================
# SmartBiz v2 Generate Secrets Script
# ==========================================
# Generate all required secret files for production
# Usage: ./generate-secrets.sh
# ==========================================

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SECRETS_DIR="$(dirname "$SCRIPT_DIR")/secrets"

log() {
    echo -e "${1}${2}${NC}"
}

# Create secrets directory
mkdir -p "$SECRETS_DIR"

log "$BLUE" "Generating secrets..."

# Database password (32 bytes hex)
log "$YELLOW" "Generating database password..."
openssl rand -hex 32 > "$SECRETS_DIR/db_password.txt"

# Redis password (32 bytes hex)
log "$YELLOW" "Generating Redis password..."
openssl rand -hex 32 > "$SECRETS_DIR/redis_password.txt"

# JWT secret (32 bytes hex)
log "$YELLOW" "Generating JWT secret..."
openssl rand -hex 32 > "$SECRETS_DIR/jwt_secret.txt"

# Metabase encryption key (base64)
log "$YELLOW" "Generating Metabase encryption key..."
openssl rand -base64 32 > "$SECRETS_DIR/metabase_encryption_key.txt"

# Set permissions
chmod 600 "$SECRETS_DIR"/*.txt

log "$GREEN" "Secrets generated successfully!"
log "$YELLOW" ""
log "$YELLOW" "Secret files created in: $SECRETS_DIR"
ls -la "$SECRETS_DIR"

log "$YELLOW" ""
log "$YELLOW" "IMPORTANT: Keep these files secure!"
log "$WHITE" "  - Never commit to version control"
log "$WHITE" "  - Use a secrets manager in production"
log "$WHITE" "  - Backup these files securely"
