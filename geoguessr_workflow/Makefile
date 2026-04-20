.PHONY: help setup install run dev clean format lint

help:
	@echo "GeoGuessr LangGraph Workflow - Available Commands"
	@echo ""
	@echo "  make setup      - Complete project setup (venv + install)"
	@echo "  make install    - Install dependencies with uv sync"
	@echo "  make run        - Run the application"
	@echo "  make dev        - Run in development mode"
	@echo "  make clean      - Clean up cache and build files"
	@echo "  make format     - Format code with black (if available)"
	@echo "  make lint       - Lint code with pylint (if available)"
	@echo ""

setup: 
	@echo "Setting up project..."
	uv venv
	. .venv/bin/activate && uv sync
	@echo "✓ Setup complete!"
	@echo "Next: cp .env.example .env && edit .env with your API key"

install:
	@echo "Installing dependencies..."
	uv sync
	@echo "✓ Dependencies installed!"

run:
	@echo "Starting GeoGuessr workflow..."
	python src/main.py

dev:
	@echo "Starting in development mode..."
	@echo "Make sure Ollama is running on localhost:11434"
	@echo "Press CTRL+C to stop"
	python -u src/main.py

clean:
	@echo "Cleaning up..."
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name "*.egg-info" -delete
	rm -rf build/ dist/
	@echo "✓ Cleanup complete!"

format:
	@echo "Formatting code..."
	black src/ || echo "black not installed, skipping"

lint:
	@echo "Linting code..."
	pylint src/ || echo "pylint not installed, skipping"
