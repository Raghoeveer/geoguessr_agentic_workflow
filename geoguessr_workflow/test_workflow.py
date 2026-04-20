"""Example script to test the workflow without running the full application."""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.config import validate_config, OUTPUT_DIR
from src.screen_capture import capture_screen, image_to_base64, save_capture
from src.state import WorkflowState
from src.workflow import run_workflow_parallel
import json


def test_workflow():
    """Test the workflow with a manual screenshot."""
    print("\n" + "="*70)
    print("🧪 Testing GeoGuessr Workflow")
    print("="*70)
    
    # Validate config
    print("\n📋 Validating configuration...")
    if not validate_config():
        print("❌ Configuration validation failed")
        return
    
    # Capture screen
    print("\n📸 Capturing screenshot...")
    image = capture_screen()
    if image is None:
        print("❌ Failed to capture screenshot")
        return
    
    # Save capture
    filepath = save_capture(image, label="test")
    print(f"✓ Screenshot saved: {filepath}")
    
    # Convert to base64
    print("\n🔄 Converting image to base64...")
    image_base64 = image_to_base64(image)
    if not image_base64:
        print("❌ Failed to convert image to base64")
        return
    
    print(f"✓ Image size: {len(image_base64) / 1024:.1f} KB")
    
    # Create initial state
    print("\n🚀 Initializing workflow state...")
    state = WorkflowState(image_base64=image_base64)
    
    # Run workflow
    print("\n" + "="*70)
    print("Running workflow with parallel specialist agents...")
    print("="*70)
    
    state = run_workflow_parallel(state)
    
    # Display results
    print("\n" + "="*70)
    print("📊 Test Results Summary")
    print("="*70)
    
    if state.result_json:
        print("\n✓ Final Prediction (JSON):")
        print(json.dumps(state.result_json, indent=2))
    
    if state.error_messages:
        print("\n⚠️  Errors encountered:")
        for error in state.error_messages:
            print(f"  • {error}")
    else:
        print("\n✓ No errors encountered!")
    
    print("\n" + "="*70)
    print("✅ Test Complete")
    print("="*70)
    print(f"\nResults saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    try:
        test_workflow()
    except KeyboardInterrupt:
        print("\n\n👋 Test interrupted by user")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
