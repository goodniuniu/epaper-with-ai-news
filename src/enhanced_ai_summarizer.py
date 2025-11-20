#!/usr/bin/env python3
"""
Enhanced AI Summarizer with Multiple AI Service Providers
Supports OpenAI, Anthropic Claude, local LLMs, and fallback extractive summarization
"""

import json
import time
import logging
import requests
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from pathlib import Path
import hashlib

from content_summarizer import ArticleSummary
from news_model import Article
from config import Config

logger = logging.getLogger(__name__)

@dataclass
class AIServiceConfig:
    """Configuration for AI service"""
    name: str
    enabled: bool
    api_key: Optional[str] = None
    api_url: Optional[str] = None
    model: Optional[str] = None
    max_tokens: int = 500
    temperature: float = 0.3
    timeout: int = 30

class BaseAIService(ABC):
    """Base class for AI summarization services"""

    def __init__(self, config: AIServiceConfig):
        self.config = config
        self.is_available_cache = True
        self.last_error_time = 0
        self.error_count = 0

    @abstractmethod
    def is_available(self) -> bool:
        """Check if the service is available"""
        pass

    @abstractmethod
    def summarize(self, article: Article, content: str) -> str:
        """Generate summary using this AI service"""
        pass

    def mark_error(self):
        """Mark service as having an error"""
        self.error_count += 1
        self.last_error_time = time.time()
        if self.error_count >= 3:  # Temporarily disable after 3 errors
            self.is_available_cache = False

    def reset_error_status(self):
        """Reset error status if enough time has passed"""
        if time.time() - self.last_error_time > 300:  # 5 minutes
            self.is_available_cache = True
            self.error_count = 0

class OpenAIService(BaseAIService):
    """OpenAI GPT-based summarization service"""

    def __init__(self, config: AIServiceConfig):
        super().__init__(config)
        self.api_url = config.api_url or "https://api.openai.com/v1/chat/completions"
        self.model = config.model or "gpt-3.5-turbo"

    def is_available(self) -> bool:
        """Check if OpenAI service is available"""
        if not self.is_available_cache:
            self.reset_error_status()

        if not self.config.api_key:
            return False

        return self.is_available_cache

    def summarize(self, article: Article, content: str) -> str:
        """Generate summary using OpenAI GPT"""
        if not self.is_available():
            raise ValueError("OpenAI service is not available")

        try:
            prompt = self._create_prompt(article, content)

            headers = {
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json"
            }

            data = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": "你是一个专业的新闻摘要助手，请用简洁清晰的中文生成新闻摘要。"},
                    {"role": "user", "content": prompt}
                ],
                "max_tokens": self.config.max_tokens,
                "temperature": self.config.temperature
            }

            response = requests.post(
                self.api_url,
                headers=headers,
                json=data,
                timeout=self.config.timeout
            )

            if response.status_code == 200:
                result = response.json()
                summary = result["choices"][0]["message"]["content"].strip()
                logger.info(f"OpenAI summary generated for: {article.title[:50]}")
                return summary
            else:
                logger.error(f"OpenAI API error: {response.status_code} - {response.text}")
                self.mark_error()
                raise ValueError(f"OpenAI API error: {response.status_code}")

        except Exception as e:
            logger.error(f"OpenAI summarization failed: {e}")
            self.mark_error()
            raise

    def _create_prompt(self, article: Article, content: str) -> str:
        """Create prompt for OpenAI"""
        return f"""
请为以下新闻文章生成一个简洁的中文摘要（200-300字）：

标题: {article.title}
来源: {article.source}

正文内容:
{content[:2000]}  # Limit content length

要求：
1. 摘要必须是简体中文
2. 长度控制在200-300字
3. 保留关键信息和要点
4. 语言简洁明了，适合在电子墨水屏上阅读
5. 如果内容涉及技术术语，请适当解释

摘要：
"""

