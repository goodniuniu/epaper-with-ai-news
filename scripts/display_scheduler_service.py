#!/usr/bin/env python3
"""
Display Scheduler Service
Independently updates display every 1 minute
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
from display_scheduler import DisplayScheduler

logger = logging.getLogger(__name__)


class DisplaySchedulerService:
    """Service for periodic display updates"""

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize display scheduler service

        Args:
            config_path: Optional path to config.yml file
        """
        self.config = Config(config_path)
        self.display_scheduler = DisplayScheduler(self.config)

        # Service configuration
        self.interval_minutes = self.config.display_scheduler.interval_minutes if self.config.display_scheduler else 1
        self.min_display_interval = self.config.display_scheduler.min_display_interval if self.config.display_scheduler else 30
        self.random_on_empty = self.config.display_scheduler.random_on_empty if self.config.display_scheduler else True
        self.enabled = self.config.display_scheduler.enabled if self.config.display_scheduler else True

        logger.info(f"Display scheduler service initialized (interval: {self.interval_minutes} minutes, enabled: {self.enabled})")

    def run_once(self) -> bool:
        """Run display update once"""
        if not self.enabled:
            logger.info("Display scheduler service is disabled")
            return False

        try:
            logger.info(f"Starting display update cycle at {datetime.now().isoformat()}")
            success = self.display_scheduler.update_display(save_debug=False)

            if success:
                logger.info("Display update completed successfully")
            else:
                logger.warning("Display update cycle completed with no display change")

            return success

        except Exception as e:
            logger.error(f"Display update cycle failed: {e}")
            return False

    def run_daemon(self):
        """Run display scheduler service as daemon"""
        if not self.enabled:
            logger.info("Display scheduler service is disabled, exiting")
            return

        logger.info("Starting display scheduler daemon")
        logger.info(f"Updating display every {self.interval_minutes} minutes")

        try:
            while True:
                start_time = time.time()

                # Run display cycle
                self.run_once()

                # Calculate sleep time
                cycle_time = time.time() - start_time
                sleep_time = max(self.min_display_interval, (self.interval_minutes * 60) - cycle_time)

                logger.info(f"Next display update in {int(sleep_time)} seconds")
                time.sleep(sleep_time)

        except KeyboardInterrupt:
            logger.info("Display scheduler daemon stopped by user")
        except Exception as e:
            logger.error(f"Display scheduler daemon crashed: {e}")
            raise

    def get_status(self) -> dict:
        """Get current service status"""
        try:
            status = self.display_scheduler.get_status()
            return {
                'service_enabled': self.enabled,
                'service_interval_minutes': self.interval_minutes,
                'min_display_interval': self.min_display_interval,
                'random_on_empty': self.random_on_empty,
                **status
            }
        except Exception as e:
            logger.error(f"Failed to get status: {e}")
            return {
                'service_enabled': self.enabled,
                'error': str(e)
            }


def main():
    """Main function for display scheduler service"""
    try:
        # Setup logging
        config = Config()
        setup_logging(config)

        # Create and run service
        service = DisplaySchedulerService()

        if len(sys.argv) > 1:
            command = sys.argv[1]

            if command == '--daemon':
                # Run as daemon
                service.run_daemon()
            elif command == '--status':
                # Show status
                status = service.get_status()
                print("📺 Display Scheduler Status")
                print("=" * 40)
                print(f"Enabled: {status['service_enabled']}")
                print(f"Display interval: {status['service_interval_minutes']} minutes")
                print(f"Min interval: {status['min_display_interval']} seconds")
                print(f"Random on empty: {status['random_on_empty']}")
                print(f"Display cycles: {status.get('display_cycles', 0)}")
                print(f"Network: {status.get('network_status', 'unknown')}")
                print(f"Content articles: {status.get('content', {}).get('total_summaries', 0)}")
                print(f"Undisplayed: {status.get('content', {}).get('undisplayed_count', 0)}")
                if status.get('last_display_time'):
                    print(f"Last display: {status['last_display_time']}")
            else:
                print("Unknown command. Use --daemon, --status, or no arguments for single run")
                sys.exit(1)
        else:
            # Run once
            success = service.run_once()
            sys.exit(0 if success else 1)

    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()