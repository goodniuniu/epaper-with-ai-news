#!/bin/bash
# AI News E-paper Display - Manual Run Script
# Run the AI news display update manually once

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Project directory
PROJECT_DIR="/home/admin/Github/epaper-with-ai-news"
cd "$PROJECT_DIR"

echo -e "${BLUE}=== AI News E-paper Display - Manual Run ===${NC}"
echo -e "${BLUE}Project directory: $PROJECT_DIR${NC}"
echo

# Check if running as correct user
if [ "$(whoami)" != "admin" ]; then
    echo -e "${YELLOW}Warning: Not running as 'admin' user${NC}"
fi

# Check if config file exists
if [ ! -f "config.yml" ]; then
    echo -e "${RED}Error: config.yml not found${NC}"
    echo "Please ensure the configuration file exists in $PROJECT_DIR"
    exit 1
fi

echo -e "${GREEN}✓ Configuration file found${NC}"

# Check if Python dependencies are installed
echo -e "${BLUE}Checking Python dependencies...${NC}"
if ! python3 -c "import yaml, feedparser, requests, PIL" 2>/dev/null; then
    echo -e "${YELLOW}Warning: Some Python dependencies may be missing${NC}"
    echo "Install them with: pip install -r requirements.txt"
fi

# Check for hardware conflicts
echo -e "${BLUE}Checking for hardware conflicts...${NC}"
if systemctl is-active --quiet weather-poetry-display.service 2>/dev/null; then
    echo -e "${YELLOW}Warning: Weather/poetry display service is active${NC}"
    echo -e "${YELLOW}This may cause conflicts with the e-paper display${NC}"
    read -p "Do you want to stop the weather/poetry service? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo -e "${BLUE}Stopping weather/poetry display service...${NC}"
        sudo systemctl stop weather-poetry-display.service
        echo -e "${GREEN}✓ Weather/poetry service stopped${NC}"
    fi
fi

# Run the application
echo -e "${BLUE}Running AI news display update...${NC}"
echo

# Set up environment
export PYTHONPATH="/home/admin/e-Paper/RaspberryPi_JetsonNano/python/lib:$PYTHONPATH"

# Run the main application
if python3 src/main.py --debug "$@"; then
    echo
    echo -e "${GREEN}✓ AI news display update completed successfully${NC}"
else
    echo
    echo -e "${RED}✗ AI news display update failed${NC}"
    echo -e "${YELLOW}Check the logs for more information:${NC}"
    echo "  sudo journalctl -u ai-news-epaper -f"
    echo "  tail -f /var/log/ai-news-epaper.log"
    exit 1
fi

echo
echo -e "${BLUE}=== To enable automatic updates ===${NC}"
echo "Install the systemd service:"
echo "  sudo ./scripts/install.sh"
echo
echo "Start the timer:"
echo "  sudo systemctl start ai-news-epaper.timer"
echo
echo "Enable on boot:"
echo "  sudo systemctl enable ai-news-epaper.timer"
echo
echo -e "${BLUE}=== Useful commands ===${NC}"
echo "Check service status:"
echo "  sudo systemctl status ai-news-epaper.timer"
echo "  sudo systemctl status ai-news-epaper.service"
echo
echo "View logs:"
echo "  sudo journalctl -u ai-news-epaper -f"
echo "  tail -f /var/log/ai-news-epaper.log"
echo
echo "Test configuration:"
echo "  python3 src/main.py --test"
echo
echo "Dry run (no display):"
echo "  python3 src/main.py --dry-run"
echo
echo "Console only:"
echo "  python3 src/main.py --console"