#!/usr/bin/env python3
"""
Quick Next Article Script
Simple and fast way to switch to next article using the new decoupled architecture
"""

import sys
import logging
from pathlib import Path
from typing import Optional

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from config import Config, setup_logging
from display_scheduler import DisplayScheduler
from content_manager import ContentManager

def main():
    """Quick navigation to next article using decoupled architecture"""
    try:
        # Setup logging
        config = Config()
        setup_logging(config)

        # Initialize display scheduler (it creates its own content manager)
        display_scheduler = DisplayScheduler(config)

        # Get next article from content manager
        next_summary = display_scheduler.content_manager.get_next_summary()

        if next_summary:
            # Display the article
            success = display_scheduler.display_summary(next_summary)

            if success:
                print(f"✅ 切换成功 - 显示: {next_summary.original_article.truncate_title(40)}...")
            else:
                print("❌ 显示失败")
        else:
            print("⚠️  没有更多文章可显示")
            return 1

    except Exception as e:
        print(f"❌ 错误: {e}")
        return 1

    return 0

if __name__ == "__main__":
    sys.exit(main())