#!/usr/bin/env python3
"""
Status Display Script
Show current AI news display status
"""

import sys
from pathlib import Path
from datetime import datetime

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from main import AINewsDisplay

def main():
    """Display current status"""
    try:
        app = AINewsDisplay()

        print("📊 AI新闻显示状态")
        print("=" * 40)

        # Pagination status
        pagination_status = app.pagination_manager.get_status()
        print(f"📖 当前页面: 第{pagination_status['current_page'] + 1}/{pagination_status['total_pages']}页")
        print(f"📰 可用文章: {pagination_status['total_articles']}篇")
        print(f"📄 当前显示: {pagination_status['articles_on_current_page']}篇")
        print(f"🔄 分页模式: {'启用' if pagination_status['pagination_enabled'] else '禁用'}")

        # Last cycle time
        if pagination_status['last_cycle_time']:
            last_cycle = datetime.fromisoformat(pagination_status['last_cycle_time'])
            time_diff = pagination_status['next_cycle_in_minutes']
            print(f"⏰ 下次切换: {int(time_diff)}分钟后")

        # Network status
        network_status = app.network_detector.get_network_status()
        print(f"🌐 网络状态: {'在线' if network_status['internet_available'] else '离线'}")

        # Cache status
        if app.offline_cache:
            cache_status = app.offline_cache.get_cache_status()
            print(f"💾 缓存文章: {cache_status['cached_articles']}篇")
            print(f"🕐 缓存状态: {'新鲜' if cache_status['is_fresh'] else '过期' if cache_status['cached_articles'] > 0 else '无'}")

            if cache_status['last_updated']:
                last_updated = datetime.fromisoformat(cache_status['last_updated'])
                print(f"📅 最后更新: {last_updated.strftime('%m-%d %H:%M')}")

        # Display mode
        if hasattr(app.config, 'content_processing') and app.config.content_processing.single_article_mode:
            print("🎯 显示模式: 单篇文章模式")
            summaries = app.pagination_manager.get_current_page_summaries()
            if summaries:
                current = summaries[0]
                print(f"📝 当前文章: {current.original_article.title[:50]}...")
                print(f"📍 来源: {current.original_article.source}")
        else:
            print("📋 显示模式: 多篇文章列表")

        print("=" * 40)

    except Exception as e:
        print(f"❌ 错误: {e}")
        return 1

    return 0

if __name__ == "__main__":
    sys.exit(main())