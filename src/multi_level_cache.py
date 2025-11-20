#!/usr/bin/env python3
"""
Multi-Level Cache System
Implements L1 (memory), L2 (disk), and L3 (offline) caching with intelligent eviction
"""

import json
import time
import logging
import threading
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path
from collections import OrderedDict
import hashlib
import pickle

from news_model import Article
from content_summarizer import ArticleSummary
from config import Config

logger = logging.getLogger(__name__)

@dataclass
class CacheEntry:
    """Cache entry with metadata"""
    data: Any
    timestamp: float
    access_count: int
    last_access: float
    size_bytes: int
    ttl_seconds: int = 86400  # 24 hours default

    def is_expired(self) -> bool:
        """Check if cache entry is expired"""
        return time.time() - self.timestamp > self.ttl_seconds

    def update_access(self):
        """Update access statistics"""
        self.access_count += 1
        self.last_access = time.time()

@dataclass
class CacheStats:
    """Cache statistics"""
    hits: int = 0
    misses: int = 0
    evictions: int = 0
    total_requests: int = 0
    l1_size: int = 0
    l2_size: int = 0
    l3_size: int = 0

    @property
    def hit_rate(self) -> float:
        """Calculate cache hit rate"""
        if self.total_requests == 0:
            return 0.0
        return self.hits / self.total_requests

class MemoryCache:
    """L1 Memory cache with LRU eviction"""

    def __init__(self, max_size: int = 100, max_memory_mb: int = 50):
        self.max_size = max_size
        self.max_memory_bytes = max_memory_mb * 1024 * 1024
        self.cache: OrderedDict[str, CacheEntry] = OrderedDict()
        self.current_memory_bytes = 0
        self.lock = threading.RLock()

    def get(self, key: str) -> Optional[Any]:
        """Get item from cache"""
        with self.lock:
            if key in self.cache:
                entry = self.cache[key]
                if entry.is_expired():
                    del self.cache[key]
                    self.current_memory_bytes -= entry.size_bytes
                    return None

                # Move to end (most recently used)
                self.cache.move_to_end(key)
                entry.update_access()
                return entry.data
            return None

    def put(self, key: str, data: Any, ttl_seconds: int = 86400) -> bool:
        """Put item in cache"""
        with self.lock:
            try:
                # Calculate size (approximate)
                size_bytes = len(pickle.dumps(data))

                # Check if we need to evict
                while (len(self.cache) >= self.max_size or
                       self.current_memory_bytes + size_bytes > self.max_memory_bytes) and self.cache:
                    self._evict_lru()

                # Add new entry
                entry = CacheEntry(
                    data=data,
                    timestamp=time.time(),
                    access_count=1,
                    last_access=time.time(),
                    size_bytes=size_bytes,
                    ttl_seconds=ttl_seconds
                )

                self.cache[key] = entry
                self.current_memory_bytes += size_bytes
                return True

            except Exception as e:
                logger.error(f"Failed to cache item: {e}")
                return False

    def remove(self, key: str) -> bool:
        """Remove item from cache"""
        with self.lock:
            if key in self.cache:
                entry = self.cache.pop(key)
                self.current_memory_bytes -= entry.size_bytes
                return True
            return False

    def _evict_lru(self):
        """Evict least recently used item"""
        if self.cache:
            key, entry = self.cache.popitem(last=False)
            self.current_memory_bytes -= entry.size_bytes
            logger.debug(f"Evicted LRU cache item: {key}")

    def clear(self):
        """Clear all cache entries"""
        with self.lock:
            self.cache.clear()
            self.current_memory_bytes = 0

    def size(self) -> int:
        """Get number of cached items"""
        return len(self.cache)

    def memory_usage(self) -> int:
        """Get memory usage in bytes"""
        return self.current_memory_bytes

