# GeoGuessr LangGraph Agentic Workflow - Project Overview

## ✅ Project Structure Created

```
geoguessr_workflow/
├── src/                          # Source code
│   ├── __init__.py
│   ├── main.py                   # Entry point
│   ├── config.py                 # Configuration & client setup
│   ├── screen_capture.py         # Screen capture utilities
│   ├── hotkey_listener.py        # Global hotkey handler
│   ├── workflow.py               # LangGraph workflow definition
│   ├── state.py                  # State management
│   └── agents/                   # Multi-agent system
│       ├── __init__.py
│       ├── vision_agent.py       # Groq: Initial analysis + routing
│       ├── vegetation_agent.py   # Ollama: Flora analysis
│       ├── meta_agent.py         # Ollama: Signs & text analysis
│       ├── climate_agent.py      # Ollama: Climate indicators
│       ├── architecture_agent.py # Ollama: Building & infrastructure
│       └── synthesizer_agent.py  # Ollama: Final synthesis → JSON
│
├── pyproject.toml                # uv project configuration
├── .env.example                  # Environment variables template
├── .gitignore
├── Makefile                      # Quick commands (make setup, make run, etc)
├── README.md                     # Full documentation
├── QUICKSTART.md                 # Quick start guide
└── PROJECT_OVERVIEW.md           # This file
```

## 🎯 System Architecture

### Workflow Flow

```
┌──────────────────────────────────────────────────────────────┐
│                                                              │
│  CTRL+SHIFT+Y Hotkey Trigger                                │
│       │                                                      │
│       ▼                                                      │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  1. SCREEN CAPTURE                                          │
│     • Capture full screen                                   │
│     • Convert to base64                                     │
│                                                              │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  2. VISION AGENT (Groq: llama-4-scout-17b-16e-instruct)    │
│     • Comprehensive initial analysis                        │
│     • Extract all visible features                          │
│     • Determine which specialists to route to               │
│                                                              │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  3. SPECIALIST AGENTS (Parallel Execution)                  │
│     ┌──────────────────────────────────────┐               │
│     │  Vegetation Agent (Ollama: llama3.1) │               │
│     │  • Flora patterns                    │               │
│     │  • Climate inference                 │               │
│     └──────────────────────────────────────┘               │
│     ┌──────────────────────────────────────┐               │
│     │  Meta/Signs Agent (Ollama: llama3.1) │               │
│     │  • Text & signs analysis             │               │
│     │  • Language & script detection       │               │
│     │  • Brand/logo identification         │               │
│     └──────────────────────────────────────┘               │
│     ┌──────────────────────────────────────┐               │
│     │  Climate Agent (Ollama: llama3.1)    │               │
│     │  • Weather indicators                │               │
│     │  • Climate zone assessment           │               │
│     │  • Regional climate patterns         │               │
│     └──────────────────────────────────────┘               │
│     ┌──────────────────────────────────────┐               │
│     │  Architecture Agent (Ollama: llama3.1)               │
│     │  • Building styles                   │               │
│     │  • Infrastructure analysis           │               │
│     │  • Development level assessment      │               │
│     └──────────────────────────────────────┘               │
│                                                              │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  4. SYNTHESIZER AGENT (Ollama: llama3.1)                   │
│     • Combine all specialist insights                       │
│     • Make final prediction                                 │
│     • Output JSON: {country, region, confidence}           │
│                                                              │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  5. SAVE RESULTS                                            │
│     • Console output                                        │
│     • JSON file saved to /tmp/geoguessr_captures/          │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

## 🤖 Multi-Agent System

### Vision Agent (Groq)
- **Model**: meta-llama/llama-4-scout-17b-16e-instruct
- **Role**: Initial comprehensive analysis
- **Function**: 
  - Analyzes screenshot in detail
  - Identifies all visible features
  - Routes to specialist agents
  - Decision making based on image content

### Specialist Agents (Ollama - Parallel)
- **Model**: llama3.1:8b (all specialists use same model)
- **Execution**: All run simultaneously for performance
- **Roles**:
  - **Vegetation**: Analyzes flora, vegetation patterns, climate indicators from plants
  - **Meta**: Analyzes text, signs, logos, language scripts, car brands
  - **Climate**: Analyzes weather, climate zones, seasonal indicators
  - **Architecture**: Analyzes buildings, infrastructure, development level

### Synthesizer Agent (Ollama)
- **Model**: llama3.1:8b
- **Role**: Final synthesis and prediction
- **Function**:
  - Combines all specialist insights
  - Makes final country/region prediction
  - Generates confidence level
  - Outputs structured JSON

## 🔄 State Management

The workflow uses a `WorkflowState` dataclass that tracks:
- Input image (base64)
- Analysis results from each agent
- Routing decisions
- Error messages
- Final JSON output

## 📋 Dependency Management

### Using uv

This project uses `uv` for dependency management (faster than pip):

```bash
# Install dependencies
uv sync

