#!/usr/bin/env python3
"""
News Article Data Model
Defines data structures for representing news articles
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)

@dataclass
class Article:
    """Represents a single news article"""
    title: str
    published_at: datetime
    source: str
    link: str
    description: Optional[str] = None

    def __post_init__(self):
        """Validate article data after initialization"""
        if not self.title or not self.title.strip():
            raise ValueError("Article title cannot be empty")
        if not self.source or not self.source.strip():
            raise ValueError("Article source cannot be empty")
        if not self.link or not self.link.strip():
            raise ValueError("Article link cannot be empty")

    def age_hours(self, reference_time: Optional[datetime] = None) -> float:
        """Calculate article age in hours relative to reference time"""
        if reference_time is None:
            reference_time = datetime.now()

        if self.published_at.tzinfo is None:
            # Assume local timezone if not specified
            try:
                import pytz
                tz = pytz.timezone('Asia/Shanghai')
                published_with_tz = tz.localize(self.published_at)
            except ImportError:
                # Fallback: treat as naive datetime
                published_with_tz = self.published_at
        else:
            published_with_tz = self.published_at

        if reference_time.tzinfo is None:
            try:
                import pytz
                tz = pytz.timezone('Asia/Shanghai')
                reference_with_tz = tz.localize(reference_time)
            except ImportError:
                # Fallback: treat as naive datetime
                reference_with_tz = reference_time
        else:
            reference_with_tz = reference_time

        delta = reference_with_tz - published_with_tz
        return delta.total_seconds() / 3600

    def is_recent(self, max_hours: int = 24) -> bool:
        """Check if article is recent within specified hours"""
        return self.age_hours() <= max_hours

    def truncate_title(self, max_length: int = 80) -> str:
        """Truncate title to specified length with ellipsis"""
        if len(self.title) <= max_length:
            return self.title
        return self.title[:max_length-3] + "..."

    def to_dict(self) -> Dict[str, Any]:
        """Convert article to dictionary representation"""
        return {
            'title': self.title,
            'published_at': self.published_at.isoformat(),
            'source': self.source,
            'link': self.link,
            'description': self.description
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Article':
        """Create article from dictionary representation"""
        published_at = data['published_at']
        if isinstance(published_at, str):
            from dateutil.parser import parse
            published_at = parse(published_at)

        return cls(
            title=data['title'],
            published_at=published_at,
            source=data['source'],
            link=data['link'],
            description=data.get('description')
        )

    def __str__(self) -> str:
        """String representation of article"""
        return f"[{self.source}] {self.title} ({self.published_at.strftime('%Y-%m-%d %H:%M')})"

    def __repr__(self) -> str:
        """Detailed string representation"""
        return (f"Article(title='{self.title[:50]}...', "
                f"source='{self.source}', "
                f"published_at='{self.published_at}')")

class ArticleCollection:
    """Collection of articles with sorting and filtering capabilities"""

    def __init__(self, articles: Optional[list[Article]] = None):
        self.articles = articles or []

    def add(self, article: Article):
        """Add an article to the collection"""
        if not isinstance(article, Article):
            raise TypeError("Only Article objects can be added")
        self.articles.append(article)

    def add_multiple(self, articles: list[Article]):
        """Add multiple articles to the collection"""
        for article in articles:
            self.add(article)

    def deduplicate_by_link(self) -> 'ArticleCollection':
        """Remove duplicate articles based on link"""
        seen_links = set()
        unique_articles = []

        for article in self.articles:
            if article.link not in seen_links:
                seen_links.add(article.link)
                unique_articles.append(article)
            else:
                logger.debug(f"Duplicate article removed: {article.title}")

        return ArticleCollection(unique_articles)

    def sort_by_date(self, descending: bool = True) -> 'ArticleCollection':
        """Sort articles by publication date"""
        sorted_articles = sorted(
            self.articles,
            key=lambda x: x.published_at,
            reverse=descending
        )
        return ArticleCollection(sorted_articles)

    def filter_by_age(self, max_hours: int) -> 'ArticleCollection':
        """Filter articles by maximum age in hours"""
        recent_articles = [
            article for article in self.articles
            if article.is_recent(max_hours)
        ]
        logger.debug(f"Filtered {len(self.articles)} articles to {len(recent_articles)} recent ones (max {max_hours} hours)")
        return ArticleCollection(recent_articles)

    def limit(self, max_count: int) -> 'ArticleCollection':
        """Limit collection to specified number of articles"""
        limited_articles = self.articles[:max_count]
        return ArticleCollection(limited_articles)

    def is_empty(self) -> bool:
        """Check if collection is empty"""
        return len(self.articles) == 0

    def count(self) -> int:
        """Get number of articles in collection"""
        return len(self.articles)

    def get_sources(self) -> list[str]:
        """Get list of unique sources in collection"""
        return list(set(article.source for article in self.articles))

    def to_list(self) -> list[Article]:
        """Get articles as a list"""
        return self.articles.copy()

    def __str__(self) -> str:
        """String representation of collection"""
        return f"ArticleCollection({len(self.articles)} articles, sources: {', '.join(self.get_sources())})"

    def __repr__(self) -> str:
        """Detailed string representation"""
        article_summaries = [f"Article(title='{a.title[:30]}...')" for a in self.articles[:3]]
        if len(self.articles) > 3:
            article_summaries.append(f"... and {len(self.articles) - 3} more")
        return f"ArticleCollection([{', '.join(article_summaries)}])"