#!/usr/bin/env python3
"""
RSS Sources Management
Handles fetching and parsing RSS feeds from multiple AI news sources
"""

import requests
import feedparser
import logging
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from dateutil.parser import parse as parse_date
from dateutil.tz import gettz

from news_model import Article, ArticleCollection
from config import Config, FeedConfig

logger = logging.getLogger(__name__)

class RSSSourceError(Exception):
    """Custom exception for RSS source errors"""
    pass

class RSSFeedParser:
    """Handles parsing of individual RSS feeds"""

    def __init__(self, feed_config: FeedConfig, network_config):
        """
        Initialize RSS feed parser

        Args:
            feed_config: Configuration for this specific feed
            network_config: Network configuration (timeout, retries)
        """
        self.feed_config = feed_config
        self.network_config = network_config

    def fetch_feed(self) -> Optional[Dict[str, Any]]:
        """
        Fetch RSS feed data from URL

        Returns:
            Parsed feed data or None if fetch failed
        """
        headers = {
            'User-Agent': 'AI-News-E-Paper-Reader/1.0 (Raspberry Pi; AI News Display)',
            'Accept': 'application/rss+xml, application/xml, text/xml',
            'Accept-Encoding': 'gzip, deflate',
        }

        for attempt in range(self.network_config.retries + 1):
            try:
                logger.debug(f"Fetching feed {self.feed_config.name} (attempt {attempt + 1})")

                response = requests.get(
                    self.feed_config.url,
                    headers=headers,
                    timeout=self.network_config.timeout_seconds
                )

                response.raise_for_status()

                # Parse RSS content
                feed_data = feedparser.parse(response.content)

                # Check if feed was parsed successfully
                if feed_data.bozo and feed_data.bozo_exception:
                    logger.warning(f"Feed {self.feed_config.name} has parsing issues: {feed_data.bozo_exception}")

                if not feed_data.entries:
                    logger.warning(f"Feed {self.feed_config.name} has no entries")
                    return None

                logger.info(f"Successfully fetched feed {self.feed_config.name} with {len(feed_data.entries)} entries")
                return feed_data

            except requests.exceptions.Timeout:
                logger.warning(f"Timeout fetching feed {self.feed_config.name} (attempt {attempt + 1})")
            except requests.exceptions.RequestException as e:
                logger.warning(f"Request error fetching feed {self.feed_config.name}: {e}")
            except Exception as e:
                logger.error(f"Unexpected error fetching feed {self.feed_config.name}: {e}")
                # Don't retry on parsing errors
                break

            if attempt < self.network_config.retries:
                import time
                time.sleep(self.network_config.retry_delay)

        logger.error(f"Failed to fetch feed {self.feed_config.name} after {self.network_config.retries + 1} attempts")
        return None

    def parse_articles(self, feed_data: Dict[str, Any]) -> List[Article]:
        """
        Parse articles from RSS feed data

        Args:
            feed_data: Parsed RSS feed data from feedparser

        Returns:
            List of Article objects
        """
        articles = []
        entry_count = 0

        for entry in feed_data.entries:
            if entry_count >= self.feed_config.max_items:
                logger.debug(f"Reached max items limit ({self.feed_config.max_items}) for feed {self.feed_config.name}")
                break

            try:
                # Extract required fields
                title = self._extract_title(entry)
                link = self._extract_link(entry)
                published_at = self._extract_published_date(entry)
                description = self._extract_description(entry)

                # Validate required fields
                if not title or not link:
                    logger.debug(f"Skipping entry with missing title or link in feed {self.feed_config.name}")
                    continue

                # Create article
                article = Article(
                    title=title,
                    published_at=published_at,
                    source=self.feed_config.name,
                    link=link,
                    description=description
                )

                articles.append(article)
                entry_count += 1

            except Exception as e:
                logger.warning(f"Error parsing article in feed {self.feed_config.name}: {e}")
                continue

        logger.info(f"Parsed {len(articles)} articles from feed {self.feed_config.name}")
        return articles

    def _extract_title(self, entry: Dict[str, Any]) -> str:
        """Extract article title from RSS entry"""
        title = entry.get('title', '').strip()
        if not title:
            raise ValueError("Article title is missing")

        # Clean up title
        title = title.replace('\n', ' ').replace('\t', ' ')
        while '  ' in title:
            title = title.replace('  ', ' ')

        return title

    def _extract_link(self, entry: Dict[str, Any]) -> str:
        """Extract article link from RSS entry"""
        link = entry.get('link', '').strip()
        if not link:
            raise ValueError("Article link is missing")

        return link

    def _extract_published_date(self, entry: Dict[str, Any]) -> datetime:
        """Extract publication date from RSS entry"""
        # Try different date fields in order of preference
        date_fields = ['published_parsed', 'updated_parsed']

        for field in date_fields:
            if hasattr(entry, field) and getattr(entry, field):
                try:
                    time_struct = getattr(entry, field)
                    return datetime(*time_struct[:6])
                except (ValueError, TypeError) as e:
                    logger.debug(f"Failed to parse {field}: {e}")
                    continue

        # Try string date fields
        date_str_fields = ['published', 'updated', 'pubDate']
        for field in date_str_fields:
            if field in entry and entry[field]:
                try:
                    date_str = entry[field]
                    return parse_date(date_str)
                except (ValueError, TypeError) as e:
                    logger.debug(f"Failed to parse {field} '{entry[field]}': {e}")
                    continue

        # If no date found, use current time
        logger.warning(f"No publication date found for article '{entry.get('title', 'Unknown')[:50]}...', using current time")
        return datetime.now()

    def _extract_description(self, entry: Dict[str, Any]) -> Optional[str]:
        """Extract article description from RSS entry"""
        description = entry.get('description', '').strip()
        if not description:
            description = entry.get('summary', '').strip()

        if description:
            # Clean up description
            description = description.replace('\n', ' ').replace('\t', ' ')
            while '  ' in description:
                description = description.replace('  ', ' ')

            # Limit description length
            if len(description) > 200:
                description = description[:197] + "..."

        return description if description else None

