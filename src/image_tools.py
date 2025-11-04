"""
Image manipulation tools using PIL
"""
from PIL import Image, ImageOps, ImageEnhance


class ImageTools:
    """Static helper functions performing PIL-based edits returning new PIL Images."""
    
    @staticmethod
    def invert(im):
        # Invert colors and return RGB image
        return ImageOps.invert(im.convert("RGB"))

    @staticmethod
    def to_grayscale(im):
        # Convert to grayscale then back to RGB to keep display code simple
        return ImageOps.grayscale(im).convert("RGB")

    @staticmethod
    def brightness(im, factor):
        # Adjust brightness by factor (1.0 = no change)
        return ImageEnhance.Brightness(im).enhance(factor).convert("RGB")

    @staticmethod
    def contrast(im, factor):
        # Adjust contrast by factor (1.0 = no change)
        return ImageEnhance.Contrast(im).enhance(factor).convert("RGB")

    @staticmethod
    def photo_filter(im, color=(255, 165, 0), density=0.2):
        # Blend the image with a solid color overlay for a 'photo filter' effect
        overlay = Image.new("RGB", im.size, color)
        return Image.blend(im.convert("RGB"), overlay, alpha=density)

    @staticmethod
    def rotate(im, degrees):
        # Rotate image by degrees; expand=True keeps the full image visible
        return im.rotate(degrees, expand=True)

    @staticmethod
    def flip_horizontal(im):
        return ImageOps.mirror(im)

    @staticmethod
    def flip_vertical(im):
        return ImageOps.flip(im)

    @staticmethod
    def extract_red_channel(im):
        """Extract red channel from image."""
        rgb_im = im.convert("RGB")
        width, height = rgb_im.size
        pixels = list(rgb_im.getdata())
        
        # Create new image with only red channel values
        red_pixels = []
        for r, g, b in pixels:
            red_pixels.append((r, 0, 0))
        
        red_image = Image.new("RGB", (width, height))
        red_image.putdata(red_pixels)
        return red_image

    @staticmethod
    def extract_green_channel(im):
        """Extract green channel from image."""
        rgb_im = im.convert("RGB")
        width, height = rgb_im.size
        pixels = list(rgb_im.getdata())
        
        # Create new image with only green channel values
        green_pixels = []
        for r, g, b in pixels:
            green_pixels.append((0, g, 0))
        
        green_image = Image.new("RGB", (width, height))
        green_image.putdata(green_pixels)
        return green_image

    @staticmethod
    def extract_blue_channel(im):
        """Extract blue channel from image."""
        rgb_im = im.convert("RGB")
        width, height = rgb_im.size
        pixels = list(rgb_im.getdata())
        
        # Create new image with only blue channel values
        blue_pixels = []
        for r, g, b in pixels:
            blue_pixels.append((0, 0, b))
        
        blue_image = Image.new("RGB", (width, height))
        blue_image.putdata(blue_pixels)
        return blue_image

    @staticmethod
    def calculate_histogram(im, channel='R'):
        """
        Calculate histogram for a specific channel.
        
        Args:
            im: PIL Image
            channel: 'R', 'G', or 'B' for red, green, blue channels
        
        Returns:
            List of 256 integers representing pixel counts for each intensity level
        """
        rgb_im = im.convert("RGB")
        pixels = list(rgb_im.getdata())
        
        # Initialize histogram with 256 bins (0-255)
        histogram = [0] * 256
        
        # Count pixels for each intensity level
        channel_idx = {'R': 0, 'G': 1, 'B': 2}[channel]
        for pixel in pixels:
            intensity = pixel[channel_idx]
            histogram[intensity] += 1
        
        return histogram

    @staticmethod
    def grayscale_transform(im):
        """
        Apply grayscale transformation using formula: s = (R + G + B) / 3
        
        Args:
            im: PIL Image
        
        Returns:
            Grayscale PIL Image (in RGB mode for consistency)
        """
        rgb_im = im.convert("RGB")
        width, height = rgb_im.size
        pixels = list(rgb_im.getdata())
        
        # Apply grayscale formula: s = (R + G + B) / 3
        gray_pixels = []
        for r, g, b in pixels:
            gray_value = int((r + g + b) / 3)
            gray_pixels.append((gray_value, gray_value, gray_value))
        
        gray_image = Image.new("RGB", (width, height))
        gray_image.putdata(gray_pixels)
        return gray_image

    @staticmethod
    def calculate_grayscale_histogram(im):
        """
        Calculate histogram for grayscale image.
        
        Args:
            im: PIL Image (grayscale or RGB)
        
        Returns:
            List of 256 integers representing pixel counts for each intensity level
        """
        rgb_im = im.convert("RGB")
        pixels = list(rgb_im.getdata())
        
        # Initialize histogram with 256 bins (0-255)
        histogram = [0] * 256
        
        # For grayscale images, R=G=B, so we just use R channel
        for r, g, b in pixels:
            histogram[r] += 1
        
        return histogram
