#!/usr/bin/env python3
"""
Enhanced Display Scheduler
Implements 1-minute display interval with unread article tracking and random shuffling
"""

import logging
import time
import random
from datetime import datetime, timedelta
from typing import Optional, List
from enum import Enum

from content_summarizer import ArticleSummary
from content_manager import ContentManager
from enhanced_content_processor import EnhancedContentProcessor
from config import Config
from render import ImageRenderer
from epaper_driver import EpaperManager
from network_detector import NetworkDetector

logger = logging.getLogger(__name__)

class DisplayMode(Enum):
    """Display mode enumeration"""
    SEQUENTIAL_UNREAD = "sequential_unread"  # Show unread articles sequentially
    RANDOM_SHUFFLE = "random_shuffle"        # Show random articles when all read
    FALLBACK_CACHE = "fallback_cache"        # Use cached content when no fresh content

class EnhancedDisplayScheduler:
    """Enhanced display scheduler with 1-minute intervals and smart content management"""

    def __init__(self, config: Config):
        """
        Initialize enhanced display scheduler

        Args:
            config: Application configuration
        """
        self.config = config
        self.content_manager = ContentManager(config)
        self.image_renderer = ImageRenderer(config)
        self.epaper_manager = EpaperManager(config.epaper_driver.existing_project_path)
        self.network_detector = NetworkDetector(timeout=config.network.timeout_seconds)

        # Display timing control
        self.last_display_time = 0
        self.display_cycle_count = 0
        self.display_interval = config.services.display_scheduler.min_display_interval  # 60 seconds

        # Content tracking
        self.current_mode = DisplayMode.SEQUENTIAL_UNREAD
        self.session_displayed_articles: List[str] = []
        self.session_start_time = datetime.now()

        # Statistics
        self.stats = {
            'total_displays': 0,
            'unread_shows': 0,
            'random_shows': 0,
            'cache_shows': 0,
            'display_errors': 0,
            'session_duration_minutes': 0
        }

        logger.info(f"Enhanced display scheduler initialized with {self.display_interval}s interval")

    def update_display(self, save_debug: bool = False) -> bool:
        """
        Update display with next available content using 1-minute intervals
        Implements unread article priority and random shuffling

        Args:
            save_debug: Whether to save debug images

        Returns:
            True if display was updated successfully, False otherwise
        """
        try:
            # Check display interval (exactly 1 minute requirement)
            current_time = time.time()
            if current_time - self.last_display_time < self.display_interval:
                remaining_time = self.display_interval - (current_time - self.last_display_time)
                logger.debug(f"Display update waiting {remaining_time:.1f}s (1-minute interval)")
                return False

            logger.info(f"Starting display update cycle at {datetime.now().strftime('%H:%M:%S')}")

            # Get content based on current mode
            summary, display_mode = self._get_next_summary()

            if summary:
                # Display the summary
                success = self._display_summary(summary, save_debug, display_mode)

                if success:
                    self.last_display_time = current_time
                    self.display_cycle_count += 1
                    self._update_statistics(display_mode)

                    # Log display info with article title
                    title_preview = summary.original_article.title[:50] + "..." if len(summary.original_article.title) > 50 else summary.original_article.title
                    logger.info(f"Display updated (cycle #{self.display_cycle_count}) - Mode: {display_mode.value}")
                    logger.info(f"Successfully displayed: {title_preview}")

                    return True
                else:
                    self.stats['display_errors'] += 1
                    logger.error(f"Failed to display article: {summary.original_article.title[:50]}")
                    return False
            else:
                logger.warning("No content available for display")
                return False

        except Exception as e:
            self.stats['display_errors'] += 1
            logger.error(f"Display update failed: {e}")
            return False

    def _get_next_summary(self) -> tuple[Optional[ArticleSummary], DisplayMode]:
        """
        Get next summary based on current mode and availability

        Returns:
            Tuple of (summary, display_mode)
        """
        # Try to get unread article first (highest priority)
        if self.config.services.display_scheduler.unread_priority:
            summary = self._get_unread_summary()
            if summary:
                return summary, DisplayMode.SEQUENTIAL_UNREAD

        # If no unread articles, check if we should shuffle
        if self.config.services.display_scheduler.shuffle_after_all_read:
            summary = self._get_random_summary()
            if summary:
                return summary, DisplayMode.RANDOM_SHUFFLE

        # Fallback to cached content if enabled
        if self.config.services.display_scheduler.random_on_empty:
            summary = self._get_cached_summary()
            if summary:
                return summary, DisplayMode.FALLBACK_CACHE

        logger.debug("No content available in any mode")
        return None, DisplayMode.SEQUENTIAL_UNREAD

    def _get_unread_summary(self) -> Optional[ArticleSummary]:
        """Get next unread article"""
        try:
            # Use content manager's built-in unread tracking
            summary = self.content_manager.get_next_summary()

            if summary:
                # Track this article as displayed in current session
                article_id = self._get_article_id(summary)
                if article_id not in self.session_displayed_articles:
                    self.session_displayed_articles.append(article_id)

                logger.debug(f"Got unread article: {summary.original_article.title[:50]}")
                return summary
            else:
                logger.debug("No unread articles available")
                return None

        except Exception as e:
            logger.error(f"Error getting unread summary: {e}")
            return None

    def _get_random_summary(self) -> Optional[ArticleSummary]:
        """Get random article from all available content"""
        try:
            # Get all summaries from content manager
            if hasattr(self.content_manager, 'summaries') and self.content_manager.summaries:
                # Choose randomly from current summaries
                summary = random.choice(self.content_manager.summaries)
                logger.debug(f"Got random article: {summary.original_article.title[:50]}")
                return summary
            else:
                # Fallback to content manager's random method
                summary = self.content_manager.get_random_summary()
                if summary:
                    logger.debug(f"Got random cached article: {summary.original_article.title[:50]}")
                return summary

        except Exception as e:
            logger.error(f"Error getting random summary: {e}")
            return None

    def _get_cached_summary(self) -> Optional[ArticleSummary]:
        """Get article from cached content"""
        try:
            summary = self.content_manager.get_random_summary()
            if summary:
                logger.debug(f"Got cached article: {summary.original_article.title[:50]}")
            return summary

        except Exception as e:
            logger.error(f"Error getting cached summary: {e}")
            return None

    def _display_summary(self, summary: ArticleSummary, save_debug: bool, display_mode: DisplayMode) -> bool:
        """
        Display the summary on e-paper

        Args:
            summary: Article summary to display
            save_debug: Whether to save debug images
            display_mode: Current display mode

        Returns:
            True if display successful
        """
        try:
            # Render the summary to image
            image = self.image_renderer.render_article_summary(summary, display_mode.value)

            # Display on e-paper
            success = self.epaper_manager.display_image(image)

            if success:
                # Mark article as read if configured
                if (self.config.services.display_scheduler.mark_as_read_after_display and
                    display_mode == DisplayMode.SEQUENTIAL_UNREAD):
                    # Content manager already handles this in get_next_summary()
                    pass

                # Optionally save debug image
                if save_debug:
                    debug_path = f"debug_display_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                    image.save(debug_path)
                    logger.debug(f"Saved debug image: {debug_path}")

            return success

        except Exception as e:
            logger.error(f"Failed to display summary: {e}")
            return False

    def _get_article_id(self, summary: ArticleSummary) -> str:
        """Generate unique article ID"""
        article = summary.original_article
        return f"{article.source}_{article.title}_{article.published_at.isoformat() if article.published_at else 'no_date'}"

    def _update_statistics(self, display_mode: DisplayMode):
        """Update display statistics"""
        self.stats['total_displays'] += 1

        if display_mode == DisplayMode.SEQUENTIAL_UNREAD:
            self.stats['unread_shows'] += 1
        elif display_mode == DisplayMode.RANDOM_SHUFFLE:
            self.stats['random_shows'] += 1
        elif display_mode == DisplayMode.FALLBACK_CACHE:
            self.stats['cache_shows'] += 1

        # Update session duration
        self.stats['session_duration_minutes'] = int(
            (datetime.now() - self.session_start_time).total_seconds() / 60
        )

    def get_status(self) -> dict:
        """Get comprehensive display scheduler status"""
        try:
            content_status = self.content_manager.get_status() if hasattr(self.content_manager, 'get_status') else {}

            status = {
                'display_scheduler': {
                    'current_mode': self.current_mode.value,
                    'display_cycle_count': self.display_cycle_count,
                    'last_display_time': datetime.fromtimestamp(self.last_display_time).isoformat() if self.last_display_time > 0 else None,
                    'display_interval_seconds': self.display_interval,
                    'session_displayed_articles': len(self.session_displayed_articles),
                    'session_duration_minutes': self.stats['session_duration_minutes'],
                    'time_until_next_display': max(0, self.display_interval - (time.time() - self.last_display_time))
                },
                'statistics': self.stats.copy(),
                'content_status': content_status,
                'network_status': {
                    'is_online': self.network_detector.is_online(),
                    'last_check': self.network_detector.last_check_time.isoformat() if hasattr(self.network_detector, 'last_check_time') else None
                }
            }

            return status

        except Exception as e:
            logger.error(f"Error getting display status: {e}")
            return {'error': str(e)}

    def reset_session(self):
        """Reset session tracking"""
        self.session_displayed_articles = []
        self.session_start_time = datetime.now()
        self.current_mode = DisplayMode.SEQUENTIAL_UNREAD

        # Reset content manager display history
        if hasattr(self.content_manager, 'reset_display_history'):
            self.content_manager.reset_display_history()

        logger.info("Display session reset")

    def force_next_display(self) -> bool:
        """Force immediate display update (skipping interval check)"""
        self.last_display_time = 0  # Reset to force immediate update
        return self.update_display()