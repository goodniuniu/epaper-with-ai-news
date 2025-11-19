#!/usr/bin/env python3
"""
Text Layout Engine
Handles text wrapping, positioning, and layout for e-paper display
"""

import logging
from datetime import datetime
from typing import List, Tuple, Optional
from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageFont

from news_model import Article, ArticleCollection
from config import Config

logger = logging.getLogger(__name__)

@dataclass
class TextLine:
    """Represents a line of text with position and style information"""
    text: str
    x: int
    y: int
    font_size: int
    font: ImageFont.ImageFont
    color: str = "black"

@dataclass
class LayoutRegion:
    """Represents a rectangular region for layout"""
    x: int
    y: int
    width: int
    height: int

    def contains_point(self, x: int, y: int) -> bool:
        """Check if point is within region"""
        return (self.x <= x <= self.x + self.width and
                self.y <= y <= self.y + self.height)

    def get_center(self) -> Tuple[int, int]:
        """Get center point of region"""
        return (self.x + self.width // 2, self.y + self.height // 2)

class LayoutEngine:
    """Handles text layout and positioning for e-paper display"""

    def __init__(self, config: Config):
        """
        Initialize layout engine

        Args:
            config: Application configuration
        """
        self.config = config
        self.display = config.display

        # Initialize fonts
        self.title_font = self._load_font(self.display.font_file, self.display.font_size_title)
        self.headline_font = self._load_font(self.display.font_file, self.display.font_size_headline)
        self.summary_font = self._load_font(self.display.font_file, self.display.font_size_summary)
        self.key_points_font = self._load_font(self.display.font_file, self.display.font_size_key_points)
        self.meta_font = self._load_font(self.display.font_file, self.display.font_size_meta)

        # Define layout regions
        self._setup_regions()

        logger.info(f"Layout engine initialized for {self.display.width}x{self.display.height} display")

    def _load_font(self, font_path: str, font_size: int) -> ImageFont.ImageFont:
        """Load font with fallback"""
        try:
            font = ImageFont.truetype(font_path, font_size)
            logger.debug(f"Loaded font: {font_path} at {font_size}px")
            return font
        except Exception as e:
            logger.warning(f"Failed to load font {font_path}: {e}")
            try:
                # Try fallback font
                fallback_font = ImageFont.truetype(self.display.font_file_fallback, font_size)
                logger.info(f"Using fallback font: {self.display.font_file_fallback}")
                return fallback_font
            except Exception as e2:
                logger.error(f"Failed to load fallback font: {e2}")
                # Use default font as last resort
                return ImageFont.load_default()

    def _setup_regions(self):
        """Setup layout regions for different content types"""
        margin = self.display.margin

        # Header region (title and date/time)
        self.header_region = LayoutRegion(
            x=margin,
            y=margin,
            width=self.display.width - 2 * margin,
            height=self.display.title_height
        )

        # Content region (news articles)
        content_top = self.header_region.y + self.header_region.height + margin
        content_bottom = self.display.height - self.display.footer_height - margin - margin
        self.content_region = LayoutRegion(
            x=margin,
            y=content_top,
            width=self.display.width - 2 * margin,
            height=content_bottom - content_top
        )

        # Footer region (update time, status)
        self.footer_region = LayoutRegion(
            x=margin,
            y=self.display.height - self.display.footer_height - margin,
            width=self.display.width - 2 * margin,
            height=self.display.footer_height
        )

        logger.debug(f"Layout regions: header={self.header_region.height}px, "
                    f"content={self.content_region.height}px, footer={self.footer_region.height}px")

    def calculate_text_width(self, text: str, font: ImageFont.ImageFont) -> int:
        """Calculate width of text with given font"""
        try:
            bbox = font.getbbox(text)
            return bbox[2] - bbox[0]
        except AttributeError:
            # Fallback for older PIL versions
            return font.getlength(text)

    def calculate_text_height(self, font: ImageFont.ImageFont) -> int:
        """Calculate height of text with given font"""
        try:
            bbox = font.getbbox("Ag")
            return bbox[3] - bbox[1]
        except AttributeError:
            # Fallback for older PIL versions
            return font.getsize("Ag")[1]

    def wrap_text(self, text: str, font: ImageFont.ImageFont, max_width: int) -> List[str]:
        """
        Wrap text to fit within specified width

        Args:
            text: Text to wrap
            font: Font to use for measurement
            max_width: Maximum width in pixels

        Returns:
            List of wrapped text lines
        """
        if not text or max_width <= 0:
            return []

        words = text.split()
        lines = []
        current_line = ""

        for word in words:
            # Test if adding this word would exceed max width
            test_line = current_line + (" " if current_line else "") + word
            test_width = self.calculate_text_width(test_line, font)

            if test_width <= max_width:
                current_line = test_line
            else:
                # If current line is not empty, add it to lines
                if current_line:
                    lines.append(current_line)
                    current_line = word
                else:
                    # Word is too long for a single line, break it
                    if self.calculate_text_width(word, font) <= max_width:
                        current_line = word
                    else:
                        # Break long word character by character
                        for char in word:
                            test_line = current_line + char
                            if self.calculate_text_width(test_line, font) <= max_width:
                                current_line = test_line
                            else:
                                if current_line:
                                    lines.append(current_line)
                                current_line = char
                        # Add remaining part of the word
                        if current_line:
                            lines.append(current_line)
                            current_line = ""

        # Add the last line if not empty
        if current_line:
            lines.append(current_line)

        return lines

    def layout_header(self, current_time: datetime) -> List[TextLine]:
        """
        Layout header content (title and date/time)

        Args:
            current_time: Current datetime for display

        Returns:
            List of text lines for header
        """
        lines = []
        x = self.header_region.x
        y = self.header_region.y

        # Title
        title_text = self.config.display_content.title_text
        title_width = self.calculate_text_width(title_text, self.title_font)
        title_x = self.header_region.get_center()[0] - title_width // 2

        lines.append(TextLine(
            text=title_text,
            x=title_x,
            y=y,
            font_size=self.display.font_size_title,
            font=self.title_font,
            color="black"
        ))

        # Date and time (if enabled)
        if self.config.display_content.show_date or self.config.display_content.show_time:
            y += self.calculate_text_height(self.title_font) + self.display.line_spacing

            datetime_parts = []
            if self.config.display_content.show_date:
                datetime_parts.append(current_time.strftime("%Y-%m-%d"))
            if self.config.display_content.show_time:
                datetime_parts.append(current_time.strftime("%H:%M"))

            datetime_text = " ".join(datetime_parts)
            datetime_width = self.calculate_text_width(datetime_text, self.meta_font)
            datetime_x = self.header_region.get_center()[0] - datetime_width // 2

            lines.append(TextLine(
                text=datetime_text,
                x=datetime_x,
                y=y,
                font_size=self.display.font_size_meta,
                font=self.meta_font,
                color="black"
            ))

        logger.debug(f"Laid out header with {len(lines)} lines")
        return lines

    def layout_articles(self, articles: ArticleCollection) -> List[TextLine]:
        """
        Layout news articles in content region

        Args:
            articles: Collection of articles to layout

        Returns:
            List of text lines for articles
        """
        lines = []
        x = self.content_region.x
        y = self.content_region.y
        max_width = self.content_region.width

        # Calculate available height
        available_height = self.content_region.height
        used_height = 0

        article_number = 1
        for article in articles.to_list():
            if used_height >= available_height:
                logger.debug(f"Reached content height limit after {article_number - 1} articles")
                break

            # Article header with number
            article_prefix = f"{article_number}. "
            headline_text = article_prefix + article.truncate_title(60)

            # Wrap headline text
            headline_lines = self.wrap_text(headline_text, self.headline_font, max_width)

            # Add headline lines if they fit
            headline_height = (len(headline_lines) *
                             (self.calculate_text_height(self.headline_font) + self.display.line_spacing))

            if used_height + headline_height > available_height:
                break

            for i, line in enumerate(headline_lines):
                line_y = y + used_height
                lines.append(TextLine(
                    text=line,
                    x=x,
                    y=line_y,
                    font_size=self.display.font_size_headline,
                    font=self.headline_font,
                    color="black"
                ))
                used_height += self.calculate_text_height(self.headline_font) + self.display.line_spacing

            # Article metadata (source and time) if enabled
            if self.config.display_content.show_source:
                meta_text = f"— {article.source}"
                meta_lines = self.wrap_text(meta_text, self.meta_font, max_width)

                meta_height = len(meta_lines) * (self.calculate_text_height(self.meta_font) + self.display.line_spacing)

                if used_height + meta_height <= available_height:
                    for line in meta_lines:
                        line_y = y + used_height
                        lines.append(TextLine(
                            text=line,
                            x=x,
                            y=line_y,
                            font_size=self.display.font_size_meta,
                            font=self.meta_font,
                            color="black"
                        ))
                        used_height += self.calculate_text_height(self.meta_font) + self.display.line_spacing

            # Add spacing between articles
            used_height += self.display.line_spacing
            article_number += 1

        logger.debug(f"Laid out {min(article_number - 1, len(articles.to_list()))} articles with {len(lines)} total lines")
        return lines

    def layout_empty_message(self, message: str) -> List[TextLine]:
        """
        Layout empty/error message in content region

        Args:
            message: Message to display

        Returns:
            List of text lines for the message
        """
        lines = []
        x = self.content_region.x
        y = self.content_region.y
        max_width = self.content_region.width

        # Wrap message text
        message_lines = self.wrap_text(message, self.headline_font, max_width)

        # Center the message vertically in content region
        total_height = len(message_lines) * (self.calculate_text_height(self.headline_font) + self.display.line_spacing)
        start_y = y + (self.content_region.height - total_height) // 2

        for i, line in enumerate(message_lines):
            line_y = start_y + i * (self.calculate_text_height(self.headline_font) + self.display.line_spacing)
            line_width = self.calculate_text_width(line, self.headline_font)
            line_x = x + (max_width - line_width) // 2  # Center horizontally

            lines.append(TextLine(
                text=line,
                x=line_x,
                y=line_y,
                font_size=self.display.font_size_headline,
                font=self.headline_font,
                color="black"
            ))

        logger.debug(f"Laid out empty message with {len(lines)} lines")
        return lines

    def layout_footer(self, update_time: datetime, article_count: int, source_count: int) -> List[TextLine]:
        """
        Layout footer content (update time and status)

        Args:
            update_time: Time of last update
            article_count: Number of articles displayed
            source_count: Number of sources used

        Returns:
            List of text lines for footer
        """
        lines = []
        x = self.footer_region.x
        y = self.footer_region.y

        if self.config.display_content.show_update_time:
            # Create footer text
            footer_parts = []
            footer_parts.append(f"Updated: {update_time.strftime('%H:%M')}")
            footer_parts.append(f"{article_count} articles")
            if source_count > 0:
                footer_parts.append(f"{source_count} sources")

            footer_text = " | ".join(footer_parts)

            # Center footer text
            footer_width = self.calculate_text_width(footer_text, self.meta_font)
            footer_x = self.footer_region.get_center()[0] - footer_width // 2

            lines.append(TextLine(
                text=footer_text,
                x=footer_x,
                y=y,
                font_size=self.display.font_size_meta,
                font=self.meta_font,
                color="black"
            ))

        logger.debug(f"Laid out footer with {len(lines)} lines")
        return lines

    def create_layout(self, articles: Optional[ArticleCollection],
                     current_time: datetime,
                     is_error: bool = False) -> List[TextLine]:
        """
        Create complete layout for the display

        Args:
            articles: Collection of articles to display (None for error)
            current_time: Current datetime
            is_error: Whether this is an error state

        Returns:
            Complete list of text lines for the display
        """
        all_lines = []

        # Header
        header_lines = self.layout_header(current_time)
        all_lines.extend(header_lines)

        # Content (articles or error message)
        if is_error or articles is None or articles.is_empty():
            message = self.config.display_content.error_message if is_error else self.config.display_content.empty_message
            content_lines = self.layout_empty_message(message)
        else:
            content_lines = self.layout_articles(articles)

        all_lines.extend(content_lines)

        # Footer
        article_count = len(articles.to_list()) if articles else 0
        source_count = len(articles.get_sources()) if articles else 0
        footer_lines = self.layout_footer(current_time, article_count, source_count)
        all_lines.extend(footer_lines)

        logger.debug(f"Created complete layout with {len(all_lines)} total lines")
        return all_lines

    def validate_layout(self, lines: List[TextLine]) -> bool:
        """
        Validate that layout fits within display bounds

        Args:
            lines: Text lines to validate

        Returns:
            True if layout is valid, False otherwise
        """
        for line in lines:
            # Check horizontal bounds
            text_width = self.calculate_text_width(line.text, line.font)
            if line.x < 0 or line.x + text_width > self.display.width:
                logger.warning(f"Text line exceeds horizontal bounds: '{line.text}' at x={line.x}, width={text_width}")
                return False

            # Check vertical bounds
            text_height = self.calculate_text_height(line.font)
            if line.y < 0 or line.y + text_height > self.display.height:
                logger.warning(f"Text line exceeds vertical bounds: '{line.text}' at y={line.y}, height={text_height}")
                return False

        logger.debug("Layout validation passed")
        return True