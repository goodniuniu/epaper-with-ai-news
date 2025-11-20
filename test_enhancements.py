#!/usr/bin/env python3
"""
Enhanced Features Integration Test
Tests all new enhancements to the AI News E-paper Display System
"""

import sys
import time
import logging
from pathlib import Path
from datetime import datetime

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from config import Config
from news_model import Article, ArticleCollection
from enhanced_ai_summarizer import EnhancedAISummarizer
from async_content_processor import AsyncContentManager
from multi_level_cache import MultiLevelCache
from enhanced_renderer import EnhancedImageRenderer
from system_health_monitor import HealthMonitor

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class EnhancementTester:
    """Test suite for enhanced features"""

    def __init__(self):
        self.config = None
        self.test_results = {
            'enhanced_ai_summarizer': False,
            'async_processor': False,
            'multi_level_cache': False,
            'enhanced_renderer': False,
            'health_monitor': False
        }

    def run_all_tests(self):
        """Run all enhancement tests"""
        logger.info("🚀 Starting Enhanced Features Integration Test")

        try:
            # Load configuration
            self.config = Config()
            logger.info("✓ Configuration loaded successfully")

            # Test each enhancement
            self.test_enhanced_ai_summarizer()
            self.test_async_content_processor()
            self.test_multi_level_cache()
            self.test_enhanced_renderer()
            self.test_health_monitor()

            # Generate summary report
            self.generate_test_report()

        except Exception as e:
            logger.error(f"❌ Test suite failed: {e}")
            return False

        return True

    def test_enhanced_ai_summarizer(self):
        """Test enhanced AI summarizer"""
        logger.info("\n🤖 Testing Enhanced AI Summarizer...")

        try:
            # Initialize enhanced AI summarizer
            ai_summarizer = EnhancedAISummarizer(self.config)

            # Create test article
            test_article = Article(
                title="测试：人工智能技术取得重大突破",
                link="https://test.com/ai-breakthrough",
                source="Test News",
                description="这是一个关于AI技术突破的测试文章",
                published_at=datetime.now()
            )

            test_content = """
            人工智能技术在最近取得了重大突破。研究人员开发出了一种新的深度学习算法，
            能够显著提高自然语言处理的准确性和效率。这项技术在多个基准测试中
            都表现出色，为未来的人工智能应用开辟了新的可能性。
            """

            # Test summarization
            summary = ai_summarizer.summarize_article(test_article, test_content)

            # Validate results
            assert summary.original_article == test_article
            assert len(summary.summary) > 0
            assert summary.processing_time > 0

            # Test service status
            service_status = ai_summarizer.get_service_status()
            assert isinstance(service_status, dict)

            logger.info("✓ Enhanced AI Summarizer test passed")
            self.test_results['enhanced_ai_summarizer'] = True

        except Exception as e:
            logger.error(f"❌ Enhanced AI Summarizer test failed: {e}")

    def test_async_content_processor(self):
        """Test async content processor"""
        logger.info("\n⚡ Testing Async Content Processor...")

        try:
            # Initialize async processor
            async_manager = AsyncContentManager(self.config)

            # Create test articles
            test_articles = []
            for i in range(3):
                article = Article(
                    title=f"测试文章 {i+1}",
                    link=f"https://test.com/article-{i+1}",
                    source="Test Source",
                    description=f"这是第{i+1}篇测试文章的描述",
                    published_at=datetime.now()
                )
                test_articles.append(article)

            # Test synchronous processing (for testing purposes)
            start_time = time.time()
            summaries = async_manager.process_articles_sync(test_articles, max_articles=3)
            processing_time = time.time() - start_time

            # Validate results
            assert len(summaries) <= len(test_articles)
            assert processing_time > 0

            # Test statistics
            stats = async_manager.get_stats()
            assert stats.total_articles == len(test_articles)

            # Test cache info
            cache_info = async_manager.get_cache_info()
            assert isinstance(cache_info, dict)

            logger.info(f"✓ Async Content Processor test passed (processed {len(summaries)} articles in {processing_time:.1f}s)")
            self.test_results['async_processor'] = True

        except Exception as e:
            logger.error(f"❌ Async Content Processor test failed: {e}")

    def test_multi_level_cache(self):
        """Test multi-level cache system"""
        logger.info("\n💾 Testing Multi-Level Cache...")

        try:
            # Initialize cache
            cache = MultiLevelCache(self.config)

            # Test basic cache operations
            test_key = "test_key"
            test_data = {"message": "Hello, Cache!", "timestamp": time.time()}

            # Test put and get
            assert cache.put(test_key, test_data)
            retrieved_data = cache.get(test_key)
            assert retrieved_data == test_data

            # Test cache statistics
            stats = cache.get_stats()
            assert stats['stats']['total_requests'] > 0
            assert stats['stats']['hits'] > 0

            # Test article caching
            test_article = Article(
                title="缓存测试文章",
                link="https://test.com/cache-test",
                source="Cache Test",
                description="这是一个缓存测试文章",
                published_at=datetime.now()
            )

            from content_summarizer import ArticleSummary
            test_summary = ArticleSummary(
                original_article=test_article,
                summary="这是一个测试摘要",
                key_points=["要点1", "要点2"],
                content_length=100,
                summary_length=20,
                processing_time=0.5
            )

            # Test article caching
            cache.cache_article(test_article, test_summary)
            cached_summary = cache.get_cached_summary(test_article)
            assert cached_summary is not None
            assert cached_summary.summary == test_summary.summary

            # Test cache health check
            health = cache.health_check()
            assert 'overall' in health

            logger.info("✓ Multi-Level Cache test passed")
            self.test_results['multi_level_cache'] = True

        except Exception as e:
            logger.error(f"❌ Multi-Level Cache test failed: {e}")

    def test_enhanced_renderer(self):
        """Test enhanced renderer"""
        logger.info("\n🎨 Testing Enhanced Renderer...")

        try:
            # Initialize enhanced renderer
            renderer = EnhancedImageRenderer(self.config)

            # Create test summary
            test_article = Article(
                title="增强渲染器测试",
                link="https://test.com/renderer-test",
                source="Render Test",
                description="这是一个渲染器测试文章",
                published_at=datetime.now()
            )

            from content_summarizer import ArticleSummary
            test_summary = ArticleSummary(
                original_article=test_article,
                summary="这是增强渲染器的测试摘要，包含了丰富的内容和格式。",
                key_points=["关键要点1", "关键要点2"],
                content_length=150,
                summary_length=30,
                processing_time=0.8
            )

            # Test enhanced rendering
            current_time = datetime.now()
            image = renderer.render_summaries_enhanced(
                [test_summary],
                current_time,
                reading_progress={"test": 0.6}
            )

            # Validate image
            assert image is not None
            assert image.size == (self.config.display.width, self.config.display.height)

            # Test enhanced features
            renderer.set_weather_data({'temperature': 22, 'condition': '晴', 'icon': '☀'})
            renderer.set_qr_code_enabled(True)
            renderer.set_weather_enabled(True)

            # Render with weather and QR code
            image_with_features = renderer.render_summaries_enhanced(
                [test_summary],
                current_time
            )

            assert image_with_features is not None

            logger.info("✓ Enhanced Renderer test passed")
            self.test_results['enhanced_renderer'] = True

        except Exception as e:
            logger.error(f"❌ Enhanced Renderer test failed: {e}")

    def test_health_monitor(self):
        """Test system health monitor"""
        logger.info("\n🏥 Testing System Health Monitor...")

        try:
            # Initialize health monitor
            health_monitor = HealthMonitor(self.config)

            # Perform health check
            health_status = health_monitor.perform_health_check()

            # Validate health status
            assert health_status.overall_status in ['healthy', 'warning', 'critical', 'offline']
            assert isinstance(health_status.metrics, dict)
            assert isinstance(health_status.services, dict)
            assert isinstance(health_status.alerts, list)
            assert isinstance(health_status.recommendations, list)

            # Test health summary
            summary = health_monitor.get_health_summary()
            assert 'status' in summary
            assert 'key_metrics' in summary

            # Test cache integration
            cache = MultiLevelCache(self.config)
            health_monitor.set_cache(cache)

            # Perform another health check with cache
            health_status_with_cache = health_monitor.perform_health_check()
            assert 'cache_hit_rate' in health_status_with_cache.metrics

            # Test health dashboard image
            dashboard_image = health_monitor.create_health_dashboard_image()
            # Note: This might fail if PIL is not available in the test environment

            logger.info("✓ System Health Monitor test passed")
            self.test_results['health_monitor'] = True

        except Exception as e:
            logger.error(f"❌ System Health Monitor test failed: {e}")

    def generate_test_report(self):
        """Generate test report"""
        logger.info("\n📋 Generating Test Report...")

        total_tests = len(self.test_results)
        passed_tests = sum(self.test_results.values())
        failed_tests = total_tests - passed_tests

        print("\n" + "="*60)
        print("🎯 AI新闻电子纸显示系统 - 增强功能测试报告")
        print("="*60)
        print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"总测试数: {total_tests}")
        print(f"通过测试: {passed_tests}")
        print(f"失败测试: {failed_tests}")
        print(f"成功率: {(passed_tests/total_tests)*100:.1f}%")
        print("-"*60)

        for feature, result in self.test_results.items():
            status = "✅ 通过" if result else "❌ 失败"
            feature_name = feature.replace('_', ' ').title()
            print(f"{feature_name:25} : {status}")

        print("-"*60)

        if failed_tests == 0:
            print("🎉 所有增强功能测试通过！系统优化成功。")
        else:
            print("⚠️  部分测试失败，请检查相关模块。")

        print("="*60)

    def save_test_results(self):
        """Save test results to file"""
        try:
            results_file = Path("data/enhancement_test_results.json")
            results_file.parent.mkdir(exist_ok=True)

            import json
            test_data = {
                'timestamp': datetime.now().isoformat(),
                'total_tests': len(self.test_results),
                'passed_tests': sum(self.test_results.values()),
                'results': self.test_results
            }

            with open(results_file, 'w', encoding='utf-8') as f:
                json.dump(test_data, f, ensure_ascii=False, indent=2)

            logger.info(f"Test results saved to: {results_file}")

        except Exception as e:
            logger.error(f"Failed to save test results: {e}")

def main():
    """Main test function"""
    tester = EnhancementTester()

    try:
        success = tester.run_all_tests()
        tester.save_test_results()
        return 0 if success else 1

    except KeyboardInterrupt:
        logger.info("Test interrupted by user")
        return 130
    except Exception as e:
        logger.error(f"Test execution failed: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())