#!/usr/bin/env python3
"""
Enhanced Content Processor
Handles article filtering, preprocessing, and quality control
"""

import logging
import re
import hashlib
from datetime import datetime, timedelta
from typing import List, Optional, Set, Dict, Tuple
from dataclasses import dataclass

from news_model import Article
from content_summarizer import ArticleSummary, AISummarizer, ArticleContentFetcher
from config import Config

logger = logging.getLogger(__name__)

@dataclass
class ContentFilter:
    """Content filtering configuration"""
    min_content_length: int = 50
    max_content_length: int = 10000
    min_title_length: int = 10
    max_title_length: int = 200
    forbidden_keywords: List[str] = None
    required_languages: List[str] = None

    def __post_init__(self):
        if self.forbidden_keywords is None:
            self.forbidden_keywords = []
        if self.required_languages is None:
            self.required_languages = ["zh", "en"]

class EnhancedContentProcessor:
    """Enhanced content processor with filtering and quality control"""

    def __init__(self, config: Config):
        self.config = config
        self.content_fetcher = ArticleContentFetcher(config)
        self.ai_summarizer = AISummarizer(config)
        self.content_filter = ContentFilter(
            min_content_length=config.content_processing.min_content_length,
            max_content_length=config.content_processing.max_content_length,
            min_title_length=config.content_processing.min_title_length,
            max_title_length=config.content_processing.max_title_length,
            forbidden_keywords=config.content_processing.forbidden_keywords,
            required_languages=config.content_processing.required_languages
        )

        # Track processed content to avoid duplicates
        self.processed_hashes: Set[str] = set()
        self.processed_count = 0
        self.filtered_count = 0

        logger.info("Enhanced content processor initialized")

    def process_articles(self, articles: List[Article]) -> List[ArticleSummary]:
        """
        Process a list of articles with filtering and quality control

        Args:
            articles: List of articles to process

        Returns:
            List of high-quality article summaries
        """
        summaries = []

        logger.info(f"Processing {len(articles)} articles with enhanced filtering")

        for article in articles[:self.config.content_processing.max_articles_to_process]:
            try:
                # Pre-filter article
                if not self._pre_filter_article(article):
                    self.filtered_count += 1
                    continue

                # Check if already processed (avoid duplicates)
                article_hash = self._get_article_hash(article)
                if article_hash in self.processed_hashes:
                    logger.debug(f"Skipping duplicate article: {article.title[:50]}")
                    self.filtered_count += 1
                    continue

                # Fetch full content
                content = self.content_fetcher.fetch_article_content(article)

                # Apply content filtering
                if not self._filter_content(article, content):
                    self.filtered_count += 1
                    continue

                # Generate summary
                summary = self._generate_summary(article, content)

                if summary and self._validate_summary(summary):
                    summaries.append(summary)
                    self.processed_hashes.add(article_hash)
                    self.processed_count += 1
                    logger.debug(f"Successfully processed: {article.title[:50]}")
                else:
                    self.filtered_count += 1

            except Exception as e:
                logger.error(f"Error processing article {article.title[:50]}: {e}")
                self.filtered_count += 1
                continue

        logger.info(f"Content processing completed: {len(summaries)} summaries from {len(articles)} articles "
                   f"(processed: {self.processed_count}, filtered: {self.filtered_count})")

        return summaries

    def _pre_filter_article(self, article: Article) -> bool:
        """Apply pre-filtering to article metadata"""
        # Title length check
        if len(article.title) < self.content_filter.min_title_length:
            logger.debug(f"Article filtered: Title too short ({len(article.title)} chars)")
            return False

        if len(article.title) > self.content_filter.max_title_length:
            logger.debug(f"Article filtered: Title too long ({len(article.title)} chars)")
            return False

        # Forbidden keywords check
        title_lower = article.title.lower()
        description_lower = article.description.lower()

        for keyword in self.content_filter.forbidden_keywords:
            if keyword.lower() in title_lower or keyword.lower() in description_lower:
                logger.debug(f"Article filtered: Contains forbidden keyword '{keyword}'")
                return False

        # Language detection (basic check for Chinese/English characters)
        if not self._detect_language(article.title + " " + article.description):
            logger.debug(f"Article filtered: Unsupported language")
            return False

        # Publication date check (not too old)
        if article.published_at:
            days_old = (datetime.now() - article.published_at).days
            max_age_days = self.config.refresh.lookback_hours / 24
            if days_old > max_age_days:
                logger.debug(f"Article filtered: Too old ({days_old} days)")
                return False

        return True

    def _filter_content(self, article: Article, content: Optional[str]) -> bool:
        """Filter article content based on quality criteria"""
        if not content:
            logger.debug(f"Article filtered: No content available")
            return False

        # Content length check
        if len(content) < self.content_filter.min_content_length:
            logger.debug(f"Article filtered: Content too short ({len(content)} chars)")
            return False

        if len(content) > self.content_filter.max_content_length:
            logger.debug(f"Article filtered: Content too long ({len(content)} chars)")
            return False

        # Content quality checks
        if self._is_low_quality_content(content):
            logger.debug(f"Article filtered: Low quality content detected")
            return False

        return True

    def _detect_language(self, text: str) -> bool:
        """Detect if text contains supported languages (Chinese or English)"""
        # Simple character-based detection
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
        english_chars = len(re.findall(r'[a-zA-Z]', text))

        # Consider supported if at least 20% characters are from supported languages
        total_chars = len(text)
        if total_chars == 0:
            return False

        supported_ratio = (chinese_chars + english_chars) / total_chars
        return supported_ratio >= 0.2

    def _is_low_quality_content(self, content: str) -> bool:
        """Detect low quality content indicators"""
        content_lower = content.lower()

        # Check for error messages or placeholders
        error_indicators = [
            "404 not found", "page not found", "error 404",
            "access denied", "forbidden", "subscription required",
            "please enable javascript", "javascript is required",
            "this content is not available", "content not found",
            "no content available", "coming soon", "under construction"
        ]

        for indicator in error_indicators:
            if indicator in content_lower:
                return True

        # Check for very short sentences or repeated content
        sentences = content.split('.')
        short_sentences = sum(1 for s in sentences if len(s.strip()) < 10)

        if len(sentences) > 0 and short_sentences / len(sentences) > 0.8:
            return True

        # Check for excessive repetition
        words = content.lower().split()
        if len(words) > 0:
            unique_words = set(words)
            repetition_ratio = 1 - (len(unique_words) / len(words))
            if repetition_ratio > 0.7:
                return True

        return False

    def _generate_summary(self, article: Article, content: str) -> Optional[ArticleSummary]:
        """Generate summary for article content"""
        try:
            start_time = datetime.now()

            # Use AI summarizer
            summary = self.ai_summarizer.summarize_article(article, content)

            processing_time = (datetime.now() - start_time).total_seconds()
            summary.processing_time = processing_time

            return summary

        except Exception as e:
            logger.error(f"Failed to generate summary for {article.title[:50]}: {e}")
            return None

    def _validate_summary(self, summary: ArticleSummary) -> bool:
        """Validate generated summary"""
        # Summary length check
        if len(summary.summary) < 20:  # Minimum summary length
            logger.debug(f"Summary filtered: Too short ({len(summary.summary)} chars)")
            return False

        if len(summary.summary) > self.config.content_processing.summary_length * 2:  # Maximum summary length
            logger.debug(f"Summary filtered: Too long ({len(summary.summary)} chars)")
            return False

        # Content quality check
        if self._is_low_quality_content(summary.summary):
            logger.debug(f"Summary filtered: Low quality summary")
            return False

        return True

    def _get_article_hash(self, article: Article) -> str:
        """Generate unique hash for article to detect duplicates"""
        content = f"{article.title}{article.link}{article.source}"
        return hashlib.md5(content.encode()).hexdigest()

    def get_processing_stats(self) -> Dict[str, int]:
        """Get content processing statistics"""
        return {
            'processed_count': self.processed_count,
            'filtered_count': self.filtered_count,
            'unique_hashes': len(self.processed_hashes)
        }

    def reset_stats(self):
        """Reset processing statistics"""
        self.processed_count = 0
        self.filtered_count = 0