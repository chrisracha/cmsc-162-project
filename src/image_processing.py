from PIL import Image
import numpy as np
import matplotlib.pyplot as plt

class ImageProcessing:
    # ========== SPATIAL DOMAIN FILTERS ==========
    
    @staticmethod
    def apply_convolution(image, kernel):
        """
        Apply a convolution kernel
        
        Args:
            image: PIL Image
            kernel: 2D list/array representing the convolution kernel
        
        Returns:
            New PIL Image with convolution applied
        """
        img = image.convert('RGB')
        width, height = img.size
        
        # Convert to numpy array [height, width, 3]
        img_array = np.array(img, dtype=np.float32)
        
        # Convert kernel to numpy array
        kernel = np.array(kernel, dtype=np.float32)
        kernel_height, kernel_width = kernel.shape
        k_center_y = kernel_height // 2
        k_center_x = kernel_width // 2
        
        # Pad image to handle boundaries (replicate edge pixels)
        padded = np.pad(img_array, 
                       ((k_center_y, k_center_y), (k_center_x, k_center_x), (0, 0)), 
                       mode='edge')
        
        # Initialize result array
        result = np.zeros_like(img_array)
        
        # Apply convolution for each channel
        for ky in range(kernel_height):
            for kx in range(kernel_width):
                # Extract the shifted image region
                shifted = padded[ky:ky+height, kx:kx+width, :]
                # Multiply by kernel weight and accumulate
                result += shifted * kernel[ky, kx]
        
        # Clamp to valid range [0, 255]
        result = np.clip(result, 0, 255).astype(np.uint8)
        
        # Convert back to PIL Image
        return Image.fromarray(result, 'RGB')
    
    @staticmethod
    def averaging_filter(image, kernel_size=3):
        """
        Apply averaging (mean) filter for smoothing.
        
        This is a low-pass filter that reduces noise by averaging pixel values
        in a neighborhood.
        
        Args:
            image: PIL Image
            kernel_size: Size of the averaging kernel (e.g., 3 for 3x3, 5 for 5x5)
        
        Returns:
            Smoothed PIL Image
        """
        # Create averaging kernel - all weights equal and sum to 1
        weight = 1.0 / (kernel_size * kernel_size)
        kernel = np.full((kernel_size, kernel_size), weight, dtype=np.float32)
        
        return ImageProcessing.apply_convolution(image, kernel)
    
    @staticmethod
    def median_filter(image, kernel_size=3):
        """
        Apply median filter for noise reduction.
        
        The median filter is particularly effective at removing salt-and-pepper noise
        while preserving edges.
        
        Args:
            image: PIL Image
            kernel_size: Size of the median filter window (e.g., 3 for 3x3)
        
        Returns:
            Filtered PIL Image
        """
        img = image.convert('RGB')
        width, height = img.size
        
        # Convert to numpy array [height, width, 3]
        img_array = np.array(img, dtype=np.uint8)
        
        # Pad image to handle boundaries (replicate edge pixels)
        half_size = kernel_size // 2
        padded = np.pad(img_array, 
                       ((half_size, half_size), (half_size, half_size), (0, 0)), 
                       mode='edge')
        
        # Initialize result array
        result = np.zeros_like(img_array)
        
        # Apply median filter - collect neighborhoods and compute median
        for y in range(height):
            for x in range(width):
                # Extract neighborhood for all channels at once
                neighborhood = padded[y:y+kernel_size, x:x+kernel_size, :]
                
                # Compute median for each channel
                # Reshape to (kernel_size*kernel_size, 3) and take median along axis 0
                neighborhood_flat = neighborhood.reshape(-1, 3)
                result[y, x] = np.median(neighborhood_flat, axis=0)
        
        # Convert back to PIL Image
        return Image.fromarray(result.astype(np.uint8), 'RGB')
    
    @staticmethod
    def laplacian_filter(image, filter_type='standard'):
        """
        Apply Laplacian highpass filter for edge detection and sharpening.
        
        The Laplacian is a second-order derivative operator that highlights
        regions of rapid intensity change.
        
        Args:
            image: PIL Image
            filter_type: Type of Laplacian kernel
                - 'standard': Basic 4-neighbor Laplacian
                - 'diagonal': Includes diagonal neighbors (8-neighbor)
                - 'enhanced': Stronger center weight
        
        Returns:
            Filtered PIL Image
        """
        # Define different Laplacian kernels
        if filter_type == 'standard':
            # 4-neighbor Laplacian
            kernel = np.array([
                [ 0, -1,  0],
                [-1,  4, -1],
                [ 0, -1,  0]
            ], dtype=np.float32)
        elif filter_type == 'diagonal':
            # 8-neighbor Laplacian (includes diagonals)
            kernel = np.array([
                [-1, -1, -1],
                [-1,  8, -1],
                [-1, -1, -1]
            ], dtype=np.float32)
        elif filter_type == 'enhanced':
            # Enhanced Laplacian with stronger response
            kernel = np.array([
                [ 1, -2,  1],
                [-2,  4, -2],
                [ 1, -2,  1]
            ], dtype=np.float32)
        else:
            kernel = np.array([
                [ 0, -1,  0],
                [-1,  4, -1],
                [ 0, -1,  0]
            ], dtype=np.float32)
        
        # Apply convolution
        return ImageProcessing.apply_convolution(image, kernel)
    
    @staticmethod
    def unsharp_masking(image, amount=1.0, kernel_size=3):
        """
        Apply unsharp masking for image sharpening.
        
        Process:
        1. Blur the original image (using averaging filter)
        2. Subtract blurred from original to get the mask (high-frequency details)
        3. Add the mask back to the original
        
        Formula: sharpened = original + amount * (original - blurred)
        
        Args:
            image: PIL Image
            amount: Sharpening strength (typically 0.5 to 2.0)
            kernel_size: Size of blur kernel
        
        Returns:
            Sharpened PIL Image
        """
        img = image.convert('RGB')
        
        # Convert to numpy arrays
        original = np.array(img, dtype=np.float32)
        
        # Step 1: Create blurred version using averaging filter
        blurred = ImageProcessing.averaging_filter(image, kernel_size)
        blurred_array = np.array(blurred, dtype=np.float32)
        
        # Step 2: Calculate mask (high-frequency details)
        mask = original - blurred_array
        
        # Step 3: Add scaled mask to original
        # Formula: sharpened = original + amount * (original - blurred)
        result = original + amount * mask
        
        # Clamp to valid range [0, 255]
        result = np.clip(result, 0, 255).astype(np.uint8)
        
        # Convert back to PIL Image
        return Image.fromarray(result, 'RGB')
    
    @staticmethod
    def highboost_filtering(image, amplification=1.5, kernel_size=3):
        """
        Apply highboost filtering for enhanced sharpening.
        
        Highboost filtering is a generalization of unsharp masking:
        Formula: result = A * original - blurred
        where A >= 1 is the amplification factor.
        
        Can also be written as:
        result = original + (A-1) * (original - blurred)
        
        Args:
            image: PIL Image
            amplification: Amplification factor A (typically 1.2 to 2.0)
                          A=1 gives simple edge detection
                          A>1 gives sharpening with highboost
            kernel_size: Size of blur kernel
        
        Returns:
            Sharpened PIL Image
        """
        img = image.convert('RGB')
        
        # Convert to numpy arrays
        original = np.array(img, dtype=np.float32)
        
        # Create blurred version
        blurred = ImageProcessing.averaging_filter(image, kernel_size)
        blurred_array = np.array(blurred, dtype=np.float32)
        
        # Apply highboost formula: result = A * original - blurred
        result = amplification * original - blurred_array
        
        # Clamp to valid range [0, 255]
        result = np.clip(result, 0, 255).astype(np.uint8)
        
        # Convert back to PIL Image
        return Image.fromarray(result, 'RGB')
    
    @staticmethod
    def sobel_gradient(image):
        """
        Apply Sobel gradient magnitude operator for edge detection.
        
        The Sobel operator uses two 3x3 kernels to compute gradient approximations
        in the horizontal (Gx) and vertical (Gy) directions.
        The magnitude is calculated as: sqrt(Gx^2 + Gy^2)
        
        Sobel kernels:
        Gx = [[-1, 0, 1],      Gy = [[-1, -2, -1],
              [-2, 0, 2],             [ 0,  0,  0],
              [-1, 0, 1]]             [ 1,  2,  1]]
        
        Args:
            image: PIL Image
        
        Returns:
            Gradient magnitude image (edges highlighted)
        """
        # Convert to grayscale first for edge detection
        gray_img = ImageProcessing.grayscale_transform(image)
        
        # Convert to numpy array and extract single channel (all same in grayscale)
        img_array = np.array(gray_img, dtype=np.float32)[:, :, 0]
        
        # Define Sobel kernels
        sobel_x = np.array([
            [-1, 0, 1],
            [-2, 0, 2],
            [-1, 0, 1]
        ], dtype=np.float32)
        
        sobel_y = np.array([
            [-1, -2, -1],
            [ 0,  0,  0],
            [ 1,  2,  1]
        ], dtype=np.float32)
        
        height, width = img_array.shape
        
        # Pad image to handle boundaries
        padded = np.pad(img_array, ((1, 1), (1, 1)), mode='edge')
        
        # Initialize gradient arrays
        gx = np.zeros_like(img_array)
        gy = np.zeros_like(img_array)
        
        # Apply Sobel operators
        for ky in range(3):
            for kx in range(3):
                # Extract shifted image region
                shifted = padded[ky:ky+height, kx:kx+width]
                # Accumulate weighted contributions
                gx += shifted * sobel_x[ky, kx]
                gy += shifted * sobel_y[ky, kx]
        
        # Calculate gradient magnitude: sqrt(Gx^2 + Gy^2)
        magnitude = np.sqrt(gx**2 + gy**2)
        
        # Clamp to valid range [0, 255]
        magnitude = np.clip(magnitude, 0, 255).astype(np.uint8)
        
        # Convert to 3-channel for consistency
        result = np.stack([magnitude, magnitude, magnitude], axis=2)
        
        # Convert back to PIL Image
        return Image.fromarray(result, 'RGB')
    
    # ========== END SPATIAL DOMAIN FILTERS ==========
    
    @staticmethod
    def grayscale_transform(image):
        """
        Convert image to grayscale using s = (R + G + B) / 3.
        """
        # Convert to RGB if not already
        img = image.convert('RGB')
        width, height = img.size
        pixels = list(img.getdata())
        
        # Apply grayscale transformation
        grayscale_pixels = []
        for r, g, b in pixels:
            # s = (R + G + B) / 3
            gray_value = int((r + g + b) / 3)
            grayscale_pixels.append((gray_value, gray_value, gray_value))
        
        # Create new image with grayscale pixels
        grayscale_image = Image.new('RGB', (width, height))
        grayscale_image.putdata(grayscale_pixels)
        return grayscale_image

    @staticmethod
    def negative_transform(image):
        """
        Create a photographic negative by subtracting each pixel intensity from 255.

        The input is a PIL Image. The function first converts to grayscale
        (average of R, G, B) and returns a new PIL Image where dark areas
        become light and light areas become dark.
        """
        # Convert to grayscale using s = (R + G + B) / 3
        grayscale = ImageProcessing.grayscale_transform(image)
        width, height = grayscale.size
        pixels = list(grayscale.getdata())
        
        # Apply negative transformation: s = 255 - r
        negative_pixels = []
        for pixel in pixels:
            intensity = pixel[0]
            # Calculate negative: s = 255 - r
            neg_value = 255 - intensity
            negative_pixels.append((neg_value, neg_value, neg_value))
        
        # Create new image with negative pixels
        negative_image = Image.new('RGB', (width, height))
        negative_image.putdata(negative_pixels)
        return negative_image

    @staticmethod
    def black_white_threshold(image, threshold):
        """
        Convert an image to a binary (black and white) image using a manual threshold.

        The inputs are a PIL Image and a threshold integer in the range
        0..255. The function returns a new PIL Image where pixels with
        intensity greater than the threshold become white and the rest
        become black.
        """
        # First convert to grayscale
        grayscale = ImageProcessing.grayscale_transform(image)
        width, height = grayscale.size
        pixels = list(grayscale.getdata())
        
        # Apply thresholding
        binary_pixels = []
        for pixel in pixels:
            # Since it's grayscale, we can just use the first value
            intensity = pixel[0]
            # If intensity is greater than threshold, make it white (255), else black (0)
            value = 255 if intensity > threshold else 0
            binary_pixels.append((value, value, value))
        
        # Create new binary image
        binary_image = Image.new('RGB', (width, height))
        binary_image.putdata(binary_pixels)
        return binary_image

    @staticmethod
    def power_law_transform(image, gamma):
        """
        Apply a power-law (gamma) transformation to the image using s = 255*(r/255)**gamma.

        The inputs are a PIL Image and a gamma value (float). The function
        returns a new PIL Image with gamma correction applied to each channel.
        """
        # Convert to RGB if not already
        img = image.convert('RGB')
        width, height = img.size
        pixels = list(img.getdata())
        
        # Normalize and apply gamma correction
        c = 255  # normalization constant
        gamma_pixels = []
        for r, g, b in pixels:
            # Apply gamma correction to each channel
            r_gamma = int(c * ((r/255) ** gamma))
            g_gamma = int(c * ((g/255) ** gamma))
            b_gamma = int(c * ((b/255) ** gamma))
            
            # Ensure values stay in valid range
            r_gamma = min(255, max(0, r_gamma))
            g_gamma = min(255, max(0, g_gamma))
            b_gamma = min(255, max(0, b_gamma))
            
            gamma_pixels.append((r_gamma, g_gamma, b_gamma))
        
        # Create new image with gamma correction applied
        gamma_image = Image.new('RGB', (width, height))
        gamma_image.putdata(gamma_pixels)
        return gamma_image

    @staticmethod
    def histogram_equalization(image):
        """
        Apply histogram equalization to improve contrast by redistributing brightness levels.

        The input is a PIL Image. The function returns a tuple containing
        (1) a new PIL Image with equalized histogram, (2) the original
        histogram as a list of 256 counts, and (3) the equalized histogram
        as a list of 256 counts.
        """
        # Convert to grayscale first
        grayscale = ImageProcessing.grayscale_transform(image)
        width, height = grayscale.size
        pixels = list(grayscale.getdata())
        
        # Step 1: Calculate original histogram
        histogram = [0] * 256
        for pixel in pixels:
            # Use first channel since it's grayscale
            histogram[pixel[0]] += 1
            
        # Step 2: Calculate normalized cumulative histogram (PDF)
        total_pixels = width * height
        cumulative_hist = [0] * 256
        cumsum = 0
        for i in range(256):
            cumsum += histogram[i]
            # Normalize by total pixels to get PDF
            cumulative_hist[i] = cumsum / total_pixels
            
        # Step 3: Create mapping function for pixel values using cumulative distribution
        # Scale to 0-255 range
        mapping = [int(cum * 255) for cum in cumulative_hist]
        
        # Step 4: Apply mapping to create equalized image
        equalized_pixels = []
        for pixel in pixels:
            new_value = mapping[pixel[0]]
            equalized_pixels.append((new_value, new_value, new_value))
        
        # Create new image with equalized histogram
        equalized_image = Image.new('RGB', (width, height))
        equalized_image.putdata(equalized_pixels)
        
        # Calculate equalized histogram for display
        equalized_histogram = [0] * 256
        for pixel in equalized_pixels:
            equalized_histogram[pixel[0]] += 1
            
        return equalized_image, histogram, equalized_histogram

    @staticmethod
    def plot_histogram(histogram, title="Histogram"):
        """
        Plot a histogram using matplotlib.

        The inputs are a list of 256 histogram values and an optional
        title string. This helper displays a bar chart of intensity
        frequency counts.
        """
        plt.figure(figsize=(8, 4))
        plt.bar(range(256), histogram, color='gray', alpha=0.7)
        plt.title(title)
        plt.xlabel('Pixel Intensity')
        plt.ylabel('Frequency')
        plt.grid(True, alpha=0.3)
        plt.show()