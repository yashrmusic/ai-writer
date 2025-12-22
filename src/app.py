import os
import sys
import logging

# Setup Logging IMMEDIATELY to catch import errors
DEBUG_LOG = os.path.expanduser("~/.ai_rewrite_debug.log")
logging.basicConfig(
    filename=DEBUG_LOG,
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logging.info("--- App initialization started ---")

import rumps
import json
import subprocess
import time
import threading
import Quartz

try:
    import ai_rewrite
    logging.info("ai_rewrite module imported successfully")
except Exception as e:
    logging.error(f"CRITICAL: Failed to import ai_rewrite: {e}")
    # We can't proceed without ai_rewrite
    sys.exit(1)

def check_accessibility():
    """Verify if the app has Accessibility permissions."""
    try:
        # Use ApplicationServices for more reliable permission checking on macOS
        from ApplicationServices import AXIsProcessTrusted, AXIsProcessTrustedWithOptions, kAXTrustedCheckOptionPrompt
        trusted = AXIsProcessTrusted()
        if not trusted:
            logging.warning("App is not trusted for Accessibility.")
            # This triggers the system prompt
            AXIsProcessTrustedWithOptions({kAXTrustedCheckOptionPrompt: True})
            return False
        return True
    except Exception as e:
        logging.error(f"Accessibility check error: {e}")
        # Fallback to Quartz if ApplicationServices isn't available
        try:
            trusted = Quartz.AXIsProcessTrusted()
            return trusted
        except:
            return True # Assume true to avoid blocking if check fails

def get_target_application():
    """Find the application that should receive the paste (skipping our own)."""
    from AppKit import NSWorkspace
    workspace = NSWorkspace.sharedWorkspace()
    front_app = workspace.frontmostApplication()
    
    # List of bundle identifiers to skip (our own and common coding tools)
    skip_list = ["com.structcrew.airewrite", "com.google.antigravity", "com.apple.Terminal"]
    
    if front_app and front_app.bundleIdentifier() not in skip_list:
        return front_app
        
    # If frontmost is us, look for the next one in the running apps list that is 'active'
    # Fallback: Just return the frontmost and hope for the best if we can't find a better one
    return front_app

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)

# Note: LSUIElement (Hide from Dock) is handled by the .spec info_plist

def send_key_combination(key_code, mask):
    """Send a native macOS key combination (e.g. Cmd+C)."""
    src = Quartz.CGEventSourceCreate(Quartz.kCGEventSourceStateHIDSystemState)
    
    # Key down
    down = Quartz.CGEventCreateKeyboardEvent(src, key_code, True)
    Quartz.CGEventSetFlags(down, mask)
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, down)
    
    # Key up
    up = Quartz.CGEventCreateKeyboardEvent(src, key_code, False)
    Quartz.CGEventSetFlags(up, mask)
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, up)

def native_copy():
    # CMD+C
    send_key_combination(8, Quartz.kCGEventFlagMaskCommand)

def native_paste():
    # Reverting to native Quartz event pasting as requested
    send_key_combination(9, Quartz.kCGEventFlagMaskCommand)

CONFIG_PATH = os.path.expanduser("~/.ai_rewrite_config.json")
# In bundle, history might be in the app or adjacent. Better to keep it in a stable place or relative.
HISTORY_PATH = os.path.expanduser("~/.ai_rewrite_history.json")
DEFAULT_MODEL = "groq"

# Paths relative to the bundle root
ICON_PATH = resource_path("assets/icon.png")

