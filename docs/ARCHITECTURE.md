# AI News E-paper Display - Architecture Documentation

## Overview

The AI News E-paper Display system is a Python application that fetches AI-related news from multiple RSS sources, processes the content, and displays it on a Raspberry Pi e-paper display. The system is designed to be modular, configurable, and maintainable.

## System Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   RSS Sources   │───▶│ RSS Source Mgr  │───▶│ Article Models  │
│ (Wired, AI etc) │    │ (fetch/parse)   │    │ (data classes)  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                                        │
┌─────────────────┐    ┌─────────────────┐             │
│   E-paper       │◀───│  Image Renderer │◀────────────┘
│   Display       │    │  (PIL Engine)   │
│   (Hardware)    │    │                 │
└─────────────────┘    └─────────────────┘
                                ▲
                                │
                       ┌─────────────────┐
                       │  Layout Engine  │
                       │ (text wrap/pos) │
                       └─────────────────┘
                                ▲
                                │
┌─────────────────┐    ┌─────────────────┐
│   Config Mgr    │───▶│   Main App      │
│  (YAML config)  │    │ (orchestration) │
└─────────────────┘    └─────────────────┘
```

## Core Components

### 1. Configuration System (`config.py`)
**Purpose**: Centralized configuration management from YAML files.

**Key Features**:
- Type-safe configuration objects
- Validation of configuration values
- Environment-specific settings
- Logging configuration

**Key Classes**:
- `Config`: Main configuration manager
- `DisplayConfig`, `FeedConfig`, `RefreshConfig`: Typed configuration sections

### 2. Data Models (`news_model.py`)
**Purpose**: Define data structures for news articles and collections.

**Key Features**:
- Type-safe article representation
- Article deduplication and sorting
- Age-based filtering
- Collection operations

**Key Classes**:
- `Article`: Single news article with metadata
- `ArticleCollection`: Collection with filtering and sorting operations

### 3. RSS Source Management (`rss_sources.py`)
**Purpose**: Fetch and parse RSS feeds from multiple sources.

**Key Features**:
- Multi-source RSS aggregation
- Error handling and retry logic
- Article deduplication
- Time-based filtering

**Key Classes**:
- `RSSFeedParser`: Individual RSS feed processing
- `RSSSourceManager`: Manages multiple feeds and aggregation

### 4. Layout Engine (`layout.py`)
**Purpose**: Handle text positioning, wrapping, and layout for the e-paper display.

**Key Features**:
- Responsive text wrapping
- Multi-font support
- Region-based layout (header, content, footer)
- Layout validation

**Key Classes**:
- `LayoutEngine`: Main layout coordination
- `TextLine`: Individual text line with positioning
- `LayoutRegion`: Rectangular region definitions

### 5. Image Rendering (`render.py`)
**Purpose**: Convert text layouts to PIL images for e-paper display.

**Key Features**:
- PIL-based image generation
- Black and white optimization
- Debug image saving
- Test image generation

**Key Classes**:
- `ImageRenderer`: Main rendering coordination

### 6. E-paper Driver (`epaper_driver.py`)
**Purpose**: Interface with the existing e-paper hardware driver.

**Key Features**:
- Hardware conflict detection
- Display initialization and management
- Error handling for hardware issues
- Resource cleanup

**Key Classes**:
- `EpaperDriver`: Low-level hardware interface
- `EpaperManager`: High-level display management

### 7. Main Application (`main.py`)
**Purpose**: Orchestrate the entire workflow from RSS to display.

**Key Features**:
- Command-line interface
- Multiple operation modes (normal, test, dry-run)
- Error handling and recovery
- Resource management

**Key Classes**:
- `AINewsDisplay`: Main application coordinator

## Data Flow

### Normal Operation Flow
1. **Configuration Loading**: Load and validate `config.yml`
2. **RSS Fetching**: Fetch articles from all enabled RSS sources
3. **Article Processing**: Deduplicate, sort, and filter articles
4. **Layout Generation**: Create text layout based on display constraints
5. **Image Rendering**: Convert layout to PIL image
6. **Display Output**: Send image to e-paper display

### Error Handling Flow
1. **RSS Failure**: Continue with other sources, show partial content
2. **Empty Content**: Display "no articles" message
3. **Display Failure**: Show error message on display
4. **Configuration Error**: Exit with descriptive error message

## Configuration Architecture

### Configuration Hierarchy
```yaml
config.yml:
  display:          # Display settings (resolution, fonts, etc.)
  feeds:           # RSS source configurations
  refresh:         # Update timing and filtering
  network:         # Network timeouts and retries
  logging:         # Logging configuration
  display_content: # Text content settings
  epaper_driver:   # Hardware driver settings