class DiskCache:
    """L2 Disk cache with size management"""

    def __init__(self, cache_dir: Path, max_size_mb: int = 500):
        self.cache_dir = Path(cache_dir)
        self.max_size_bytes = max_size_mb * 1024 * 1024
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self._index_file = self.cache_dir / "cache_index.json"
        self.index: Dict[str, Dict[str, Any]] = {}
        self._load_index()

    def get(self, key: str) -> Optional[Any]:
        """Get item from disk cache"""
        with self.lock:
            if key not in self.index:
                return None

            entry_info = self.index[key]
            cache_file = self.cache_dir / f"{key}.cache"

            if not cache_file.exists():
                self._remove_from_index(key)
                return None

            # Check expiration
            if time.time() - entry_info['timestamp'] > entry_info['ttl']:
                cache_file.unlink(missing_ok=True)
                self._remove_from_index(key)
                return None

            try:
                with open(cache_file, 'rb') as f:
                    data = pickle.load(f)

                # Update access info
                entry_info['last_access'] = time.time()
                entry_info['access_count'] += 1
                self._save_index()

                return data

            except Exception as e:
                logger.error(f"Failed to load disk cache item {key}: {e}")
                cache_file.unlink(missing_ok=True)
                self._remove_from_index(key)
                return None

    def put(self, key: str, data: Any, ttl_seconds: int = 86400) -> bool:
        """Put item in disk cache"""
        with self.lock:
            try:
                cache_file = self.cache_dir / f"{key}.cache"

                # Save data
                with open(cache_file, 'wb') as f:
                    pickle.dump(data, f)

                # Update index
                file_size = cache_file.stat().st_size
                self.index[key] = {
                    'timestamp': time.time(),
                    'last_access': time.time(),
                    'access_count': 1,
                    'size_bytes': file_size,
                    'ttl': ttl_seconds
                }

                self._save_index()
                self._manage_size()

                return True

            except Exception as e:
                logger.error(f"Failed to save disk cache item {key}: {e}")
                return False

    def remove(self, key: str) -> bool:
        """Remove item from disk cache"""
        with self.lock:
            if key in self.index:
                cache_file = self.cache_dir / f"{key}.cache"
                cache_file.unlink(missing_ok=True)
                self._remove_from_index(key)
                return True
            return False

    def _remove_from_index(self, key: str):
        """Remove item from index"""
        if key in self.index:
            del self.index[key]
            self._save_index()

    def _manage_size(self):
        """Manage cache size by evicting old items"""
        total_size = sum(info['size_bytes'] for info in self.index.values())

        while total_size > self.max_size_bytes and self.index:
            # Find least recently used item
            lru_key = min(self.index.keys(),
                         key=lambda k: self.index[k]['last_access'])

            self.remove(lru_key)
            total_size = sum(info['size_bytes'] for info in self.index.values())
            logger.debug(f"Evicted LRU disk cache item: {lru_key}")

    def _load_index(self):
        """Load cache index from disk"""
        try:
            if self._index_file.exists():
                with open(self._index_file, 'r') as f:
                    self.index = json.load(f)
                logger.debug(f"Loaded disk cache index with {len(self.index)} items")
        except Exception as e:
            logger.warning(f"Failed to load disk cache index: {e}")
            self.index = {}

    def _save_index(self):
        """Save cache index to disk"""
        try:
            with open(self._index_file, 'w') as f:
                json.dump(self.index, f)
        except Exception as e:
            logger.error(f"Failed to save disk cache index: {e}")

    def clear(self):
        """Clear all cache entries"""
        with self.lock:
            # Remove all cache files
            for cache_file in self.cache_dir.glob("*.cache"):
                cache_file.unlink(missing_ok=True)

            # Clear index
            self.index.clear()
            self._save_index()

    def size(self) -> int:
        """Get number of cached items"""
        return len(self.index)

    def disk_usage(self) -> int:
        """Get disk usage in bytes"""
        return sum(info['size_bytes'] for info in self.index.values())

