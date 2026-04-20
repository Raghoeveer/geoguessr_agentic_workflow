"""Main entry point for GeoGuessr agentic workflow."""
import os
import sys
import json
from datetime import datetime
from pathlib import Path

from config import validate_config, OUTPUT_DIR
from screen_capture import capture_screen, save_capture, image_to_base64
from hotkey_listener import create_hotkey_listener
from state import WorkflowState
from workflow import run_workflow_parallel


def save_result(state: WorkflowState):
    """Save the workflow result to a JSON file."""
    if state.result_json:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        result_file = OUTPUT_DIR / f"result_{timestamp}.json"
        
        with open(result_file, 'w') as f:
            json.dump({
                "timestamp": timestamp,
                "prediction": state.result_json,
                "analyses": {
                    "vision": state.vision_analysis[:200] if state.vision_analysis else None,
                    "vegetation": state.vegetation_analysis[:200] if state.vegetation_analysis else None,
                    "meta": state.meta_analysis[:200] if state.meta_analysis else None,
                    "climate": state.climate_analysis[:200] if state.climate_analysis else None,
                    "architecture": state.architecture_analysis[:200] if state.architecture_analysis else None,
                },
                "errors": state.error_messages,
            }, f, indent=2)
        
        print(f"✓ Result saved to: {result_file}")


def process_screenshot():
    """Process a screenshot through the workflow."""
    print("\n" + "🎬 Capturing screenshot...")
    
    # Capture screen
    image = capture_screen()
    if image is None:
        print("❌ Failed to capture screenshot")
        return
    
    # Save capture
    filepath = save_capture(image, label="analysis")
    
    # Convert to base64
    image_base64 = image_to_base64(image)
    if not image_base64:
        print("❌ Failed to convert image to base64")
        return
    
    # Initialize state
    state = WorkflowState(image_base64=image_base64)
    
    # Run workflow with parallel execution
    state = run_workflow_parallel(state)
    
    # Save result
    save_result(state)
    
    # Print any errors
    if state.error_messages:
        print("\n⚠️  Errors encountered:")
        for error in state.error_messages:
            print(f"  • {error}")


def main():
    """Main application entry point."""
    print("\n" + "="*70)
    print("🌍 GeoGuessr LangGraph Agentic Workflow")
    print("="*70)
    
    # Validate configuration
    print("\n📋 Validating configuration...")
    if not validate_config():
        print("❌ Configuration validation failed")
        sys.exit(1)
    
    # Create hotkey listener
    print("\n🔧 Setting up hotkey listener...")
    listener = create_hotkey_listener(process_screenshot)
    
    try:
        # Start listening
        listener.start()
        
        print("\n✅ Application ready!")
        print(f"   Output directory: {OUTPUT_DIR}")
        print(f"   Listening for: CTRL+SHIFT+Y")
        print("\n   📌 Instructions:")
        print("   1. Open GeoGuessr in your browser")
        print("   2. Press CTRL+SHIFT+Y when you want analysis")
        print("   3. Results will appear in the console and be saved as JSON")
        print("   4. Press CTRL+C to exit")
        print("\n" + "="*70)
        
        # Keep the application running
        while True:
            pass
    
    except KeyboardInterrupt:
        print("\n\n👋 Shutting down...")
        listener.stop()
        print("✓ Goodbye!")
        sys.exit(0)
    
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        listener.stop()
        sys.exit(1)


if __name__ == "__main__":
    main()
