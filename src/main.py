#!/usr/bin/env python3
"""
AI News E-paper Display - Main Application
Main entry point for fetching, processing, and displaying AI news on e-paper
"""

import sys
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, List

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from config import Config, setup_logging
from rss_sources import RSSSourceManager
from render import ImageRenderer
from epaper_driver import EpaperManager
from news_model import ArticleCollection
from content_summarizer import ContentProcessor
from pagination import PaginationManager
from offline_cache import OfflineCacheManager
from network_detector import NetworkDetector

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
        self.pagination_manager: Optional[PaginationManager] = None
        self.content_processor: Optional[ContentProcessor] = None
        self.offline_cache: Optional[OfflineCacheManager] = None
        self.network_detector: Optional[NetworkDetector] = None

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

            # Initialize pagination manager
            self.pagination_manager = PaginationManager(self.config)
            logger.info("Pagination manager initialized")

            # Initialize content processor
            self.content_processor = ContentProcessor(self.config)
            logger.info("Content processor initialized")

            # Initialize offline cache manager
            self.offline_cache = OfflineCacheManager(self.config)
            logger.info("Offline cache manager initialized")

            # Initialize network detector
            self.network_detector = NetworkDetector(timeout=self.config.network.timeout_seconds)
            logger.info("Network detector initialized")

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

            # Update pagination manager with new articles
            self.pagination_manager.set_articles(articles.to_list())

            # Get articles for current page if pagination is enabled
            if self.config.refresh.pagination_mode:
                current_articles = self.pagination_manager.get_current_page_articles()
                page_info = self.pagination_manager.get_page_info()
                logger.info(f"Pagination mode: showing {len(current_articles)} articles, {page_info}")
                return ArticleCollection(current_articles)
            else:
                logger.info(f"Successfully fetched and processed {articles.count()} articles")
                return articles

        except Exception as e:
            logger.error(f"Failed to fetch and process news: {e}")
            return None

    def check_and_cycle_page(self) -> bool:
        """
        Check if it's time to cycle to next page and do so if needed

        Returns:
            True if page changed, False otherwise
        """
        try:
            if self.config.refresh.pagination_mode and self.pagination_manager:
                if self.pagination_manager.should_cycle_to_next_page():
                    if self.pagination_manager.cycle_to_next_page():
                        page_info = self.pagination_manager.get_page_info()
                        logger.info(f"Cycled to {page_info}")
                        return True
            return False
        except Exception as e:
            logger.error(f"Failed to check page cycling: {e}")
            return False

    def fetch_and_process_summaries(self) -> Optional[List]:
        """
        Fetch news and generate AI summaries

        Returns:
            List of article summaries or None if failed
        """
        try:
            logger.info("Starting news fetch and summarization process")

            # Step 1: Fetch articles from RSS sources
            articles = self.rss_manager.fetch_all_articles()

            if articles.is_empty():
                logger.warning("No articles fetched from any source")
                return None

            logger.info(f"Successfully fetched {articles.count()} articles from RSS sources")

            # Step 2: Process articles and generate summaries
            if self.config.content_processing.enable_summarization:
                max_process = self.config.content_processing.max_articles_to_process
                logger.info(f"Generating AI summaries for up to {max_process} articles")

                summaries = self.content_processor.process_articles(
                    articles.to_list(),
                    max_articles=max_process
                )

                logger.info(f"Generated {len(summaries)} AI summaries")
                return summaries
            else:
                # If summarization is disabled, convert articles to simple summary objects
                from content_summarizer import ArticleSummary
                summaries = []
                for article in articles.to_list()[:6]:  # Limit to 6 for display
                    summary = ArticleSummary(
                        original_article=article,
                        summary=article.description or article.title,
                        key_points=[],
                        content_length=0,
                        summary_length=len(article.description or article.title),
                        processing_time=0
                    )
                    summaries.append(summary)

                logger.info(f"Created {len(summaries)} simple summaries (AI disabled)")
                return summaries

        except Exception as e:
            logger.error(f"Failed to fetch and process summaries: {e}")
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

    def create_summary_image(self, summaries: Optional[List], current_time: datetime) -> Optional:
        """
        Create display image from article summaries

        Args:
            summaries: List of article summaries to display
            current_time: Current datetime

        Returns:
            PIL image or None if failed
        """
        try:
            logger.info("Creating summary display image")

            if summaries is None or len(summaries) == 0:
                # Render empty state
                image = self.image_renderer.render_empty_state(current_time)
                logger.info("Created empty state image")
            else:
                # Get page info for single article mode
                page_info = None
                if hasattr(self.config, 'content_processing') and self.config.content_processing.single_article_mode:
                    page_info = self.pagination_manager.get_page_info()
                    # Set page info in renderer
                    self.image_renderer._page_info = page_info

                # Render summaries
                image = self.image_renderer.render_summaries(summaries, current_time)
                logger.info(f"Created summary image with {len(summaries)} articles")

            return image

        except Exception as e:
            logger.error(f"Failed to create summary image: {e}")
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

    def run_intelligent_update(self, save_debug: bool = False, check_pagination: bool = True, use_summaries: bool = None) -> bool:
        """
        Run intelligent update with online/offline mode detection

        Args:
            save_debug: Whether to save debug images
            check_pagination: Whether to check for page cycling
            use_summaries: Whether to use AI summaries (None = auto from config)

        Returns:
            True if update successful, False otherwise
        """
        try:
            # Check network status
            network_status = self.network_detector.get_network_status()
            is_online = network_status['internet_available']
            cache_available = self.offline_cache.is_cache_available() if self.offline_cache else False
            cache_fresh = self.offline_cache.is_cache_fresh() if self.offline_cache else False

            logger.info(f"Network status: {network_status['overall_status']}, Cache available: {cache_available}, Cache fresh: {cache_fresh}")

            if is_online:
                # Online mode: fetch fresh content
                logger.info("Running in online mode - fetching fresh content")
                success = self.run_update(save_debug, check_pagination, use_summaries)

                if success and self.offline_cache:
                    # Cache the successful results for offline use
                    try:
                        articles = self.fetch_and_process_news()
                        if articles and not articles.is_empty():
                            summaries = self.content_processor.process_articles(articles.to_list()[:self.config.content_processing.max_articles_to_process])
                            if summaries:
                                self.offline_cache.cache_articles(articles.to_list(), summaries)
                                logger.info("Cached fresh content for offline use")
                    except Exception as e:
                        logger.warning(f"Failed to cache content: {e}")

                return success

            else:
                # Offline mode: use cached content
                if cache_available and cache_fresh:
                    logger.info("Running in offline mode with fresh cached content")
                    return self._run_offline_update(save_debug, check_pagination)
                elif cache_available:
                    logger.warning("Running in offline mode with stale cached content")
                    return self._run_offline_update(save_debug, check_pagination, show_stale_warning=True)
                else:
                    logger.error("No network connection and no cached content available")
                    return self.display_error_message("⚠️ 无网络连接且无缓存内容", save_debug)

        except Exception as e:
            logger.error(f"Intelligent update failed: {e}")
            return self.display_error_message(f"更新失败: {str(e)[:50]}...", save_debug)

    def _run_offline_update(self, save_debug: bool = False, check_pagination: bool = True, show_stale_warning: bool = False) -> bool:
        """
        Run update using cached content

        Args:
            save_debug: Whether to save debug images
            check_pagination: Whether to check for page cycling
            show_stale_warning: Whether to show stale content warning

        Returns:
            True if update successful, False otherwise
        """
        try:
            if not self.offline_cache:
                logger.error("Offline cache not available")
                return False

            # Get cached articles
            cached_articles = self.offline_cache.get_fresh_articles(count=20)
            if not cached_articles:
                logger.error("No cached articles available")
                return False

            # Convert cached data to Article objects and summaries
            from content_summarizer import ArticleSummary
            from news_model import Article
            from datetime import datetime

            articles = []
            summaries = []

            for cached_data in cached_articles[:self.config.content_processing.max_articles_to_process]:
                # Create Article object
                article = Article(
                    title=cached_data['title'],
                    link=cached_data['link'],
                    description=cached_data.get('description', ''),
                    source=cached_data['source'],
                    published_at=datetime.fromisoformat(cached_data['published_at']) if cached_data['published_at'] else None
                )
                articles.append(article)

                # Create ArticleSummary object if summary data exists
                if cached_data.get('summary'):
                    summary = ArticleSummary(
                        title=cached_data['title'],
                        summary=cached_data['summary']['content'],
                        key_points=cached_data['summary']['key_points'],
                        original_article=article
                    )
                    summaries.append(summary)

            if not articles:
                logger.error("No valid cached articles found")
                return False

            # Set up pagination with cached content
            if hasattr(self.config, 'content_processing') and self.config.content_processing.single_article_mode:
                self.pagination_manager.set_summaries(summaries)
            else:
                article_collection = ArticleCollection()
                for article in articles:
                    article_collection.add_article(article)
                self.pagination_manager.set_articles(article_collection)

            # Check for pagination cycling
            if check_pagination and self.pagination_manager.should_cycle_to_next_page():
                self.pagination_manager.cycle_to_next_page()
                logger.info(f"Cycled to {self.pagination_manager.get_page_info()}")

            # Create display image
            current_time = datetime.now()

            if hasattr(self.config, 'content_processing') and self.config.content_processing.single_article_mode:
                # Get current page summaries
                current_summaries = self.pagination_manager.get_current_page_summaries()
                if show_stale_warning and current_summaries:
                    # Add stale warning to first article
                    first_summary = current_summaries[0]
                    if first_summary.summary:
                        first_summary.summary = "⚠️ [离线模式] " + first_summary.summary

                image = self.create_summary_image(current_summaries, current_time)
            else:
                # Get current page articles
                current_articles = self.pagination_manager.get_current_page_articles()
                if show_stale_warning and current_articles and not current_articles.is_empty():
                    # Add stale warning by modifying display content
                    pass  # Could modify display content if needed

                image = self.create_display_image(current_articles, current_time)

            if image is None:
                logger.error("Failed to create display image from cached content")
                return False

            # Display on e-paper
            success = self.epaper_manager.show_image(image, save_debug)

            if success:
                content_type = "summaries" if hasattr(self.config, 'content_processing') and self.config.content_processing.single_article_mode else "articles"
                article_count = len(summaries) if summaries else len(articles)
                logger.info(f"Successfully displayed cached {content_type} ({article_count} items)")
            else:
                logger.error("Failed to display cached content")

            return success

        except Exception as e:
            logger.error(f"Offline update failed: {e}")
            return False

    def run_update(self, save_debug: bool = False, check_pagination: bool = True, use_summaries: bool = None) -> bool:
        """
        Run a complete update cycle

        Args:
            save_debug: Whether to save debug images
            check_pagination: Whether to check for page cycling
            use_summaries: Whether to use AI summaries (None = auto from config)

        Returns:
            True if update successful, False otherwise
        """
        try:
            logger.info("Starting update cycle")
            start_time = datetime.now()

            # Determine if we should use summaries
            if use_summaries is None:
                use_summaries = self.config.content_processing.enable_summarization

            # Step 1: Check if we need to cycle to next page (pagination mode)
            page_changed = False
            if check_pagination:
                page_changed = self.check_and_cycle_page()

            # Step 2: Fetch and process content
            if use_summaries:
                # AI summary mode
                if page_changed and self.pagination_manager:
                    # Page changed, get new summaries for current page
                    current_summaries = self.pagination_manager.get_current_page_summaries()
                    summaries = current_summaries
                    logger.info(f"Page changed - displaying {len(current_summaries)} summaries")
                else:
                    # Normal fetch or initial load
                    summaries = self.fetch_and_process_summaries()
                    # Update pagination manager with summaries
                    if summaries and self.pagination_manager:
                        self.pagination_manager.set_summaries(summaries)

                content_type = "summaries"
                content_count = len(summaries) if summaries else 0
            else:
                # Regular article mode
                if page_changed and self.pagination_manager:
                    # Page changed, get new articles for current page
                    current_articles = self.pagination_manager.get_current_page_articles()
                    articles = ArticleCollection(current_articles)
                    logger.info(f"Page changed - displaying {len(current_articles)} articles")
                else:
                    # Normal fetch or initial load
                    articles = self.fetch_and_process_news()

                summaries = None
                content_type = "articles"
                content_count = len(articles.to_list()) if articles else 0

            # Step 3: Create display image
            current_time = datetime.now()
            if use_summaries:
                image = self.create_summary_image(summaries, current_time)
            else:
                articles = ArticleCollection(summaries[0].original_article for summary in summaries) if summaries else None
                image = self.create_display_image(articles, current_time)

            if image is None:
                # Display error if image creation failed
                error_msg = "Failed to create display image"
                return self.display_error_message(error_msg, save_debug)

            # Step 4: Display image
            success = self.display_image(image, save_debug)

            # Step 5: Log completion
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()

            if success:
                page_info = self.pagination_manager.get_page_info() if self.pagination_manager and not use_summaries else ""
                mode_info = "AI Summary" if use_summaries else "Article"
                duration_info = f"Update completed successfully in {duration:.1f}s - {content_count} {content_type} displayed ({mode_info})"
                if page_info:
                    duration_info += f" ({page_info})"
                logger.info(duration_info)
            else:
                logger.error(f"Update failed after {duration:.1f}s")

            return success

        except Exception as e:
            logger.error(f"Update cycle failed: {e}")
            return self.display_error_message(f"Update failed: {str(e)}", save_debug)

    def run_continuous_mode(self, save_debug: bool = False) -> None:
        """
        Run in continuous mode, handling both content updates and page cycling

        Args:
            save_debug: Whether to save debug images
        """
        try:
            logger.info("Starting continuous mode")

            # Initial update
            self.run_update(save_debug=save_debug, check_pagination=False)

            # Main loop
            import time
            while True:
                time.sleep(60)  # Check every minute

                # Check if we need to cycle page or update content
                if self.pagination_manager and self.config.refresh.pagination_mode:
                    if self.pagination_manager.should_cycle_to_next_page():
                        # Just cycle to next page without fetching new content
                        if self.pagination_manager.cycle_to_next_page():
                            self.run_update(save_debug=save_debug, check_pagination=False)
                else:
                    # Normal content update
                    self.run_update(save_debug=save_debug, check_pagination=True)

        except KeyboardInterrupt:
            logger.info("Continuous mode interrupted by user")
        except Exception as e:
            logger.error(f"Continuous mode failed: {e}")
            raise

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
    parser.add_argument("--continuous", action="store_true", help="Run in continuous mode with pagination")
    parser.add_argument("--next-page", action="store_true", help="Force cycle to next page")
    parser.add_argument("--pagination-status", action="store_true", help="Show pagination status")
    parser.add_argument("--summaries", action="store_true", help="Use AI summaries instead of headlines")
    parser.add_argument("--test-summaries", action="store_true", help="Test AI summarization with dry run")

    args = parser.parse_args()

    try:
        # Initialize application
        app = AINewsDisplay(args.config)

        # Run tests if requested
        if args.test:
            success = app.test_configuration()
            sys.exit(0 if success else 1)

        # Test summaries mode
        if args.test_summaries:
            logger.info("Running AI summarization test")
            summaries = app.fetch_and_process_summaries()

            if summaries:
                print(f"Successfully generated {len(summaries)} AI summaries:")
                for i, summary in enumerate(summaries, 1):
                    article = summary.original_article
                    print(f"\n{i}. [{article.source}] {article.title}")
                    print(f"   Summary: {summary.summary}")
                    if summary.key_points:
                        print(f"   Key points:")
                        for point in summary.key_points:
                            print(f"   • {point}")
                    print(f"   Processing time: {summary.processing_time:.2f}s")

                # Create and save debug image
                current_time = datetime.now()
                image = app.create_summary_image(summaries, current_time)
                if image and args.debug:
                    app.image_renderer.save_debug_image(image, "summaries_test.png")
                    print(f"\nDebug image saved: debug_images/summaries_test.png")
            else:
                print("Failed to generate summaries")

            app.cleanup()
            sys.exit(0)

        # Dry run mode
        if args.dry_run:
            logger.info("Running in dry-run mode")
            use_summaries = args.summaries
            if use_summaries:
                summaries = app.fetch_and_process_summaries()
                if summaries:
                    current_time = datetime.now()
                    image = app.create_summary_image(summaries, current_time)
                    if image and args.debug:
                        app.image_renderer.save_debug_image(image, "dry_run_summaries.png")
                    print(f"Successfully processed {len(summaries)} AI summaries")
                else:
                    print("No summaries generated")
            else:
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

        # Handle pagination status
        if args.pagination_status:
            if app.pagination_manager:
                status = app.pagination_manager.get_status()
                print("=== 分页状态 ===")
                print(f"总文章数: {status['total_articles']}")
                print(f"当前页: {status['current_page'] + 1}/{status['total_pages']}")
                print(f"当前页文章数: {status['articles_on_current_page']}")
                print(f"分页模式: {'启用' if status['pagination_enabled'] else '禁用'}")
                if status['last_cycle_time']:
                    print(f"上次切换时间: {status['last_cycle_time']}")
                if status['next_cycle_in_minutes'] > 0:
                    print(f"下次切换时间: {status['next_cycle_in_minutes']:.1f}分钟")
            else:
                print("分页管理器未初始化")
            sys.exit(0)

        # Handle next page
        if args.next_page:
            success = False
            try:
                # First, fetch content if we don't have any
                articles = app.fetch_and_process_news()
                if articles is None:
                    print("无法获取新闻内容")
                    app.cleanup()
                    sys.exit(1)

                # Then try to switch page
                if app.pagination_manager:
                    if app.pagination_manager.force_next_page():
                        page_info = app.pagination_manager.get_page_info()
                        print(f"已切换到 {page_info}")
                        # Get articles for new page
                        current_articles = app.pagination_manager.get_current_page_articles()
                        articles = ArticleCollection(current_articles)
                        # Display the new page
                        current_time = datetime.now()
                        image = app.create_display_image(articles, current_time)
                        if image:
                            success = app.display_image(image, save_debug=args.debug)
                            if success:
                                article_count = len(current_articles)
                                print(f"成功显示第{page_info}，{article_count}篇文章")
                            else:
                                print("显示图片失败")
                        else:
                            print("创建图片失败")
                    else:
                        print("无法切换到下一页（可能只有一页）")
                        # Still show current page
                        success = app.run_update(save_debug=args.debug, check_pagination=False)
                else:
                    print("分页管理器未初始化")
            except Exception as e:
                print(f"页面切换失败: {e}")

            app.cleanup()
            sys.exit(0 if success else 1)

        # Continuous mode
        if args.continuous:
            logger.info("Starting continuous mode")
            try:
                app.run_continuous_mode(save_debug=args.debug)
            finally:
                app.cleanup()
            sys.exit(0)

        # Normal operation
        logger.info("Starting normal operation")
        use_summaries = args.summaries
        success = app.run_update(save_debug=args.debug, use_summaries=use_summaries)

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