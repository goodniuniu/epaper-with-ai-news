#!/usr/bin/env python3
"""
Comprehensive Test Suite for AI News E-paper Display
Tests all components and functionality
"""

import sys
import os
import unittest
import tempfile
import shutil
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

# Import test modules
from config import Config
from news_model import Article, ArticleCollection
from layout import LayoutEngine
from render import ImageRenderer
from rss_sources import RSSSourceManager

class TestConfig(unittest.TestCase):
    """Test configuration management"""

    def setUp(self):
        self.test_config = {
            'display': {
                'width': 240,
                'height': 360,
                'rotation': 0,
                'font_file': '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
                'font_file_fallback': '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
                'font_size_title': 24,
                'font_size_headline': 18,
                'font_size_meta': 12,
                'line_spacing': 3,
                'margin': 10,
                'title_height': 40,
                'footer_height': 25
            },
            'feeds': [
                {
                    'name': 'Test Feed',
                    'url': 'http://example.com/rss.xml',
                    'enabled': True,
                    'max_items': 5
                }
            ],
            'refresh': {
                'max_articles': 6,
                'lookback_hours': 24,
                'interval_minutes': 60,
                'timezone': 'Asia/Shanghai'
            },
            'network': {
                'timeout_seconds': 10,
                'retries': 2,
                'retry_delay': 2
            },
            'logging': {
                'level': 'INFO',
                'logfile': '/tmp/test.log',
                'max_log_size': 1048576,
                'backup_count': 3
            },
            'display_content': {
                'title_text': 'AI NEWS',
                'show_date': True,
                'show_time': True,
                'show_source': True,
                'show_update_time': True,
                'empty_message': 'No articles',
                'error_message': 'Error occurred'
            },
            'epaper_driver': {
                'existing_project_path': '/tmp/test_project',
                'driver_init_method': 'working'
            }
        }

    def test_config_validation(self):
        """Test configuration validation"""
        # Create temporary config file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
            import yaml
            yaml.dump(self.test_config, f)
            config_path = f.name

        try:
            config = Config(config_path)
            self.assertEqual(config.display.width, 240)
            self.assertEqual(config.display.height, 360)
            self.assertEqual(len(config.feeds), 1)
            self.assertEqual(config.feeds[0].name, 'Test Feed')
            self.assertTrue(config.feeds[0].enabled)
        finally:
            os.unlink(config_path)

    def test_invalid_config(self):
        """Test invalid configuration handling"""
        invalid_config = {
            'display': {
                'width': -100,  # Invalid width
                'height': 360,
                'rotation': 45,  # Invalid rotation
                'font_file': '/nonexistent/font.ttf'
            },
            'feeds': [],  # No feeds configured
            'refresh': {
                'max_articles': -1,  # Invalid
                'lookback_hours': 0,  # Invalid
                'interval_minutes': -1  # Invalid
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
            import yaml
            yaml.dump(invalid_config, f)
            config_path = f.name

        try:
            with self.assertRaises(ValueError):
                Config(config_path)
        finally:
            os.unlink(config_path)

class TestNewsModel(unittest.TestCase):
    """Test news data models"""

    def test_article_creation(self):
        """Test article creation and validation"""
        now = datetime.now()
        article = Article(
            title="Test Article",
            published_at=now,
            source="Test Source",
            link="http://example.com/article",
            description="Test description"
        )

        self.assertEqual(article.title, "Test Article")
        self.assertEqual(article.source, "Test Source")
        self.assertEqual(article.link, "http://example.com/article")
        self.assertEqual(article.published_at, now)

    def test_article_validation(self):
        """Test article validation"""
        with self.assertRaises(ValueError):
            Article("", datetime.now(), "Source", "Link")  # Empty title

        with self.assertRaises(ValueError):
            Article("Title", datetime.now(), "", "Link")  # Empty source

        with self.assertRaises(ValueError):
            Article("Title", datetime.now(), "Source", "")  # Empty link

    def test_article_age_calculation(self):
        """Test article age calculation"""
        now = datetime.now()
        old_time = now - timedelta(hours=5)

        article = Article(
            title="Test",
            published_at=old_time,
            source="Test",
            link="http://example.com"
        )

        self.assertAlmostEqual(article.age_hours(now), 5, delta=0.1)
        self.assertTrue(article.is_recent(6))
        self.assertFalse(article.is_recent(4))

    def test_article_collection(self):
        """Test article collection operations"""
        now = datetime.now()
        articles = [
            Article("Article 1", now, "Source 1", "http://example.com/1"),
            Article("Article 2", now - timedelta(hours=1), "Source 2", "http://example.com/2"),
            Article("Article 3", now - timedelta(hours=2), "Source 1", "http://example.com/3"),
            Article("Article 1", now, "Source 1", "http://example.com/1"),  # Duplicate
        ]

        collection = ArticleCollection(articles)

        # Test deduplication
        deduplicated = collection.deduplicate_by_link()
        self.assertEqual(deduplicated.count(), 3)

        # Test sorting
        sorted_collection = deduplicated.sort_by_date(descending=True)
        self.assertEqual(sorted_collection.articles[0].title, "Article 1")

        # Test limiting
        limited = sorted_collection.limit(2)
        self.assertEqual(limited.count(), 2)

        # Test filtering by age
        recent = sorted_collection.filter_by_age(1.5)  # 1.5 hours
        self.assertEqual(recent.count(), 2)

class TestLayoutEngine(unittest.TestCase):
    """Test layout engine"""

    def setUp(self):
        # Create test config
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
            import yaml
            test_config = {
                'display': {
                    'width': 240,
                    'height': 360,
                    'rotation': 0,
                    'font_file': '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
                    'font_file_fallback': '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
                    'font_size_title': 24,
                    'font_size_headline': 18,
                    'font_size_meta': 12,
                    'line_spacing': 3,
                    'margin': 10,
                    'title_height': 40,
                    'footer_height': 25
                },
                'feeds': [],
                'refresh': {},
                'network': {},
                'logging': {},
                'display_content': {
                    'title_text': 'AI NEWS',
                    'show_date': True,
                    'show_time': True,
                    'show_source': True,
                    'show_update_time': True,
                    'empty_message': 'No articles',
                    'error_message': 'Error occurred'
                },
                'epaper_driver': {}
            }
            yaml.dump(test_config, f)
            config_path = f.name

        self.config = Config(config_path)
        self.layout_engine = LayoutEngine(self.config)

        # Clean up temp file
        os.unlink(config_path)

    def test_text_wrapping(self):
        """Test text wrapping functionality"""
        font = Mock()
        font.getbbox = Mock(return_value=(0, 0, 100, 10))  # width=100, height=10

        long_text = "This is a very long text that should be wrapped into multiple lines"
        lines = self.layout_engine.wrap_text(long_text, font, 150)

        self.assertGreater(len(lines), 1)  # Should be wrapped
        for line in lines:
            self.assertLess(len(line), len(long_text))

    def test_layout_creation(self):
        """Test layout creation"""
        now = datetime.now()
        articles = ArticleCollection([
            Article("Test Article 1", now, "Test Source", "http://example.com/1"),
            Article("Test Article 2", now - timedelta(hours=1), "Test Source", "http://example.com/2")
        ])

        lines = self.layout_engine.create_layout(articles, now)
        self.assertGreater(len(lines), 0)

        # Test empty state
        empty_lines = self.layout_engine.create_layout(None, now)
        self.assertGreater(len(empty_lines), 0)

    def test_layout_validation(self):
        """Test layout validation"""
        from layout import TextLine

        # Valid lines
        valid_lines = [
            TextLine("Test", 10, 10, 18, Mock()),
            TextLine("Test 2", 10, 30, 18, Mock())
        ]

        self.assertTrue(self.layout_engine.validate_layout(valid_lines))

        # Invalid lines (out of bounds)
        font = Mock()
        font.getbbox = Mock(return_value=(0, 0, 200, 18))  # width=200

        invalid_lines = [
            TextLine("Test", 50, 350, 18, font)  # Too close to bottom (350+18 > 360)
        ]

        self.assertFalse(self.layout_engine.validate_layout(invalid_lines))

class TestImageRenderer(unittest.TestCase):
    """Test image rendering"""

    def setUp(self):
        # Create test config
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
            import yaml
            test_config = {
                'display': {
                    'width': 240,
                    'height': 360,
                    'rotation': 0,
                    'font_file': '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
                    'font_file_fallback': '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
                    'font_size_title': 24,
                    'font_size_headline': 18,
                    'font_size_meta': 12,
                    'line_spacing': 3,
                    'margin': 10,
                    'title_height': 40,
                    'footer_height': 25
                },
                'feeds': [],
                'refresh': {},
                'network': {},
                'logging': {},
                'display_content': {
                    'title_text': 'AI NEWS',
                    'show_date': True,
                    'show_time': True,
                    'show_source': True,
                    'show_update_time': True,
                    'empty_message': 'No articles',
                    'error_message': 'Error occurred'
                },
                'epaper_driver': {}
            }
            yaml.dump(test_config, f)
            config_path = f.name

        self.config = Config(config_path)
        self.renderer = ImageRenderer(self.config)

        # Clean up temp file
        os.unlink(config_path)

    def test_blank_image_creation(self):
        """Test blank image creation"""
        image = self.renderer.create_blank_image()
        self.assertEqual(image.size, (240, 360))
        self.assertEqual(image.mode, "1")

    def test_test_image_creation(self):
        """Test image creation"""
        test_image = self.renderer.create_test_image("TEST")
        self.assertEqual(test_image.size, (240, 360))
        self.assertEqual(test_image.mode, "1")

    def test_error_message_rendering(self):
        """Test error message rendering"""
        error_image = self.renderer.render_error_message("Test Error", datetime.now())
        self.assertEqual(error_image.size, (240, 360))
        self.assertEqual(error_image.mode, "1")

    def test_empty_state_rendering(self):
        """Test empty state rendering"""
        empty_image = self.renderer.render_empty_state(datetime.now())
        self.assertEqual(empty_image.size, (240, 360))
        self.assertEqual(empty_image.mode, "1")

class TestRSSFeeds(unittest.TestCase):
    """Test RSS feed functionality"""

    def setUp(self):
        # Create test config
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
            import yaml
            test_config = {
                'display': {},
                'feeds': [
                    {
                        'name': 'Test Feed',
                        'url': 'http://example.com/rss.xml',
                        'enabled': True,
                        'max_items': 5
                    }
                ],
                'refresh': {
                    'max_articles': 6,
                    'lookback_hours': 24,
                    'interval_minutes': 60,
                    'timezone': 'Asia/Shanghai'
                },
                'network': {
                    'timeout_seconds': 10,
                    'retries': 2,
                    'retry_delay': 2
                },
                'logging': {},
                'display_content': {},
                'epaper_driver': {}
            }
            yaml.dump(test_config, f)
            config_path = f.name

        self.config = Config(config_path)
        self.rss_manager = RSSSourceManager(self.config)

        # Clean up temp file
        os.unlink(config_path)

    @patch('requests.get')
    @patch('feedparser.parse')
    def test_feed_parsing(self, mock_parse, mock_get):
        """Test RSS feed parsing"""
        # Mock HTTP response
        mock_response = Mock()
        mock_response.raise_for_status.return_value = None
        mock_response.content = b'<rss></rss>'
        mock_get.return_value = mock_response

        # Mock feedparser response
        mock_feed = {
            'entries': [
                {
                    'title': 'Test Article',
                    'link': 'http://example.com/article1',
                    'published': 'Mon, 01 Jan 2024 12:00:00 GMT',
                    'description': 'Test description'
                }
            ]
        }
        mock_parse.return_value = mock_feed

        # Test parsing
        parser = self.rss_manager.parsers[0]
        feed_data = parser.fetch_feed()
        self.assertIsNotNone(feed_data)

        articles = parser.parse_articles(feed_data)
        self.assertEqual(len(articles), 1)
        self.assertEqual(articles[0].title, 'Test Article')

def run_integration_tests():
    """Run integration tests"""
    print("Running integration tests...")

    # Test configuration loading
    try:
        config = Config()
        print("✓ Configuration loaded successfully")
    except Exception as e:
        print(f"✗ Configuration test failed: {e}")
        return False

    # Test RSS feed connectivity
    try:
        manager = RSSSourceManager(config)
        results = manager.test_feeds()
        accessible = sum(1 for success in results.values() if success)
        total = len(results)
        print(f"✓ RSS feed test: {accessible}/{total} feeds accessible")
    except Exception as e:
        print(f"✗ RSS feed test failed: {e}")
        return False

    # Test image rendering
    try:
        renderer = ImageRenderer(config)
        test_image = renderer.create_test_image("INTEGRATION TEST")
        print("✓ Image rendering test passed")
    except Exception as e:
        print(f"✗ Image rendering test failed: {e}")
        return False

    print("All integration tests passed!")
    return True

def main():
    """Main test runner"""
    print("AI News E-paper Display - Test Suite")
    print("=" * 50)

    # Run unit tests
    print("\n1. Running unit tests...")
    unittest.main(argv=[''], exit=False, verbosity=2)

    # Run integration tests
    print("\n2. Running integration tests...")
    success = run_integration_tests()

    if success:
        print("\n" + "=" * 50)
        print("All tests completed successfully!")
        return 0
    else:
        print("\n" + "=" * 50)
        print("Some tests failed!")
        return 1

if __name__ == "__main__":
    sys.exit(main())