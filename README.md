# E-paper AI News Display System

A Raspberry Pi e-paper display system that shows AI-powered news summaries from multiple RSS sources.

![Python Version](https://img.shields.io/badge/python-3.8+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

## Features

✅ **AI News Aggregation** - Fetches from multiple RSS sources (Wired AI, AI Weekly, etc.)
✅ **Smart Display Layout** - Optimized for 3.52-inch e-paper screen (240x360 pixels)
✅ **Automatic Updates** - Configurable refresh intervals via systemd timer
✅ **Error Resilience** - Graceful handling of network failures and source errors
✅ **Hardware Reuse** - Leverages existing e-paper driver infrastructure
✅ **Configuration-Driven** - All settings customizable via config.yml

## Quick Start

### Prerequisites

- Raspberry Pi with existing e-paper display setup
- Python 3.8+ installed
- Internet connection for RSS feeds

### Installation

```bash
# Clone and setup
cd /home/admin/Github/epaper-with-ai-news

# Install dependencies
pip install -r requirements.txt

# Configure RSS sources (edit config.yml)
nano config.yml

# Install systemd service
./scripts/install.sh

# Start the service
sudo systemctl start ai-news-epaper.timer
```

### Manual Testing

```bash
# Run once for testing
./scripts/run-once.sh

# Check logs
tail -f /var/log/ai-news-epaper.log
```

## Project Structure

```
epaper-with-ai-news/
├── src/                     # Main source code
│   ├── config.py           # Configuration management
│   ├── rss_sources.py      # RSS feed fetching and parsing
│   ├── news_model.py       # Article data structures
│   ├── layout.py           # Text layout engine
│   ├── render.py           # PIL image rendering
│   ├── epaper_driver.py    # E-paper display wrapper
│   └── main.py             # Main application
├── scripts/                # Management scripts
│   ├── install.sh          # Installation script
│   ├── run-once.sh         # Manual execution
│   ├── ai-news-epaper.service
│   └── ai-news-epaper.timer
├── config.yml              # Main configuration
└── requirements.txt        # Python dependencies
```

## Configuration

The system is configured through `config.yml`:

```yaml
display:
  width: 240
  height: 360
  font_size_title: 24
  font_size_headline: 18

feeds:
  - name: "Wired AI"
    url: "https://www.wired.com/feed/tag/ai/latest/rss"
    enabled: true
  - name: "AI Weekly"
    url: "https://aiweekly.co/rss"
    enabled: true

refresh:
  interval_minutes: 60
  max_articles: 6
```

## Data Sources

Default RSS sources include:
- **Wired AI** - Latest AI technology news
- **AI Weekly** - Curated AI articles and tools
- **AI Blog News** - Artificial Intelligence blog updates

## Hardware Compatibility

- **Display**: 3.52-inch Waveshare e-paper (240x360 pixels)
- **Platform**: Raspberry Pi 3B+ or newer
- **Dependencies**: Reuses existing e-paper library infrastructure

## Troubleshooting

### Common Issues

1. **Display not updating**:
   ```bash
   sudo systemctl status ai-news-epaper.service
   tail -f /var/log/ai-news-epaper.log
   ```

2. **RSS feed errors**:
   - Check network connectivity
   - Verify RSS URLs in config.yml
   - Review logs for parsing errors

3. **Hardware conflicts**:
   - Stop existing weather/poetry service: `sudo systemctl stop weather-poetry-display.service`
   - Ensure only one e-paper service runs at a time

## License

MIT License - see LICENSE file for details.

---

**Note**: This project reuses e-paper drivers from the existing weather/poetry display system.