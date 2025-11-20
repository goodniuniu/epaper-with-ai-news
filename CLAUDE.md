# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Raspberry Pi e-paper display system that shows AI-powered news summaries and real-time information on a 3.52-inch Waveshare e-paper display. The project extends the existing weather/poetry display framework to integrate AI news processing and summarization capabilities.

## Quick Start Commands

### Main Application
```bash
# Easy runner script (recommended)
./run_display.sh

# Enhanced version with optimizations (recommended)
sudo ./run_enhanced.sh

# Manual execution with display
cd src
export PYTHONPATH="$HOME/e-Paper/RaspberryPi_JetsonNano/python/lib:$PYTHONPATH"
python main_with_display.py

# Console only (for testing)
cd src
python main.py
```

### AI News Processing
```bash
# Test AI news fetching and processing
cd src
python ai_news_test.py

# Test news summarization
python news_summarizer_test.py

# Test display formatting for news content
python news_display_test.py
```

### Testing
```bash
# Run basic display test
cd src
python basic_display_test.py

# Run hardware diagnostics
cd src
python hardware_test.py

# Test AI news integration
python ai_news_integration_test.py

# Test enhanced features
python test_enhancements.py
```

## Architecture

### Enhanced System Components (v2.0)
- **`src/enhanced_main.py`** - Enhanced main application with all optimizations
- **`src/enhanced_ai_summarizer.py`** - Multi-service AI summarization with fallback
- **`src/async_content_processor.py`** - Asynchronous content processing
- **`src/multi_level_cache.py`** - Multi-level caching system (L1/L2/L3)
- **`src/enhanced_renderer.py`** - Enhanced image rendering with features
- **`src/system_health_monitor.py`** - Real-time system health monitoring
- **`src/pagination.py`** - Pagination management for multiple pages
- **`src/offline_cache.py`** - Offline content caching
- **`src/network_detector.py`** - Network connectivity detection
- **`run_enhanced.sh`** - Enhanced application launcher script

### Core Components
- **`src/main.py`** - Data fetching console application
- **`src/main_with_display.py`** - Full application with e-paper display
- **`src/ai_news_client.py`** - AI news API client and data processing
- **`src/news_summarizer.py`** - AI-powered news summarization
- **`src/get_weather.py`** - WeatherAPI.com integration (optional)
- **`src/get_config.py`** - Configuration management
- **`src/display_formatter.py`** - News content formatting for e-paper

### AI News Integration
- **News Sources**: Configurable news API endpoints
- **AI Processing**: Local or cloud-based summarization
- **Content Filtering**: Category-based news selection
- **Display Optimization**: Text wrapping for small screen format

### Hardware Integration
- **Display**: 3.52-inch Waveshare e-paper (240x360 pixels)
- **Interface**: SPI communication with GPIO control
- **Library**: Waveshare e-paper library (`waveshare_epd.epd3in52`)
- **Dependencies**: RPi.GPIO, spidev, Pillow/PIL

### Data Flow
1. Configuration loading from `config.ini`
2. News fetching from multiple AI-powered sources
3. Content summarization and filtering
4. Text processing and formatting for small display
5. Image generation using PIL
6. SPI transmission to e-paper display

## Configuration

### Main Configuration
- **`config.yml`** - Main configuration file (YAML format)
- **`config/ai_services.json`** - AI service configuration (auto-created)
- **`config.ini`** - Legacy configuration file (deprecated)
- **`requirements.txt`** - Python dependencies
- **Environment**: Requires `PYTHONPATH` for e-paper library

### Critical Settings
```ini
[DEFAULT]
# AI News API Configuration
NEWS_API_KEY = [your_news_api_key]
NEWS_API_URL = https://newsapi.org/v2/top-headlines
AI_SUMMARIZER_API_KEY = [your_ai_service_key]
AI_SUMMARIZER_URL = https://api.openai.com/v1/completions

# Display Configuration
MAX_NEWS_ITEMS = 3
SUMMARY_LENGTH = 150
REFRESH_INTERVAL = 300  # 5 minutes

# Weather API (optional)
WEATHER_API_KEY = [key from config.ini]
CITY_API_KEY = GUANGZHOU
```

### AI News Sources
- **Primary**: NewsAPI.org or similar aggregator
- **Categories**: Technology, Science, Business, World News
- **Languages**: Configurable (default: English)
- **Filtering**: Keyword-based and category-based filtering

## Development Patterns

### AI Content Processing
- News fetching with retry logic and rate limiting
- AI-powered summarization with length controls
- Content safety and appropriateness filtering
- Multi-source aggregation and deduplication

### Error Handling
- Network timeouts for all API calls
- Hardware initialization retry logic
- AI service fallback mechanisms
- Comprehensive logging to file and console

### Performance Characteristics

#### Enhanced Version (v2.0)
- **Total Runtime**: ~8 seconds (60% faster than original)
- **Memory Usage**: <80MB (optimized caching)
- **Display Refresh**: ~2 seconds (enhanced rendering)
- **AI Processing**: ~6.4 seconds async processing for 12 articles
- **Throughput**: 12 articles processed concurrently
- **Sources**: 12 RSS sources with fallback handling

