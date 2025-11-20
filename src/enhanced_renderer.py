#!/usr/bin/env python3
"""
Enhanced Renderer with Rich Display Formats
Adds progress bars, QR codes, weather info, and improved layouts
"""

import logging
import time
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any, Tuple
from PIL import Image, ImageDraw, ImageFont
import io
import qrcode
import math

from layout import LayoutEngine, TextLine
from config import Config
from content_summarizer import ArticleSummary
from news_model import Article

logger = logging.getLogger(__name__)

class EnhancedImageRenderer:
    """Enhanced image renderer with rich display features"""

    def __init__(self, config: Config):
        self.config = config
        self.display = config.display
        self.layout_engine = LayoutEngine(config)

        # Enhanced features
        self.show_progress = True
        self.show_qr_code = False
        self.show_weather = False
        self.show_reading_time = True
        self.show_category_icons = True

        # Weather data (placeholder)
        self.weather_data = {
            'temperature': 22,
            'condition': '晴',
            'icon': '☀'
        }

        # Reading progress tracking
        self.reading_progress = {}
        self.article_start_times = {}

        logger.info("Enhanced image renderer initialized")

    def render_summaries_enhanced(self, summaries: List[ArticleSummary],
                                 current_time: datetime,
                                 reading_progress: Optional[Dict[str, float]] = None,
                                 background_color: str = "white",
                                 text_color: str = "black") -> Image.Image:
        """
        Render summaries with enhanced features

        Args:
            summaries: List of article summaries to render
            current_time: Current datetime
            reading_progress: Reading progress for each article
            background_color: Background color
            text_color: Text color

        Returns:
            Enhanced PIL image
        """
        logger.info(f"Rendering {len(summaries)} summaries with enhanced features")

        if reading_progress:
            self.reading_progress = reading_progress

        # Check if single article mode is enabled
        if hasattr(self.config, 'content_processing') and self.config.content_processing.single_article_mode:
            return self._render_single_article_enhanced(summaries, current_time, text_color)
        else:
            return self._render_multiple_articles_enhanced(summaries, current_time, text_color)

    def _render_single_article_enhanced(self, summaries: List[ArticleSummary],
                                       current_time: datetime, text_color: str) -> Image.Image:
        """Render single article with enhanced features"""
        if not summaries:
            return self._create_empty_state_enhanced(current_time, text_color)

        # Create base layout
        lines = self._create_enhanced_single_article_layout(summaries[0], current_time, text_color)

        # Create base image
        image = self._create_base_image(lines, text_color)

        # Add enhanced features
        draw = ImageDraw.Draw(image)

        # Add reading progress bar
        if self.show_progress:
            self._add_progress_bar(draw, summaries[0])

        # Add QR code for original article
        if self.show_qr_code:
            self._add_qr_code(draw, summaries[0])

        # Add weather info
        if self.show_weather:
            self._add_weather_info(draw, current_time)

        # Add reading time estimate
        if self.show_reading_time:
            self._add_reading_time(draw, summaries[0])

        # Add category icon
        if self.show_category_icons:
            self._add_category_icon(draw, summaries[0])

        return image

    def _render_multiple_articles_enhanced(self, summaries: List[ArticleSummary],
                                         current_time: datetime, text_color: str) -> Image.Image:
        """Render multiple articles with enhanced features"""
        if not summaries:
            return self._create_empty_state_enhanced(current_time, text_color)

        # Create compact layout for multiple articles
        lines = self._create_enhanced_multi_article_layout(summaries, current_time, text_color)

        # Create base image
        image = self._create_base_image(lines, text_color)

        # Add subtle enhancements
        draw = ImageDraw.Draw(image)

        # Add page indicator
        self._add_page_indicator(draw, len(summaries))

        # Add summary count badge
        self._add_count_badge(draw, len(summaries))

        return image

    def _create_base_image(self, lines: List[TextLine], text_color: str) -> Image.Image:
        """Create base image from text lines"""
        # Create blank image
        image = Image.new("1", (self.display.width, self.display.height), "white")
        draw = ImageDraw.Draw(image)

        # Render each text line
        for line in lines:
            try:
                color = line.color if line.color != "black" else text_color
                draw.text((line.x, line.y), line.text, font=line.font, fill=color)
            except Exception as e:
                logger.error(f"Error rendering text line '{line.text}': {e}")
                continue

        return image

    def _create_enhanced_single_article_layout(self, summary: ArticleSummary,
                                             current_time: datetime, text_color: str) -> List[TextLine]:
        """Create enhanced layout for single article"""
        lines = []
        article = summary.original_article
        import re

        # Enhanced header with status indicators
        current_y = 4

        # Status bar with time, weather, connectivity
        status_line = self._create_status_line(current_time)
        for status_text in status_line:
            lines.append(TextLine(
                text=status_text,
                x=0,
                y=current_y,
                font_size=self.display.font_size_meta - 1,
                font=self.layout_engine.meta_font,
                color="black"
            ))
            current_y += 12

        # Title with visual separator
        title_lines = self.layout_engine.wrap_text(
            f"📰 {article.title}",
            self.layout_engine.headline_font,
            self.display.width - 40  # Leave space for indicators
        )

        for title_line in title_lines:
            if current_y + 20 > 80:  # Limit title area
                break
            lines.append(TextLine(
                text=title_line,
                x=0,
                y=current_y,
                font_size=self.display.font_size_headline,
                font=self.layout_engine.headline_font,
                color="black"
            ))
            current_y += 18

        # Visual separator
        current_y += 4
        lines.append(TextLine(
            text="╌" * 30,
            x=0,
            y=current_y,
            font_size=self.display.font_size_meta,
            font=self.layout_engine.meta_font,
            color="black"
        ))
        current_y += 12

        # Metadata with icons
        metadata_lines = self._create_enhanced_metadata(article, summary)
        for metadata_line in metadata_lines:
            lines.append(TextLine(
                text=metadata_line,
                x=0,
                y=current_y,
                font_size=self.display.font_size_meta,
                font=self.layout_engine.meta_font,
                color="black"
            ))
            current_y += 12

        # Content area with better spacing
        current_y += 8

        # Summary section with label
        lines.append(TextLine(
            text="📝 内容摘要",
            x=0,
            y=current_y,
            font_size=self.display.font_size_headline - 1,
            font=self.layout_engine.headline_font,
            color="black"
        ))
        current_y += 16

        # Summary content with smart wrapping
        if summary.summary:
            summary_text = self._clean_text(summary.summary)
            max_length = self.config.content_processing.summary_length if hasattr(self.config, 'content_processing') else 350

            if len(summary_text) > max_length:
                summary_text = summary_text[:max_length-3] + "..."

            summary_lines = self.layout_engine.wrap_text(
                summary_text,
                self.layout_engine.summary_font,
                self.display.width - 10
            )

            for summary_line in summary_lines:
                if current_y + 16 > 280:  # Leave space for footer
                    break

                lines.append(TextLine(
                    text=summary_line,
                    x=5,  # Indentation
                    y=current_y,
                    font_size=self.display.font_size_summary,
                    font=self.layout_engine.summary_font,
                    color="black"
                ))
                current_y += 15

        # Key points with visual bullets
        if summary.key_points and current_y < 240:
            current_y += 8
            lines.append(TextLine(
                text="🔑 关键要点",
                x=0,
                y=current_y,
                font_size=self.display.font_size_headline - 1,
                font=self.layout_engine.headline_font,
                color="black"
            ))
            current_y += 14

            for i, point in enumerate(summary.key_points[:2]):  # Max 2 points
                if current_y + 14 > 280:
                    break

                point_text = self._clean_text(str(point)[:80])  # Limit length
                lines.append(TextLine(
                    text=f"• {point_text}",
                    x=15,  # More indentation
                    y=current_y,
                    font_size=self.display.font_size_key_points,
                    font=self.layout_engine.key_points_font,
                    color="black"
                ))
                current_y += 14

        # Enhanced footer
        self._add_enhanced_footer(lines, current_time, summary)

        return lines

    def _create_enhanced_multi_article_layout(self, summaries: List[ArticleSummary],
                                           current_time: datetime, text_color: str) -> List[TextLine]:
        """Create enhanced layout for multiple articles"""
        lines = []

        # Enhanced header
        header_y = 8
        title = f"📰 AI新闻摘要 {current_time.strftime('%m-%d %H:%M')}"
        header_lines = self.layout_engine.wrap_text(
            title,
            self.layout_engine.title_font,
            self.display.width - 60
        )

        for header_line in header_lines:
            lines.append(TextLine(
                text=header_line,
                x=0,
                y=header_y,
                font_size=self.display.font_size_title,
                font=self.layout_engine.title_font,
                color="black"
            ))
            header_y += 16

        # Visual separator
        header_y += 4
        lines.append(TextLine(
            text="─" * 35,
            x=0,
            y=header_y,
            font_size=self.display.font_size_meta,
            font=self.layout_engine.meta_font,
            color="black"
        ))

        # Article summaries
        current_y = header_y + 12
        for i, summary in enumerate(summaries):
            if current_y + 60 > 320:  # Leave space for footer
                break

            article = summary.original_article

            # Article number and title
            title_text = f"{i+1}. {article.title[:40]}{'...' if len(article.title) > 40 else ''}"
            lines.append(TextLine(
                text=title_text,
                x=0,
                y=current_y,
                font_size=self.display.font_size_headline,
                font=self.layout_engine.headline_font,
                color="black"
            ))
            current_y += 14

            # Summary (truncated)
            if summary.summary:
                summary_preview = summary.summary[:80] + "..." if len(summary.summary) > 80 else summary.summary
                lines.append(TextLine(
                    text=f"▸ {summary_preview}",
                    x=8,  # Indentation
                    y=current_y,
                    font_size=self.display.font_size_summary,
                    font=self.layout_engine.summary_font,
                    color="black"
                ))
                current_y += 12

            # Source and time
            source_text = f"📍 {article.source} • {current_time.strftime('%H:%M')}"
            lines.append(TextLine(
                text=source_text,
                x=8,
                y=current_y,
                font_size=self.display.font_size_meta - 1,
                font=self.layout_engine.meta_font,
                color="black"
            ))
            current_y += 12

            # Separator between articles
            if i < len(summaries) - 1:
                lines.append(TextLine(
                    text="·" * 20,
                    x=10,
                    y=current_y,
                    font_size=self.display.font_size_meta,
                    font=self.layout_engine.meta_font,
                    color="black"
                ))
                current_y += 8

        return lines

    def _create_status_line(self, current_time: datetime) -> List[str]:
        """Create status line with time, weather, and connectivity"""
        status_parts = []

        # Time
        status_parts.append(f"🕐 {current_time.strftime('%H:%M')}")

        # Weather (if available)
        if self.show_weather and self.weather_data:
            status_parts.append(f"{self.weather_data['icon']} {self.weather_data['temperature']}°")

        # Date
        status_parts.append(current_time.strftime('%m-%d'))

        # Connectivity status (placeholder)
        status_parts.append("📶 在线")

        return [" ".join(status_parts)]

    def _create_enhanced_metadata(self, article: Article, summary: ArticleSummary) -> List[str]:
        """Create enhanced metadata lines"""
        metadata_lines = []

        # Source and time
        source_line = f"📍 来源: {article.source}"
        if hasattr(article, 'published_at') and article.published_at:
            source_line += f" • 🕐 {article.published_at.strftime('%m-%d %H:%M')}"

        metadata_lines.append(source_line)

        # Reading time estimate
        reading_time = self._estimate_reading_time(summary)
        metadata_lines.append(f"⏱️ 预计阅读: {reading_time}分钟")

        # Content length
        metadata_lines.append(f"📏 内容: {summary.content_length}字 • 摘要: {summary.summary_length}字")

        return metadata_lines

    def _add_enhanced_footer(self, lines: List[TextLine], current_time: datetime, summary: ArticleSummary):
        """Add enhanced footer with multiple information"""
        footer_y = 340

        # Page info
        page_info = f"📄 AI新闻摘要 • 更新: {current_time.strftime('%H:%M')}"
        lines.append(TextLine(
            text=page_info,
            x=0,
            y=footer_y,
            font_size=self.display.font_size_meta - 1,
            font=self.layout_engine.meta_font,
            color="black"
        ))

    def _add_progress_bar(self, draw: ImageDraw, summary: ArticleSummary):
        """Add reading progress bar"""
        # Create progress bar at bottom
        bar_width = 200
        bar_height = 4
        bar_x = (self.display.width - bar_width) // 2
        bar_y = 320

        # Background
        draw.rectangle([(bar_x, bar_y), (bar_x + bar_width, bar_y + bar_height)], fill="white", outline="black")

        # Progress (mock 60% for demo)
        progress = 0.6
        progress_width = int(bar_width * progress)
        if progress_width > 0:
            draw.rectangle([(bar_x, bar_y), (bar_x + progress_width, bar_y + bar_height)], fill="black")

    def _add_qr_code(self, draw: ImageDraw, summary: ArticleSummary):
        """Add QR code for original article"""
        try:
            # Create small QR code
            qr = qrcode.QRCode(version=1, box_size=2, border=0)
            qr.add_data(summary.original_article.link)
            qr.make(fit=True)

            qr_image = qr.make_image(fill_color="black", back_color="white")
            qr_image = qr_image.resize((40, 40))

            # Paste QR code in corner
            base_image = Image.new("1", (self.display.width, self.display.height), "white")
            base_image.paste(qr_image, (self.display.width - 50, 10))

        except Exception as e:
            logger.error(f"Failed to generate QR code: {e}")

    def _add_weather_info(self, draw: ImageDraw, current_time: datetime):
        """Add weather information"""
        try:
            weather_text = f"{self.weather_data['icon']} {self.weather_data['temperature']}°C {self.weather_data['condition']}"

            # Use small font for weather
            font = self.layout_engine.meta_font
            text_width = draw.textlength(weather_text, font=font)
            x = self.display.width - text_width - 10
            y = 60

            # Add weather background
            draw.rectangle([(x-2, y-2), (x+text_width+2, y+12)], fill="white", outline="black")
            draw.text((x, y), weather_text, font=font, fill="black")

        except Exception as e:
            logger.error(f"Failed to add weather info: {e}")

    def _add_reading_time(self, draw: ImageDraw, summary: ArticleSummary):
        """Add reading time estimate"""
        reading_time = self._estimate_reading_time(summary)
        reading_text = f"⏱️ {reading_time}分钟阅读"

        try:
            font = self.layout_engine.meta_font
            draw.text((10, 60), reading_text, font=font, fill="black")
        except Exception as e:
            logger.error(f"Failed to add reading time: {e}")

    def _add_category_icon(self, draw: ImageDraw, summary: ArticleSummary):
        """Add category icon based on content"""
        # Simple keyword-based categorization
        title = summary.original_article.title.lower()
        summary_text = summary.summary.lower()

        if any(keyword in title or keyword in summary_text for keyword in ['ai', '人工智能', '机器学习']):
            icon = "🤖"
        elif any(keyword in title or keyword in summary_text for keyword in ['技术', 'tech', '开发']):
            icon = "💻"
        elif any(keyword in title or keyword in summary_text for keyword in ['商业', 'business', '投资']):
            icon = "💰"
        else:
            icon = "📰"

        try:
            font = ImageFont.load_default()
            draw.text((self.display.width - 30, 10), icon, font=font, fill="black")
        except Exception as e:
            logger.error(f"Failed to add category icon: {e}")

    def _add_page_indicator(self, draw: ImageDraw, total_articles: int):
        """Add page indicator for multiple articles"""
        indicator_text = f"共 {total_articles} 篇文章"
        try:
            font = self.layout_engine.meta_font
            text_width = draw.textlength(indicator_text, font=font)
            x = (self.display.width - text_width) // 2
            y = 10
            draw.text((x, y), indicator_text, font=font, fill="black")
        except Exception as e:
            logger.error(f"Failed to add page indicator: {e}")

    def _add_count_badge(self, draw: ImageDraw, count: int):
        """Add count badge"""
        badge_text = f"{count}"
        try:
            font = ImageFont.load_default()
            text_width = draw.textlength(badge_text, font=font)

            # Draw badge circle
            badge_x = self.display.width - 25
            badge_y = 15
            radius = 10

            draw.ellipse([(badge_x-radius, badge_y-radius), (badge_x+radius, badge_y+radius)],
                        fill="black", outline="black")

            # Draw number
            draw.text((badge_x - text_width//2, badge_y - 6), badge_text, font=font, fill="white")
        except Exception as e:
            logger.error(f"Failed to add count badge: {e}")

    def _create_empty_state_enhanced(self, current_time: datetime, text_color: str) -> Image.Image:
        """Create enhanced empty state"""
        lines = []

        # Time and status
        status_lines = self._create_status_line(current_time)
        for status_line in status_lines:
            lines.append(TextLine(
                text=status_line,
                x=0,
                y=10,
                font_size=self.display.font_size_meta,
                font=self.layout_engine.meta_font,
                color="black"
            ))

        # Empty message with icon
        empty_msg = "📭 暂无AI新闻内容"
        lines.append(TextLine(
            text=empty_msg,
            x=0,
            y=150,
            font_size=self.display.font_size_headline,
            font=self.layout_engine.headline_font,
            color="black"
        ))

        # Suggestions
        suggestions = [
            "• 检查网络连接",
            "• 稍后重试",
            "• 联系管理员"
        ]

        y = 200
        for suggestion in suggestions:
            lines.append(TextLine(
                text=suggestion,
                x=20,
                y=y,
                font_size=self.display.font_size_summary,
                font=self.layout_engine.summary_font,
                color="black"
            ))
            y += 20

        return self._create_base_image(lines, text_color)

    def _clean_text(self, text: str) -> str:
        """Clean text for display"""
        import re
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', text)
        # Clean up whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        return text

    def _estimate_reading_time(self, summary: ArticleSummary) -> int:
        """Estimate reading time in minutes"""
        # Average reading speed: 200 Chinese characters per minute
        chars_per_minute = 200
        total_chars = summary.summary_length + (len(summary.key_points) * 20)  # Estimate key points length
        return max(1, int(total_chars / chars_per_minute))

    def set_weather_data(self, weather_data: Dict[str, Any]):
        """Set weather data for display"""
        self.weather_data = weather_data

    def set_qr_code_enabled(self, enabled: bool):
        """Enable/disable QR code display"""
        self.show_qr_code = enabled

    def set_weather_enabled(self, enabled: bool):
        """Enable/disable weather display"""
        self.show_weather = enabled

    def update_reading_progress(self, article_link: str, progress: float):
        """Update reading progress for an article"""
        self.reading_progress[article_link] = progress