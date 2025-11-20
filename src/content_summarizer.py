"""
Article Content Fetcher and AI Summarizer
Fetches full article content and generates concise summaries for e-paper display.
"""

import requests
import re
import time
import logging
from typing import Optional, Dict, List
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from dataclasses import dataclass
from pathlib import Path

from news_model import Article
from config import Config

logger = logging.getLogger(__name__)

@dataclass
class ArticleSummary:
    """Represents a summarized article with key information."""
    original_article: Article
    summary: str
    key_points: List[str]
    content_length: int
    summary_length: int
    processing_time: float

class ArticleContentFetcher:
    """Fetches full article content from web pages."""

    def __init__(self, config: Config):
        self.config = config
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })

    def fetch_article_content(self, article: Article) -> Optional[str]:
        """
        Fetch full article content from the article URL.

        Args:
            article: Article object with URL

        Returns:
            Full article text or None if failed
        """
        try:
            logger.info(f"Fetching content for: {article.title[:50]}...")

            response = self.session.get(
                article.link,
                timeout=self.config.network.timeout_seconds
            )
            response.raise_for_status()

            # Parse HTML content
            soup = BeautifulSoup(response.text, 'html.parser')

            # Remove unwanted elements
            for element in soup(['script', 'style', 'nav', 'header', 'footer', 'aside', 'ad']):
                element.decompose()

            # Try to find main content
            content_selectors = [
                'article',
                '[role="main"]',
                '.content',
                '.article-content',
                '.post-content',
                '.entry-content',
                '.story-body',
                'main'
            ]

            main_content = None
            for selector in content_selectors:
                main_content = soup.select_one(selector)
                if main_content:
                    break

            if not main_content:
                # Fallback to the whole body
                main_content = soup.find('body') or soup

            # Extract text
            text_content = self._extract_text_from_element(main_content)

            # Clean up text
            cleaned_text = self._clean_text(text_content)

            if len(cleaned_text) > 200:  # Minimum content length
                logger.info(f"Successfully fetched {len(cleaned_text)} characters")
                return cleaned_text
            else:
                logger.warning(f"Content too short: {len(cleaned_text)} characters")
                return None

        except Exception as e:
            logger.error(f"Failed to fetch content for {article.title[:50]}: {e}")
            return None

    def _extract_text_from_element(self, element) -> str:
        """Extract text from HTML element, preserving paragraph structure."""
        # Check if element is a NavigableString (text content)
        if hasattr(element, 'name') and element.name:
            # It's a tag element
            if element.name in ['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
                return element.get_text().strip() + '\n'

            text_parts = []
            for child in element.children:
                if hasattr(child, 'name') and child.name:
                    if child.name in ['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
                        text_parts.append(child.get_text().strip())
                    elif child.name not in ['script', 'style', 'nav', 'header', 'footer']:
                        text_parts.append(self._extract_text_from_element(child))
                else:
                    # It's a NavigableString
                    text = str(child).strip()
                    if text:
                        text_parts.append(text)

            return '\n'.join(filter(None, text_parts))
        else:
            # It's a NavigableString, just return the text
            return str(element).strip() + '\n' if str(element).strip() else ""

    def _clean_text(self, text: str) -> str:
        """Clean extracted text."""
        # Remove multiple newlines
        text = re.sub(r'\n\s*\n\s*\n', '\n\n', text)

        # Remove excessive whitespace
        text = re.sub(r'[ \t]+', ' ', text)

        # Remove common publication artifacts
        lines = text.split('\n')
        cleaned_lines = []

        skip_patterns = [
            r'^\s*click here\s*',
            r'^\s*read more\s*',
            r'^\s*share.*',
            r'^\s*subscribe.*',
            r'^\s*follow.*',
            r'^\s*\d+.*comments?.*$',
            r'^\s*advertisement.*',
            r'^\s*sponsored.*',
            r'^\s*$'
        ]

        for line in lines:
            line = line.strip()
            if not line:
                continue

            skip = False
            for pattern in skip_patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    skip = True
                    break

            if not skip:
                cleaned_lines.append(line)

        return '\n'.join(cleaned_lines)

class AISummarizer:
    """Generates AI-powered summaries of article content."""

    def __init__(self, config: Config):
        self.config = config
        # Initialize with a mock summarizer - can be replaced with real AI service
        self._setup_summarizer()

    def _setup_summarizer(self):
        """Setup the AI summarization service."""
        # This is a placeholder for AI summarization
        # In a real implementation, you could integrate with:
        # - OpenAI GPT API
        # - Local LLM (Ollama, Llama.cpp)
        # - Anthropic Claude
        # - Google Gemini
        logger.info("AI Summarizer initialized (extractive summarization)")

    def summarize_article(self, article: Article, content: str) -> ArticleSummary:
        """
        Generate a summary of the article content.

        Args:
            article: Original article object
            content: Full article content

        Returns:
            ArticleSummary object with summary and key points
        """
        start_time = time.time()

        try:
            # For now, use extractive summarization
            # This can be replaced with AI summarization later
            summary, key_points = self._extractive_summary(content, article)

            processing_time = time.time() - start_time

            return ArticleSummary(
                original_article=article,
                summary=summary,
                key_points=key_points,
                content_length=len(content),
                summary_length=len(summary),
                processing_time=processing_time
            )

        except Exception as e:
            logger.error(f"Failed to summarize article: {e}")
            # Fallback to description
            fallback_summary = article.description or article.title
            return ArticleSummary(
                original_article=article,
                summary=fallback_summary,
                key_points=[],
                content_length=len(content) if content else 0,
                summary_length=len(fallback_summary),
                processing_time=time.time() - start_time
            )

    def _extractive_summary(self, content: str, article: Article) -> tuple[str, List[str]]:
        """
        Generate extractive summary by selecting important sentences.

        Args:
            content: Full article content
            article: Original article for context

        Returns:
            Tuple of (summary_text, key_points)
        """
        # Split content into sentences
        sentences = self._split_sentences(content)

        # Remove very short sentences
        sentences = [s for s in sentences if len(s.strip()) > 20]

        if not sentences:
            return article.description or article.title, []

        # Simple extractive summarization
        # Select first few sentences and some from the middle
        summary_sentences = []
        key_points = []

        # Take first 2-3 sentences
        for i, sentence in enumerate(sentences[:3]):
            if len(summary_sentences) < 2 or len(' '.join(summary_sentences)) < 200:
                summary_sentences.append(sentence)

        # Look for sentences with keywords
        keywords = ['important', 'key', 'significant', 'major', 'announced', 'launched', 'developed']
        for sentence in sentences[3:]:
            if any(keyword in sentence.lower() for keyword in keywords):
                if len(key_points) < 3 and len(sentence) < 150:
                    key_points.append(sentence)

        # Create summary
        summary = ' '.join(summary_sentences)

        # Limit summary length for e-paper display
        if len(summary) > 300:
            summary = summary[:297] + '...'

        return summary, key_points[:3]  # Max 3 key points

    def _split_sentences(self, text: str) -> List[str]:
        """Split text into sentences."""
        # Simple sentence splitting
        sentences = re.split(r'[.!?]+', text)
        return [s.strip() for s in sentences if s.strip()]

class ContentProcessor:
    """Main class for processing article content and generating summaries."""

    def __init__(self, config: Config):
        self.config = config
        self.fetcher = ArticleContentFetcher(config)

        # Try to use enhanced AI summarizer first
        try:
            from enhanced_ai_summarizer import EnhancedAISummarizer
            self.summarizer = EnhancedAISummarizer(config)
            logger.info("Using enhanced AI summarizer with multiple service providers")
        except ImportError as e:
            logger.warning(f"Enhanced AI summarizer not available: {e}, using fallback")
            self.summarizer = AISummarizer(config)

        self.cache_dir = Path("data/article_cache")
        self.cache_dir.mkdir(exist_ok=True)

    def process_articles(self, articles: List[Article], max_articles: int = None) -> List[ArticleSummary]:
        """
        Process multiple articles and generate summaries.

        Args:
            articles: List of articles to process
            max_articles: Maximum number of articles to process

        Returns:
            List of article summaries
        """
        if max_articles:
            articles = articles[:max_articles]

        summaries = []
        total_start = time.time()

        for i, article in enumerate(articles):
            logger.info(f"Processing article {i+1}/{len(articles)}: {article.title[:50]}...")

            # Check cache first
            cached_summary = self._load_cached_summary(article)
            if cached_summary:
                summaries.append(cached_summary)
                logger.info(f"Used cached summary for: {article.title[:50]}")
                continue

            # Fetch content
            content = self.fetcher.fetch_article_content(article)

            if content:
                # Generate summary
                summary = self.summarizer.summarize_article(article, content)
                summaries.append(summary)

                # Cache the summary
                self._cache_summary(summary)

                logger.info(f"Generated summary ({summary.summary_length} chars)")
            else:
                # Use original article as fallback
                fallback_summary = ArticleSummary(
                    original_article=article,
                    summary=article.description or article.title,
                    key_points=[],
                    content_length=0,
                    summary_length=len(article.description or article.title),
                    processing_time=0
                )
                summaries.append(fallback_summary)
                logger.warning(f"Using fallback summary for: {article.title[:50]}")

            # Small delay between requests
            time.sleep(0.5)

        total_time = time.time() - total_start
        logger.info(f"Processed {len(summaries)} articles in {total_time:.1f}s")

        return summaries

    def _get_cache_path(self, article: Article) -> Path:
        """Get cache file path for an article."""
        # Use URL hash as filename
        import hashlib
        url_hash = hashlib.md5(article.link.encode()).hexdigest()
        return self.cache_dir / f"{url_hash}.json"

    def _cache_summary(self, summary: ArticleSummary) -> None:
        """Cache an article summary."""
        try:
            import json
            cache_path = self._get_cache_path(summary.original_article)

            cache_data = {
                'summary': summary.summary,
                'key_points': summary.key_points,
                'content_length': summary.content_length,
                'summary_length': summary.summary_length,
                'processing_time': summary.processing_time,
                'cached_at': time.time()
            }

            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, ensure_ascii=False, indent=2)

        except Exception as e:
            logger.error(f"Failed to cache summary: {e}")

    def _load_cached_summary(self, article: Article) -> Optional[ArticleSummary]:
        """Load cached summary if available and not too old."""
        try:
            import json
            cache_path = self._get_cache_path(article)

            if not cache_path.exists():
                return None

            with open(cache_path, 'r', encoding='utf-8') as f:
                cache_data = json.load(f)

            # Check if cache is not too old (24 hours)
            cached_at = cache_data.get('cached_at', 0)
            if time.time() - cached_at > 86400:  # 24 hours
                return None

            return ArticleSummary(
                original_article=article,
                summary=cache_data['summary'],
                key_points=cache_data['key_points'],
                content_length=cache_data['content_length'],
                summary_length=cache_data['summary_length'],
                processing_time=cache_data['processing_time']
            )

        except Exception as e:
            logger.error(f"Failed to load cached summary: {e}")
            return None