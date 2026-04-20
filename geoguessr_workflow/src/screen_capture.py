"""Screen capture and image processing utilities."""
from typing import Optional
import base64
from io import BytesIO
from PIL import Image
import pyautogui
from pathlib import Path
from datetime import datetime
from config import OUTPUT_DIR


def capture_screen() -> Optional[Image.Image]:
    """Capture the current screen and return as PIL Image object."""
    try:
        screenshot = pyautogui.screenshot()
        return screenshot
    except Exception as e:
        print(f"❌ Error capturing screen: {e}")
        return None


def save_capture(image: Image.Image, label: str = "capture") -> Optional[str]:
    """Save the captured image to disk with timestamp."""
    if image is None:
        return None
    
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"geoguessr_{label}_{timestamp}.png"
        filepath = OUTPUT_DIR / filename
        image.save(str(filepath))
        print(f"✓ Screenshot saved: {filepath}")
        return str(filepath)
    except Exception as e:
        print(f"❌ Error saving screenshot: {e}")
        return None


def image_to_base64(image: Image.Image) -> Optional[str]:
    """Convert PIL Image to base64 string for API transmission."""
    try:
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        buffer = BytesIO()
        image.save(buffer, format='PNG')
        buffer.seek(0)
        
        base64_string = base64.b64encode(buffer.getvalue()).decode('utf-8')
        return base64_string
    except Exception as e:
        print(f"❌ Error converting image to base64: {e}")
        return None


def base64_to_image(base64_string: str) -> Optional[Image.Image]:
    """Convert base64 string back to PIL Image."""
    try:
        image_data = base64.b64decode(base64_string)
        image = Image.open(BytesIO(image_data))
        return image
    except Exception as e:
        print(f"❌ Error converting base64 to image: {e}")
        return None
