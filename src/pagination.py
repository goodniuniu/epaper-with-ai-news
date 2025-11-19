"""
Content Pagination Manager
Manages splitting articles into pages and cycling through them.
"""

import json
import math
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional

from news_model import Article
from config import Config


class PaginationManager:
    """Manages article pagination and cycling."""

    def __init__(self, config: Config):
        self.config = config
        self.articles: List[Article] = []
        self.summaries: List = []  # For summary mode
        self.current_page = 0
        self.total_pages = 0
        self.last_cycle_time = 0
        self.state_file = Path("data/pagination_state.json")

        # Ensure data directory exists
        self.state_file.parent.mkdir(exist_ok=True)

        # Load previous state if exists
        self._load_state()

    def set_articles(self, articles: List[Article]) -> None:
        """Set articles and calculate pagination."""
        self.articles = articles
        articles_per_page = self.config.refresh.articles_per_page

        if articles_per_page > 0:
            self.total_pages = math.ceil(len(articles) / articles_per_page)
        else:
            self.total_pages = 1

        # Reset to first page if we have new content
        if self.total_pages > 0:
            self.current_page = 0
        else:
            self.current_page = -1

        self._save_state()

    def set_summaries(self, summaries: List) -> None:
        """Set summaries and calculate pagination for summary mode."""
        self.summaries = summaries

        # Use content_processing config for summary mode
        if hasattr(self.config, 'content_processing') and self.config.content_processing.single_article_mode:
            articles_per_page = self.config.content_processing.articles_per_page
            cycle_interval = self.config.content_processing.cycle_interval
        else:
            articles_per_page = self.config.refresh.articles_per_page
            cycle_interval = self.config.refresh.cycle_interval

        if articles_per_page > 0:
            self.total_pages = math.ceil(len(summaries) / articles_per_page)
        else:
            self.total_pages = 1

        # Reset to first page if we have new content
        if self.total_pages > 0:
            self.current_page = 0
        else:
            self.current_page = -1

        self._save_state()

    def get_current_page_articles(self) -> List[Article]:
        """Get articles for current page."""
        if not self.articles or self.current_page < 0:
            return []

        articles_per_page = self.config.refresh.articles_per_page
        start_idx = self.current_page * articles_per_page
        end_idx = start_idx + articles_per_page

        return self.articles[start_idx:end_idx]

    def get_current_page_summaries(self) -> List:
        """Get summaries for current page."""
        if not self.summaries or self.current_page < 0:
            return []

        # Use content_processing config for summary mode
        if hasattr(self.config, 'content_processing') and self.config.content_processing.single_article_mode:
            articles_per_page = self.config.content_processing.articles_per_page
        else:
            articles_per_page = self.config.refresh.articles_per_page

        start_idx = self.current_page * articles_per_page
        end_idx = start_idx + articles_per_page

        return self.summaries[start_idx:end_idx]

    def should_cycle_to_next_page(self) -> bool:
        """Check if it's time to cycle to next page."""
        # Check pagination mode
        pagination_enabled = self.config.refresh.pagination_mode

        # Also check if single article summary mode is enabled
        single_article_mode = False
        if hasattr(self.config, 'content_processing') and self.config.content_processing.single_article_mode:
            single_article_mode = True
            pagination_enabled = True  # Enable pagination for single article mode

        if not pagination_enabled:
            return False

        if self.total_pages <= 1:
            return False

        current_time = time.time()

        # Use appropriate cycle interval
        if single_article_mode:
            cycle_interval_seconds = self.config.content_processing.cycle_interval * 60
        else:
            cycle_interval_seconds = self.config.refresh.cycle_interval * 60

        return (current_time - self.last_cycle_time) >= cycle_interval_seconds

    def cycle_to_next_page(self) -> bool:
        """Cycle to next page. Returns True if page changed."""
        if not self.should_cycle_to_next_page():
            return False

        if self.total_pages <= 1:
            return False

        self.current_page = (self.current_page + 1) % self.total_pages
        self.last_cycle_time = time.time()
        self._save_state()

        return True

    def get_page_info(self) -> str:
        """Get formatted page information for display."""
        if not self.config.refresh.pagination_mode or self.total_pages <= 1:
            return ""

        return f"第{self.current_page + 1}/{self.total_pages}页"

    def force_next_page(self) -> bool:
        """Force cycle to next page immediately."""
        if self.total_pages <= 1:
            return False

        self.current_page = (self.current_page + 1) % self.total_pages
        self.last_cycle_time = time.time()
        self._save_state()

        return True

    def reset(self) -> None:
        """Reset pagination state."""
        self.current_page = 0
        self.total_pages = 0
        self.last_cycle_time = 0
        self.articles = []
        self._save_state()

    def _load_state(self) -> None:
        """Load pagination state from file."""
        try:
            if self.state_file.exists():
                with open(self.state_file, 'r', encoding='utf-8') as f:
                    state = json.load(f)

                self.current_page = state.get('current_page', 0)
                self.last_cycle_time = state.get('last_cycle_time', 0)
                self.total_pages = state.get('total_pages', 0)

                # Validate current page
                if self.current_page < 0:
                    self.current_page = 0

                # Try to load previous articles if available
                if 'articles' in state:
                    # For now, we'll just keep the page state
                    pass
        except Exception as e:
            # If loading fails, use defaults
            self.current_page = 0
            self.last_cycle_time = 0
            self.total_pages = 0

    def _save_state(self) -> None:
        """Save pagination state to file."""
        try:
            state = {
                'current_page': self.current_page,
                'last_cycle_time': self.last_cycle_time,
                'total_pages': self.total_pages,
                'timestamp': datetime.now().isoformat()
            }

            with open(self.state_file, 'w', encoding='utf-8') as f:
                json.dump(state, f, ensure_ascii=False, indent=2)
        except Exception as e:
            # If saving fails, continue without persistence
            pass

    def get_status(self) -> dict:
        """Get current pagination status."""
        return {
            'total_articles': len(self.articles),
            'current_page': self.current_page,
            'total_pages': self.total_pages,
            'articles_on_current_page': len(self.get_current_page_articles()),
            'pagination_enabled': self.config.refresh.pagination_mode,
            'last_cycle_time': datetime.fromtimestamp(self.last_cycle_time).isoformat() if self.last_cycle_time > 0 else None,
            'next_cycle_in_minutes': self.config.refresh.cycle_interval - ((time.time() - self.last_cycle_time) / 60) if self.last_cycle_time > 0 else 0
        }