class ClaudeService(BaseAIService):
    """Anthropic Claude-based summarization service"""

    def __init__(self, config: AIServiceConfig):
        super().__init__(config)
        self.api_url = config.api_url or "https://api.anthropic.com/v1/messages"
        self.model = config.model or "claude-3-haiku-20240307"

    def is_available(self) -> bool:
        """Check if Claude service is available"""
        if not self.is_available_cache:
            self.reset_error_status()

        if not self.config.api_key:
            return False

        return self.is_available_cache

    def summarize(self, article: Article, content: str) -> str:
        """Generate summary using Claude"""
        if not self.is_available():
            raise ValueError("Claude service is not available")

        try:
            prompt = self._create_prompt(article, content)

            headers = {
                "x-api-key": self.config.api_key,
                "Content-Type": "application/json",
                "anthropic-version": "2023-06-01"
            }

            data = {
                "model": self.model,
                "max_tokens": self.config.max_tokens,
                "temperature": self.config.temperature,
                "messages": [
                    {"role": "user", "content": prompt}
                ]
            }

            response = requests.post(
                self.api_url,
                headers=headers,
                json=data,
                timeout=self.config.timeout
            )

            if response.status_code == 200:
                result = response.json()
                summary = result["content"][0]["text"].strip()
                logger.info(f"Claude summary generated for: {article.title[:50]}")
                return summary
            else:
                logger.error(f"Claude API error: {response.status_code} - {response.text}")
                self.mark_error()
                raise ValueError(f"Claude API error: {response.status_code}")

        except Exception as e:
            logger.error(f"Claude summarization failed: {e}")
            self.mark_error()
            raise

    def _create_prompt(self, article: Article, content: str) -> str:
        """Create prompt for Claude"""
        return f"""
作为新闻摘要专家，请为以下AI相关新闻生成一个简洁的中文摘要：

标题: {article.title}
来源: {article.source}

正文内容:
{content[:2000]}

摘要要求：
- 200-300字的中文摘要
- 突出关键信息和要点
- 语言简洁易懂
- 适合电子墨水屏阅读
- 保留重要的技术细节

请生成摘要：
"""

class LocalLLMService(BaseAIService):
    """Local LLM service (Ollama or similar)"""

    def __init__(self, config: AIServiceConfig):
        super().__init__(config)
        self.api_url = config.api_url or "http://localhost:11434/api/generate"
        self.model = config.model or "qwen:7b"

    def is_available(self) -> bool:
        """Check if local LLM service is available"""
        if not self.is_available_cache:
            self.reset_error_status()

        try:
            # Quick health check
            response = requests.get(f"{self.api_url.replace('/api/generate', '/api/tags')}", timeout=5)
            is_available = response.status_code == 200
            if is_available:
                self.is_available_cache = True
            return is_available
        except:
            self.is_available_cache = False
            return False

    def summarize(self, article: Article, content: str) -> str:
        """Generate summary using local LLM"""
        if not self.is_available():
            raise ValueError("Local LLM service is not available")

        try:
            prompt = self._create_prompt(article, content)

            data = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": self.config.temperature,
                    "num_predict": self.config.max_tokens
                }
            }

            response = requests.post(
                self.api_url,
                json=data,
                timeout=self.config.timeout
            )

            if response.status_code == 200:
                result = response.json()
                summary = result.get("response", "").strip()
                logger.info(f"Local LLM summary generated for: {article.title[:50]}")
                return summary
            else:
                logger.error(f"Local LLM API error: {response.status_code}")
                self.mark_error()
                raise ValueError(f"Local LLM API error: {response.status_code}")

        except Exception as e:
            logger.error(f"Local LLM summarization failed: {e}")
            self.mark_error()
            raise

    def _create_prompt(self, article: Article, content: str) -> str:
        """Create prompt for local LLM"""
        return f"""
请为以下新闻文章生成摘要：

标题: {article.title}
来源: {article.source}

内容:
{content[:1500]}

请用中文生成一个200-300字的简洁摘要，突出要点：
"""

