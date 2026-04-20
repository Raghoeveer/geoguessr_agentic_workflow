# GeoGuessr Agentic Workflow

A multi-agent GeoGuessr assistant that captures a screenshot, runs targeted analysis agents, and returns a structured country/region prediction.

This project uses:
- LangGraph for orchestration
- Groq models for vision and specialist reasoning
- Optional Tavily web search for OCR/text clue validation
- Optional Chroma-based retrieval for Meta and Vegetation signals

## What This Project Does

When you trigger analysis (hotkey or dashboard), the app:
1. Captures the current screen.
2. Runs a vision pass to extract location signals.
3. Dynamically routes to specialist agents in parallel.
4. Synthesizes all evidence into a final JSON prediction.
5. Saves outputs to disk for later review.

This is useful for fast, repeatable GeoGuessr-style inference with transparent intermediate reasoning.

## Workflow Overview

```
Hotkey (CTRL+SHIFT+Y) or Manual Upload
								|
								v
					Screen Capture
								|
								v
			Vision Agent (Groq Vision)
								|
								v
		 Conditional Routing by Signals
			/      |       |      |      \
Vegetation  Meta   Climate  Arch   Search (optional Tavily)
			\      |       |      |      /
								v
				 Synthesizer Agent
								|
								v
	Final JSON: country, region, confidence, reasoning
```

### Agent Responsibilities

- Vision Agent: scene-level understanding + routing decisions.
- Vegetation Agent: flora/biome clues.
- Meta Agent: signs, road markings, utility clues (can use retrieval).
- Climate Agent: weather and climate zone inference.
- Architecture Agent: built environment and infrastructure patterns.
- Search Agent: validates text clues with web search (if `TAVILY_API_KEY` is present).
- Synthesizer Agent: combines all signals into the final answer.

## Setup

### 1. Prerequisites

- Python 3.11+
- `uv` package manager
- macOS permissions for screen recording/accessibility (needed for capture + global hotkey)
- Groq API key

Install `uv` on macOS:

```bash
brew install uv
```

### 2. Create Environment and Install Dependencies

From the repository root:

```bash
cd geoguessr_workflow
uv venv
source .venv/bin/activate
uv sync
```

Or use the Makefile helper:

```bash
cd geoguessr_workflow
make setup
```

### 3. Configure Environment Variables

```bash
cd geoguessr_workflow
cp .env.example .env
```

Required:
- `GROQ_API_KEY`

Recommended:
- `TAVILY_API_KEY` (enables Search Agent when text clues are detected)

Optional retrieval/RAG flags are already documented in `.env.example`.

### 4. Run the App

CLI hotkey mode:

```bash
cd geoguessr_workflow
python src/main.py
```

Or:

```bash
cd geoguessr_workflow
make run
```

Dashboard mode (upload images + hotkey listener controls):

```bash
cd geoguessr_workflow
streamlit run streamlit_app.py
```

## How To Use

### CLI Hotkey Mode

1. Start the app with `python src/main.py`.
2. Open GeoGuessr in your browser.
3. Press `CTRL+SHIFT+Y` to trigger analysis.
4. Check console output and saved JSON results.

### Streamlit Dashboard Mode

1. Start with `streamlit run streamlit_app.py`.
2. Either upload a screenshot manually or enable hotkey mode in the sidebar.
3. Review routing decisions and each agent's output in tabs.

## Output

By default, results are written to:

```text
/tmp/geoguessr_captures/
```

Typical files:
- `geoguessr_analysis_*.png` (captured image)
- `result_*.json` (prediction and summarized agent outputs)

Example final JSON shape:

```json
{
	"country": "Japan",
	"region": "Kanto",
	"confidence": "HIGH",
	"reasoning": "..."
}
```

## Workspace Structure

```
geoguessr_agent/
├── README.md
├── .gitignore
├── geoguessr_workflow/
│   ├── src/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── workflow.py
│   │   ├── state.py
│   │   ├── screen_capture.py
│   │   ├── hotkey_listener.py
│   │   └── agents/
│   │       ├── vision_agent.py
│   │       ├── vegetation_agent.py
│   │       ├── meta_agent.py
│   │       ├── climate_agent.py
│   │       ├── architecture_agent.py
│   │       ├── search_agent.py
│   │       └── synthesizer_agent.py
│   ├── streamlit_app.py
│   ├── geoguessr_data/
│   ├── geoguessr_collections_db/
│   ├── embedding_creation/
│   ├── pyproject.toml
│   ├── .env.example
│   └── Makefile
├── notebooks/
├── scraping/
└── scraped_data/
```

## Common Commands

Run these from `geoguessr_workflow/`:

```bash
make help      # list available commands
make setup     # create venv + install deps
make install   # install deps with uv sync
make run       # run CLI hotkey app
make dev       # run CLI with unbuffered output
make clean     # cleanup caches/artifacts
```

## Troubleshooting

- `GROQ_API_KEY` missing:
	- Ensure `.env` exists and contains a valid key.
- Search agent errors:
	- Add `TAVILY_API_KEY` to `.env`.
- Hotkey not triggering on macOS:
	- Grant Terminal/IDE accessibility and input monitoring permissions.
- Screen capture fails:
	- Grant screen recording permissions and restart the app.

## Notes

- The system routes specialists dynamically; not all agents run every time.
- Search is only used when vision extracts useful OCR/text clues.
- Retrieval toggles in `.env` let you enable/disable category-specific augmentation.

## Git Ignore Policy

Root-level `.gitignore` is the canonical ignore file for the entire workspace.
Nested `.gitignore` files are intentionally avoided to keep behavior predictable.