class RSSSourceManager:
    """Manages multiple RSS sources and aggregates articles"""

    def __init__(self, config: Config):
        """
        Initialize RSS source manager

        Args:
            config: Application configuration
        """
        self.config = config
        self.parsers = self._create_parsers()

    def _create_parsers(self) -> List[RSSFeedParser]:
        """Create RSS feed parsers for enabled feeds"""
        parsers = []
        enabled_feeds = self.config.get_enabled_feeds()

        for feed_config in enabled_feeds:
            parser = RSSFeedParser(feed_config, self.config.network)
            parsers.append(parser)
            logger.info(f"Created parser for feed: {feed_config.name}")

        logger.info(f"Created {len(parsers)} RSS feed parsers")
        return parsers

    def fetch_all_articles(self) -> ArticleCollection:
        """
        Fetch articles from all configured RSS sources

        Returns:
            Collection of aggregated articles
        """
        all_articles = ArticleCollection()
        successful_sources = 0
        failed_sources = 0

        logger.info(f"Fetching articles from {len(self.parsers)} RSS sources")

        for parser in self.parsers:
            try:
                feed_data = parser.fetch_feed()
                if feed_data:
                    articles = parser.parse_articles(feed_data)
                    all_articles.add_multiple(articles)
                    successful_sources += 1
                    logger.info(f"Successfully fetched {len(articles)} articles from {parser.feed_config.name}")
                else:
                    failed_sources += 1
                    logger.warning(f"Failed to fetch articles from {parser.feed_config.name}")

            except Exception as e:
                failed_sources += 1
                logger.error(f"Error processing feed {parser.feed_config.name}: {e}")
                continue

        logger.info(f"Fetched total {all_articles.count()} articles from {successful_sources} sources ({failed_sources} failed)")

        if all_articles.is_empty():
            logger.warning("No articles fetched from any source")
            return all_articles

        # Process articles: deduplicate, sort, filter
        processed_articles = self._process_articles(all_articles)
        logger.info(f"Processed to {processed_articles.count()} articles after deduplication and filtering")

        return processed_articles

    def _process_articles(self, articles: ArticleCollection) -> ArticleCollection:
        """
        Process fetched articles: deduplicate, sort, filter by age, limit

        Args:
            articles: Raw collection of fetched articles

        Returns:
            Processed collection of articles
        """
        # Step 1: Remove duplicates by link
        deduplicated = articles.deduplicate_by_link()
        logger.debug(f"Deduplicated {articles.count()} articles to {deduplicated.count()} unique articles")

        # Step 2: Sort by publication date (newest first)
        sorted_articles = deduplicated.sort_by_date(descending=True)
        logger.debug("Sorted articles by publication date (newest first)")

        # Step 3: Filter by age
        recent_articles = sorted_articles.filter_by_age(self.config.refresh.lookback_hours)
        logger.debug(f"Filtered to {recent_articles.count()} articles within last {self.config.refresh.lookback_hours} hours")

        # Step 4: Limit to maximum number
        limited_articles = recent_articles.limit(self.config.refresh.max_articles)
        logger.debug(f"Limited to {limited_articles.count()} articles (max: {self.config.refresh.max_articles})")

        return limited_articles

    def get_source_status(self) -> Dict[str, Dict[str, Any]]:
        """
        Get status information for all RSS sources

        Returns:
            Dictionary with source status information
        """
        status = {}

        for parser in self.parsers:
            status[parser.feed_config.name] = {
                'url': parser.feed_config.url,
                'enabled': parser.feed_config.enabled,
                'max_items': parser.feed_config.max_items,
                'last_checked': None,  # TODO: Track last check time
                'status': 'unknown'
            }

        return status

    def test_feeds(self) -> Dict[str, bool]:
        """
        Test all configured RSS feeds for connectivity

        Returns:
            Dictionary mapping feed names to test results
        """
        results = {}

        logger.info("Testing RSS feed connectivity")

        for parser in self.parsers:
            try:
                feed_data = parser.fetch_feed()
                success = feed_data is not None and len(feed_data.entries) > 0
                results[parser.feed_config.name] = success

                if success:
                    logger.info(f"✓ Feed {parser.feed_config.name} is accessible ({len(feed_data.entries)} entries)")
                else:
                    logger.warning(f"✗ Feed {parser.feed_config.name} is not accessible")

            except Exception as e:
                results[parser.feed_config.name] = False
                logger.error(f"✗ Feed {parser.feed_config.name} test failed: {e}")

        return results