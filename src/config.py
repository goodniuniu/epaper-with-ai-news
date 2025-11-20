#!/usr/bin/env python3
"""
Configuration Management
Handles loading and validation of configuration from config.yml
"""

import yaml
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class DisplayConfig:
    """Display configuration"""
    width: int
    height: int
    rotation: int
    font_file: str
    font_file_fallback: str
    font_size_title: int
    font_size_headline: int
    font_size_summary: int
    font_size_key_points: int
    font_size_meta: int
    line_spacing: int
    margin: int
    title_height: int
    footer_height: int

@dataclass
class FeedConfig:
    """RSS feed configuration"""
    name: str
    url: str
    enabled: bool
    max_items: int
    priority: int = 3  # Default priority

@dataclass
class RefreshConfig:
    """Refresh configuration"""
    max_articles: int
    articles_per_page: int
    lookback_hours: int
    interval_minutes: int
    cycle_interval: int
    timezone: str
    pagination_mode: bool
    articles_per_fetch: int = 50
    daily_target: int = 300

@dataclass
class NetworkConfig:
    """Network configuration"""
    timeout_seconds: int
    retries: int
    retry_delay: int

@dataclass
class LoggingConfig:
    """Logging configuration"""
    level: str
    logfile: str
    max_log_size: int
    backup_count: int

@dataclass
class ContentProcessingConfig:
    """Content processing configuration"""
    enable_summarization: bool
    max_articles_to_process: int
    summary_length: int
    cache_duration_hours: int
    content_fetch_delay: float
    single_article_mode: bool
    articles_per_page: int
    cycle_interval: int

    # Content filtering and preprocessing
    min_content_length: int = 50
    max_content_length: int = 10000
    enable_content_filtering: bool = True
    remove_duplicates: bool = True
    track_read_status: bool = True
    preprocess_content: bool = True

    # Quality filters
    min_title_length: int = 10
    max_title_length: int = 200
    forbidden_keywords: list = None
    required_languages: list = None

    def __post_init__(self):
        if self.forbidden_keywords is None:
            self.forbidden_keywords = []
        if self.required_languages is None:
            self.required_languages = ["zh", "en"]

@dataclass
class DisplayContentConfig:
    """Display content configuration"""
    title_text: str
    show_date: bool
    show_time: bool
    show_source: bool
    show_update_time: bool
    empty_message: str
    error_message: str

@dataclass
class OfflineCacheConfig:
    """Offline cache configuration"""
    enabled: bool
    max_cached_articles: int
    batch_fetch_count: int
    cache_file: str
    image_cache_dir: str
    max_image_cache: int
    fallback_content_hours: int
    auto_refresh_when_online: bool

@dataclass
class ServicesConfig:
    """Decoupled services configuration"""
    enabled: bool
    interval_minutes: int
    max_articles_per_fetch: int = 50
    daily_limit: int = 300

@dataclass
class DisplaySchedulerConfig:
    """Display scheduler configuration"""
    enabled: bool
    interval_minutes: int
    min_display_interval: int
    random_on_empty: bool
    unread_priority: bool = True
    mark_as_read_after_display: bool = True
    shuffle_after_all_read: bool = True

@dataclass
class HealthMonitorConfig:
    """Health monitor configuration"""
    enabled: bool
    check_interval_minutes: int

@dataclass
class EpaperDriverConfig:
    """E-paper driver configuration"""
    existing_project_path: str
    driver_init_method: str