class AIRewriteMenuBar(rumps.App):
    def __init__(self):
        super(AIRewriteMenuBar, self).__init__("AI", icon=ICON_PATH, quit_button=None)
        self.current_model = self.load_config()
        self.model_status = {}
        
        # Define menu items as properties so we can reference them safely
        self.btn_quick = rumps.MenuItem("⚡ Quick Fix", callback=self.quick_fix)
        self.btn_pro = rumps.MenuItem("✨ Make Professional", callback=self.make_professional)
        self.btn_coherent = rumps.MenuItem("📝 Make Coherent", callback=self.make_coherent)
        self.btn_roast = rumps.MenuItem("🔥 Roast & Counter", callback=self.make_roast)
        self.btn_custom = rumps.MenuItem("✏️ Custom Instructions...", callback=self.custom_instructions)
        
        self.history_submenu = rumps.MenuItem("📋 Clipboard History")
        self.model_label = rumps.MenuItem("Current Model: " + self.current_model.title())
        
        # Model selection items
        self.items_model = {
            "gemini": rumps.MenuItem("⚪ Gemini", callback=self.select_gemini),
            "openai": rumps.MenuItem("⚪ OpenAI", callback=self.select_openai),
            "claude": rumps.MenuItem("⚪ Claude", callback=self.select_claude),
            "groq": rumps.MenuItem("⚪ Groq (Llama 3)", callback=self.select_groq),
            "cohere": rumps.MenuItem("⚪ Cohere", callback=self.select_cohere)
        }
        
        self.menu = [
            self.btn_quick,
            self.btn_pro,
            self.btn_coherent,
            self.btn_roast,
            self.btn_custom,
            None,
            self.history_submenu,
            None,
            self.model_label,
            self.items_model["gemini"],
            self.items_model["openai"],
            self.items_model["claude"],
            self.items_model["groq"],
            self.items_model["cohere"],
            None,
            rumps.MenuItem("🔄 Update & Test Keys", callback=self.update_keys),
            rumps.MenuItem("📜 View Full History", callback=self.view_history),
            None,
            rumps.MenuItem("Quit", callback=rumps.quit_application)
        ]
        
        try:
            self.update_menu_checkmarks()
            self.update_clipboard_menu()
            # Trigger background check using CACHED keys (lightweight)
            self._bg_test_keys(force_refresh=False)
            
            # Check for accessibility permissions
            if not check_accessibility():
                rumps.alert("Permissions Required", 
                            "AI Rewrite needs Accessibility permissions to paste text into other apps.\n\n"
                            "Please ensure 'AI Rewrite' is enabled in: \nSystem Settings > Privacy & Security > Accessibility.")
        except Exception as e:
            logging.error(f"Startup tasks failed: {e}")
    
    def load_config(self):
        try:
            with open(CONFIG_PATH, "r") as f:
                config = json.load(f)
                return config.get("model", DEFAULT_MODEL)
        except (FileNotFoundError, json.JSONDecodeError):
            return DEFAULT_MODEL
    
    def toggle_thinking(self, busy):
        """Update menu bar title to show status."""
        if busy:
            self.title = "AI (Thinking...)"
        else:
            self.title = "AI"

    def save_config(self, model):
        config = {"model": model}
        with open(CONFIG_PATH, "w") as f:
            json.dump(config, f)
        self.current_model = model
        self.update_menu_checkmarks()
    
    def update_menu_checkmarks(self):
        # Update checkmarks on model items
        for name, item in self.items_model.items():
            item.state = 1 if self.current_model == name else 0
        
        self.model_label.title = "Current Model: " + self.current_model.title()

    def _update_status_labels(self):
        """Update model labels based on connectivity status."""
        logging.info(f"Updating status labels: {self.model_status}")
        for model, status in self.model_status.items():
            if model in self.items_model:
                item = self.items_model[model]
                emoji = "🟢" if status == "Working" else "🔴"
                
                # Extract clean name (everything after the first space/emoji)
                title = item.title
                if title[0] in ["⚪", "🟢", "🔴"]:
                    clean_name = title.split(" ", 1)[1] if " " in title else title[1:].strip()
                else:
                    clean_name = title
                
                item.title = f"{emoji} {clean_name}"
                logging.info(f"Updated {model} label to {item.title}")
        
        # Also update the main model label
        if hasattr(self, 'model_label'):
            self.model_label.title = "Current Model: " + self.current_model.title()
    
    def select_gemini(self, _):
        self.save_config("gemini")
    
    def select_openai(self, _):
        self.save_config("openai")
    
    def select_claude(self, _):
        self.save_config("claude")
        
    def select_groq(self, _):
        self.save_config("groq")

    def select_cohere(self, _):
        self.save_config("cohere")
    
    def _copy_process_paste(self, style, custom_prompt=None):
        """Copy selection, process with AI, paste result."""
        # Capture the target app immediately upon menu click
        target_app = get_target_application()
        
        def worker():
            logging.info(f"Starting rewrite flow: style={style}")
            logging.info(f"Target app captured: {target_app.localizedName() if target_app else 'Unknown'}")
            
            # Step 0: Small delay to let menu close
            self.toggle_thinking(True)
            time.sleep(0.8) 
            
            # Step 1: Backup current clipboard and Copy selected text
            try:
                # Store old clipboard to restore it later
                original_clipboard = ai_rewrite.get_clipboard()
                
                # Trigger Copy
                native_copy()
                logging.info("Sent native Copy command.")
                
                # Wait for clipboard to change from its current state (if it was filled)
                # or just wait for it to be non-empty.
                input_text = ""
                max_retries = 10
                for i in range(max_retries):
                    time.sleep(0.15)
                    input_text = ai_rewrite.get_clipboard()
                    # We look for a change or at least a non-empty string if it was different
                    if input_text and input_text != original_clipboard:
                        break
                    # If we already had something, but it's been long enough, maybe the copy didn't do anything
                    # So we retry copy
                    if i in [3, 6]:
                        native_copy()
            except Exception as e:
                logging.error(f"Copy exception: {e}")
                return
            
            if not input_text or not input_text.strip():
                logging.warning("No text found in clipboard after retries.")
                rumps.notification("AI Rewrite", "No Text Detected", "Select text and try again.")
                return
            
            logging.info(f"Processing input (len={len(input_text)}): '{input_text[:50]}...'")
            
            # Step 3: Process with AI
            try:
                rewritten, provider = ai_rewrite.perform_rewrite(
                    input_text, 
                    style=style, 
                    model=self.current_model, 
                    custom_prompt=custom_prompt
                )
                
                if not rewritten:
                    logging.warning("AI rewrite returned nothing.")
                    rumps.notification("AI Rewrite", "Failed", "Check your keys with 'Update & Test Keys'.")
                    return
                
                logging.info(f"AI processing complete with {provider}. Output: '{rewritten[:50]}...'")
                
                # Step 4: Set result and paste
                logging.info(f"Setting clipboard to rewritten text (len={len(rewritten)})")
                ai_rewrite.set_clipboard(rewritten)
                
                # Check if clipboard actually has the new text
                verify_text = ai_rewrite.get_clipboard()
                if verify_text == rewritten:
                    logging.info("Clipboard verification: Success")
                else:
                    logging.error("Clipboard verification: FAILED (mismatch)")

                # Force activation of target app
                if target_app:
                    logging.info(f"Activating {target_app.localizedName()} for paste.")
                    target_app.activateWithOptions_(AppKit.NSApplicationActivateIgnoringOtherApps)
                    time.sleep(1.0) # Longer wait for activation
                
                # Double check frontmost application
                try:
                    current_front = NSWorkspace.sharedWorkspace().frontmostApplication()
                    logging.info(f"Frontmost app BEFORE PASTE: {current_front.localizedName() if current_front else 'Unknown'}")
                except Exception as e:
                    logging.error(f"Failed to check frontmost app: {e}")

                time.sleep(0.5)
                native_paste()
                logging.info("Sent native Paste command (Quartz).")
                rumps.notification("AI Rewrite", "✓ Done", f"Pasted using {provider.title()}.")
                
                # Step 5: Restore original clipboard
                if original_clipboard:
                    # Conservative 2-second delay to ensure the OS and target app 
                    # have fully processed the paste event before swapping the clipboard back.
                    time.sleep(2.0) 
                    ai_rewrite.set_clipboard(original_clipboard)
                    logging.info("Restored original clipboard.")
                
                self.update_clipboard_menu()
                
            except Exception as e:
                logging.error(f"AI execution exception: {e}")
                rumps.alert("Execution Error", str(e))
            finally:
                self.toggle_thinking(False)

        # Run in background to keep UI alive
        threading.Thread(target=worker, daemon=True).start()

    def update_clipboard_menu(self):
        """Populate the Clipboard History submenu."""
        try:
            items = []
            if os.path.exists(ai_rewrite.HISTORY_PATH):
                with open(ai_rewrite.HISTORY_PATH, "r") as f:
                    history = json.load(f)
                    seen = set()
                    count = 0
                    for entry in history:
                        text = entry.get("rewritten", "").strip()
                        if text and text not in seen:
                            seen.add(text)
                            display_text = (text[:40] + '...') if len(text) > 40 else text
                            menu_item = rumps.MenuItem(display_text, callback=self._copy_history_item)
                            menu_item.full_text = text
                            items.append(menu_item)
                            count += 1
                        if count >= 10: break
            
            if not items:
                items.append(rumps.MenuItem("No history yet"))
            
            self.history_submenu.update(items)
            
        except Exception as e:
            logging.error(f"Failed to update clipboard menu: {e}")

    def _copy_history_item(self, sender):
        """Copy historical item back to clipboard."""
        if hasattr(sender, 'full_text'):
            ai_rewrite.set_clipboard(sender.full_text)
            rumps.notification("AI Rewrite", "Copied", "Text copied back to clipboard.")

    def quick_fix(self, _):
        """Quick grammar and coherence fix."""
        self._copy_process_paste("coherent")
    
    def make_professional(self, _):
        """Rewrite as professional, detailed response."""
        self._copy_process_paste("longer")
    
    def make_coherent(self, _):
        """Clean up and make coherent."""
        self._copy_process_paste("coherent")
    
    def make_roast(self, _):
        """Counter and roast the text."""
        self._copy_process_paste("roast")
    
    def custom_instructions(self, _):
        """Show dialog for custom instructions."""
        # Show dialog for custom prompt (using ai_rewrite's helper)
        try:
            native_copy()
            time.sleep(0.3)
            # Use ai_rewrite's dialog helper
            style, custom_prompt = ai_rewrite.show_menu_with_custom_prompt()
            if style:
                self._copy_process_paste(style, custom_prompt)
        except Exception as e:
            logging.error(f"Custom instructions error: {e}")
            
    def view_history(self, _):
        """Open history file."""
        if os.path.exists(ai_rewrite.HISTORY_PATH):
            subprocess.run(['open', ai_rewrite.HISTORY_PATH])
        else:
            rumps.alert("No history found yet.")

    def update_keys(self, _):
        """Run the key discovery and test suite with force refresh."""
        rumps.notification("AI Rewrite", "Testing Keys", "Probing Gopass for working API keys...")
        self._bg_test_keys(show_alert=True, force_refresh=True)

    def _bg_test_keys(self, show_alert=False, force_refresh=False):
        def worker():
            try:
                # Use force_refresh only when explicitly requested (e.g. via 'Update & Test Keys')
                report = ai_rewrite.test_all_keys(force_refresh=force_refresh)
                
                self.model_status = report
                self._update_status_labels()
                self.update_menu_checkmarks() # Refresh checkmarks for new labels
                
                if show_alert:
                    working = [k for k, v in report.items() if v == "Working"]
                    failed = [k for k, v in report.items() if v != "Working"]
                    msg = f"Working: {', '.join(working) if working else 'None'}\n"
                    if failed:
                        msg += f"Failed: {', '.join(failed)}"
                    rumps.alert("Key Test Report", msg)
            except Exception as e:
                logging.error(f"Key test failed: {e}")
                if show_alert:
                    rumps.alert("Error", f"Failed to run key test: {e}")
        
        threading.Thread(target=worker, daemon=True).start()

if __name__ == "__main__":
    AIRewriteMenuBar().run()
