#!/usr/bin/env python3
"""
Content Manager
Manages article fetching, processing, and storage independently from display
"""

import json
import logging
import random
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional, Dict, Any
import threading

from news_model import Article, ArticleCollection
from content_summarizer import ArticleSummary
from config import Config
from rss_sources import RSSSourceManager
from content_summarizer import ContentProcessor
from enhanced_content_processor import EnhancedContentProcessor
from offline_cache import OfflineCacheManager

logger = logging.getLogger(__name__)


class ContentManager:
    """Manages content fetching, processing and storage independently"""

    def __init__(self, config: Config):
        """
        Initialize content manager

        Args:
            config: Application configuration
        """
        self.config = config
        self.rss_manager = RSSSourceManager(config)

        # Use enhanced content processor for filtering and quality control
        if config.content_processing.enable_content_filtering:
            self.content_processor = EnhancedContentProcessor(config)
        else:
            self.content_processor = ContentProcessor(config)

        self.offline_cache = OfflineCacheManager(config)

        # Content storage
        self.articles: List[Article] = []
        self.summaries: List[ArticleSummary] = []
        self.displayed_summaries: List[str] = []  # Track displayed article IDs
        self.last_fetch_time = 0
        self.last_display_index = 0

        # File paths
        self.content_file = Path("data/current_content.json")
        self.display_history_file = Path("data/display_history.json")

        # Ensure data directory exists
        self.content_file.parent.mkdir(exist_ok=True)

        # Thread safety
        self._lock = threading.Lock()

        # Load existing content
        self._load_content()
        self._load_display_history()

        logger.info("Content manager initialized")

    def fetch_and_process_content(self) -> bool:
        """
        Fetch and process new content from RSS sources
        This should be called periodically (e.g., every 10 minutes)

        Returns:
            True if new content was fetched and processed successfully
        """
        try:
            logger.info("Starting content fetch and processing")

            # Check if enough time has passed since last fetch
            current_time = time.time()
            if current_time - self.last_fetch_time < self.config.refresh.interval_minutes * 60:
                logger.debug("Content fetch too recent, skipping")
                return False

            # Fetch articles from RSS sources
            logger.info("Fetching articles from RSS sources")
            articles = self._fetch_articles()
            if not articles or articles.is_empty():
                logger.warning("No articles fetched from RSS sources")
                return False

            # Process articles (generate summaries)
            logger.info(f"Processing {articles.count()} articles")
            summaries = self.content_processor.process_articles(
                articles.to_list()[:self.config.content_processing.max_articles_to_process]
            )

            if not summaries:
                logger.warning("No summaries generated")
                return False

            # Update content storage
            with self._lock:
                self.articles = articles.to_list()
                self.summaries = summaries
                self.last_fetch_time = current_time

                # Save to files
                self._save_content()

            # Cache for offline use
            if self.offline_cache:
                self.offline_cache.cache_articles(self.articles, self.summaries)

            logger.info(f"Content fetch completed: {len(self.articles)} articles, {len(self.summaries)} summaries")
            return True

        except Exception as e:
            logger.error(f"Content fetch and processing failed: {e}")
            return False

    def _fetch_articles(self) -> Optional[ArticleCollection]:
        """Fetch articles from RSS sources"""
        try:
            articles = self.rss_manager.fetch_all_articles()
            if articles and not articles.is_empty():
                logger.info(f"Fetched {articles.count()} articles from RSS sources")
                return articles
            return None
        except Exception as e:
            logger.error(f"Failed to fetch articles: {e}")
            return None

    def get_next_summary(self) -> Optional[ArticleSummary]:
        """
        Get next summary for display
        This should be called frequently (e.g., every 1 minute)

        Returns:
            Next article summary to display, or None if no content available
        """
        try:
            with self._lock:
                # If we have summaries that haven't been displayed
                if self.summaries:
                    # Get undisplayed summaries
                    undisplayed = []
                    for summary in self.summaries:
                        summary_id = self._get_summary_id(summary)
                        if summary_id not in self.displayed_summaries:
                            undisplayed.append(summary)

                    if undisplayed:
                        # Return next undisplayed summary
                        summary = undisplayed[0]
                        summary_id = self._get_summary_id(summary)
                        self.displayed_summaries.append(summary_id)
                        self.last_display_index += 1

                        logger.info(f"Displaying new article: {summary.original_article.title[:50]}...")
                        self._save_display_history()
                        return summary

                    # If all summaries have been displayed, reset and start over
                    if len(self.displayed_summaries) >= len(self.summaries):
                        logger.info("All articles displayed, resetting display history")
                        self.displayed_summaries = []
                        self.last_display_index = 0
                        self._save_display_history()

                        # Return first summary again
                        if self.summaries:
                            summary = self.summaries[0]
                            summary_id = self._get_summary_id(summary)
                            self.displayed_summaries.append(summary_id)
                            self.last_display_index = 1

                            logger.info(f"Displaying first article again: {summary.original_article.title[:50]}...")
                            return summary

                # If no current summaries, try to use cached content
                if self.offline_cache and self.offline_cache.is_cache_available():
                    logger.info("Using cached content for display")
                    cached_articles = self.offline_cache.get_fresh_articles(count=20)
                    if cached_articles:
                        # Convert cached articles to summaries
                        summaries = self._convert_cached_to_summaries(cached_articles)
                        if summaries:
                            # Pick a random summary
                            summary = random.choice(summaries)
                            logger.info(f"Displaying random cached article: {summary.original_article.title[:50]}...")
                            return summary

                return None

        except Exception as e:
            logger.error(f"Failed to get next summary: {e}")
            return None

    def get_random_summary(self) -> Optional[ArticleSummary]:
        """
        Get a random summary from available content
        Used when no new content is available

        Returns:
            Random article summary, or None if no content available
        """
        try:
            with self._lock:
                if self.summaries:
                    # Get a random summary from current content
                    summary = random.choice(self.summaries)
                    logger.info(f"Displaying random article: {summary.original_article.title[:50]}...")
                    return summary

                # Try cached content
                if self.offline_cache and self.offline_cache.is_cache_available():
                    cached_articles = self.offline_cache.get_fresh_articles(count=20)
                    if cached_articles:
                        summaries = self._convert_cached_to_summaries(cached_articles)
                        if summaries:
                            summary = random.choice(summaries)
                            logger.info(f"Displaying random cached article: {summary.original_article.title[:50]}...")
                            return summary

                return None

        except Exception as e:
            logger.error(f"Failed to get random summary: {e}")
            return None

    def _get_summary_id(self, summary: ArticleSummary) -> str:
        """Generate unique ID for a summary"""
        return f"{summary.original_article.source}_{summary.original_article.title}_{summary.original_article.published_at.isoformat() if summary.original_article.published_at else 'no_date'}"

    def _convert_cached_to_summaries(self, cached_articles: List[Dict]) -> List[ArticleSummary]:
        """Convert cached article data to ArticleSummary objects"""
        summaries = []
        for cached_data in cached_articles:
            try:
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
                        content_length=len(cached_data.get('content', '')),
                        summary_length=len(cached_data['summary']['content']),
                        processing_time=cached_data['summary'].get('processing_time', 0.0)
                    )
                    summaries.append(summary)

            except Exception as e:
                logger.warning(f"Failed to convert cached article to summary: {e}")
                continue

        return summaries

    def _load_content(self):
        """Load current content from file"""
        try:
            if self.content_file.exists():
                with open(self.content_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                # Convert JSON data back to objects
                self.last_fetch_time = data.get('last_fetch_time', 0)
                self.last_display_index = data.get('last_display_index', 0)

                # Load articles (simplified version - we mainly need summaries)
                self.articles = []  # Could implement full article loading if needed

                logger.debug("Loaded current content from file")
            else:
                logger.debug("No existing content file found")

        except Exception as e:
            logger.warning(f"Failed to load content from file: {e}")

    def _save_content(self):
        """Save current content to file"""
        try:
            data = {
                'last_fetch_time': self.last_fetch_time,
                'last_display_index': self.last_display_index,
                'article_count': len(self.articles),
                'summary_count': len(self.summaries),
                'last_updated': datetime.now().isoformat()
            }

            with open(self.content_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            logger.debug("Saved current content to file")

        except Exception as e:
            logger.warning(f"Failed to save content to file: {e}")

    def _load_display_history(self):
        """Load display history from file"""
        try:
            if self.display_history_file.exists():
                with open(self.display_history_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                self.displayed_summaries = data.get('displayed_summaries', [])
                logger.debug(f"Loaded display history: {len(self.displayed_summaries)} displayed articles")
        except Exception as e:
            logger.warning(f"Failed to load display history: {e}")
            self.displayed_summaries = []

    def _save_display_history(self):
        """Save display history to file"""
        try:
            data = {
                'displayed_summaries': self.displayed_summaries,
                'last_display_index': self.last_display_index,
                'last_updated': datetime.now().isoformat()
            }

            with open(self.display_history_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            logger.debug("Saved display history to file")

        except Exception as e:
            logger.warning(f"Failed to save display history: {e}")

    def get_status(self) -> Dict[str, Any]:
        """Get current content manager status"""
        with self._lock:
            return {
                'total_articles': len(self.articles),
                'total_summaries': len(self.summaries),
                'displayed_count': len(self.displayed_summaries),
                'last_fetch_time': datetime.fromtimestamp(self.last_fetch_time).isoformat() if self.last_fetch_time > 0 else None,
                'last_display_index': self.last_display_index,
                'cache_available': self.offline_cache.is_cache_available() if self.offline_cache else False,
                'cache_fresh': self.offline_cache.is_cache_fresh() if self.offline_cache else False,
                'undisplayed_count': len(self.summaries) - len(self.displayed_summaries)
            }

    def force_refresh(self) -> bool:
        """Force immediate content refresh"""
        logger.info("Force refreshing content")
        self.last_fetch_time = 0  # Reset fetch time to force refresh
        return self.fetch_and_process_content()

    def reset_display_history(self):
        """Reset display history to start showing articles from beginning"""
        with self._lock:
            self.displayed_summaries = []
            self.last_display_index = 0
            self._save_display_history()
            logger.info("Display history reset")