class Config:
    """Main configuration manager"""

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize configuration manager

        Args:
            config_path: Path to config.yml file. If None, uses default location.
        """
        if config_path is None:
            # Default to config.yml in project root
            config_path = str(Path(__file__).parent.parent / "config.yml")

        self.config_path = Path(config_path)
        self._raw_config: Dict[str, Any] = {}

        # Configuration sections
        self.display: Optional[DisplayConfig] = None
        self.feeds: List[FeedConfig] = []
        self.refresh: Optional[RefreshConfig] = None
        self.network: Optional[NetworkConfig] = None
        self.logging: Optional[LoggingConfig] = None
        self.content_processing: Optional[ContentProcessingConfig] = None
        self.display_content: Optional[DisplayContentConfig] = None
        self.epaper_driver: Optional[EpaperDriverConfig] = None
        self.offline_cache: Optional[OfflineCacheConfig] = None
        self.services: Optional[ServicesConfig] = None
        self.display_scheduler: Optional[DisplaySchedulerConfig] = None
        self.health_monitor: Optional[HealthMonitorConfig] = None

        self.load()

    def load(self):
        """Load configuration from YAML file"""
        try:
            if not self.config_path.exists():
                raise FileNotFoundError(f"Configuration file not found: {self.config_path}")

            with open(self.config_path, 'r', encoding='utf-8') as f:
                self._raw_config = yaml.safe_load(f)

            logger.info(f"Loaded configuration from {self.config_path}")
            self._parse_config()
            self._validate_config()

        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            raise

    def _parse_config(self):
        """Parse raw configuration into typed objects"""
        # Parse display configuration
        display_data = self._raw_config.get('display', {})
        self.display = DisplayConfig(**display_data)

        # Parse feeds configuration
        feeds_data = self._raw_config.get('feeds', [])
        self.feeds = [FeedConfig(**feed_data) for feed_data in feeds_data]

        # Parse refresh configuration
        refresh_data = self._raw_config.get('refresh', {})
        self.refresh = RefreshConfig(**refresh_data)

        # Parse network configuration
        network_data = self._raw_config.get('network', {})
        self.network = NetworkConfig(**network_data)

        # Parse logging configuration
        logging_data = self._raw_config.get('logging', {})
        self.logging = LoggingConfig(**logging_data)

        # Parse content processing configuration
        content_proc_data = self._raw_config.get('content_processing', {})
        self.content_processing = ContentProcessingConfig(**content_proc_data)

        # Parse display content configuration
        content_data = self._raw_config.get('display_content', {})
        self.display_content = DisplayContentConfig(**content_data)

        # Parse offline cache configuration
        cache_data = self._raw_config.get('offline_cache', {})
        self.offline_cache = OfflineCacheConfig(**cache_data)

        # Parse e-paper driver configuration
        driver_data = self._raw_config.get('epaper_driver', {})
        self.epaper_driver = EpaperDriverConfig(**driver_data)

        # Parse services configuration
        services_data = self._raw_config.get('services', {})
        if services_data:
            content_fetch_data = services_data.get('content_fetch', {})
            self.services = ServicesConfig(**content_fetch_data)

            display_scheduler_data = services_data.get('display_scheduler', {})
            self.display_scheduler = DisplaySchedulerConfig(**display_scheduler_data)

            health_monitor_data = services_data.get('health_monitor', {})
            self.health_monitor = HealthMonitorConfig(**health_monitor_data)

    def _validate_config(self):
        """Validate configuration values"""
        errors = []

        # Validate display configuration
        if self.display:
            if self.display.width <= 0 or self.display.height <= 0:
                errors.append("Display dimensions must be positive")
            if self.display.rotation not in [0, 90, 180, 270]:
                errors.append("Display rotation must be 0, 90, 180, or 270")
            if not Path(self.display.font_file).exists():
                logger.warning(f"Font file not found: {self.display.font_file}")

        # Validate feeds configuration
        if not self.feeds:
            errors.append("At least one RSS feed must be configured")

        enabled_feeds = [f for f in self.feeds if f.enabled]
        if not enabled_feeds:
            errors.append("At least one RSS feed must be enabled")

        for feed in self.feeds:
            if feed.enabled and not feed.url.strip():
                errors.append(f"Feed '{feed.name}' is enabled but has no URL")

        # Validate refresh configuration
        if self.refresh:
            if self.refresh.max_articles <= 0:
                errors.append("max_articles must be positive")
            if self.refresh.lookback_hours <= 0:
                errors.append("lookback_hours must be positive")
            if self.refresh.interval_minutes <= 0:
                errors.append("interval_minutes must be positive")

        # Validate network configuration
        if self.network:
            if self.network.timeout_seconds <= 0:
                errors.append("timeout_seconds must be positive")
            if self.network.retries < 0:
                errors.append("retries must be non-negative")

        if errors:
            error_msg = "Configuration validation failed: " + "; ".join(errors)
            logger.error(error_msg)
            raise ValueError(error_msg)

    def get_enabled_feeds(self) -> List[FeedConfig]:
        """Get list of enabled RSS feeds"""
        return [feed for feed in self.feeds if feed.enabled]

    def get_feed_urls(self) -> List[str]:
        """Get list of enabled feed URLs"""
        return [feed.url for feed in self.get_enabled_feeds()]

    def get_total_max_items(self) -> int:
        """Get total maximum items across all feeds"""
        return sum(feed.max_items for feed in self.get_enabled_feeds())

    def is_logging_enabled(self) -> bool:
        """Check if logging is enabled"""
        return self.logging is not None

    def get_log_level(self) -> str:
        """Get configured log level"""
        return self.logging.level if self.logging else "INFO"

    def get_log_file_path(self) -> str:
        """Get log file path"""
        return self.logging.logfile if self.logging else "/var/log/ai-news-epaper.log"

    def __str__(self) -> str:
        """String representation of configuration"""
        enabled_feeds = len(self.get_enabled_feeds())
        return (f"Config(display={self.display.width}x{self.display.height}, "
                f"feeds={enabled_feeds} enabled, "
                f"refresh={self.refresh.interval_minutes}min)")

    def __repr__(self) -> str:
        """Detailed string representation"""
        return f"Config(path='{self.config_path}', display={self.display}, feeds={len(self.feeds)})"

def setup_logging(config: Config) -> logging.Logger:
    """Setup logging configuration"""
    log_level = getattr(logging, config.get_log_level().upper())
    log_file = config.get_log_file_path()

    # Create log directory if it doesn't exist
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    # Setup logging handlers
    from logging import handlers
    handlers = [
        logging.StreamHandler(),  # Console output
        logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=config.logging.max_log_size,
            backupCount=config.logging.backup_count,
            encoding='utf-8'
        )
    ]

    # Configure root logger
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=handlers,
        force=True  # Reset any existing configuration
    )

    logger = logging.getLogger(__name__)
    logger.info(f"Logging configured at level {config.get_log_level()}")
    logger.info(f"Log file: {log_file}")

    return logger