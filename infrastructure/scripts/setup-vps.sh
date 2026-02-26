#!/bin/bash
# ==========================================
# SmartBiz v2 VPS Initial Setup Script
# ==========================================
# Run this script on a fresh VPS to configure:
# - System updates
# - Docker & Docker Compose
# - Firewall (UFW)
# - Fail2ban
# - Swap file (for low-RAM VPS)
# ==========================================

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log() {
    echo -e "${1}${2}${NC}"
}

# ==========================================
# System Update
# ==========================================
system_update() {
    log "$BLUE" "Updating system packages..."

    apt-get update
    apt-get upgrade -y
    apt-get install -y \
        curl \
        wget \
        git \
        htop \
        vim \
        unzip \
        ca-certificates \
        gnupg \
        lsb-release \
        ufw \
        fail2ban

    log "$GREEN" "System packages updated"
}

# ==========================================
# Install Docker
# ==========================================
install_docker() {
    if command -v docker &> /dev/null; then
        log "$YELLOW" "Docker is already installed"
        return
    fi

    log "$BLUE" "Installing Docker..."

    # Add Docker's official GPG key
    install -m 0755 -d /etc/apt/keyrings
    curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
    chmod a+r /etc/apt/keyrings/docker.gpg

    # Set up Docker repository
    echo \
        "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
        $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
        tee /etc/apt/sources.list.d/docker.list > /dev/null

    # Install Docker
    apt-get update
    apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

    # Enable Docker
    systemctl enable docker
    systemctl start docker

    # Add current user to docker group
    usermod -aG docker ${SUDO_USER:-$USER}

    log "$GREEN" "Docker installed successfully"
}

# ==========================================
# Configure Firewall (UFW)
# ==========================================
configure_firewall() {
    log "$BLUE" "Configuring UFW firewall..."

    # Reset UFW
    ufw --force reset

    # Default policies
    ufw default deny incoming
    ufw default allow outgoing

    # Allow SSH
    ufw allow 22/tcp comment 'SSH'

    # Allow HTTP and HTTPS
    ufw allow 80/tcp comment 'HTTP'
    ufw allow 443/tcp comment 'HTTPS'

    # Enable firewall
    ufw --force enable

    log "$GREEN" "Firewall configured"
    ufw status verbose
}

# ==========================================
# Configure Fail2ban
# ==========================================
configure_fail2ban() {
    log "$BLUE" "Configuring Fail2ban..."

    # Create jail.local
    cat > /etc/fail2ban/jail.local << EOF
[DEFAULT]
bantime = 3600
findtime = 600
maxretry = 5
ignoreip = 127.0.0.1/8

[sshd]
enabled = true
port = ssh
filter = sshd
logpath = /var/log/auth.log
maxretry = 3
bantime = 7200
EOF

    # Enable and start fail2ban
    systemctl enable fail2ban
    systemctl restart fail2ban

    log "$GREEN" "Fail2ban configured"
}

# ==========================================
# Create Swap File (for low-RAM VPS)
# ==========================================
create_swap() {
    if swapon --show | grep -q "swapfile"; then
        log "$YELLOW" "Swap file already exists"
        return
    fi

    log "$BLUE" "Creating swap file (2GB)..."

    # Create swap file
    fallocate -l 2G /swapfile
    chmod 600 /swapfile
    mkswap /swapfile
    swapon /swapfile

    # Make permanent
    echo '/swapfile none swap sw 0 0' >> /etc/fstab

    # Optimize swap usage
    sysctl vm.swappiness=10
    sysctl vm.vfs_cache_pressure=50

    # Persist sysctl settings
    cat >> /etc/sysctl.conf << EOF

# Swap optimization
vm.swappiness=10
vm.vfs_cache_pressure=50
EOF

    log "$GREEN" "Swap file created"
}

# ==========================================
# Configure System Limits
# ==========================================
configure_limits() {
    log "$BLUE" "Configuring system limits..."

    cat >> /etc/security/limits.conf << EOF

# SmartBiz limits
* soft nofile 65535
* hard nofile 65535
root soft nofile 65535
root hard nofile 65535
EOF

    log "$GREEN" "System limits configured"
}

# ==========================================
# Create Application User
# ==========================================
create_app_user() {
    if id "smartbiz" &>/dev/null; then
        log "$YELLOW" "User 'smartbiz' already exists"
        return
    fi

    log "$BLUE" "Creating application user..."

    useradd -m -s /bin/bash smartbiz
    usermod -aG docker smartbiz

    # Create application directory
    mkdir -p /opt/smartbiz
    chown smartbiz:smartbiz /opt/smartbiz

    log "$GREEN" "Application user created"
}

# ==========================================
# Install Optional Monitoring Tools
# ==========================================
install_monitoring() {
    log "$BLUE" "Installing monitoring tools..."

    # Install node exporter (optional)
    # wget https://github.com/prometheus/node_exporter/releases/download/v1.7.0/node_exporter-1.7.0.linux-amd64.tar.gz
    # tar xzf node_exporter-1.7.0.linux-amd64.tar.gz
    # mv node_exporter-1.7.0.linux-amd64/node_exporter /usr/local/bin/

    log "$YELLOW" "Monitoring tools skipped (use Docker-based monitoring)"
}

# ==========================================
# Main Execution
# ==========================================
main() {
    log "$BLUE" "=========================================="
    log "$BLUE" "SmartBiz v2 VPS Setup"
    log "$BLUE" "=========================================="

    # Check if running as root
    if [[ $EUID -ne 0 ]]; then
        log "$RED" "This script must be run as root"
        exit 1
    fi

    system_update
    install_docker
    configure_firewall
    configure_fail2ban
    create_swap
    configure_limits
    create_app_user

    log "$GREEN" "=========================================="
    log "$GREEN" "VPS Setup Complete!"
    log "$GREEN" "=========================================="

    echo ""
    log "$YELLOW" "Next steps:"
    log "$WHITE" "1. Logout and login again (for docker group)"
    log "$WHITE" "2. Clone the repository: git clone <repo> /opt/smartbiz"
    log "$WHITE" "3. Copy .env.example to .env and configure"
    log "$WHITE" "4. Create secrets: ./infrastructure/scripts/generate-secrets.sh"
    log "$WHITE" "5. Deploy: ./infrastructure/scripts/deploy.sh"
}

# Run main
main "$@"
