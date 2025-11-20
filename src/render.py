#!/usr/bin/env python3
"""
PIL Image Rendering System
Handles rendering of text layouts to PIL images for e-paper display
"""

import logging
from datetime import datetime
from typing import List, Optional, Tuple
from PIL import Image, ImageDraw, ImageFont

from layout import LayoutEngine, TextLine
from config import Config
from content_summarizer import ArticleSummary

logger = logging.getLogger(__name__)

class ImageRenderer:
    """Renders text layouts to PIL images for e-paper display"""

    def __init__(self, config: Config):
        """
        Initialize image renderer

        Args:
            config: Application configuration
        """
        self.config = config
        self.display = config.display

        # Initialize layout engine
        self.layout_engine = LayoutEngine(config)

        logger.info(f"Image renderer initialized for {self.display.width}x{self.display.height} display")

    def create_blank_image(self, mode: str = "1", background_color: str = "white") -> Image.Image:
        """
        Create a blank image with specified dimensions

        Args:
            mode: Image mode ("1" for 1-bit black and white)
            background_color: Background color of the image

        Returns:
            Blank PIL image
        """
        image = Image.new(mode, (self.display.width, self.display.height), background_color)
        logger.debug(f"Created blank {mode} image with {background_color} background")
        return image

    def render_text_to_image(self, lines: List[TextLine],
                           background_color: str = "white",
                           text_color: str = "black") -> Image.Image:
        """
        Render text lines to PIL image

        Args:
            lines: List of text lines to render
            background_color: Background color
            text_color: Default text color (can be overridden per line)

        Returns:
            PIL image with rendered text
        """
        # Swap colors: We want white background with black text
        # But if display shows opposite, we swap here
        actual_background = "black"  # Black background for display
        actual_text_color = "white"   # White text for display

        # Create blank image in RGB mode first for better color control
        image = Image.new("RGB", (self.display.width, self.display.height), actual_background)
        draw = ImageDraw.Draw(image)

        # Validate layout before rendering
        if not self.layout_engine.validate_layout(lines):
            logger.warning("Layout validation failed, rendering anyway")

        # Render each text line
        for line in lines:
            try:
                # Use line-specific color if provided, otherwise use swapped default
                if line.color != "black":
                    # For special colors, keep them as is
                    color = line.color
                else:
                    # Use swapped text color
                    color = actual_text_color

                # Render text
                draw.text((line.x, line.y), line.text, font=line.font, fill=color)

                logger.debug(f"Rendered text: '{line.text[:30]}...' at ({line.x}, {line.y}) with color {color}")

            except Exception as e:
                logger.error(f"Error rendering text line '{line.text}': {e}")
                continue

        logger.info(f"Rendered {len(lines)} text lines to {self.display.width}x{self.display.height} image")
        return image

    def render_articles(self, articles, current_time: datetime,
                       background_color: str = "white",
                       text_color: str = "black") -> Image.Image:
        """
        Render articles to PIL image

        Args:
            articles: Collection of articles to render
            current_time: Current datetime
            background_color: Background color
            text_color: Text color

        Returns:
            PIL image with rendered articles
        """
        logger.info(f"Rendering {len(articles.to_list()) if articles else 0} articles")

        # Create layout
        lines = self.layout_engine.create_layout(
            articles=articles,
            current_time=current_time,
            is_error=False
        )

        # Render layout to image
        image = self.render_text_to_image(lines, background_color, text_color)

        return image

    def render_error_message(self, error_message: str, current_time: datetime,
                           background_color: str = "white",
                           text_color: str = "black") -> Image.Image:
        """
        Render error message to PIL image

        Args:
            error_message: Error message to display
            current_time: Current datetime
            background_color: Background color
            text_color: Text color

        Returns:
            PIL image with rendered error message
        """
        logger.info(f"Rendering error message: '{error_message}'")

        # Create layout with error state
        lines = self.layout_engine.create_layout(
            articles=None,
            current_time=current_time,
            is_error=True
        )

        # Update the empty message line with actual error message
        for line in lines:
            if line.text == self.config.display_content.error_message:
                # Split error message into lines that fit
                max_width = self.layout_engine.content_region.width
                error_lines = self.layout_engine.wrap_text(
                    error_message,
                    self.layout_engine.headline_font,
                    max_width
                )

                if error_lines:
                    line.text = error_lines[0]
                    # Add additional lines if needed
                    additional_lines = []
                    for i, error_line in enumerate(error_lines[1:], 1):
                        new_line = TextLine(
                            text=error_line,
                            x=line.x,
                            y=line.y + i * (self.layout_engine.calculate_text_height(line.font) + self.display.line_spacing),
                            font_size=line.font_size,
                            font=line.font,
                            color=line.color
                        )
                        additional_lines.append(new_line)

                    # Insert additional lines after the current line
                    line_index = lines.index(line)
                    for i, new_line in enumerate(additional_lines):
                        lines.insert(line_index + i + 1, new_line)

                break

        # Render layout to image
        image = self.render_text_to_image(lines, background_color, text_color)

        return image

    def render_summaries(self, summaries: List[ArticleSummary], current_time: datetime,
                         background_color: str = "white",
                         text_color: str = "black") -> Image.Image:
        """
        Render AI-summarized articles to PIL image

        Args:
            summaries: List of article summaries to render
            current_time: Current datetime
            background_color: Background color
            text_color: Text color

        Returns:
            PIL image with rendered article summaries
        """
        logger.info(f"Rendering {len(summaries)} article summaries")

        # Check if single article mode is enabled
        if hasattr(self.config, 'content_processing') and self.config.content_processing.single_article_mode:
            # Render single article detailed view
            lines = self._create_single_article_layout(summaries, current_time, text_color)
        else:
            # Render multiple articles
            lines = self._create_summary_layout(summaries, current_time, text_color)

        # Render layout to image
        image = self.render_text_to_image(lines, background_color, text_color)

        return image

    def _create_single_article_layout(self, summaries: List[ArticleSummary], current_time: datetime, text_color: str = "black") -> List[TextLine]:
        """
        Create detailed layout for a single article summary with improved readability

        Args:
            summaries: List of article summaries (first one will be displayed)
            current_time: Current datetime
            text_color: Text color

        Returns:
            List of TextLine objects
        """
        lines = []

        if not summaries:
            return lines

        summary = summaries[0]  # Use only the first summary
        article = summary.original_article
        import re

        # Start with top margin for better spacing
        current_y = 8

        # Compact title with emoji icons
        title_parts = []
        if self.config.display_content.show_date:
            title_parts.append(current_time.strftime("%m-%d"))
        if self.config.display_content.show_time:
            title_parts.append(current_time.strftime("%H:%M"))

        title = f"📰 AI新闻 {' | '.join(title_parts)}" if title_parts else "📰 AI新闻"

        # Use smaller font for title to save space
        title_lines = self.layout_engine.wrap_text(
            title,
            self.layout_engine.headline_font,  # Use headline font instead of large
            self.layout_engine.content_region.width
        )

        for title_line in title_lines:
            lines.append(TextLine(
                text=title_line,
                x=0,
                y=current_y,
                font_size=self.display.font_size_headline,
                font=self.layout_engine.headline_font,
                color="black"
            ))
            current_y += self.layout_engine.calculate_text_height(self.layout_engine.headline_font) + 3

        # Separator line
        current_y += 2
        lines.append(TextLine(
            text="─" * 25,
            x=0,
            y=current_y,
            font_size=self.display.font_size_meta,
            font=self.layout_engine.meta_font,
            color="black"
        ))
        current_y += self.layout_engine.calculate_text_height(self.layout_engine.meta_font) + 6

        # Article source and date with icons
        source_info = f"📍 {article.source}"
        if hasattr(article, 'published_at') and article.published_at:
            source_info += f" | 🕐 {article.published_at.strftime('%m-%d %H:%M')}"

        lines.append(TextLine(
            text=source_info,
            x=0,
            y=current_y,
            font_size=self.display.font_size_meta,
            font=self.layout_engine.meta_font,
            color="black"
        ))
        current_y += self.layout_engine.calculate_text_height(self.layout_engine.meta_font) + 8

        # Article title with improved wrapping and spacing
        title_lines = self.layout_engine.wrap_text(
            article.title,
            self.layout_engine.headline_font,  # Use headline font for article title
            self.layout_engine.content_region.width
        )

        for title_line in title_lines:
            if current_y + self.layout_engine.calculate_text_height(self.layout_engine.headline_font) > 320:  # Leave margin
                break

            lines.append(TextLine(
                text=title_line,
                x=0,
                y=current_y,
                font_size=self.display.font_size_headline,
                font=self.layout_engine.headline_font,
                color="black"
            ))
            current_y += self.layout_engine.calculate_text_height(self.layout_engine.headline_font) + 4  # More spacing

        # Another separator
        current_y += 4
        lines.append(TextLine(
            text="─" * 20,
            x=0,
            y=current_y,
            font_size=self.display.font_size_meta,
            font=self.layout_engine.meta_font,
            color="black"
        ))
        current_y += self.layout_engine.calculate_text_height(self.layout_engine.meta_font) + 8

        # Summary section with better label
        lines.append(TextLine(
            text="📝 内容概要",
            x=0,
            y=current_y,
            font_size=self.display.font_size_headline,
            font=self.layout_engine.headline_font,
            color="black"
        ))
        current_y += self.layout_engine.calculate_text_height(self.layout_engine.headline_font) + 6

        # Summary content with improved formatting
        if summary.summary:
            summary_text = summary.summary
            # Remove HTML tags if present
            summary_text = re.sub(r'<[^>]+>', '', summary_text)

            # Clean up extra whitespace
            summary_text = re.sub(r'\s+', ' ', summary_text).strip()

            # Get appropriate length
            max_chars = self.config.content_processing.summary_length if hasattr(self.config, 'content_processing') else 400

            if len(summary_text) > max_chars:
                summary_text = summary_text[:max_chars-3] + "..."

            # Smart wrapping with better spacing
            summary_lines = self.layout_engine.wrap_text(
                summary_text,
                self.layout_engine.summary_font,  # Use summary font for better readability
                self.layout_engine.content_region.width - 4  # Small margin
            )

            for summary_line in summary_lines:
                if current_y + self.layout_engine.calculate_text_height(self.layout_engine.summary_font) > 310:  # Leave margin
                    break

                lines.append(TextLine(
                    text=summary_line,
                    x=4,  # Small indentation
                    y=current_y,
                    font_size=self.display.font_size_summary,
                    font=self.layout_engine.summary_font,
                    color="black"
                ))
                current_y += self.layout_engine.calculate_text_height(self.layout_engine.summary_font) + 5  # Good line spacing

        # Key points section (only if we have space)
        if summary.key_points and current_y < 260:
            current_y += 8
            lines.append(TextLine(
                text="🔑 关键要点",
                x=0,
                y=current_y,
                font_size=self.display.font_size_headline,
                font=self.layout_engine.headline_font,
                color="black"
            ))
            current_y += self.layout_engine.calculate_text_height(self.layout_engine.headline_font) + 6

            # Show up to 2 key points with better formatting
            for i, point in enumerate(summary.key_points[:2]):
                if current_y + self.layout_engine.calculate_text_height(self.layout_engine.key_points_font) > 310:
                    break

                # Clean the point text
                point_text = str(point).strip()
                point_text = re.sub(r'<[^>]+>', '', point_text)
                point_text = re.sub(r'\s+', ' ', point_text)  # Clean whitespace

                # Truncate if too long
                if len(point_text) > 80:
                    point_text = point_text[:77] + "..."

                # Better bullet point with proper spacing
                lines.append(TextLine(
                    text=f"• {point_text}",
                    x=12,  # More indentation
                    y=current_y,
                    font_size=self.display.font_size_key_points,
                    font=self.layout_engine.key_points_font,
                    color="black"
                ))
                current_y += self.layout_engine.calculate_text_height(self.layout_engine.key_points_font) + 4

        # Page indicator at bottom
        if hasattr(self, '_page_info') and self._page_info and current_y < 330:
            lines.append(TextLine(
                text=self._page_info,
                x=0,
                y=340,
                font_size=self.display.font_size_meta,
                font=self.layout_engine.meta_font,
                color="black"
            ))

        return lines

    def _create_summary_layout(self, summaries: List[ArticleSummary], current_time: datetime, text_color: str = "black") -> List[TextLine]:
        """
        Create text layout from article summaries

        Args:
            summaries: List of article summaries
            current_time: Current datetime

        Returns:
            List of TextLine objects
        """
        lines = []

        # Title section
        title = self.config.display_content.title_text
        if self.config.display_content.show_date:
            date_str = current_time.strftime("%m-%d")
            title += f" ({date_str})"
        if self.config.display_content.show_time:
            time_str = current_time.strftime("%H:%M")
            title += f" {time_str}"

        title_lines = self.layout_engine.wrap_text(
            title,
            self.layout_engine.title_font,
            self.layout_engine.content_region.width
        )

        title_y = self.layout_engine.header_region.y
        for title_line in title_lines:
            lines.append(TextLine(
                text=title_line,
                x=self.layout_engine.header_region.x,
                y=title_y,
                font_size=self.display.font_size_title,
                font=self.layout_engine.title_font,
                color="black"
            ))
            title_y += self.layout_engine.calculate_text_height(self.layout_engine.title_font) + 2

        # Article summaries section
        current_y = self.layout_engine.content_region.y
        article_number = 1

        for summary in summaries:
            if current_y + 100 > self.layout_engine.content_region.y + self.layout_engine.content_region.height:
                logger.debug(f"Reached content height limit after article {article_number - 1}")
                break

            article = summary.original_article

            # Article title
            title_text = f"{article_number}. {article.title}"
            title_lines = self.layout_engine.wrap_text(
                title_text,
                self.layout_engine.headline_font,
                self.layout_engine.content_region.width
            )

            # Render title lines
            for title_line in title_lines:
                if current_y + self.layout_engine.calculate_text_height(self.layout_engine.headline_font) > self.layout_engine.content_region.y + self.layout_engine.content_region.height:
                    break

                lines.append(TextLine(
                    text=title_line,
                    x=self.layout_engine.content_region.x,
                    y=current_y,
                    font_size=self.display.font_size_headline,
                    font=self.layout_engine.headline_font,
                    color=text_color
                ))
                current_y += self.layout_engine.calculate_text_height(self.layout_engine.headline_font) + self.display.line_spacing

            # Article summary
            summary_text = summary.summary
            if summary_text:
                # Add prefix to indicate it's a summary
                summary_text = f"▸ {summary_text}"
                summary_lines = self.layout_engine.wrap_text(
                    summary_text,
                    self.layout_engine.summary_font,
                    self.layout_engine.content_region.width - 10  # Indent
                )

                for summary_line in summary_lines:
                    if current_y + self.layout_engine.calculate_text_height(self.layout_engine.summary_font) > self.layout_engine.content_region.y + self.layout_engine.content_region.height:
                        break

                    lines.append(TextLine(
                        text=summary_line,
                        x=self.layout_engine.content_region.x + 10,  # Indent
                        y=current_y,
                        font_size=self.display.font_size_summary,
                        font=self.layout_engine.summary_font,
                        color=text_color
                    ))
                    current_y += self.layout_engine.calculate_text_height(self.layout_engine.summary_font) + self.display.line_spacing

            # Key points
            if summary.key_points:
                for point in summary.key_points[:2]:  # Max 2 key points
                    if current_y + self.layout_engine.calculate_text_height(self.layout_engine.key_points_font) > self.layout_engine.content_region.y + self.layout_engine.content_region.height:
                        break

                    point_text = f"• {point}"
                    if len(point_text) > 80:  # Truncate long points
                        point_text = point_text[:77] + "..."

                    lines.append(TextLine(
                        text=point_text,
                        x=self.layout_engine.content_region.x + 15,  # More indent
                        y=current_y,
                        font_size=self.display.font_size_key_points,
                        font=self.layout_engine.key_points_font,
                        color=text_color
                    ))
                    current_y += self.layout_engine.calculate_text_height(self.layout_engine.key_points_font) + self.display.line_spacing

            # Source and date
            if self.config.display_content.show_source:
                source_text = f"— {article.source}"
                if hasattr(article, 'published_at') and article.published_at:
                    source_text += f" • {article.published_at.strftime('%m-%d %H:%M')}"

                lines.append(TextLine(
                    text=source_text,
                    x=self.layout_engine.content_region.x + 5,
                    y=current_y,
                    font_size=self.display.font_size_meta - 1,  # Smaller font
                    font=self.layout_engine.meta_font,
                    color=text_color
                ))
                current_y += self.layout_engine.calculate_text_height(self.layout_engine.meta_font) + self.display.line_spacing + 3

            current_y += 8  # Extra space between articles
            article_number += 1

        # Footer section
        if self.config.display_content.show_update_time:
            footer_text = f"Updated: {current_time.strftime('%H:%M')} | AI Summary"
        else:
            footer_text = "AI News Summary"

        footer_lines = self.layout_engine.wrap_text(
            footer_text,
            self.layout_engine.meta_font,
            self.layout_engine.footer_region.width
        )

        footer_y = self.layout_engine.footer_region.y
        for footer_line in footer_lines:
            lines.append(TextLine(
                text=footer_line,
                x=self.layout_engine.footer_region.x,
                y=footer_y,
                font_size=self.display.font_size_meta,
                font=self.layout_engine.meta_font,
                color=text_color
            ))
            footer_y += self.layout_engine.calculate_text_height(self.layout_engine.meta_font)

        return lines

    def render_empty_state(self, current_time: datetime,
                         background_color: str = "white",
                         text_color: str = "black") -> Image.Image:
        """
        Render empty state (no articles) to PIL image

        Args:
            current_time: Current datetime
            background_color: Background color
            text_color: Text color

        Returns:
            PIL image with rendered empty state
        """
        logger.info("Rendering empty state")

        # Create layout with empty articles
        lines = self.layout_engine.create_layout(
            articles=None,
            current_time=current_time,
            is_error=False
        )

        # Render layout to image
        image = self.render_text_to_image(lines, background_color, text_color)

        return image

    def save_debug_image(self, image: Image.Image, filename: str) -> bool:
        """
        Save image to file for debugging purposes

        Args:
            image: PIL image to save
            filename: Filename to save to

        Returns:
            True if save was successful, False otherwise
        """
        try:
            # Create debug directory if it doesn't exist
            import os
            debug_dir = "debug_images"
            os.makedirs(debug_dir, exist_ok=True)

            # Save image with timestamp
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = os.path.join(debug_dir, f"{timestamp}_{filename}")

            image.save(filepath, "PNG")
            logger.info(f"Saved debug image: {filepath}")
            return True

        except Exception as e:
            logger.error(f"Failed to save debug image '{filename}': {e}")
            return False

    def create_test_image(self, test_text: str = "TEST") -> Image.Image:
        """
        Create a test image for display validation

        Args:
            test_text: Text to display on test image

        Returns:
            PIL test image
        """
        logger.info(f"Creating test image with text: '{test_text}'")

        # Create blank image
        image = self.create_blank_image("1", "white")
        draw = ImageDraw.Draw(image)

        # Draw border
        border_rect = [(2, 2), (self.display.width - 3, self.display.height - 3)]
        draw.rectangle(border_rect, outline="black", width=1)

        # Draw test text in center
        font = self.layout_engine.title_font
        text_width = self.layout_engine.calculate_text_width(test_text, font)
        text_height = self.layout_engine.calculate_text_height(font)

        center_x = (self.display.width - text_width) // 2
        center_y = (self.display.height - text_height) // 2

        draw.text((center_x, center_y), test_text, font=font, fill="black")

        # Add timestamp
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        timestamp_font = self.layout_engine.meta_font
        timestamp_width = self.layout_engine.calculate_text_width(timestamp, timestamp_font)
        timestamp_x = (self.display.width - timestamp_width) // 2
        timestamp_y = self.display.height - 30

        draw.text((timestamp_x, timestamp_y), timestamp, font=timestamp_font, fill="black")

        return image

    def invert_colors(self, image: Image.Image) -> Image.Image:
        """
        Invert colors of image (for alternative display modes)

        Args:
            image: PIL image to invert

        Returns:
            Inverted PIL image
        """
        if image.mode == "1":
            # For 1-bit images, invert using ImageOps.invert
            from PIL import ImageOps
            return ImageOps.invert(image)
        else:
            # For other modes, use point operation
            return image.point(lambda x: 255 - x)

    def get_image_info(self, image: Image.Image) -> dict:
        """
        Get information about the image

        Args:
            image: PIL image

        Returns:
            Dictionary with image information
        """
        return {
            'size': image.size,
            'mode': image.mode,
            'format': image.format,
            'width': image.width,
            'height': image.height
        }

    def optimize_image_for_epaper(self, image: Image.Image) -> Image.Image:
        """
        Optimize image for e-paper display

        Args:
            image: PIL image to optimize

        Returns:
            Optimized PIL image
        """
        # Ensure image is in correct mode for e-paper
        if image.mode != "1":
            logger.debug(f"Converting image from {image.mode} to 1-bit mode")
            # Convert to grayscale first, then to 1-bit
            if image.mode != "L":
                image = image.convert("L")
            # Use dithering for better quality
            image = image.convert("1", dither=Image.Dither.FLOYDSTEINBERG)

        logger.debug("Image optimized for e-paper display")
        return image