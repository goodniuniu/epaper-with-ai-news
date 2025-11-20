#!/usr/bin/env python3
"""
E-paper Display Driver
Wraps and manages the existing e-paper display driver from the weather/poetry project
"""

import sys
import os
import logging
from pathlib import Path
from typing import Optional, Tuple
from PIL import Image

logger = logging.getLogger(__name__)

class EpaperDisplayError(Exception):
    """Custom exception for e-paper display errors"""
    pass

class EpaperDriver:
    """E-paper display driver wrapper"""

    def __init__(self, existing_project_path: str = "/home/admin/Github/epaper-with-raspberrypi"):
        """
        Initialize e-paper display driver

        Args:
            existing_project_path: Path to existing e-paper project
        """
        self.existing_project_path = Path(existing_project_path)
        self.epd = None
        self.is_initialized = False

        # Add existing project's e-paper library to Python path
        self._setup_library_path()

        logger.info(f"E-paper driver initialized with existing project: {existing_project_path}")

    def _setup_library_path(self):
        """Setup Python path for e-paper library"""
        # Add the existing project's e-paper library path
        epaper_lib_path = self.existing_project_path / "e-Paper" / "RaspberryPi_JetsonNano" / "python" / "lib"

        if epaper_lib_path.exists():
            sys.path.insert(0, str(epaper_lib_path))
            logger.debug(f"Added e-paper library path: {epaper_lib_path}")
        else:
            # Try alternative path from handover document
            alt_lib_path = Path("/home/admin/e-Paper/RaspberryPi_JetsonNano/python/lib")
            if alt_lib_path.exists():
                sys.path.insert(0, str(alt_lib_path))
                logger.debug(f"Added alternative e-paper library path: {alt_lib_path}")
            else:
                logger.warning(f"E-paper library not found at {epaper_lib_path} or {alt_lib_path}")

    def _check_hardware_conflicts(self) -> bool:
        """
        Check for potential hardware conflicts with existing services

        Returns:
            True if no conflicts detected, False if conflicts found
        """
        try:
            # Check if weather/poetry service is running
            import subprocess
            result = subprocess.run(
                ["systemctl", "is-active", "weather-poetry-display.service"],
                capture_output=True,
                text=True,
                timeout=5
            )

            if result.returncode == 0 and result.stdout.strip() == "active":
                logger.warning("Weather/poetry display service is currently active")
                logger.warning("Please stop it before running AI news display")
                return False

        except (subprocess.TimeoutExpired, subprocess.CalledProcessError, FileNotFoundError):
            # systemctl command failed, assume no conflict
            logger.debug("Could not check service status, assuming no conflict")

        try:
            # Check for GPIO usage
            result = subprocess.run(
                ["lsof", "/dev/gpiomem"],
                capture_output=True,
                text=True,
                timeout=5
            )

            if result.returncode == 0 and result.stdout.strip():
                logger.warning(f"GPIO device in use:\n{result.stdout}")
                # Note: This is a warning, not a failure, as our service might be the one using it

        except (subprocess.TimeoutExpired, subprocess.CalledProcessError, FileNotFoundError):
            logger.debug("Could not check GPIO usage")

        return True

    def init_display(self) -> bool:
        """
        Initialize the e-paper display using the working method from handover document

        Returns:
            True if initialization successful, False otherwise
        """
        try:
            # Check for hardware conflicts
            if not self._check_hardware_conflicts():
                raise EpaperDisplayError("Hardware conflicts detected")

            # Import e-paper driver module
            try:
                from waveshare_epd import epd3in52
                logger.debug("Successfully imported epd3in52 module")
            except ImportError as e:
                logger.error(f"Failed to import e-paper driver: {e}")
                raise EpaperDisplayError(f"Cannot import e-paper driver: {e}")

            # Initialize display using the working method from handover document
            self.epd = epd3in52.EPD()

            # Use the proven initialization sequence
            logger.info("Initializing e-paper display...")
            self.epd.init()

            # Key steps from handover document
            self.epd.display_NUM(self.epd.WHITE)  # Clear to white
            self.epd.lut_GC()  # Load lookup table
            self.epd.refresh()  # Refresh display

            self.is_initialized = True
            logger.info("E-paper display initialized successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to initialize e-paper display: {e}")
            self.is_initialized = False
            return False

    def display_image(self, image: Image.Image) -> bool:
        """
        Display an image on the e-paper display

        Args:
            image: PIL image to display

        Returns:
            True if display successful, False otherwise
        """
        # Auto-initialize if needed (since we release GPIO after each display)
        if not self.is_initialized or self.epd is None:
            logger.debug("Auto-initializing display for image display...")
            if not self.init_display():
                logger.error("Failed to auto-initialize display")
                return False

        try:
            # Validate image dimensions
            if image.size != (240, 360):  # Expected dimensions from handover document
                logger.warning(f"Image size {image.size} differs from expected (240, 360)")
                # Resize image to match display dimensions
                image = image.resize((240, 360), Image.Resampling.LANCZOS)
                logger.info("Resized image to match display dimensions")

            # Ensure image is in correct mode for white background with black text
            if image.mode != "1":
                logger.debug(f"Converting image from {image.mode} to 1-bit mode (white background, black text)")

                # For white background with black text, we need to ensure proper color mapping
                # In 1-bit mode: 0=black, 1=white (255 in PIL). We want white background with black text.

                if image.mode == "RGB":
                    # Ensure pure white background and black text before conversion
                    # Convert to grayscale first
                    gray_image = image.convert("L")
                    # Then to 1-bit with white=255, black=0
                    image = gray_image.convert("1", dither=Image.NONE)
                elif image.mode == "L":
                    # Direct conversion from grayscale
                    image = image.convert("1", dither=Image.NONE)
                else:
                    # Handle other modes by converting to RGB first
                    rgb_image = image.convert("RGB")
                    gray_image = rgb_image.convert("L")
                    image = gray_image.convert("1", dither=Image.NONE)

            # Display the image using the working method
            logger.info("Displaying image on e-paper...")

            # Use the display method that works (from handover document)
            # Try clearing to BLACK to see if that gives us white background effect
            # This is experimental - some e-paper displays have inverted color mapping
            self.epd.display_NUM(self.epd.BLACK)  # Try clearing to black
            self.epd.lut_GC()  # Load lookup table

            # Display the image using the working method from existing project
            self.epd.display(self.epd.getbuffer(image))
            self.epd.refresh()

            logger.info("Image displayed successfully")

            # Auto-release GPIO after display to allow other processes to use the display
            logger.debug("Auto-releasing GPIO after display...")
            self.epd.sleep()
            self.is_initialized = False  # Mark as not initialized since GPIO are released

            return True

        except Exception as e:
            logger.error(f"Failed to display image: {e}")
            return False

    def clear_display(self) -> bool:
        """
        Clear the e-paper display

        Returns:
            True if clear successful, False otherwise
        """
        if not self.is_initialized or self.epd is None:
            logger.error("E-paper display not initialized")
            return False

        try:
            logger.info("Clearing e-paper display...")

            # Clear to white using the working method
            self.epd.display_NUM(self.epd.WHITE)
            self.epd.lut_GC()
            self.epd.refresh()

            logger.info("Display cleared successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to clear display: {e}")
            return False

    def sleep(self) -> bool:
        """
        Put the e-paper display to sleep

        Returns:
            True if sleep successful, False otherwise
        """
        if not self.is_initialized or self.epd is None:
            logger.error("E-paper display not initialized")
            return False

        try:
            logger.info("Putting e-paper display to sleep...")
            self.epd.sleep()
            logger.info("Display asleep")
            return True

        except Exception as e:
            logger.error(f"Failed to put display to sleep: {e}")
            return False

    def wake_up(self) -> bool:
        """
        Wake up the e-paper display from sleep

        Returns:
            True if wakeup successful, False otherwise
        """
        if not self.is_initialized or self.epd is None:
            logger.error("E-paper display not initialized")
            return False

        try:
            logger.info("Waking up e-paper display...")
            self.epd.init()
            self.epd.lut_GC()
            logger.info("Display awake")
            return True

        except Exception as e:
            logger.error(f"Failed to wake up display: {e}")
            return False

    def get_display_info(self) -> dict:
        """
        Get information about the display

        Returns:
            Dictionary with display information
        """
        info = {
            'initialized': self.is_initialized,
            'type': 'Waveshare 3.52-inch e-paper',
            'resolution': (240, 360),
            'mode': '1-bit black and white',
            'library_path': str(self.existing_project_path)
        }

        if self.epd:
            try:
                # Get additional info if available
                info['epd_object'] = str(type(self.epd))
            except:
                pass

        return info

    def cleanup(self):
        """Cleanup resources and put display to sleep"""
        try:
            if self.is_initialized and self.epd:
                logger.info("Cleaning up e-paper display...")
                self.sleep()
                self.is_initialized = False
                logger.info("E-paper display cleanup completed")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")

    def __enter__(self):
        """Context manager entry"""
        self.init_display()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.cleanup()

