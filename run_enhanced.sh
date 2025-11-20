#!/bin/bash

# Enhanced AI News E-paper Display Runner
# This script starts the enhanced version with all optimizations

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Project directory
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

echo -e "${BLUE}🚀 AI新闻电子纸显示系统 - 增强版本${NC}"
echo -e "${BLUE}===============================================${NC}"

# Check if running as root (required for GPIO access)
if [[ $EUID -ne 0 ]]; then
   echo -e "${RED}❌ 此脚本需要root权限来访问GPIO${NC}"
   echo -e "${YELLOW}请使用: sudo ./run_enhanced.sh${NC}"
   exit 1
fi

# Function to show help
show_help() {
    echo "用法: $0 [选项]"
    echo ""
    echo "选项:"
    echo "  --normal         运行标准版本 (main.py)"
    echo "  --enhanced       运行增强版本 (enhanced_main.py) [默认]"
    echo "  --test           运行增强功能测试"
    echo "  --health         显示健康仪表板"
    echo "  --status         显示系统状态"
    echo "  --debug          启用调试模式"
    echo "  --config FILE    指定配置文件"
    echo "  --help           显示此帮助信息"
    echo ""
    echo "示例:"
    echo "  $0 --enhanced --debug"
    echo "  $0 --test"
    echo "  $0 --health"
}

# Parse command line arguments
MODE="enhanced"
DEBUG_MODE=false
CONFIG_FILE=""
ARGS=()

while [[ $# -gt 0 ]]; do
    case $1 in
        --normal)
            MODE="normal"
            shift
            ;;
        --enhanced)
            MODE="enhanced"
            shift
            ;;
        --test)
            MODE="test"
            shift
            ;;
        --health)
            MODE="health"
            shift
            ;;
        --status)
            MODE="status"
            shift
            ;;
        --debug)
            DEBUG_MODE=true
            shift
            ;;
        --config)
            CONFIG_FILE="$2"
            shift 2
            ;;
        --help)
            show_help
            exit 0
            ;;
        *)
            echo -e "${RED}❌ 未知选项: $1${NC}"
            show_help
            exit 1
            ;;
    esac
done

# Build arguments
if [[ "$DEBUG_MODE" == true ]]; then
    ARGS+=(--debug)
fi

if [[ -n "$CONFIG_FILE" ]]; then
    ARGS+=(--config "$CONFIG_FILE")
fi

# Check dependencies
echo -e "${YELLOW}🔍 检查依赖...${NC}"

# Check Python modules
python3 -c "import aiohttp, psutil, qrcode" 2>/dev/null || {
    echo -e "${RED}❌ 缺少依赖模块${NC}"
    echo -e "${YELLOW}请安装: pip install aiohttp psutil qrcode[pil]${NC}"
    exit 1
}

# Check configuration
if [[ ! -f "config.yml" ]]; then
    echo -e "${RED}❌ 配置文件 config.yml 不存在${NC}"
    exit 1
fi

# Check AI service configuration
if [[ ! -f "config/ai_services.json" ]]; then
    echo -e "${YELLOW}⚠️  AI服务配置文件不存在，将创建默认配置${NC}"
    mkdir -p config
    cat > config/ai_services.json << 'EOF'
{
  "openai": {
    "enabled": false,
    "api_key": "your-openai-api-key-here",
    "model": "gpt-3.5-turbo",
    "max_tokens": 500,
    "temperature": 0.3
  },
  "claude": {
    "enabled": false,
    "api_key": "your-claude-api-key-here",
    "model": "claude-3-haiku-20240307",
    "max_tokens": 500,
    "temperature": 0.3
  },
  "local_llm": {
    "enabled": false,
    "api_url": "http://localhost:11434/api/generate",
    "model": "qwen:7b",
    "max_tokens": 500,
    "temperature": 0.3
  }
}
EOF
fi

# Create data directories
mkdir -p data/cache/{l2,l3}
mkdir -p data/ai_cache
mkdir -p data/async_cache
mkdir -p debug_images

# Execute based on mode
case $MODE in
    "normal")
        echo -e "${GREEN}🔄 启动标准版本...${NC}"
        cd src
        python3 main.py "${ARGS[@]}"
        ;;
    "enhanced")
        echo -e "${GREEN}🚀 启动增强版本...${NC}"
        cd src
        python3 enhanced_main.py "${ARGS[@]}"
        ;;
    "test")
        echo -e "${GREEN}🧪 运行增强功能测试...${NC}"
        python3 test_enhancements.py
        ;;
    "health")
        echo -e "${GREEN}🏥 显示健康仪表板...${NC}"
        cd src
        python3 enhanced_main.py --health-dashboard "${ARGS[@]}"
        ;;
    "status")
        echo -e "${GREEN}📊 显示系统状态...${NC}"
        cd src
        python3 enhanced_main.py --status "${ARGS[@]}"
        ;;
esac

echo -e "${GREEN}✅ 程序执行完成${NC}"