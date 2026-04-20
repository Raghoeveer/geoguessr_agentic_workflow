"""Global hotkey listener for triggering GeoGuessr analysis."""
import threading
import time
from pynput import keyboard
from pynput.keyboard import Key, Listener
from config import HOTKEY


class HotkeyListener:
    """Manages global hotkey listening."""
    
    def __init__(self, callback):
        """
        Initialize the hotkey listener.
        
        Args:
            callback: Function to call when hotkey is pressed
        """
        self.callback = callback
        self.active_keys = set()
        self.listener = None
        self.running = False
        
        # Parse hotkey string
        self.parse_hotkey(HOTKEY)
    
    def parse_hotkey(self, hotkey_str: str):
        """Parse hotkey string like 'ctrl+shift+y' into components."""
        parts = hotkey_str.lower().split('+')
        self.required_keys = set()
        
        for part in parts:
            part = part.strip()
            if part == 'ctrl':
                self.required_keys.add('ctrl')
            elif part == 'shift':
                self.required_keys.add('shift')
            else:
                self.required_keys.add(part)
    
    def on_press(self, key):
        """Handle key press events."""
        try:
            # Track modifier keys
            if key == Key.ctrl_l or key == Key.ctrl_r:
                self.active_keys.add('ctrl')
            elif key == Key.shift or key == Key.shift_l or key == Key.shift_r:
                self.active_keys.add('shift')
            elif hasattr(key, 'char') and key.char:
                self.active_keys.add(key.char.lower())
            
            # Check if hotkey is pressed
            if self.required_keys.issubset(self.active_keys):
                if not hasattr(self, '_triggered'):
                    self._triggered = True
                    print("🔑 Hotkey triggered!")
                    # Run callback in a separate thread to not block listener
                    thread = threading.Thread(target=self.callback, daemon=True)
                    thread.start()
        
        except Exception as e:
            print(f"Error in on_press: {e}")
    
    def on_release(self, key):
        """Handle key release events."""
        try:
            # Remove released keys
            if key == Key.ctrl_l or key == Key.ctrl_r:
                self.active_keys.discard('ctrl')
            elif key == Key.shift or key == Key.shift_l or key == Key.shift_r:
                self.active_keys.discard('shift')
            elif hasattr(key, 'char') and key.char:
                self.active_keys.discard(key.char.lower())
            
            # Reset trigger flag when keys are released
            if hasattr(self, '_triggered'):
                delattr(self, '_triggered')
        
        except Exception as e:
            print(f"Error in on_release: {e}")
    
    def start(self):
        """Start listening for hotkey."""
        if not self.running:
            self.running = True
            self.listener = Listener(on_press=self.on_press, on_release=self.on_release)
            self.listener.start()
            print(f"✓ Hotkey listener started. Listening for: {HOTKEY.upper()}")
    
    def stop(self):
        """Stop listening for hotkey."""
        if self.running and self.listener:
            self.running = False
            self.listener.stop()
            print("✓ Hotkey listener stopped")


def create_hotkey_listener(callback):
    """Create and return a configured hotkey listener."""
    return HotkeyListener(callback)
