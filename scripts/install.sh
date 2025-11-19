#!/bin/bash
# AI News E-paper Display - Installation Script
# Install dependencies, create systemd services, and set up the application

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Project directory
PROJECT_DIR="/home/admin/Github/epaper-with-ai-news"
INSTALL_DIR="$PROJECT_DIR"
SERVICE_NAME="ai-news-epaper"

echo -e "${BLUE}=== AI News E-paper Display - Installation ===${NC}"
echo -e "${BLUE}Project directory: $PROJECT_DIR${NC}"
echo

# Check if running as root for system operations
if [[ $EUID -eq 0 ]]; then
   echo -e "${RED}Error: This script should not be run as root${NC}"
   echo "Run as regular user. sudo will be used when needed."
   exit 1
fi

# Function to ask yes/no question
ask_yes_no() {
    local prompt="$1"
    local default="${2:-N}"
    local reply

    if [[ "$default" == "Y" ]]; then
        prompt="$prompt [Y/n]: "
    else
        prompt="$prompt [y/N]: "
    fi

    read -p "$prompt" -n 1 -r
    echo

    if [[ $REPLY =~ ^[Yy]$ ]] || ( [[ $REPLY == "" ]] && [[ "$default" == "Y" ]] ); then
        return 0
    else
        return 1
    fi
}

# Check project directory
if [ ! -d "$PROJECT_DIR" ]; then
    echo -e "${RED}Error: Project directory not found: $PROJECT_DIR${NC}"
    exit 1
fi

cd "$PROJECT_DIR"
echo -e "${GREEN}✓ Changed to project directory${NC}"

# Check configuration file
if [ ! -f "config.yml" ]; then
    echo -e "${RED}Error: config.yml not found${NC}"
    echo "Please ensure the configuration file exists before continuing."
    exit 1
fi
echo -e "${GREEN}✓ Configuration file found${NC}"

# Check Python version
echo -e "${BLUE}Checking Python installation...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: Python 3 is not installed${NC}"
    exit 1
fi

PYTHON_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
echo -e "${GREEN}✓ Python $PYTHON_VERSION found${NC}"

# Check if pip is available
if ! command -v pip3 &> /dev/null; then
    echo -e "${YELLOW}Warning: pip3 not found, attempting to install...${NC}"
    sudo apt update && sudo apt install -y python3-pip
fi

# Install Python dependencies
echo -e "${BLUE}Installing Python dependencies...${NC}"
if [ -f "requirements.txt" ]; then
    pip3 install -r requirements.txt
    echo -e "${GREEN}✓ Python dependencies installed${NC}"
else
    echo -e "${YELLOW}Warning: requirements.txt not found${NC}"
fi

# Check system dependencies
echo -e "${BLUE}Checking system dependencies...${NC}"
missing_packages=()

# Check for required system packages
for package in python3-yaml python3-pil python3-requests; do
    if ! dpkg -l | grep -q "$package"; then
        missing_packages+=("$package")
    fi
done

