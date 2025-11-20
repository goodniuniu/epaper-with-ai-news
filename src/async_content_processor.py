#!/usr/bin/env python3
"""
Asynchronous Content Processor
Improves performance by processing articles in parallel with controlled concurrency
"""

import asyncio
import aiohttp
import time
import logging
from typing import List, Optional, Dict, Any, Set
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
import hashlib
import json

from news_model import Article
from config import Config
from content_summarizer import ArticleSummary, ContentProcessor

logger = logging.getLogger(__name__)

@dataclass
class ProcessingStats:
    """Statistics for content processing"""
    total_articles: int
    successful_fetches: int
    successful_summaries: int
    total_time: float
    avg_fetch_time: float
    avg_summary_time: float
    cache_hits: int
    failed_articles: List[str]

class AsyncContentProcessor:
    """Asynchronous content processor with parallel fetching and summarization"""

    def __init__(self, config: Config):
        self.config = config
        self.max_concurrent_fetches = 5  # Limit concurrent HTTP requests
        self.max_concurrent_summaries = 3  # Limit concurrent AI calls
        self.request_delay = 0.5  # Delay between requests to be polite

        # Cache for article content
        self.content_cache: Dict[str, Dict[str, Any]] = {}
        self.cache_dir = Path("data/async_cache")
        self.cache_dir.mkdir(exist_ok=True)

        # Thread pool for CPU-intensive operations
        self.executor = ThreadPoolExecutor(max_workers=3)

        # Fallback to synchronous processor
        self.sync_processor = ContentProcessor(config)

        # Statistics
        self.stats = ProcessingStats(
            total_articles=0,
            successful_fetches=0,
            successful_summaries=0,
            total_time=0.0,
            avg_fetch_time=0.0,
            avg_summary_time=0.0,
            cache_hits=0,
            failed_articles=[]
        )

    async def process_articles(self, articles: List[Article], max_articles: int = None) -> List[ArticleSummary]:
        """
        Process articles asynchronously with parallel fetching and summarization

        Args:
            articles: List of articles to process
            max_articles: Maximum number of articles to process

        Returns:
            List of article summaries
        """
        if max_articles:
            articles = articles[:max_articles]

        start_time = time.time()
        self.stats.total_articles = len(articles)

        logger.info(f"Starting async processing of {len(articles)} articles")

        try:
            # Phase 1: Parallel content fetching
            articles_with_content = await self._fetch_articles_parallel(articles)

            # Phase 2: Parallel summarization
            summaries = await self._summarize_articles_parallel(articles_with_content)

            # Calculate statistics
            self.stats.total_time = time.time() - start_time
            self.stats.avg_fetch_time = self.stats.total_time / len(articles) if articles else 0
            self.stats.avg_summary_time = self.stats.total_time / len(summaries) if summaries else 0

            logger.info(f"Async processing completed in {self.stats.total_time:.1f}s: "
                       f"{len(summaries)} summaries from {len(articles)} articles")

            return summaries

        except Exception as e:
            logger.error(f"Async processing failed: {e}")
            # Fallback to synchronous processing
            logger.info("Falling back to synchronous processing")
            return self.sync_processor.process_articles(articles, max_articles)

        finally:
            # Save cache
            await self._save_cache()

    async def _fetch_articles_parallel(self, articles: List[Article]) -> List[Dict[str, Any]]:
        """Fetch article content in parallel with controlled concurrency"""
        semaphore = asyncio.Semaphore(self.max_concurrent_fetches)

        async def fetch_with_semaphore(article: Article) -> Optional[Dict[str, Any]]:
            async with semaphore:
                return await self._fetch_single_article(article)

        # Add delay between requests to be polite
        tasks = []
        for i, article in enumerate(articles):
            task = asyncio.create_task(fetch_with_semaphore(article))
            tasks.append(task)

            # Add delay between task creation
            if i < len(articles) - 1:
                await asyncio.sleep(self.request_delay)

        # Wait for all fetches to complete
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Process results
        articles_with_content = []
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Fetch error: {result}")
                self.stats.failed_articles.append(str(result))
            elif result:
                articles_with_content.append(result)
                self.stats.successful_fetches += 1

        logger.info(f"Fetched content for {len(articles_with_content)}/{len(articles)} articles")
        return articles_with_content

    async def _fetch_single_article(self, article: Article) -> Optional[Dict[str, Any]]:
        """Fetch content for a single article"""
        # Check cache first
        cache_key = hashlib.md5(article.link.encode()).hexdigest()
        if cache_key in self.content_cache:
            cache_entry = self.content_cache[cache_key]
            if time.time() - cache_entry['timestamp'] < 86400:  # 24 hours
                self.stats.cache_hits += 1
                return {
                    'article': article,
                    'content': cache_entry['content'],
                    'cached': True
                }

        # Fetch from web
        try:
            content = await self._fetch_content_async(article)
            if content:
                # Cache the result
                self.content_cache[cache_key] = {
                    'content': content,
                    'timestamp': time.time()
                }
                return {
                    'article': article,
                    'content': content,
                    'cached': False
                }
        except Exception as e:
            logger.error(f"Failed to fetch content for {article.title[:50]}: {e}")
            self.stats.failed_articles.append(article.title)

        return None

    async def _fetch_content_async(self, article: Article) -> Optional[str]:
        """Fetch article content asynchronously"""
        # Run the synchronous fetch in a thread pool
        loop = asyncio.get_event_loop()
        fetcher = self.sync_processor.fetcher

        try:
            content = await loop.run_in_executor(
                self.executor,
                fetcher.fetch_article_content,
                article
            )
            return content
        except Exception as e:
            logger.error(f"Async fetch failed for {article.title[:50]}: {e}")
            return None

    async def _summarize_articles_parallel(self, articles_with_content: List[Dict[str, Any]]) -> List[ArticleSummary]:
        """Summarize articles in parallel with controlled concurrency"""
        semaphore = asyncio.Semaphore(self.max_concurrent_summaries)

        async def summarize_with_semaphore(article_data: Dict[str, Any]) -> Optional[ArticleSummary]:
            async with semaphore:
                return await self._summarize_single_article(article_data)

        # Create tasks for summarization
        tasks = [
            asyncio.create_task(summarize_with_semaphore(article_data))
            for article_data in articles_with_content
        ]

        # Wait for all summarizations to complete
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Process results
        summaries = []
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Summarization error: {result}")
                self.stats.failed_articles.append(str(result))
            elif result:
                summaries.append(result)
                self.stats.successful_summaries += 1

        logger.info(f"Generated {len(summaries)}/{len(articles_with_content)} summaries")
        return summaries

    async def _summarize_single_article(self, article_data: Dict[str, Any]) -> Optional[ArticleSummary]:
        """Summarize a single article"""
        article = article_data['article']
        content = article_data['content']
        was_cached = article_data.get('cached', False)

        # If content was cached, try to load cached summary
        if was_cached:
            cached_summary = await self._load_cached_summary(article)
            if cached_summary:
                return cached_summary

        # Generate new summary
        try:
            # Run synchronous summarization in thread pool
            loop = asyncio.get_event_loop()
            summary = await loop.run_in_executor(
                self.executor,
                self.sync_processor.summarizer.summarize_article,
                article,
                content
            )

            # Cache the summary
            await self._cache_summary(summary)

            return summary

        except Exception as e:
            logger.error(f"Failed to summarize {article.title[:50]}: {e}")
            return None

    async def _load_cached_summary(self, article: Article) -> Optional[ArticleSummary]:
        """Load cached summary if available"""
        try:
            cache_key = hashlib.md5(article.link.encode()).hexdigest()
            summary_cache_file = self.cache_dir / f"summary_{cache_key}.json"

            if summary_cache_file.exists():
                with open(summary_cache_file, 'r', encoding='utf-8') as f:
                    cache_data = json.load(f)

                # Check if cache is fresh (24 hours)
                if time.time() - cache_data.get('timestamp', 0) < 86400:
                    return ArticleSummary(
                        original_article=article,
                        summary=cache_data['summary'],
                        key_points=cache_data['key_points'],
                        content_length=cache_data['content_length'],
                        summary_length=cache_data['summary_length'],
                        processing_time=cache_data['processing_time']
                    )
        except Exception as e:
            logger.warning(f"Failed to load cached summary: {e}")

        return None

    async def _cache_summary(self, summary: ArticleSummary):
        """Cache a summary"""
        try:
            cache_key = hashlib.md5(summary.original_article.link.encode()).hexdigest()
            summary_cache_file = self.cache_dir / f"summary_{cache_key}.json"

            cache_data = {
                'summary': summary.summary,
                'key_points': summary.key_points,
                'content_length': summary.content_length,
                'summary_length': summary.summary_length,
                'processing_time': summary.processing_time,
                'timestamp': time.time()
            }

            with open(summary_cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, ensure_ascii=False, indent=2)

        except Exception as e:
            logger.warning(f"Failed to cache summary: {e}")

    async def _save_cache(self):
        """Save content cache to disk"""
        try:
            cache_file = self.cache_dir / "content_cache.json"
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.content_cache, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.warning(f"Failed to save content cache: {e}")

    def load_cache(self):
        """Load cache from disk"""
        try:
            cache_file = self.cache_dir / "content_cache.json"
            if cache_file.exists():
                with open(cache_file, 'r', encoding='utf-8') as f:
                    self.content_cache = json.load(f)
                logger.info(f"Loaded {len(self.content_cache)} cached articles")
        except Exception as e:
            logger.warning(f"Failed to load content cache: {e}")

    def get_stats(self) -> ProcessingStats:
        """Get processing statistics"""
        return self.stats

    def clear_cache(self):
        """Clear all caches"""
        try:
            # Clear content cache
            self.content_cache.clear()

            # Clear cache files
            for cache_file in self.cache_dir.glob("*.json"):
                cache_file.unlink()

            logger.info("Cleared async processor cache")
        except Exception as e:
            logger.error(f"Failed to clear cache: {e}")

    def get_cache_info(self) -> Dict[str, Any]:
        """Get cache information"""
        return {
            'content_cache_size': len(self.content_cache),
            'cache_dir': str(self.cache_dir),
            'cache_files': len(list(self.cache_dir.glob("*.json"))),
            'cache_hits': self.stats.cache_hits
        }

class AsyncContentManager:
    """High-level manager for async content processing"""

    def __init__(self, config: Config):
        self.config = config
        self.processor = AsyncContentProcessor(config)
        self.processor.load_cache()

    async def process_articles_async(self, articles: List[Article], max_articles: int = None) -> List[ArticleSummary]:
        """
        Public interface for async article processing
        """
        return await self.processor.process_articles(articles, max_articles)

    def process_articles_sync(self, articles: List[Article], max_articles: int = None) -> List[ArticleSummary]:
        """
        Synchronous wrapper for async processing
        """
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(
                self.process_articles_async(articles, max_articles)
            )
        finally:
            loop.close()

    def get_stats(self) -> ProcessingStats:
        """Get processing statistics"""
        return self.processor.get_stats()

    def get_cache_info(self) -> Dict[str, Any]:
        """Get cache information"""
        return self.processor.get_cache_info()

    def clear_cache(self):
        """Clear all caches"""
        self.processor.clear_cache()