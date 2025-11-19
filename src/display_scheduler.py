#!/usr/bin/env python3
"""
Display Scheduler
Manages display updates independently from content fetching
"""

import logging
import time
from datetime import datetime
from typing import Optional

from content_summarizer import ArticleSummary
from content_manager import ContentManager
from config import Config
from render import ImageRenderer
from epaper_driver import EpaperManager
from network_detector import NetworkDetector

logger = logging.getLogger(__name__)


class DisplayScheduler:
    """Manages display updates independently from content fetching"""

    def __init__(self, config: Config):
        """
        Initialize display scheduler

        Args:
            config: Application configuration
        """
        self.config = config
        self.content_manager = ContentManager(config)
        self.image_renderer = ImageRenderer(config)
        self.epaper_manager = EpaperManager(config.epaper_driver.existing_project_path)
        self.network_detector = NetworkDetector(timeout=config.network.timeout_seconds)

        self.last_display_time = 0
        self.display_cycle_count = 0

        logger.info("Display scheduler initialized")

    def update_display(self, save_debug: bool = False) -> bool:
        """
        Update display with next available content
        This should be called frequently (e.g., every 1 minute)

        Args:
            save_debug: Whether to save debug images

        Returns:
            True if display was updated successfully, False otherwise
        """
        try:
            current_time = time.time()
            if current_time - self.last_display_time < 30:  # Minimum 30 seconds between displays
                logger.debug("Display update too frequent, skipping")
                return False

            # Get next summary to display
            summary = self.content_manager.get_next_summary()

            if summary:
                # Display the summary
                success = self._display_summary(summary, save_debug)
                if success:
                    self.last_display_time = current_time
                    self.display_cycle_count += 1
                    logger.info(f"Display updated (cycle #{self.display_cycle_count})")
                return success
            else:
                # No new content available, try random selection
                logger.info("No new content available, trying random selection")
                summary = self.content_manager.get_random_summary()
                if summary:
                    success = self._display_summary(summary, save_debug)
                    if success:
                        self.last_display_time = current_time
                        logger.info(f"Display updated with random content (cycle #{self.display_cycle_count})")
                    return success
                else:
                    logger.warning("No content available for display")
                    return False

        except Exception as e:
            logger.error(f"Display update failed: {e}")
            return False

    def _display_summary(self, summary: ArticleSummary, save_debug: bool = False) -> bool:
        """
        Display a single summary on the e-paper

        Args:
            summary: Article summary to display
            save_debug: Whether to save debug images

        Returns:
            True if display was successful
        """
        try:
            current_time = datetime.now()

            # Create display image with single summary
            image = self.image_renderer.render_summaries([summary], current_time)

            if image is None:
                logger.error("Failed to create display image")
                return False

            # Display on e-paper
            success = self.epaper_manager.show_image(image, save_debug)

            if success:
                logger.info(f"Successfully displayed: {summary.original_article.title[:50]}...")
            else:
                logger.error("Failed to display image on e-paper")

            return success

        except Exception as e:
            logger.error(f"Failed to display summary: {e}")
            return False

    def show_status_message(self, message: str, save_debug: bool = False) -> bool:
        """
        Show a status message on the display

        Args:
            message: Message to display
            save_debug: Whether to save debug images

        Returns:
            True if display was successful
        """
        try:
            current_time = datetime.now()
            image = self.image_renderer.render_error_message(message, current_time)

            if image is None:
                logger.error("Failed to create status message image")
                return False

            success = self.epaper_manager.show_image(image, save_debug)
            if success:
                logger.info(f"Status message displayed: {message}")

            return success

        except Exception as e:
            logger.error(f"Failed to display status message: {e}")
            return False

    def force_refresh_content(self) -> bool:
        """Force content refresh and display update"""
        try:
            logger.info("Force refreshing content and display")

            # Force content refresh
            refresh_success = self.content_manager.force_refresh()
            if refresh_success:
                logger.info("Content refresh successful")
            else:
                logger.warning("Content refresh failed, trying to display existing content")

            # Update display
            display_success = self.update_display(save_debug=True)
            return display_success

        except Exception as e:
            logger.error(f"Force refresh failed: {e}")
            return False

    def get_status(self) -> dict:
        """Get comprehensive status of the display system"""
        try:
            # Get content manager status
            content_status = self.content_manager.get_status()

            # Get network status
            network_status = self.network_detector.get_network_status()

            # Calculate next display time
            time_until_next = max(0, 30 - (time.time() - self.last_display_time))

            return {
                'display_cycles': self.display_cycle_count,
                'last_display_time': datetime.fromtimestamp(self.last_display_time).isoformat() if self.last_display_time > 0 else None,
                'seconds_until_next_display': int(time_until_next),
                'network_status': network_status['overall_status'],
                'internet_available': network_status['internet_available'],
                'content': content_status,
                'system_healthy': True
            }

        except Exception as e:
            logger.error(f"Failed to get status: {e}")
            return {
                'display_cycles': self.display_cycle_count,
                'system_healthy': False,
                'error': str(e)
            }

    def display_summary(self, summary: ArticleSummary, save_debug: bool = False) -> bool:
        """
        Display a specific summary
        This method is used by manual navigation scripts

        Args:
            summary: The ArticleSummary to display
            save_debug: Whether to save debug images

        Returns:
            True if display was updated successfully, False otherwise
        """
        try:
            current_time = time.time()
            if current_time - self.last_display_time < 5:  # Minimum 5 seconds for manual display
                logger.debug("Manual display update too frequent, skipping")
                return False

            return self._display_summary(summary, save_debug)

        except Exception as e:
            logger.error(f"Failed to display summary manually: {e}")
            return False

    def reset_display_history(self):
        """Reset display history and start fresh"""
        try:
            self.content_manager.reset_display_history()
            self.display_cycle_count = 0
            logger.info("Display history reset")
        except Exception as e:
            logger.error(f"Failed to reset display history: {e}")

    def check_system_health(self) -> dict:
        """Check overall system health"""
        health_status = {
            'content_manager': True,
            'image_renderer': True,
            'epaper_manager': True,
            'network_detector': True,
            'overall': True
        }

        issues = []

        try:
            # Check content manager
            content_status = self.content_manager.get_status()
            if content_status.get('total_summaries', 0) == 0:
                health_status['content_manager'] = False
                issues.append("No content available")

            # Check image renderer
            if not self.image_renderer:
                health_status['image_renderer'] = False
                issues.append("Image renderer not available")

            # Check e-paper manager
            if not self.epaper_manager:
                health_status['epaper_manager'] = False
                issues.append("E-paper manager not available")

            # Check network detector
            network_status = self.network_detector.get_network_status()
            if not network_status.get('internet_available', False):
                health_status['network_detector'] = False
                issues.append("No internet connection")

            # Overall health
            health_status['overall'] = all(health_status.values())
            health_status['issues'] = issues

            return health_status

        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                'overall': False,
                'error': str(e),
                'issues': [f"Health check error: {str(e)}"]
            }