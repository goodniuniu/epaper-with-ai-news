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
        # Create blank image
        image = self.create_blank_image("1", background_color)
        draw = ImageDraw.Draw(image)

        # Validate layout before rendering
        if not self.layout_engine.validate_layout(lines):
            logger.warning("Layout validation failed, rendering anyway")

        # Render each text line
        for line in lines:
            try:
                # Use line-specific color if provided, otherwise use default
                color = line.color if line.color != "black" else text_color

                # Render text
                draw.text((line.x, line.y), line.text, font=line.font, fill=color)

                logger.debug(f"Rendered text: '{line.text[:30]}...' at ({line.x}, {line.y})")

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