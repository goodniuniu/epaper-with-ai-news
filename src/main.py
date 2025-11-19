#!/usr/bin/env python3
"""
AI News E-paper Display - Main Application
Main entry point for fetching, processing, and displaying AI news on e-paper
"""

import sys
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from config import Config, setup_logging
from rss_sources import RSSSourceManager
from render import ImageRenderer
from epaper_driver import EpaperManager
from news_model import ArticleCollection

# Configure module logger
logger = logging.getLogger(__name__)

class AINewsDisplay:
    """Main application class for AI news e-paper display"""

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize the AI news display application

        Args:
            config_path: Optional path to config.yml file
        """
        self.config: Optional[Config] = None
        self.rss_manager: Optional[RSSSourceManager] = None
        self.image_renderer: Optional[ImageRenderer] = None
        self.epaper_manager: Optional[EpaperManager] = None

        try:
            # Load configuration
            self.config = Config(config_path)
            logger.info(f"Loaded configuration from {self.config.config_path}")

            # Setup logging
            setup_logging(self.config)
            logger.info("Logging system initialized")

            # Initialize components
            self._initialize_components()

            logger.info("AI News Display application initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize application: {e}")
            raise

    def _initialize_components(self):
        """Initialize application components"""
        try:
            # Initialize RSS manager
            self.rss_manager = RSSSourceManager(self.config)
            logger.info("RSS manager initialized")

            # Initialize image renderer
            self.image_renderer = ImageRenderer(self.config)
            logger.info("Image renderer initialized")

            # Initialize e-paper manager
            self.epaper_manager = EpaperManager(self.config.epaper_driver.existing_project_path)
            logger.info("E-paper manager initialized")

        except Exception as e:
            logger.error(f"Failed to initialize components: {e}")
            raise

    def fetch_and_process_news(self) -> Optional[ArticleCollection]:
        """
        Fetch and process news from RSS sources

        Returns:
            Collection of processed articles or None if failed
        """
        try:
            logger.info("Starting news fetch process")

            # Fetch articles from all RSS sources
            articles = self.rss_manager.fetch_all_articles()

            if articles.is_empty():
                logger.warning("No articles fetched from any source")
                return None

            logger.info(f"Successfully fetched and processed {articles.count()} articles")
            return articles

        except Exception as e:
            logger.error(f"Failed to fetch and process news: {e}")
            return None

    def create_display_image(self, articles: Optional[ArticleCollection],
                           current_time: datetime) -> Optional:
        """
        Create display image from articles

        Args:
            articles: Collection of articles to display
            current_time: Current datetime

        Returns:
            PIL image or None if failed
        """
        try:
            logger.info("Creating display image")

            if articles is None or articles.is_empty():
                # Render empty state
                image = self.image_renderer.render_empty_state(current_time)
                logger.info("Created empty state image")
            else:
                # Render articles
                image = self.image_renderer.render_articles(articles, current_time)
                logger.info(f"Created image with {articles.count()} articles")

            return image

        except Exception as e:
            logger.error(f"Failed to create display image: {e}")
            return None

    def display_image(self, image, save_debug: bool = False) -> bool:
        """
        Display image on e-paper

        Args:
            image: PIL image to display
            save_debug: Whether to save debug image

        Returns:
            True if display successful, False otherwise
        """
        try:
            logger.info("Displaying image on e-paper")

            success = self.epaper_manager.show_image(image, save_debug)

            if success:
                logger.info("Image displayed successfully")
            else:
                logger.error("Failed to display image")

            return success

        except Exception as e:
            logger.error(f"Failed to display image: {e}")
            return False

    def display_error_message(self, error_message: str, save_debug: bool = False) -> bool:
        """
        Display error message on e-paper

        Args:
            error_message: Error message to display
            save_debug: Whether to save debug image

        Returns:
            True if display successful, False otherwise
        """
        try:
            logger.error(f"Displaying error message: {error_message}")

            success = self.epaper_manager.show_error_message(error_message, save_debug)

            if success:
                logger.info("Error message displayed successfully")
            else:
                logger.error("Failed to display error message")

            return success

        except Exception as e:
            logger.error(f"Failed to display error message: {e}")
            return False

    def run_update(self, save_debug: bool = False) -> bool:
        """
        Run a complete update cycle

        Args:
            save_debug: Whether to save debug images

        Returns:
            True if update successful, False otherwise
        """
        try:
            logger.info("Starting update cycle")
            start_time = datetime.now()

            # Step 1: Fetch and process news
            articles = self.fetch_and_process_news()

            # Step 2: Create display image
            current_time = datetime.now()
            image = self.create_display_image(articles, current_time)

            if image is None:
                # Display error if image creation failed
                error_msg = "Failed to create display image"
                return self.display_error_message(error_msg, save_debug)

            # Step 3: Display image
            success = self.display_image(image, save_debug)

            # Step 4: Log completion
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()

            if success:
                article_count = len(articles.to_list()) if articles else 0
                logger.info(f"Update completed successfully in {duration:.1f}s - {article_count} articles displayed")
            else:
                logger.error(f"Update failed after {duration:.1f}s")

            return success

        except Exception as e:
            logger.error(f"Update cycle failed: {e}")
            return self.display_error_message(f"Update failed: {str(e)}", save_debug)

    def test_configuration(self) -> bool:
        """
        Test application configuration and components

        Returns:
            True if all tests pass, False otherwise
        """
        logger.info("Starting configuration tests")

        tests_passed = 0
        tests_total = 0

        # Test 1: Configuration loading
        tests_total += 1
        try:
            logger.info("Testing configuration loading...")
            if self.config and self.config.display and self.config.feeds:
                logger.info("✓ Configuration loaded successfully")
                tests_passed += 1
            else:
                logger.error("✗ Configuration loading failed")
        except Exception as e:
            logger.error(f"✗ Configuration test failed: {e}")

        # Test 2: RSS feeds
        tests_total += 1
        try:
            logger.info("Testing RSS feed connectivity...")
            if self.rss_manager:
                results = self.rss_manager.test_feeds()
                successful_feeds = sum(1 for success in results.values() if success)
                total_feeds = len(results)

                if successful_feeds > 0:
                    logger.info(f"✓ RSS feeds test passed: {successful_feeds}/{total_feeds} accessible")
                    tests_passed += 1
                else:
                    logger.error(f"✗ RSS feeds test failed: {successful_feeds}/{total_feeds} accessible")
            else:
                logger.error("✗ RSS manager not initialized")
        except Exception as e:
            logger.error(f"✗ RSS feeds test failed: {e}")

        # Test 3: Image rendering
        tests_total += 1
        try:
            logger.info("Testing image rendering...")
            if self.image_renderer:
                test_image = self.image_renderer.create_test_image("TEST OK")
                if test_image:
                    logger.info("✓ Image rendering test passed")
                    tests_passed += 1
                else:
                    logger.error("✗ Image rendering test failed")
            else:
                logger.error("✗ Image renderer not initialized")
        except Exception as e:
            logger.error(f"✗ Image rendering test failed: {e}")

        # Test 4: E-paper display (optional - don't fail if not available)
        try:
            logger.info("Testing e-paper display...")
            if self.epaper_manager:
                status = self.epaper_manager.get_status()
                if status.get('initialized', False):
                    logger.info("✓ E-paper display test passed")
                else:
                    logger.warning("⚠ E-paper display not initialized (may be normal)")
            else:
                logger.warning("⚠ E-paper manager not initialized")
        except Exception as e:
            logger.warning(f"⚠ E-paper display test failed: {e}")

        # Summary
        logger.info(f"Configuration tests completed: {tests_passed}/{tests_total} passed")

        return tests_passed == tests_total

    def cleanup(self):
        """Cleanup application resources"""
        try:
            logger.info("Cleaning up application resources")

            if self.epaper_manager:
                self.epaper_manager.cleanup()

            logger.info("Application cleanup completed")

        except Exception as e:
            logger.error(f"Error during cleanup: {e}")

def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description="AI News E-paper Display")
    parser.add_argument("--config", help="Path to config.yml file")
    parser.add_argument("--test", action="store_true", help="Run configuration tests")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode (save debug images)")
    parser.add_argument("--dry-run", action="store_true", help="Run without displaying on e-paper")
    parser.add_argument("--console", action="store_true", help="Run in console mode (no e-paper)")

    args = parser.parse_args()

    try:
        # Initialize application
        app = AINewsDisplay(args.config)

        # Run tests if requested
        if args.test:
            success = app.test_configuration()
            sys.exit(0 if success else 1)

        # Dry run mode
        if args.dry_run:
            logger.info("Running in dry-run mode")
            articles = app.fetch_and_process_news()
            current_time = datetime.now()
            image = app.create_display_image(articles, current_time)

            if image and args.debug:
                app.image_renderer.save_debug_image(image, "dry_run.png")

            if articles:
                print(f"Successfully processed {articles.count()} articles")
                for article in articles.to_list()[:5]:  # Show first 5
                    print(f"  - [{article.source}] {article.title}")
            else:
                print("No articles found")
            sys.exit(0)

        # Console mode
        if args.console:
            logger.info("Running in console mode")
            articles = app.fetch_and_process_news()

            if articles and not articles.is_empty():
                print(f"=== AI NEWS ({datetime.now().strftime('%Y-%m-%d %H:%M')}) ===")
                for i, article in enumerate(articles.to_list(), 1):
                    print(f"{i}. [{article.source}] {article.title}")
                    print(f"   Published: {article.published_at.strftime('%m-%d %H:%M')}")
                    if article.description:
                        desc = article.description[:100] + "..." if len(article.description) > 100 else article.description
                        print(f"   {desc}")
                    print()
            else:
                print("No AI news articles found")
            sys.exit(0)

        # Normal operation
        logger.info("Starting normal operation")
        success = app.run_update(save_debug=args.debug)

        # Cleanup
        app.cleanup()

        sys.exit(0 if success else 1)

    except KeyboardInterrupt:
        logger.info("Operation interrupted by user")
        sys.exit(130)

    except Exception as e:
        logger.error(f"Application failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()