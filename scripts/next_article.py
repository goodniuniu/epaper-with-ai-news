#!/usr/bin/env python3
"""
Manual Article Navigation Script
Manually cycle to the next article using the new decoupled architecture
"""

import sys
import logging
from pathlib import Path

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from config import Config, setup_logging
from display_scheduler import DisplayScheduler

def main():
    """Main function to cycle to next article using decoupled architecture"""
    try:
        # Initialize configuration and logging
        config = Config()
        setup_logging(config)
        logger = logging.getLogger(__name__)

        print("📰 AI News - Manual Article Navigation (Decoupled)")
        print("=" * 50)

        # Initialize display scheduler (it creates its own components)
        print("🔧 Initializing decoupled components...")
        display_scheduler = DisplayScheduler(config)

        # Access internal components
        content_manager = display_scheduler.content_manager
        network_detector = display_scheduler.network_detector
        offline_cache = content_manager.offline_cache

        # Check network status
        network_status = network_detector.get_network_status()
        print(f"🌐 Network: {network_status['overall_status']}")

        # Check cache status
        cache_status = offline_cache.get_cache_status()
        print(f"💾 Cache: {cache_status['cached_articles']} articles cached")

        # Get content manager status
        content_status = content_manager.get_status()
        print(f"📊 Content Status:")
        print(f"   Total summaries: {content_status.get('total_summaries', 0)}")
        print(f"   Undisplayed: {content_status.get('undisplayed_count', 0)}")
        print(f"   Displayed: {content_status.get('displayed_count', 0)}")

        # Get display scheduler status
        display_status = display_scheduler.get_status()
        print(f"🖥️  Display Status:")
        print(f"   Display cycles: {display_status.get('display_cycles', 0)}")
        print(f"   Last display: {display_status.get('last_display_time', 'Never')}")

        print("\n🔄 Attempting to get next article...")

        # Try to get next article
        next_summary = content_manager.get_next_summary()

        if next_summary:
            print(f"✅ Found next article:")
            print(f"📖 Title: {next_summary.original_article.title[:60]}...")
            print(f"📍 Source: {next_summary.original_article.source}")
            print(f"⏱️  Published: {next_summary.original_article.published_at}")

            # Display the article
            print("🖥️  Updating e-paper display...")
            success = display_scheduler.display_summary(next_summary)

            if success:
                print("🎉 Display updated successfully!")

                # Get updated content status
                updated_status = content_manager.get_status()
                print(f"📊 Updated Content Status:")
                print(f"   Undisplayed remaining: {updated_status.get('undisplayed_count', 0)}")
            else:
                print("❌ Failed to update display")

        else:
            print("⚠️  No more articles available:")
            print("   - All articles have been displayed")
            print("   - Try fetching new content or wait for automatic refresh")

            # Try random selection as fallback
            print("🎲 Attempting to display random article...")
            random_summary = content_manager.get_random_summary()
            if random_summary:
                print(f"📖 Random: {random_summary.original_article.title[:40]}...")
                success = display_scheduler.display_summary(random_summary)
                if success:
                    print("🎉 Random article displayed successfully!")
                else:
                    print("❌ Failed to display random article")
            else:
                print("❌ No content available for display")

    except KeyboardInterrupt:
        print("\n👋 Operation cancelled by user")
        return 0
    except Exception as e:
        print(f"❌ Error: {e}")
        logging.error(f"Manual navigation failed: {e}", exc_info=True)
        return 1

    return 0

if __name__ == "__main__":
    sys.exit(main())