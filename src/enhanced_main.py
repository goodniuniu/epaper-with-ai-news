#!/usr/bin/env python3
"""
Enhanced AI News E-paper Display - Main Application
Integrates all optimization enhancements for improved performance and user experience
"""

import sys
import logging
import asyncio
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from config import Config, setup_logging
from rss_sources import RSSSourceManager
from epaper_driver import EpaperManager
from news_model import ArticleCollection
from enhanced_ai_summarizer import EnhancedAISummarizer
from async_content_processor import AsyncContentManager
from multi_level_cache import MultiLevelCache
from enhanced_renderer import EnhancedImageRenderer
from system_health_monitor import HealthMonitor
from pagination import PaginationManager
from offline_cache import OfflineCacheManager
from network_detector import NetworkDetector

# Configure module logger
logger = logging.getLogger(__name__)

class EnhancedAINewsDisplay:
    """Enhanced AI news display application with all optimizations"""

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize the enhanced AI news display application

        Args:
            config_path: Optional path to config.yml file
        """
        self.config: Optional[Config] = None
        self.rss_manager: Optional[RSSSourceManager] = None
        self.enhanced_renderer: Optional[EnhancedImageRenderer] = None
        self.epaper_manager: Optional[EpaperManager] = None
        self.pagination_manager: Optional[PaginationManager] = None
        self.content_processor: Optional[AsyncContentManager] = None
        self.offline_cache: Optional[OfflineCacheManager] = None
        self.network_detector: Optional[NetworkDetector] = None
        self.ai_summarizer: Optional[EnhancedAISummarizer] = None
        self.cache: Optional[MultiLevelCache] = None
        self.health_monitor: Optional[HealthMonitor] = None

        # Performance tracking
        self.performance_stats = {
            'total_updates': 0,
            'successful_updates': 0,
            'avg_update_time': 0.0,
            'last_update_time': None
        }

        try:
            # Load configuration
            self.config = Config(config_path)
            logger.info(f"Loaded configuration from {self.config.config_path}")

            # Setup logging
            setup_logging(self.config)
            logger.info("Logging system initialized")

            # Initialize components
            self._initialize_enhanced_components()

            # Setup health monitoring
            self._setup_health_monitoring()

            logger.info("Enhanced AI News Display application initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize application: {e}")
            raise

    def _initialize_enhanced_components(self):
        """Initialize enhanced application components"""
        try:
            # Initialize basic components
            self.rss_manager = RSSSourceManager(self.config)
            logger.info("RSS manager initialized")

            # Initialize enhanced AI summarizer
            try:
                self.ai_summarizer = EnhancedAISummarizer(self.config)
                logger.info("Enhanced AI summarizer initialized")
            except Exception as e:
                logger.warning(f"Enhanced AI summarizer initialization failed: {e}")

            # Initialize multi-level cache
            self.cache = MultiLevelCache(self.config)
            logger.info("Multi-level cache initialized")

            # Initialize async content processor
            self.content_processor = AsyncContentManager(self.config)
            logger.info("Async content processor initialized")

            # Initialize enhanced renderer
            self.enhanced_renderer = EnhancedImageRenderer(self.config)
            logger.info("Enhanced renderer initialized")

            # Initialize e-paper manager
            self.epaper_manager = EpaperManager(self.config.epaper_driver.existing_project_path)
            logger.info("E-paper manager initialized")

            # Initialize pagination manager
            self.pagination_manager = PaginationManager(self.config)
            logger.info("Pagination manager initialized")

            # Initialize offline cache manager
            self.offline_cache = OfflineCacheManager(self.config)
            logger.info("Offline cache manager initialized")

            # Initialize network detector
            self.network_detector = NetworkDetector(timeout=self.config.network.timeout_seconds)
            logger.info("Network detector initialized")

        except Exception as e:
            logger.error(f"Failed to initialize enhanced components: {e}")
            raise

    def _setup_health_monitoring(self):
        """Setup system health monitoring"""
        try:
            self.health_monitor = HealthMonitor(self.config)
            self.health_monitor.set_cache(self.cache)

            # Add alert callback
            def handle_alert(alert):
                logger.warning(f"Health Alert [{alert['severity']}]: {alert['message']}")

            self.health_monitor.add_alert_callback(handle_alert)

            # Start health monitoring
            if hasattr(self.config, 'health_monitor') and self.config.health_monitor.enabled:
                self.health_monitor.start_monitoring()
                logger.info("Health monitoring started")

        except Exception as e:
            logger.warning(f"Failed to setup health monitoring: {e}")

    async def fetch_and_process_news_async(self) -> Optional[List]:
        """
        Fetch and process news using async processing

        Returns:
            List of article summaries or None if failed
        """
        try:
            logger.info("Starting async news fetch and processing")

            # Step 1: Fetch articles from RSS sources
            articles = self.rss_manager.fetch_all_articles()

            if articles.is_empty():
                logger.warning("No articles fetched from any source")
                return None

            logger.info(f"Successfully fetched {articles.count()} articles from RSS sources")

            # Step 2: Process articles asynchronously
            if self.config.content_processing.enable_summarization:
                max_process = self.config.content_processing.max_articles_to_process
                logger.info(f"Async processing up to {max_process} articles")

                summaries = await self.content_processor.process_articles_async(
                    articles.to_list(),
                    max_articles=max_process
                )

                logger.info(f"Async processed {len(summaries)} articles")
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
            logger.error(f"Failed to fetch and process news async: {e}")
            return None

    def run_intelligent_update_enhanced(self, save_debug: bool = False) -> bool:
        """
        Run enhanced intelligent update with all optimizations

        Args:
            save_debug: Whether to save debug images

        Returns:
            True if update successful, False otherwise
        """
        start_time = datetime.now()

        try:
            # Check network status
            network_status = self.network_detector.get_network_status()
            is_online = network_status['internet_available']
            cache_available = self.offline_cache.is_cache_available() if self.offline_cache else False
            cache_fresh = self.offline_cache.is_cache_fresh() if self.offline_cache else False

            logger.info(f"Network: {network_status['overall_status']}, Cache: {'available' if cache_available else 'unavailable'}, {'fresh' if cache_fresh else 'stale'}")

            if is_online:
                # Online mode: Use enhanced async processing
                logger.info("Running in enhanced online mode")
                success = self._run_enhanced_online_update(save_debug)

                if success and self.offline_cache:
                    # Cache the successful results
                    self._cache_update_results()

                return success
            else:
                # Offline mode: Use cached content
                if cache_available and cache_fresh:
                    logger.info("Running in offline mode with fresh cached content")
                    return self._run_offline_update_enhanced(save_debug)
                elif cache_available:
                    logger.warning("Running in offline mode with stale cached content")
                    return self._run_offline_update_enhanced(save_debug, show_stale_warning=True)
                else:
                    logger.error("No network connection and no cached content available")
                    return self._display_system_status("⚠️ 无网络连接且无缓存内容", save_debug)

        except Exception as e:
            logger.error(f"Enhanced intelligent update failed: {e}")
            return self._display_system_status(f"更新失败: {str(e)[:50]}...", save_debug)

        finally:
            # Update performance statistics
            self._update_performance_stats(start_time, success if 'success' in locals() else False)

    def _run_enhanced_online_update(self, save_debug: bool) -> bool:
        """Run enhanced online update"""
        try:
            # Use async processing
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

            try:
                summaries = loop.run_until_complete(self.fetch_and_process_news_async())
            finally:
                loop.close()

            if summaries and self.pagination_manager:
                # Update pagination with summaries
                self.pagination_manager.set_summaries(summaries)

                # Get current page summaries
                current_summaries = self.pagination_manager.get_current_page_summaries()

                # Create enhanced display image
                current_time = datetime.now()
                reading_progress = self._calculate_reading_progress(current_summaries)

                image = self.enhanced_renderer.render_summaries_enhanced(
                    current_summaries,
                    current_time,
                    reading_progress=reading_progress
                )

                if image:
                    return self.epaper_manager.show_image(image, save_debug)

            return False

        except Exception as e:
            logger.error(f"Enhanced online update failed: {e}")
            return False

    def _run_offline_update_enhanced(self, save_debug: bool, show_stale_warning: bool = False) -> bool:
        """Run enhanced offline update"""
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

                # Create ArticleSummary object if summary data exists
                if cached_data.get('summary'):
                    summary = ArticleSummary(
                        original_article=article,
                        summary=cached_data['summary']['content'],
                        key_points=cached_data['summary']['key_points'],
                        content_length=len(cached_data.get('description', '')),
                        summary_length=len(cached_data['summary']['content']),
                        processing_time=0
                    )
                    summaries.append(summary)

            if not summaries:
                logger.error("No valid cached articles found")
                return False

            # Set up pagination with cached content
            if self.pagination_manager:
                self.pagination_manager.set_summaries(summaries)

                # Get current page summaries
                current_summaries = self.pagination_manager.get_current_page_summaries()

                # Add stale warning if needed
                if show_stale_warning and current_summaries:
                    for summary in current_summaries:
                        if summary.summary:
                            summary.summary = "⚠️ [离线模式] " + summary.summary

                # Create enhanced display image
                current_time = datetime.now()
                image = self.enhanced_renderer.render_summaries_enhanced(
                    current_summaries,
                    current_time
                )

                if image:
                    return self.epaper_manager.show_image(image, save_debug)

            return False

        except Exception as e:
            logger.error(f"Enhanced offline update failed: {e}")
            return False

    def _display_system_status(self, message: str, save_debug: bool) -> bool:
        """Display system status message"""
        try:
            current_time = datetime.now()
            image = self.enhanced_renderer.render_summaries_enhanced(
                [],  # Empty summaries
                current_time
            )

            # Add status message (this would need to be implemented in the renderer)
            if image:
                return self.epaper_manager.show_image(image, save_debug)

            return False

        except Exception as e:
            logger.error(f"Failed to display system status: {e}")
            return False

    def _cache_update_results(self):
        """Cache successful update results"""
        try:
            # This would cache the current state for offline use
            # Implementation depends on the specific cache structure
            pass
        except Exception as e:
            logger.warning(f"Failed to cache update results: {e}")

    def _calculate_reading_progress(self, summaries: List) -> Dict[str, float]:
        """Calculate reading progress for articles"""
        progress = {}
        for summary in summaries:
            # Mock progress calculation (in real implementation, this would track actual reading)
            progress[summary.original_article.link] = 0.0  # Start at 0%
        return progress

    def _update_performance_stats(self, start_time: datetime, success: bool):
        """Update performance statistics"""
        try:
            self.performance_stats['total_updates'] += 1
            if success:
                self.performance_stats['successful_updates'] += 1

            # Calculate average update time
            update_time = (datetime.now() - start_time).total_seconds()
            if self.performance_stats['avg_update_time'] == 0:
                self.performance_stats['avg_update_time'] = update_time
            else:
                # Simple moving average
                self.performance_stats['avg_update_time'] = (
                    self.performance_stats['avg_update_time'] * 0.8 + update_time * 0.2
                )

            self.performance_stats['last_update_time'] = datetime.now()

        except Exception as e:
            logger.error(f"Failed to update performance stats: {e}")

    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        status = {
            'application': {
                'uptime': (datetime.now() - self.performance_stats.get('start_time', datetime.now())).total_seconds() if 'start_time' in self.performance_stats else 0,
                'performance': self.performance_stats
            },
            'components': {
                'rss_manager': bool(self.rss_manager),
                'enhanced_renderer': bool(self.enhanced_renderer),
                'epaper_manager': bool(self.epaper_manager),
                'content_processor': bool(self.content_processor),
                'cache': bool(self.cache),
                'health_monitor': bool(self.health_monitor)
            }
        }

        # Add network status
        if self.network_detector:
            status['network'] = self.network_detector.get_network_status()

        # Add health status
        if self.health_monitor:
            status['health'] = self.health_monitor.get_health_summary()

        # Add cache status
        if self.cache:
            status['cache'] = self.cache.get_stats()

        return status

    def run_health_dashboard(self, save_debug: bool = False) -> bool:
        """Display health dashboard"""
        try:
            if self.health_monitor:
                image = self.health_monitor.create_health_dashboard_image()
                if image:
                    return self.epaper_manager.show_image(image, save_debug)
            return False
        except Exception as e:
            logger.error(f"Failed to display health dashboard: {e}")
            return False

    def cleanup(self):
        """Cleanup enhanced application resources"""
        try:
            logger.info("Cleaning up enhanced application resources")

            if self.health_monitor:
                self.health_monitor.stop_monitoring_service()

            if self.epaper_manager:
                self.epaper_manager.cleanup()

            if self.content_processor:
                self.content_processor.clear_cache()

            if self.cache:
                self.cache.optimize()

            logger.info("Enhanced application cleanup completed")

        except Exception as e:
            logger.error(f"Error during enhanced cleanup: {e}")

def main():
    """Main entry point for enhanced application"""
    import argparse

    parser = argparse.ArgumentParser(description="Enhanced AI News E-paper Display")
    parser.add_argument("--config", help="Path to config.yml file")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode")
    parser.add_argument("--health-dashboard", action="store_true", help="Display health dashboard")
    parser.add_argument("--test-enhancements", action="store_true", help="Run enhancement tests")
    parser.add_argument("--status", action="store_true", help="Show system status")

    args = parser.parse_args()

    try:
        # Run enhancement tests if requested
        if args.test_enhancements:
            from test_enhancements import EnhancementTester
            tester = EnhancementTester()
            success = tester.run_all_tests()
            sys.exit(0 if success else 1)

        # Initialize enhanced application
        app = EnhancedAINewsDisplay(args.config)

        # Health dashboard mode
        if args.health_dashboard:
            success = app.run_health_dashboard(save_debug=args.debug)
            app.cleanup()
            sys.exit(0 if success else 1)

        # System status mode
        if args.status:
            status = app.get_system_status()
            print(json.dumps(status, indent=2, default=str, ensure_ascii=False))
            app.cleanup()
            sys.exit(0)

        # Normal operation
        logger.info("Starting enhanced normal operation")
        success = app.run_intelligent_update_enhanced(save_debug=args.debug)

        # Cleanup
        app.cleanup()

        sys.exit(0 if success else 1)

    except KeyboardInterrupt:
        logger.info("Operation interrupted by user")
        sys.exit(130)

    except Exception as e:
        logger.error(f"Enhanced application failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    import json
    main()