class EpaperManager:
    """High-level manager for e-paper display operations"""

    def __init__(self, existing_project_path: str = "/home/admin/Github/epaper-with-raspberrypi"):
        """
        Initialize e-paper manager

        Args:
            existing_project_path: Path to existing e-paper project
        """
        self.driver = EpaperDriver(existing_project_path)
        self.last_image: Optional[Image.Image] = None

    def show_image(self, image: Image.Image, save_debug: bool = False) -> bool:
        """
        Show an image on the display

        Args:
            image: PIL image to display
            save_debug: Whether to save debug image

        Returns:
            True if display successful, False otherwise
        """
        try:
            # Initialize display if needed
            if not self.driver.is_initialized:
                if not self.driver.init_display():
                    return False

            # Save debug image if requested
            if save_debug:
                try:
                    from render import ImageRenderer
                    renderer = ImageRenderer(None)  # Config not needed for debug save
                    renderer.save_debug_image(image, "ai_news_display.png")
                except Exception as e:
                    logger.warning(f"Failed to save debug image: {e}")

            # Display the image
            success = self.driver.display_image(image)
            if success:
                self.last_image = image

            return success

        except Exception as e:
            logger.error(f"Failed to show image: {e}")
            return False

    def show_error_message(self, error_text: str, save_debug: bool = False) -> bool:
        """
        Show an error message on the display

        Args:
            error_text: Error message to display
            save_debug: Whether to save debug image

        Returns:
            True if display successful, False otherwise
        """
        try:
            # Create simple error image
            image = Image.new('1', (240, 360), 'white')
            from PIL import ImageDraw, ImageFont

            draw = ImageDraw.Draw(image)

            # Draw border
            draw.rectangle([(2, 2), (237, 357)], outline='black', width=2)

            # Draw error text
            try:
                font = ImageFont.load_default()
            except:
                font = None

            # Split error text into lines
            words = error_text.split()
            lines = []
            current_line = []
            for word in words:
                current_line.append(word)
                test_text = ' '.join(current_line)
                if font:
                    text_width = font.getlength(test_text)
                else:
                    text_width = len(test_text) * 6  # Approximate

                if text_width > 200:  # Leave margin
                    if len(current_line) > 1:
                        current_line.pop()  # Remove the word that made it too long
                        lines.append(' '.join(current_line))
                        current_line = [word]
                    else:
                        lines.append(test_text)
                        current_line = []

            if current_line:
                lines.append(' '.join(current_line))

            # Draw text centered
            y = 100
            for line in lines[:10]:  # Limit to 10 lines
                if font:
                    text_width = font.getlength(line)
                    x = (240 - text_width) // 2
                else:
                    x = 60  # Approximate centering

                draw.text((x, y), line, fill='black', font=font)
                y += 20

            # Add "ERROR" at top
            if font:
                error_width = font.getlength("ERROR")
                error_x = (240 - error_width) // 2
            else:
                error_x = 100

            draw.text((error_x, 50), "ERROR", fill='black', font=font)

            # Display the error image
            return self.show_image(image, save_debug)

        except Exception as e:
            logger.error(f"Failed to show error message: {e}")
            return False

    def clear(self) -> bool:
        """Clear the display"""
        try:
            return self.driver.clear_display()
        except Exception as e:
            logger.error(f"Failed to clear display: {e}")
            return False

    def get_status(self) -> dict:
        """Get display status"""
        return self.driver.get_display_info()

    def cleanup(self):
        """Cleanup resources"""
        self.driver.cleanup()