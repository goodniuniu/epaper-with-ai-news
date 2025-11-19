#!/usr/bin/env python3
"""
Offline Cache Manager
Manages offline storage of articles and pre-rendered images for fallback display
"""

import json
import os
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional, Dict, Any
import logging

from news_model import Article
from content_summarizer import ArticleSummary
from config import Config

logger = logging.getLogger(__name__)


class OfflineCacheManager:
    """Manages offline caching of articles and display images"""

    def __init__(self, config: Config):
        """
        Initialize offline cache manager

        Args:
            config: Application configuration
        """
        self.config = config
        self.cache_config = config.offline_cache

        # Ensure cache directories exist
        self.cache_file = Path(self.cache_config.cache_file)
        self.image_cache_dir = Path(self.cache_config.image_cache_dir)

        self.cache_file.parent.mkdir(exist_ok=True)
        self.image_cache_dir.mkdir(exist_ok=True)

        self._cache_data = self._load_cache()

    def _load_cache(self) -> Dict[str, Any]:
        """Load cache data from file"""
        try:
            if self.cache_file.exists():
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    cache_data = json.load(f)
                logger.info(f"Loaded offline cache with {len(cache_data.get('articles', []))} articles")
                return cache_data
        except Exception as e:
            logger.warning(f"Failed to load offline cache: {e}")

        # Return empty cache structure
        return {
            'articles': [],
            'last_updated': None,
            'version': '1.0'
        }

    def _save_cache(self) -> bool:
        """Save cache data to file"""
        try:
            self._cache_data['last_updated'] = datetime.now().isoformat()
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self._cache_data, f, ensure_ascii=False, indent=2)
            logger.debug("Offline cache saved successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to save offline cache: {e}")
            return False

    def cache_articles(self, articles: List[Article], summaries: List[ArticleSummary]) -> bool:
        """
        Cache articles and summaries for offline use

        Args:
            articles: List of articles to cache
            summaries: List of article summaries to cache

        Returns:
            True if caching was successful
        """
        if not self.cache_config.enabled:
            return False

        try:
            current_time = datetime.now()

            # Prepare article data for caching
            cached_articles = []
            for i, article in enumerate(articles):
                if i >= self.cache_config.max_cached_articles:
                    break

                summary = summaries[i] if i < len(summaries) else None

                article_data = {
                    'title': article.title,
                    'link': article.link,
                    'source': article.source,
                    'published_at': article.published_at.isoformat() if article.published_at else None,
                    'description': article.description,
                    'cached_at': current_time.isoformat(),
                    'summary': {
                        'content': summary.summary if summary else article.description,
                        'key_points': summary.key_points if summary else [],
                        'original_title': summary.original_article.title if summary and summary.original_article else article.title
                    } if summary else None
                }
                cached_articles.append(article_data)

            # Update cache (keep newest articles)
            existing_articles = self._cache_data.get('articles', [])

            # Merge with existing articles, avoiding duplicates
            seen_links = {article['link'] for article in cached_articles}
            for existing in existing_articles:
                if existing['link'] not in seen_links:
                    cached_articles.append(existing)

            # Sort by cached date and keep only the newest
            cached_articles.sort(key=lambda x: x['cached_at'], reverse=True)
            cached_articles = cached_articles[:self.cache_config.max_cached_articles]

            self._cache_data['articles'] = cached_articles

            # Save to file
            success = self._save_cache()

            if success:
                logger.info(f"Cached {len(cached_articles)} articles for offline use")

            return success

        except Exception as e:
            logger.error(f"Failed to cache articles: {e}")
            return False

    def get_cached_articles(self, max_age_hours: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Get cached articles within specified age

        Args:
            max_age_hours: Maximum age of articles to return (None for all)

        Returns:
            List of cached article data
        """
        if not self.cache_config.enabled:
            return []

        try:
            articles = self._cache_data.get('articles', [])

            if max_age_hours is not None:
                cutoff_time = datetime.now() - timedelta(hours=max_age_hours)
                filtered_articles = []

                for article in articles:
                    cached_at = datetime.fromisoformat(article['cached_at'])
                    if cached_at >= cutoff_time:
                        filtered_articles.append(article)

                return filtered_articles

            return articles

        except Exception as e:
            logger.error(f"Failed to get cached articles: {e}")
            return []

    def get_fresh_articles(self, count: int = 10) -> List[Dict[str, Any]]:
        """
        Get fresh cached articles for display

        Args:
            count: Maximum number of articles to return

        Returns:
            List of fresh cached articles
        """
        if not self.cache_config.enabled:
            return []

        try:
            articles = self.get_cached_articles(max_age_hours=self.cache_config.fallback_content_hours)
            return articles[:count]

        except Exception as e:
            logger.error(f"Failed to get fresh cached articles: {e}")
            return []

    def is_cache_available(self) -> bool:
        """Check if offline cache is available"""
        if not self.cache_config.enabled:
            return False

        articles = self._cache_data.get('articles', [])
        return len(articles) > 0

    def is_cache_fresh(self) -> bool:
        """Check if cache contains relatively fresh content"""
        if not self.is_cache_available():
            return False

        try:
            last_updated = self._cache_data.get('last_updated')
            if not last_updated:
                return False

            last_update_time = datetime.fromisoformat(last_updated)
            cutoff_time = datetime.now() - timedelta(hours=self.cache_config.fallback_content_hours)

            return last_update_time >= cutoff_time

        except Exception as e:
            logger.error(f"Failed to check cache freshness: {e}")
            return False

    def cache_display_image(self, image_data: bytes, article_key: str, timestamp: Optional[datetime] = None) -> bool:
        """
        Cache a pre-rendered display image

        Args:
            image_data: Raw image data to cache
            article_key: Unique key for the article
            timestamp: Timestamp for the image (default: current time)

        Returns:
            True if caching was successful
        """
        if not self.cache_config.enabled:
            return False

        try:
            if timestamp is None:
                timestamp = datetime.now()

            # Create filename with timestamp
            filename = f"{article_key}_{timestamp.strftime('%Y%m%d_%H%M%S')}.png"
            filepath = self.image_cache_dir / filename

            # Save image
            with open(filepath, 'wb') as f:
                f.write(image_data)

            logger.debug(f"Cached display image: {filename}")

            # Clean old cached images
            self._clean_old_images()

            return True

        except Exception as e:
            logger.error(f"Failed to cache display image: {e}")
            return False

    def get_cached_image(self, article_key: str) -> Optional[bytes]:
        """
        Get newest cached image for an article

        Args:
            article_key: Article key to find image for

        Returns:
            Cached image data or None if not found
        """
        if not self.cache_config.enabled:
            return None

        try:
            # Find all cached images for this article
            pattern = f"{article_key}_*.png"
            matching_files = list(self.image_cache_dir.glob(pattern))

            if not matching_files:
                return None

            # Get the newest file
            newest_file = max(matching_files, key=lambda f: f.stat().st_mtime)

            with open(newest_file, 'rb') as f:
                return f.read()

        except Exception as e:
            logger.error(f"Failed to get cached image: {e}")
            return None

    def _clean_old_images(self):
        """Clean old cached images to maintain cache size"""
        try:
            # Get all cached PNG files
            cached_files = list(self.image_cache_dir.glob("*.png"))

            if len(cached_files) <= self.cache_config.max_image_cache:
                return

            # Sort by modification time (oldest first)
            cached_files.sort(key=lambda f: f.stat().st_mtime)

            # Remove oldest files to maintain cache size
            files_to_remove = cached_files[:-self.cache_config.max_image_cache]

            for file_path in files_to_remove:
                file_path.unlink()
                logger.debug(f"Removed old cached image: {file_path}")

        except Exception as e:
            logger.warning(f"Failed to clean old cached images: {e}")

    def clear_cache(self) -> bool:
        """Clear all cached data"""
        try:
            self._cache_data = {
                'articles': [],
                'last_updated': None,
                'version': '1.0'
            }

            # Remove cache file
            if self.cache_file.exists():
                self.cache_file.unlink()

            # Remove cached images
            for image_file in self.image_cache_dir.glob("*.png"):
                image_file.unlink()

            logger.info("Offline cache cleared")
            return True

        except Exception as e:
            logger.error(f"Failed to clear offline cache: {e}")
            return False

    def get_cache_status(self) -> Dict[str, Any]:
        """Get current cache status information"""
        try:
            articles = self._cache_data.get('articles', [])
            cached_images = len(list(self.image_cache_dir.glob("*.png")))

            return {
                'enabled': self.cache_config.enabled,
                'cached_articles': len(articles),
                'cached_images': cached_images,
                'last_updated': self._cache_data.get('last_updated'),
                'is_fresh': self.is_cache_fresh(),
                'cache_file_size': self.cache_file.stat().st_size if self.cache_file.exists() else 0
            }

        except Exception as e:
            logger.error(f"Failed to get cache status: {e}")
            return {'error': str(e)}