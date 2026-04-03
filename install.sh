#!/bin/bash

# nexcon-emerge AI - One-Command Installer
# Supports: Ubuntu/Debian, Windows WSL, OVH VPS

set -e

echo "=========================================="
echo "  nexcon-emerge AI - Installation Script  "
echo "=========================================="

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo -e "${YELLOW}Note: Running without root. Some features may require sudo.${NC}"
fi

# Detect OS
if [ -f /etc/os-release ]; then
    . /etc/os-release
    OS=$NAME
else
    OS=$(uname -s)
fi

echo -e "${GREEN}Detected OS: $OS${NC}"

# Install Docker if not present
install_docker() {
    if ! command -v docker &> /dev/null; then
        echo -e "${YELLOW}Installing Docker...${NC}"
        curl -fsSL https://get.docker.com | sh
        sudo systemctl enable docker
        sudo systemctl start docker
        sudo usermod -aG docker $USER
        echo -e "${GREEN}Docker installed successfully!${NC}"
    else
        echo -e "${GREEN}Docker already installed.${NC}"
    fi
}

# Install Docker Compose if not present
install_docker_compose() {
    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        echo -e "${YELLOW}Installing Docker Compose...${NC}"
        sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
        sudo chmod +x /usr/local/bin/docker-compose
        echo -e "${GREEN}Docker Compose installed successfully!${NC}"
    else
        echo -e "${GREEN}Docker Compose already installed.${NC}"
    fi
}

# Create environment file
create_env() {
    if [ ! -f .env ]; then
        echo -e "${YELLOW}Creating .env file...${NC}"
        cat > .env << EOF
# nexcon-emerge AI Configuration
JWT_SECRET=$(openssl rand -hex 32)
ADMIN_EMAIL=admin@nexcon.ai
ADMIN_PASSWORD=admin123
EMERGENT_LLM_KEY=
GITHUB_CLIENT_ID=
GITHUB_CLIENT_SECRET=
STRIPE_SECRET_KEY=
EOF
        echo -e "${GREEN}.env file created. Edit it to add your API keys.${NC}"
    else
        echo -e "${GREEN}.env file already exists.${NC}"
    fi
}

# Main installation
main() {
    echo ""
    echo "Step 1: Installing Docker..."
    install_docker

    echo ""
    echo "Step 2: Installing Docker Compose..."
    install_docker_compose

    echo ""
    echo "Step 3: Creating environment file..."
    create_env

    echo ""
    echo "Step 4: Starting services..."
    docker-compose up -d --build

    echo ""
    echo "=========================================="
    echo -e "${GREEN}Installation Complete!${NC}"
    echo "=========================================="
    echo ""
    echo "Your nexcon-emerge AI is now running at:"
    echo -e "  Frontend: ${GREEN}http://localhost:3000${NC}"
    echo -e "  Backend:  ${GREEN}http://localhost:8001${NC}"
    echo ""
    echo "Default login:"
    echo "  Email: admin@nexcon.ai"
    echo "  Password: admin123"
    echo ""
    echo "To add your LLM API key, edit the .env file and restart:"
    echo "  nano .env"
    echo "  docker-compose restart"
    echo ""
    echo "To view logs:"
    echo "  docker-compose logs -f"
    echo ""
    echo "To stop:"
    echo "  docker-compose down"
    echo ""
}

# Run main function
main
