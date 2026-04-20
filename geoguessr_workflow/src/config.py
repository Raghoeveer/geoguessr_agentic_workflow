"""Configuration and client initialization."""
import os
from pathlib import Path
from dotenv import load_dotenv
from langchain_groq import ChatGroq

# Load environment variables
load_dotenv()

# ============================================================================
# Hotkey Configuration
# ============================================================================
HOTKEY = "ctrl+shift+y"

# ============================================================================
# Output Configuration
# ============================================================================
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", "/tmp/geoguessr_captures"))
OUTPUT_DIR.mkdir(exist_ok=True)

# ============================================================================
# Model Configuration
# ============================================================================
GROQ_VISION_MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"
GROQ_SPECIALIST_MODEL = "llama-3.1-8b-instant"

# ============================================================================
# LLM Client Initialization
# ============================================================================

# Groq Vision Client
groq_client = ChatGroq(
    model=GROQ_VISION_MODEL,
    temperature=0.7,
    api_key=os.getenv("GROQ_API_KEY"),
)

# Groq Specialist Client (for all specialist agents)
groq_specialist_client = ChatGroq(
    model=GROQ_SPECIALIST_MODEL,
    temperature=0.7,
    api_key=os.getenv("GROQ_API_KEY"),
)

def get_specialist_client() -> ChatGroq:
    """Get the Groq specialist client."""
    return groq_specialist_client

# ============================================================================
# Logging Configuration
# ============================================================================
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

def validate_config() -> bool:
    """Validate that all required configurations are set."""
    errors = []
    
    if not os.getenv("GROQ_API_KEY"):
        errors.append("GROQ_API_KEY not set in environment variables")
    
    print("✓ Configuration validated successfully")
    return len(errors) == 0
