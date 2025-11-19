# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Raspberry Pi e-paper display system that shows AI-powered news summaries and real-time information on a 3.52-inch Waveshare e-paper display. The project extends the existing weather/poetry display framework to integrate AI news processing and summarization capabilities.

## Quick Start Commands

### Main Application
```bash
# Easy runner script (recommended)
./run_display.sh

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
```

## Architecture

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
- **`config.ini`** - Contains API keys and settings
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