#!/usr/bin/env python3
"""
Content Fetch Service
Independently fetches and processes content every 10 minutes
"""

import sys
import logging
import time
from pathlib import Path
from datetime import datetime
from typing import Optional

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from config import Config, setup_logging
from content_manager import ContentManager

logger = logging.getLogger(__name__)


class ContentFetchService:
    """Service for periodic content fetching"""

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize content fetch service

        Args:
            config_path: Optional path to config.yml file
        """
        self.config = Config(config_path)
        self.content_manager = ContentManager(self.config)

        # Service configuration
        self.interval_minutes = self.config.services.interval_minutes if self.config.services else 10
        self.enabled = self.config.services.enabled if self.config.services else True

        logger.info(f"Content fetch service initialized (interval: {self.interval_minutes} minutes, enabled: {self.enabled})")

    def run_once(self) -> bool:
        """Run content fetch once"""
        if not self.enabled:
            logger.info("Content fetch service is disabled")
            return False

        try:
            logger.info(f"Starting content fetch cycle at {datetime.now().isoformat()}")
            success = self.content_manager.fetch_and_process_content()

            if success:
                status = self.content_manager.get_status()
                logger.info(f"Content fetch completed successfully: {status['total_summaries']} summaries, {status['undisplayed_count']} undisplayed")
            else:
                logger.warning("Content fetch cycle completed with no new content")

            return success

        except Exception as e:
            logger.error(f"Content fetch cycle failed: {e}")
            return False

    def run_daemon(self):
        """Run content fetch service as daemon"""
        if not self.enabled:
            logger.info("Content fetch service is disabled, exiting")
            return

        logger.info("Starting content fetch daemon")
        logger.info(f"Fetching content every {self.interval_minutes} minutes")

        try:
            while True:
                start_time = time.time()

                # Run fetch cycle
                self.run_once()

                # Calculate sleep time
                cycle_time = time.time() - start_time
                sleep_time = max(60, (self.interval_minutes * 60) - cycle_time)  # Minimum 1 minute sleep

                logger.info(f"Next content fetch in {int(sleep_time/60)} minutes and {int(sleep_time%60)} seconds")
                time.sleep(sleep_time)

        except KeyboardInterrupt:
            logger.info("Content fetch daemon stopped by user")
        except Exception as e:
            logger.error(f"Content fetch daemon crashed: {e}")
            raise


def main():
    """Main function for content fetch service"""
    try:
        # Setup logging
        config = Config()
        setup_logging(config)

        # Create and run service
        service = ContentFetchService()

        if len(sys.argv) > 1 and sys.argv[1] == '--daemon':
            # Run as daemon
            service.run_daemon()
        else:
            # Run once
            success = service.run_once()
            sys.exit(0 if success else 1)

    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()