# Add new package
uv add package_name

# Remove package
uv remove package_name
```

### Required Packages
- `pillow`: Image processing
- `pyautogui`: Screen capture
- `pynput`: Global hotkey detection
- `groq`: Groq API client
- `langgraph`: Multi-agent orchestration
- `langchain`: LLM framework
- `langchain-groq`: Groq integration
- `ollama`: Ollama client
- `python-dotenv`: Environment variables

## 🚀 Getting Started

### Quick Setup (3 commands)

```bash
# 1. Setup project
make setup

# 2. Configure environment
cp .env.example .env
# Edit .env with your GROQ_API_KEY

# 3. Run
make run
```

### Manual Setup

```bash
# Create venv
uv venv
source .venv/bin/activate

# Install dependencies
uv sync

# Setup environment
cp .env.example .env
nano .env

# Run
python src/main.py
```

## 🔧 Configuration

Edit `.env` file with:
```
GROQ_API_KEY=your_actual_key_here
OLLAMA_BASE_URL=http://localhost:11434
OUTPUT_DIR=/tmp/geoguessr_captures
LOG_LEVEL=INFO
```

## 📊 Output Format

Results saved as JSON:
```json
{
  "timestamp": "20240411_143022",
  "prediction": {
    "country": "Japan",
    "region": "Tokyo",
    "confidence": "HIGH",
    "reasoning": "Based on visible Japanese signage, architecture style, and vegetation..."
  },
  "analyses": {
    "vision": "Initial comprehensive analysis...",
    "vegetation": "Flora analysis summary...",
    "meta": "Signs and text analysis summary...",
    "climate": "Climate indicators summary...",
    "architecture": "Building style analysis summary..."
  },
  "errors": []
}
```

## 🎛️ Hotkey Listener

The global hotkey listener:
- Listens for **CTRL+SHIFT+Y** (configurable in `config.py`)
- Works across all applications
- Captures screenshot on trigger
- Runs workflow in non-blocking thread

## ⚡ Performance Characteristics

- **Vision Agent**: ~5-15 seconds (Groq API call)
- **Specialist Agents**: ~15-30 seconds (Ollama, parallel execution)
- **Synthesizer Agent**: ~5-10 seconds (Ollama)
- **Total**: ~30-60 seconds per analysis

**Note**: First run slower as models initialize

## 🧪 Testing

Run a test manually:
```python
from src.screen_capture import capture_screen, image_to_base64
from src.state import WorkflowState
from src.workflow import run_workflow_parallel

image = capture_screen()
base64_img = image_to_base64(image)
state = WorkflowState(image_base64=base64_img)
result_state = run_workflow_parallel(state)
print(result_state.result_json)
```

## 📝 Customization

### Change Hotkey
Edit `src/config.py`:
```python
HOTKEY = "ctrl+alt+g"  # Change to your preference
```

### Use Different Models
Edit `src/config.py`:
```python
GROQ_VISION_MODEL = "your-preferred-model"
OLLAMA_MODEL = "your-ollama-model:tag"
```

### Adjust Temperature/Creativity
Edit creation of clients in `src/config.py`:
```python
groq_client = ChatGroq(
    model=GROQ_VISION_MODEL,
    temperature=0.5,  # Lower = more deterministic, higher = more creative
    ...
)
```

### Add/Remove Specialist Agents
Edit `src/workflow.py` to modify the routing and graph structure

## 🔗 Integration Points

The system is modular and can be integrated with:
- External APIs for historical GeoGuessr data
- Database for result persistence
- Web UI for visualization
- Mobile apps via API wrapper

## 🐛 Debugging

Enable debug mode by setting:
```bash
LOG_LEVEL=DEBUG
```

Check logs in:
- Console output
- Saved JSON result files in `/tmp/geoguessr_captures/`

## 📚 Project Files Reference

| File | Purpose |
|------|---------|
| `main.py` | Application entry point, hotkey setup, workflow orchestration |
| `config.py` | Configuration, LLM client initialization |
| `state.py` | State dataclass for workflow |
| `screen_capture.py` | Screen capture and image utilities |
| `hotkey_listener.py` | Global hotkey detection |
| `workflow.py` | LangGraph workflow definition and parallel execution |
| `agents/*.py` | Individual agent implementations |

## 🎓 Learning Resources

- [LangGraph Documentation](https://python.langchain.com/docs/langgraph/)
- [Groq API Documentation](https://console.groq.com/docs/)
- [Ollama Documentation](https://github.com/ollama/ollama)
- [uv Package Manager](https://docs.astral.sh/uv/)

## 📝 Notes

- All timestamps use ISO format (YYYYMMDD_HHMMSS)
- Screenshots automatically saved for reference
- Parallel execution of specialist agents for efficiency
- Modular design for easy extension and customization

---

**Version**: 0.1.0  
**Created**: April 2026  
**Author**: GeoGuessr AI Workflow Team
