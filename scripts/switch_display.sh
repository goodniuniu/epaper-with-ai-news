#!/bin/bash
# E-paper Display Switch Manager
# Switch between weather/poetry display and AI news display

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}=== E-paper Display Switch Manager ===${NC}"

# Function to show current status
show_status() {
    echo -e "${BLUE}Current Status:${NC}"

    # Check weather/poetry service
    if systemctl is-active --quiet weather-poetry-display.service; then
        echo -e "  Weather/Poetry Service: ${GREEN}ACTIVE${NC}"
    else
        echo -e "  Weather/Poetry Service: ${YELLOW}INACTIVE${NC}"
    fi

    # Check AI news service
    if systemctl is-active --quiet ai-news-epaper.timer; then
        echo -e "  AI News Timer: ${GREEN}ACTIVE${NC}"
        next_run=$(systemctl list-timers ai-news-epaper --no-pager | tail -n 1 | awk '{print $1, $2, $3, $4}')
        echo -e "  Next AI News Update: ${next_run}"
    else
        echo -e "  AI News Timer: ${YELLOW}INACTIVE${NC}"
    fi

    echo
}

# Function to switch to weather/poetry
switch_to_weather() {
    echo -e "${BLUE}Switching to Weather/Poetry display...${NC}"

    # Stop AI news timer if running
    if systemctl is-active --quiet ai-news-epaper.timer; then
        echo -e "${YELLOW}Stopping AI news timer...${NC}"
        sudo systemctl stop ai-news-epaper.timer
    fi

    # Start weather/poetry service
    if ! systemctl is-active --quiet weather-poetry-display.service; then
        echo -e "${GREEN}Starting weather/poetry service...${NC}"
        sudo systemctl start weather-poetry-display.service

        # Wait a moment for service to start
        sleep 2

        if systemctl is-active --quiet weather-poetry-display.service; then
            echo -e "${GREEN}✓ Weather/Poetry display started successfully${NC}"
        else
            echo -e "${RED}✗ Failed to start weather/poetry service${NC}"
            return 1
        fi
    else
        echo -e "${YELLOW}Weather/Poetry service is already running${NC}"
    fi

    echo -e "${GREEN}✓ Switched to Weather/Poetry display${NC}"
}

# Function to switch to AI news
switch_to_ai_news() {
    echo -e "${BLUE}Switching to AI News display...${NC}"

    # Stop weather/poetry service if running
    if systemctl is-active --quiet weather-poetry-display.service; then
        echo -e "${YELLOW}Stopping weather/poetry service...${NC}"
        sudo systemctl stop weather-poetry-display.service
    fi

    # Start AI news timer
    if ! systemctl is-active --quiet ai-news-epaper.timer; then
        echo -e "${GREEN}Starting AI news timer...${NC}"
        sudo systemctl start ai-news-epaper.timer

        # Wait a moment for timer to start
        sleep 2

        if systemctl is-active --quiet ai-news-epaper.timer; then
            echo -e "${GREEN}✓ AI news timer started successfully${NC}"
        else
            echo -e "${RED}✗ Failed to start AI news timer${NC}"
            return 1
        fi
    else
        echo -e "${YELLOW}AI news timer is already running${NC}"
    fi

    # Run AI news update immediately
    echo -e "${BLUE}Running AI news update immediately...${NC}"
    cd /home/admin/Github/epaper-with-ai-news
    if ./scripts/run-once.sh; then
        echo -e "${GREEN}✓ AI news display updated successfully${NC}"
    else
        echo -e "${RED}✗ Failed to update AI news display${NC}"
        return 1
    fi

    echo -e "${GREEN}✓ Switched to AI News display${NC}"
}

# Function to stop all services
stop_all() {
    echo -e "${BLUE}Stopping all display services...${NC}"

    if systemctl is-active --quiet weather-poetry-display.service; then
        sudo systemctl stop weather-poetry-display.service
        echo -e "${YELLOW}✓ Weather/Poetry service stopped${NC}"
    fi

    if systemctl is-active --quiet ai-news-epaper.timer; then
        sudo systemctl stop ai-news-epaper.timer
        echo -e "${YELLOW}✓ AI news timer stopped${NC}"
    fi

    echo -e "${GREEN}✓ All services stopped${NC}"
}

# Function to install AI news service
install_ai_news() {
    echo -e "${BLUE}Installing AI news service...${NC}"

    cd /home/admin/Github/epaper-with-ai-news
    ./scripts/install.sh
}

# Function to show help
show_help() {
    echo -e "${BLUE}Usage: $0 [COMMAND]${NC}"
    echo
    echo -e "${BLUE}Commands:${NC}"
    echo "  status          Show current display status"
    echo "  weather         Switch to Weather/Poetry display"
    echo "  ai-news         Switch to AI News display"
    echo "  stop            Stop all display services"
    echo "  install         Install AI news service"
    echo "  help            Show this help message"
    echo
    echo -e "${BLUE}Examples:${NC}"
    echo "  $0 ai-news      # Switch to AI news (updates every 1 minute)"
    echo "  $0 weather      # Switch to weather/poetry"
    echo "  $0 status       # Show current status"
    echo
    echo -e "${BLUE}Quick Switch:${NC}"
    echo "  - To AI News:   $0 ai-news"
    echo "  - To Weather:   $0 weather"
    echo "  - Stop All:     $0 stop"
}

# Main logic
case "${1:-}" in
    "status")
        show_status
        ;;
    "weather")
        switch_to_weather
        show_status
        ;;
    "ai-news")
        switch_to_ai_news
        show_status
        ;;
    "stop")
        stop_all
        show_status
        ;;
    "install")
        install_ai_news
        ;;
    "help"|"--help"|"-h")
        show_help
        ;;
    "")
        show_help
        ;;
    *)
        echo -e "${RED}Unknown command: $1${NC}"
        echo
        show_help
        exit 1
        ;;
esac