class MultiLevelCache:
    """Multi-level cache system with L1 (memory), L2 (disk), and L3 (offline)"""

    def __init__(self, config: Config):
        self.config = config

        # Initialize cache levels
        self.l1_cache = MemoryCache(
            max_size=50,  # Max 50 items in memory
            max_memory_mb=20  # Max 20MB memory usage
        )

        self.l2_cache = DiskCache(
            cache_dir=Path("data/cache/l2"),
            max_size_mb=200  # Max 200MB disk usage
        )

        self.l3_cache = DiskCache(
            cache_dir=Path("data/cache/l3"),
            max_size_mb=1000  # Max 1GB for offline cache
        )

        self.stats = CacheStats()
        self.lock = threading.RLock()

    def get(self, key: str, use_l3: bool = True) -> Optional[Any]:
        """Get item from cache (tries L1, then L2, then L3)"""
        with self.lock:
            self.stats.total_requests += 1

            # L1: Memory cache
            data = self.l1_cache.get(key)
            if data is not None:
                self.stats.hits += 1
                logger.debug(f"Cache hit (L1): {key}")
                return data

            # L2: Disk cache
            data = self.l2_cache.get(key)
            if data is not None:
                self.stats.hits += 1
                # Promote to L1
                self.l1_cache.put(key, data)
                logger.debug(f"Cache hit (L2): {key}")
                return data

            # L3: Offline cache (if enabled)
            if use_l3:
                data = self.l3_cache.get(key)
                if data is not None:
                    self.stats.hits += 1
                    # Promote to L2 and L1
                    self.l2_cache.put(key, data, ttl_seconds=7*86400)  # 7 days
                    self.l1_cache.put(key, data)
                    logger.debug(f"Cache hit (L3): {key}")
                    return data

            # Cache miss
            self.stats.misses += 1
            logger.debug(f"Cache miss: {key}")
            return None

    def put(self, key: str, data: Any, cache_level: str = "auto", ttl_seconds: int = 86400) -> bool:
        """Put item in cache"""
        with self.lock:
            success = True

            if cache_level in ["auto", "l1"]:
                if not self.l1_cache.put(key, data, ttl_seconds):
                    success = False

            if cache_level in ["auto", "l2"]:
                if not self.l2_cache.put(key, data, ttl_seconds):
                    success = False

            if cache_level in ["auto", "l3"]:
                # Use longer TTL for L3 (offline cache)
                l3_ttl = ttl_seconds * 7  # 7 times longer
                if not self.l3_cache.put(key, data, l3_ttl):
                    success = False

            return success

    def cache_article(self, article: Article, summary: ArticleSummary, cache_level: str = "auto"):
        """Cache article and summary"""
        # Create unique key
        article_key = f"article_{hashlib.md5(article.link.encode()).hexdigest()}"
        summary_key = f"summary_{hashlib.md5(article.link.encode()).hexdigest()}"

        # Cache article
        self.put(article_key, {
            'article': article,
            'summary': summary
        }, cache_level=cache_level)

        # Cache summary separately for faster access
        self.put(summary_key, summary, cache_level=cache_level)

    def get_cached_summary(self, article: Article, use_l3: bool = True) -> Optional[ArticleSummary]:
        """Get cached summary for article"""
        summary_key = f"summary_{hashlib.md5(article.link.encode()).hexdigest()}"
        return self.get(summary_key, use_l3=use_l3)

    def get_cached_article_data(self, article: Article, use_l3: bool = True) -> Optional[Tuple[Article, ArticleSummary]]:
        """Get cached article data"""
        article_key = f"article_{hashlib.md5(article.link.encode()).hexdigest()}"
        data = self.get(article_key, use_l3=use_l3)

        if data:
            return data['article'], data['summary']
        return None

    def remove(self, key: str) -> bool:
        """Remove item from all cache levels"""
        with self.lock:
            success = True
            success &= self.l1_cache.remove(key)
            success &= self.l2_cache.remove(key)
            success &= self.l3_cache.remove(key)
            return success

    def clear(self, level: str = "all"):
        """Clear cache level(s)"""
        with self.lock:
            if level in ["all", "l1"]:
                self.l1_cache.clear()
            if level in ["all", "l2"]:
                self.l2_cache.clear()
            if level in ["all", "l3"]:
                self.l3_cache.clear()

            logger.info(f"Cleared cache level: {level}")

    def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive cache statistics"""
        with self.lock:
            return {
                'stats': asdict(self.stats),
                'l1': {
                    'size': self.l1_cache.size(),
                    'memory_bytes': self.l1_cache.memory_usage(),
                    'memory_mb': self.l1_cache.memory_usage() / (1024 * 1024)
                },
                'l2': {
                    'size': self.l2_cache.size(),
                    'disk_bytes': self.l2_cache.disk_usage(),
                    'disk_mb': self.l2_cache.disk_usage() / (1024 * 1024)
                },
                'l3': {
                    'size': self.l3_cache.size(),
                    'disk_bytes': self.l3_cache.disk_usage(),
                    'disk_mb': self.l3_cache.disk_usage() / (1024 * 1024)
                }
            }

    def optimize(self):
        """Optimize cache by moving frequently accessed items to higher levels"""
        with self.lock:
            logger.info("Optimizing cache levels...")

            # This is a placeholder for more sophisticated optimization logic
            # In practice, you could implement:
            # - Moving hot items from L2 to L1
            # - Moving cold items from L1 to L2
            # - Adjusting TTL based on access patterns

            logger.info("Cache optimization completed")

    def health_check(self) -> Dict[str, Any]:
        """Perform cache health check"""
        with self.lock:
            health = {
                'overall': 'healthy',
                'issues': [],
                'recommendations': []
            }

            # Check hit rate
            if self.stats.hit_rate < 0.3 and self.stats.total_requests > 100:
                health['issues'].append("Low cache hit rate")
                health['recommendations'].append("Consider increasing cache sizes or TTL")

            # Check memory usage
            if self.l1_cache.memory_usage() > self.l1_cache.max_memory_bytes * 0.9:
                health['issues'].append("High memory cache usage")
                health['recommendations'].append("Consider increasing L1 cache size")

            # Check disk usage
            if self.l2_cache.disk_usage() > self.l2_cache.max_size_bytes * 0.9:
                health['issues'].append("High disk cache usage")
                health['recommendations'].append("Consider increasing L2 cache size")

            if health['issues']:
                health['overall'] = 'warning'

            return health