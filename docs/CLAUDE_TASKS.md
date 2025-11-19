# Claude Code Task Guide

This document provides specific guidance for Claude Code when working with the AI News E-paper Display project.

## Project Context

This is a Python-based Raspberry Pi application that displays AI news from RSS feeds on an e-paper display. The project reuses existing e-paper driver infrastructure from a weather/poetry display system.

## Common Claude Code Tasks

### 1. Configuration Management

**When asked to modify configuration:**
- Always validate changes against the schema in `src/config.py`
- Test configuration with `python3 src/main.py --test`
- Consider hardware constraints when changing display settings

**Example task:** "Add a new RSS source"
```bash
# Edit config.yml to add new feed
# Test the new feed
python3 src/main.py --test

# Test with dry run
python3 src/main.py --dry-run
```

### 2. RSS Feed Management

**When working with RSS sources:**
- Test feed accessibility before adding to configuration
- Handle feed parsing errors gracefully
- Consider feed update frequency and reliability

**Common commands:**
```bash
# Test all RSS feeds
python3 -c "
from src.config import Config
from src.rss_sources import RSSSourceManager
config = Config()
manager = RSSSourceManager(config)
results = manager.test_feeds()
for feed, success in results.items():
    print(f'{feed}: {'✓' if success else '✗'}')
"
```

### 3. Display Layout Issues

**When debugging layout problems:**
- Use `--dry-run` mode to generate debug images
- Check `debug_images/` directory for output
- Verify text wrapping with different content lengths

**Layout debugging:**
```bash
# Generate test layout
python3 src/main.py --dry-run --debug

# Check debug output
ls -la debug_images/
```

### 4. Hardware Integration

**When troubleshooting e-paper display:**
- Always check for hardware conflicts first
- Use manual script for testing
- Review system logs for hardware errors

**Hardware checks:**
```bash
# Check for conflicting services
sudo systemctl status weather-poetry-display.service

# Run manual test
./scripts/run-once.sh

# Check hardware access
ls -la /dev/gpiomem
```

### 5. Performance Optimization

**When optimizing performance:**
- Monitor RSS fetch times
- Check memory usage during operation
- Validate that resource limits are appropriate

**Performance monitoring:**
```bash
# Monitor resource usage
htop -p $(pgrep -f "python3 src/main.py")

# Check timing
time python3 src/main.py --dry-run
```

### 6. Error Handling

**When investigating errors:**
- Check both systemd logs and application logs
- Look for network timeout issues
- Verify configuration validity

**Log analysis:**
```bash
# System logs
sudo journalctl -u ai-news-epaper -f

# Application logs
tail -f /var/log/ai-news-epaper.log

# Service status
sudo systemctl status ai-news-epaper.service
```

## Development Workflow

### 1. Making Changes
1. Understand the current architecture (read ARCHITECTURE.md)
2. Make changes to appropriate modules
3. Test configuration with `--test`
4. Test functionality with `--dry-run`
5. Test on hardware with manual run
6. Restart service if needed

### 2. Testing Changes
```bash
# Step 1: Configuration test
python3 src/main.py --test

# Step 2: Dry run test
python3 src/main.py --dry-run --debug

# Step 3: Console test
python3 src/main.py --console

# Step 4: Manual hardware test
./scripts/run-once.sh

# Step 5: Service restart (if needed)
sudo systemctl restart ai-news-epaper.timer
```

### 3. Debugging Workflow
1. Check service status
2. Review recent logs
3. Test individual components
4. Generate debug images
5. Validate configuration

## File Organization

### Core Files
- `src/main.py`: Main application entry point
- `src/config.py`: Configuration management
- `src/rss_sources.py`: RSS feed handling
- `src/news_model.py`: Data models
- `src/layout.py`: Text layout engine
- `src/render.py`: Image rendering
- `src/epaper_driver.py`: Hardware interface

### Configuration
- `config.yml`: Main configuration file
- `requirements.txt`: Python dependencies

### Scripts
- `scripts/install.sh`: Installation script
- `scripts/run-once.sh`: Manual execution script
- `scripts/ai-news-epaper.service`: Systemd service
- `scripts/ai-news-epaper.timer`: Systemd timer

## Common Pitfalls

### 1. Hardware Conflicts
- Always check for weather/poetry service
- Only one e-paper service can run at a time
- GPIO access requires proper permissions

### 2. Network Issues
- RSS feeds may be temporarily unavailable
- Check network connectivity
- Verify feed URLs are accessible

### 3. Font Issues
- Font files must exist on the system
- Check font path configuration
- Use fallback fonts for robustness

### 4. Display Issues
- Ensure proper initialization sequence
- Check display power supply
- Validate image format and dimensions

## Configuration Tips

### Display Settings
- `width/height`: Must match e-paper display (240x360)
- `font_file`: Use full paths to system fonts
- `margin`: Leave adequate space for text

### RSS Settings
- `enabled`: Set to false to temporarily disable feeds
- `max_items`: Limit per-source to prevent overwhelming
- `timeout`: Adjust for slow feeds

### Refresh Settings
- `interval_minutes`: Balance freshness and system load
- `lookback_hours`: Filter old articles
- `max_articles`: Limit for display space

## Service Management

### Useful Commands
```bash
# Check status
sudo systemctl status ai-news-epaper.timer
sudo systemctl status ai-news-epaper.service

# View logs
sudo journalctl -u ai-news-epaper -f
tail -f /var/log/ai-news-epaper.log

# Manual operations
sudo systemctl start ai-news-epaper.service
sudo systemctl stop ai-news-epaper.timer
sudo systemctl restart ai-news-epaper.timer

# Installation
./scripts/install.sh
```

### Timer Configuration
- Timer runs service every 60 minutes by default
- First run is 5 minutes after boot
- Configure via `config.yml` or systemd timer files

## Testing Strategies

### Unit Testing
- Test individual modules in isolation
- Validate configuration parsing
- Test RSS feed parsing with sample data

### Integration Testing
- Test complete workflow
- Verify hardware integration
- Check error handling paths

### System Testing
- Test service installation
- Verify timer functionality
- Check resource usage and limits

## Performance Considerations

### Optimization Targets
- RSS fetch time: <15 seconds total
- Image rendering: <3 seconds
- Display update: <5 seconds
- Memory usage: <100MB

### Bottlenecks
- Network latency for RSS feeds
- Image processing for text rendering
- Display refresh time

## Security Notes

### Network Security
- RSS feeds use HTTP/HTTPS
- Set appropriate timeouts
- Validate feed content

### System Security
- Runs as non-root user
- Limited file system access
- Resource constraints via systemd

### Hardware Security
- GPIO access validation
- Hardware conflict detection
- Service isolation