```

### Environment Integration
- Systemd timer for automatic updates
- Systemd service for execution
- Log rotation via journald and file logging
- Hardware resource management

## Security Considerations

### Network Security
- HTTPS RSS feed connections where possible
- Request timeouts and retry limits
- User-Agent header for request identification

### System Security
- Non-root user execution
- Limited file system access via systemd
- Resource limits (memory, tasks)

### Hardware Security
- GPIO access validation
- Hardware conflict detection
- Service isolation

## Performance Characteristics

### Resource Usage
- **Memory**: <100MB during operation
- **CPU**: Short bursts during RSS fetching and rendering
- **Storage**: Minimal, mainly for logs
- **Network**: ~1-2KB per update cycle

### Timing
- **RSS Fetching**: 5-15 seconds (depends on feed responsiveness)
- **Layout/Rendering**: 1-3 seconds
- **Display Update**: 3-5 seconds
- **Total Cycle**: ~10-25 seconds

### Scalability
- Supports 5-10 RSS sources simultaneously
- Handles 50-100 articles per cycle
- Configurable update intervals (15 minutes to 24 hours)

## Hardware Integration

### Display Specifications
- **Type**: Waveshare 3.52-inch e-paper
- **Resolution**: 240x360 pixels
- **Colors**: 1-bit black and white
- **Interface**: SPI via GPIO

### Driver Architecture
- Reuses existing proven driver code
- Hardware conflict detection
- Initialization sequence based on working implementation
- Error recovery mechanisms

## Testing Strategy

### Unit Testing
- Configuration validation
- RSS parsing logic
- Text wrapping algorithms
- Layout calculations

### Integration Testing
- End-to-end RSS to display workflow
- Hardware integration
- Error scenario handling
- Performance validation

### System Testing
- Service installation and operation
- Timer functionality
- Log rotation
- Resource cleanup

## Deployment Architecture

### System Integration
- **Systemd Service**: Manages execution
- **Systemd Timer**: Schedules periodic updates
- **Log Management**: Combined journald and file logging
- **Resource Management**: Memory and CPU limits

### Maintenance Operations
- Configuration validation
- Service status monitoring
- Log analysis
- Hardware diagnostics

## Extensibility

### Adding New RSS Sources
1. Add entry to `config.yml` under `feeds`
2. Configure name, URL, and limits
3. Test with `--test` flag
4. Restart service

### Modifying Display Layout
1. Update `config.yml` display settings
2. Modify `layout.py` for new regions if needed
3. Test with `--dry-run` flag
4. Validate on hardware

### Adding New Features
1. Implement new module following existing patterns
2. Add configuration options as needed
3. Update main application orchestration
4. Add tests and documentation

## Troubleshooting Guide

### Common Issues
1. **Display Not Updating**: Check service status and logs
2. **RSS Feed Errors**: Verify network connectivity and feed URLs
3. **Hardware Conflicts**: Stop other e-paper services
4. **Font Issues**: Verify font file paths and permissions

### Debug Tools
- `--test` flag: Configuration validation
- `--dry-run` flag: Test without display
- `--console` flag: Console-only output
- `--debug` flag: Enable debug image saving

### Log Analysis
- Systemd journal: `journalctl -u ai-news-epaper -f`
- Application log: `/var/log/ai-news-epaper.log`
- Debug images: `debug_images/` directory