class EnhancedAISummarizer:
    """Enhanced AI summarizer with multiple service providers and intelligent fallback"""

    def __init__(self, config: Config):
        self.config = config
        self.services: Dict[str, BaseAIService] = {}
        self.service_order: List[str] = []
        self.cache_dir = Path("data/ai_cache")
        self.cache_dir.mkdir(exist_ok=True)

        # Initialize AI services
        self._initialize_services()

        # Fallback to original summarizer
        from content_summarizer import AISummarizer
        self.fallback_summarizer = AISummarizer(config)

    def _initialize_services(self):
        """Initialize AI services based on configuration"""
        # Try to load AI service configuration
        ai_config = self._load_ai_config()

        # Initialize OpenAI service
        if ai_config.get('openai', {}).get('enabled', False):
            openai_config = AIServiceConfig(
                name="OpenAI",
                enabled=True,
                api_key=ai_config['openai'].get('api_key'),
                model=ai_config['openai'].get('model', 'gpt-3.5-turbo'),
                max_tokens=ai_config['openai'].get('max_tokens', 500),
                temperature=ai_config['openai'].get('temperature', 0.3)
            )
            self.services['openai'] = OpenAIService(openai_config)
            self.service_order.append('openai')

        # Initialize Claude service
        if ai_config.get('claude', {}).get('enabled', False):
            claude_config = AIServiceConfig(
                name="Claude",
                enabled=True,
                api_key=ai_config['claude'].get('api_key'),
                model=ai_config['claude'].get('model', 'claude-3-haiku-20240307'),
                max_tokens=ai_config['claude'].get('max_tokens', 500),
                temperature=ai_config['claude'].get('temperature', 0.3)
            )
            self.services['claude'] = ClaudeService(claude_config)
            self.service_order.append('claude')

        # Initialize Local LLM service
        if ai_config.get('local_llm', {}).get('enabled', False):
            local_config = AIServiceConfig(
                name="LocalLLM",
                enabled=True,
                api_url=ai_config['local_llm'].get('api_url'),
                model=ai_config['local_llm'].get('model', 'qwen:7b'),
                max_tokens=ai_config['local_llm'].get('max_tokens', 500),
                temperature=ai_config['local_llm'].get('temperature', 0.3)
            )
            self.services['local_llm'] = LocalLLMService(local_config)
            self.service_order.append('local_llm')

        logger.info(f"Initialized {len(self.services)} AI services: {list(self.services.keys())}")

    def _load_ai_config(self) -> Dict[str, Any]:
        """Load AI service configuration"""
        config_file = Path("config/ai_services.json")

        # Default configuration
        default_config = {
            "openai": {
                "enabled": False,
                "api_key": "",
                "model": "gpt-3.5-turbo",
                "max_tokens": 500,
                "temperature": 0.3
            },
            "claude": {
                "enabled": False,
                "api_key": "",
                "model": "claude-3-haiku-20240307",
                "max_tokens": 500,
                "temperature": 0.3
            },
            "local_llm": {
                "enabled": False,
                "api_url": "http://localhost:11434/api/generate",
                "model": "qwen:7b",
                "max_tokens": 500,
                "temperature": 0.3
            }
        }

        if config_file.exists():
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    user_config = json.load(f)
                # Merge with defaults
                for service in default_config:
                    if service in user_config:
                        default_config[service].update(user_config[service])
            except Exception as e:
                logger.warning(f"Failed to load AI config: {e}")

        # Create config file if it doesn't exist
        if not config_file.exists():
            config_file.parent.mkdir(exist_ok=True)
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(default_config, f, ensure_ascii=False, indent=2)
            logger.info(f"Created AI service config template: {config_file}")

        return default_config

    def summarize_article(self, article: Article, content: str) -> ArticleSummary:
        """Generate article summary using available AI services"""
        start_time = time.time()

        # Check cache first
        cached_summary = self._load_cached_summary(article)
        if cached_summary:
            logger.info(f"Using cached AI summary for: {article.title[:50]}")
            return cached_summary

        # Try each AI service in order
        for service_name in self.service_order:
            service = self.services[service_name]
            if service.is_available():
                try:
                    summary_text = service.summarize(article, content)

                    # Generate key points from summary
                    key_points = self._extract_key_points(summary_text)

                    summary = ArticleSummary(
                        original_article=article,
                        summary=summary_text,
                        key_points=key_points,
                        content_length=len(content),
                        summary_length=len(summary_text),
                        processing_time=time.time() - start_time
                    )

                    # Cache the result
                    self._cache_summary(summary)

                    return summary

                except Exception as e:
                    logger.warning(f"AI service {service_name} failed: {e}")
                    continue
            else:
                logger.debug(f"AI service {service_name} not available")

        # Fallback to extractive summarization
        logger.info("Using fallback extractive summarization")
        return self.fallback_summarizer.summarize_article(article, content)

    def _extract_key_points(self, summary: str, max_points: int = 3) -> List[str]:
        """Extract key points from summary"""
        # Simple key point extraction - look for sentences with keywords
        sentences = [s.strip() for s in summary.split('。') if s.strip()]
        key_indicators = ['关键', '重要', '主要', '核心', '重点', '特别', '显著']

        key_points = []
        for sentence in sentences:
            if any(indicator in sentence for indicator in key_indicators):
                key_points.append(sentence)
                if len(key_points) >= max_points:
                    break

        # If no key points found, use first few sentences
        if not key_points and sentences:
            key_points = sentences[:max_points]

        return key_points

    def _get_cache_path(self, article: Article) -> Path:
        """Get cache file path for an article"""
        url_hash = hashlib.md5(article.link.encode()).hexdigest()
        return self.cache_dir / f"ai_summary_{url_hash}.json"

    def _cache_summary(self, summary: ArticleSummary):
        """Cache AI summary"""
        try:
            cache_path = self._get_cache_path(summary.original_article)
            cache_data = {
                'summary': summary.summary,
                'key_points': summary.key_points,
                'content_length': summary.content_length,
                'summary_length': summary.summary_length,
                'processing_time': summary.processing_time,
                'cached_at': time.time(),
                'ai_generated': True
            }

            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, ensure_ascii=False, indent=2)

        except Exception as e:
            logger.warning(f"Failed to cache AI summary: {e}")

    def _load_cached_summary(self, article: Article) -> Optional[ArticleSummary]:
        """Load cached AI summary if available"""
        try:
            cache_path = self._get_cache_path(article)
            if not cache_path.exists():
                return None

            with open(cache_path, 'r', encoding='utf-8') as f:
                cache_data = json.load(f)

            # Check if cache is fresh (24 hours)
            cached_at = cache_data.get('cached_at', 0)
            if time.time() - cached_at > 86400:
                return None

            if cache_data.get('ai_generated'):
                return ArticleSummary(
                    original_article=article,
                    summary=cache_data['summary'],
                    key_points=cache_data['key_points'],
                    content_length=cache_data['content_length'],
                    summary_length=cache_data['summary_length'],
                    processing_time=cache_data['processing_time']
                )

        except Exception as e:
            logger.warning(f"Failed to load cached AI summary: {e}")

        return None

    def get_service_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all AI services"""
        status = {}
        for name, service in self.services.items():
            status[name] = {
                'available': service.is_available(),
                'error_count': service.error_count,
                'last_error_time': service.last_error_time,
                'config': {
                    'model': service.config.model,
                    'max_tokens': service.config.max_tokens,
                    'temperature': service.config.temperature
                }
            }
        return status

    def test_all_services(self) -> Dict[str, bool]:
        """Test all AI services"""
        results = {}
        test_article = Article(
            title="测试文章",
            link="https://test.com",
            source="Test",
            description="这是一个测试文章",
            published_at=None
        )
        test_content = "这是一个测试内容，用于验证AI摘要服务是否正常工作。"

        for name, service in self.services.items():
            try:
                if service.is_available():
                    summary = service.summarize(test_article, test_content)
                    results[name] = len(summary) > 10  # Basic validation
                else:
                    results[name] = False
            except Exception as e:
                logger.error(f"Test failed for {name}: {e}")
                results[name] = False

        return results