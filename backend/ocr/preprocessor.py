import cv2
import numpy as np
from PIL import Image

def load_cv_image(image_input) -> np.ndarray:
    """
    Helper to convert input (path, PIL Image, or numpy array) into a cv2-compatible numpy array.
    """
    if isinstance(image_input, str):
        # Read from path
        img = cv2.imread(image_input)
        if img is None:
            raise ValueError(f"Could not read image from path: {image_input}")
        return img
    elif isinstance(image_input, Image.Image):
        # Convert PIL to BGR OpenCV image
        return cv2.cvtColor(np.array(image_input), cv2.COLOR_RGB2BGR)
    elif isinstance(image_input, np.ndarray):
        return image_input.copy()
    else:
        raise TypeError("Unsupported image type. Must be file path, PIL Image, or numpy array.")

def get_grayscale(image: np.ndarray) -> np.ndarray:
    """
    Convert image to grayscale.
    """
    if len(image.shape) == 2:
        return image
    return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

def thresholding(image: np.ndarray) -> np.ndarray:
    """
    Apply Otsu's thresholding to binarize the image.
    """
    gray = get_grayscale(image)
    return cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]

def remove_noise(image: np.ndarray) -> np.ndarray:
    """
    Denoise image using median blur.
    """
    gray = get_grayscale(image)
    return cv2.medianBlur(gray, 3)

def deskew(image: np.ndarray) -> np.ndarray:
    """
    Detect text skew angle and rotate the image to align it horizontally.
    """
    gray = get_grayscale(image)
    
    # Invert the image (threshold to get white text on black background)
    thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    
    # Find all coordinates that are non-zero (white text pixels)
    coords = np.column_stack(np.where(thresh > 0))
    if len(coords) == 0:
        return image
        
    # Get bounding box of all text pixels and extract angle
    angle = cv2.minAreaRect(coords)[-1]
    
    # OpenCV minAreaRect returns angle in range [-90, 0)
    # Adjust the angle depending on its magnitude
    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle
        
    # Limit extreme rotations to avoid rotating correctly oriented text
    if abs(angle) < 0.1 or abs(angle) > 45:
        return image
        
    # Rotate the image
    (h, w) = image.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(image, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    
    return rotated

def preprocess_for_ocr(image_input) -> np.ndarray:
    """
    Apply the full pipeline of image preprocessing to maximize OCR accuracy:
    Grayscale -> Deskew -> Denoise -> Thresholding.
    """
    img = load_cv_image(image_input)
    gray = get_grayscale(img)
    deskewed = deskew(gray)
    denoised = remove_noise(deskewed)
    binarized = thresholding(denoised)
    return binarized