if [ ${#missing_packages[@]} -gt 0 ]; then
    echo -e "${YELLOW}Installing missing system packages: ${missing_packages[*]}${NC}"
    sudo apt update
    sudo apt install -y "${missing_packages[@]}"
    echo -e "${GREEN}✓ System packages installed${NC}"
else
    echo -e "${GREEN}✓ All system packages found${NC}"
fi

# Create log directory
echo -e "${BLUE}Setting up logging...${NC}"
LOG_DIR="/var/log"
if [ ! -d "$LOG_DIR" ]; then
    echo -e "${YELLOW}Log directory $LOG_DIR does not exist${NC}"
fi

# Test the application
echo -e "${BLUE}Testing application configuration...${NC}"
export PYTHONPATH="/home/admin/e-Paper/RaspberryPi_JetsonNano/python/lib:$PYTHONPATH"

if python3 src/main.py --test; then
    echo -e "${GREEN}✓ Application tests passed${NC}"
else
    echo -e "${RED}✗ Application tests failed${NC}"
    echo "Please fix configuration issues before continuing."
    if ! ask_yes_no "Continue with installation anyway?"; then
        exit 1
    fi
fi

# Install systemd service
echo -e "${BLUE}Installing systemd service...${NC}"

# Copy service files
sudo cp scripts/${SERVICE_NAME}.service /etc/systemd/system/
sudo cp scripts/${SERVICE_NAME}.timer /etc/systemd/system/

echo -e "${GREEN}✓ Service files copied${NC}"

# Reload systemd
sudo systemctl daemon-reload
echo -e "${GREEN}✓ Systemd reloaded${NC}"

# Check for existing services
echo -e "${BLUE}Checking for existing e-paper services...${NC}"

if systemctl list-unit-files | grep -q "weather-poetry-display.service"; then
    echo -e "${YELLOW}Warning: Weather/poetry display service found${NC}"
    echo -e "${YELLOW}This may conflict with the AI news display service${NC}"

    if ask_yes_no "Stop and disable the weather/poetry service?"; then
        sudo systemctl stop weather-poetry-display.service 2>/dev/null || true
        sudo systemctl disable weather-poetry-display.service 2>/dev/null || true
        echo -e "${GREEN}✓ Weather/poetry service stopped and disabled${NC}"
    fi
fi

# Enable and start the timer
echo -e "${BLUE}Enabling and starting timer...${NC}"

sudo systemctl enable ${SERVICE_NAME}.timer
sudo systemctl start ${SERVICE_NAME}.timer

echo -e "${GREEN}✓ Timer enabled and started${NC}"

# Check timer status
if systemctl is-active --quiet ${SERVICE_NAME}.timer; then
    echo -e "${GREEN}✓ Timer is active${NC}"
else
    echo -e "${RED}✗ Timer failed to start${NC}"
fi

# Show status
echo
echo -e "${BLUE}=== Service Status ===${NC}"
echo "Timer:"
sudo systemctl status ${SERVICE_NAME}.timer --no-pager -l
echo
echo "Service:"
sudo systemctl status ${SERVICE_NAME}.service --no-pager -l

# Show next run time
echo
echo -e "${BLUE}=== Next Scheduled Run ===${NC}"
next_run=$(systemctl list-timers ${SERVICE_NAME}.timer --no-pager | tail -n 1 | awk '{print $1, $2, $3, $4}')
if [ -n "$next_run" ]; then
    echo "Next run: $next_run"
else
    echo "Timer information not available"
fi

# Installation complete
echo
echo -e "${GREEN}=== Installation Complete ===${NC}"
echo
echo -e "${BLUE}The AI news display service is now installed and will run automatically.${NC}"
echo
echo -e "${BLUE}Useful commands:${NC}"
echo "  Check status:           sudo systemctl status ${SERVICE_NAME}.timer"
echo "  View logs:              sudo journalctl -u ${SERVICE_NAME} -f"
echo "  Run manually:           ./scripts/run-once.sh"
echo "  Test configuration:     python3 src/main.py --test"
echo "  Stop service:           sudo systemctl stop ${SERVICE_NAME}.timer"
echo "  Start service:          sudo systemctl start ${SERVICE_NAME}.timer"
echo
echo -e "${BLUE}Log file location:${NC}"
echo "  /var/log/ai-news-epaper.log"
echo
echo -e "${YELLOW}Note: The first automatic run will occur in 5 minutes, then every 60 minutes.${NC}"
echo -e "${YELLOW}You can run it immediately with: ./scripts/run-once.sh${NC}"

# Ask if user wants to run it now
echo
if ask_yes_no "Run the display update now?" Y; then
    echo -e "${BLUE}Running display update now...${NC}"
    ./scripts/run-once.sh
fi

echo
echo -e "${GREEN}Installation completed successfully!${NC}"