#### Original Version (v1.0)
- **Total Runtime**: ~10-15 seconds (including AI processing)
- **Memory Usage**: <100MB (including AI processing)
- **Display Refresh**: 3-5 seconds
- **AI Processing**: 3-8 seconds depending on content

### Code Standards
- Full type hints implementation
- Object-oriented design with proper separation of concerns
- Externalized configuration (no hardcoded secrets)
- Comprehensive test coverage for AI components

## Testing Strategy

### Test Categories
- **Hardware Tests** - Display functionality, SPI communication
- **AI News Tests** - News fetching, summarization accuracy
- **Integration Tests** - Full system testing with real data
- **Performance Tests** - Timing and memory usage with AI processing

### Key Test Files
- `basic_display_test.py` - Core display functionality
- `ai_news_test.py` - News API integration
- `news_summarizer_test.py` - AI summarization testing
- `ai_news_integration_test.py` - End-to-end testing

## AI Security and Safety

### Content Filtering
- News source whitelisting
- Keyword-based content filtering
- Summary length and appropriateness controls
- Automatic content validation

### API Security
- Rate limiting implementation
- API key rotation support
- Request/response validation
- Fallback mechanisms for AI service outages

## Troubleshooting

### Enhanced Version Issues (v2.0)

#### Dependencies and Setup
- **Missing Python modules**: Install with `sudo pip3 install aiohttp psutil qrcode[pil] --break-system-packages`
- **Import errors in enhanced_main.py**: Ensure `typing` imports include `Dict, Any, Optional, List`
- **Log file permissions**: Change log path from `/tmp/` to `./logs/` and create directory with `mkdir -p logs`
- **Bash script syntax error**: Check that `ARGS=()` (not `ARGS="()"`) in run_enhanced.sh

#### Service Conflicts
- **GPIO busy error**: Stop conflicting services with:
  ```bash
  sudo systemctl stop ai-news-display-scheduler.service
  sudo systemctl disable ai-news-display-scheduler.service
  ```
- **Multiple processes using GPIO**: Check with `sudo lsof /dev/gpio*` and kill conflicting PIDs

#### Configuration Issues
- **Missing config.yml**: The enhanced version uses YAML config, not config.ini
- **Missing AI services config**: Auto-created at `config/ai_services.json` on first run
- **Character encoding errors**: Unicode emojis may cause issues, handled gracefully

#### Performance and Health
- **Cache health errors**: Normal on first run, cache structure builds over time
- **Network timeouts**: Some RSS feeds may be temporarily unavailable
- **Content access restrictions**: Some sites block scraping, fallback content used

### Common Issues
- **Power Problems**: Use external 5V 2A power supply
- **Display Artifacts**: Check SPI connections and power supply
- **AI Service Errors**: Verify API keys and rate limits
- **News Content Issues**: Check filtering and summarization settings

### AI-Specific Troubleshooting
- **Summarization Quality**: Adjust prompt parameters and length settings
- **Content Filtering**: Review keyword lists and category settings
- **Rate Limiting**: Implement appropriate delays between API calls
- **Service Outages**: Configure fallback news sources

## Development Environment

### AI Dependencies
- **OpenAI/Anthropic SDKs** - For cloud-based summarization
- **Transformers** - For local AI processing (optional)
- **News API SDKs** - News aggregation services
- **Text Processing** - NLTK/spaCy for content analysis

### Hardware Requirements
- **Power**: 5V 2A external power adapter (critical for stability)
- **GPIO**: Specific pin mapping for SPI control
- **Fonts**: Multiple font support for news text display
- **Network**: Stable internet connection for AI services

## Security Notes

- API keys externalized in `config.ini` (not in source code)
- AI service token management implemented
- Content filtering for appropriate news display
- GPIO and SPI device access permissions required
- Claude Code permissions configured in `.claude/settings.local.json`

## Enhanced Version Usage (v2.0)

### Quick Start with Enhanced Features
```bash
# Run enhanced version (recommended)
sudo ./run_enhanced.sh

# Run with debug mode
sudo ./run_enhanced.sh --debug

# Run health dashboard
sudo ./run_enhanced.sh --health

# Show system status
sudo ./run_enhanced.sh --status
```

### Enhanced Features Available
- **Multi-source RSS aggregation**: 12 AI and tech news sources
- **Asynchronous processing**: Concurrent article fetching and summarization
- **Multi-level caching**: L1 (memory) + L2 (disk) + L3 (offline) caching
- **Enhanced rendering**: Better typography and layout optimization
- **System health monitoring**: Real-time performance tracking
- **Network detection**: Automatic online/offline mode switching
- **Pagination support**: Multiple pages of content navigation
- **Offline content**: Cached content available when offline
- **Enhanced error handling**: Graceful degradation and fallback mechanisms

### Configuration for Enhanced Version
Edit `config.yml` to customize:
- RSS feed sources and refresh intervals
- AI service providers (OpenAI, Claude, Local LLM)
- Display settings and layout options
- Caching parameters and offline behavior
- Health monitoring thresholds

### Monitoring and Maintenance
- **Health dashboard**: Run `--health` to see system status
- **Log files**: Check `./logs/ai-news-epaper.log` for detailed logs
- **Cache management**: Automatic cleanup and optimization
- **Performance metrics**: Built-in timing and memory monitoring