import pystray
from PIL import Image
import os
import subprocess
import json
import time
import threading
import pyperclip
import logging
import tkinter as tk
from tkinter import simpledialog

try:
    import keyboard
except ImportError:
    keyboard = None

# Setup logging
log_file = os.path.expanduser("~/.ai_rewrite_win_debug.log")
logging.basicConfig(filename=log_file, level=logging.DEBUG, 
                    format='%(asctime)s - %(levelname)s - %(message)s')

# Constants
CONFIG_PATH = os.path.expanduser("~/.ai_rewrite_config.json")
SCRIPT_PATH = os.path.join(os.path.dirname(__file__), "ai_rewrite.py")
ICON_PATH = os.path.join(os.path.dirname(__file__), "..", "assets", "icon.png")

# Import ai_rewrite directly for logic
try:
    import ai_rewrite
    logging.info("ai_rewrite module imported successfully")
except Exception as e:
    logging.error(f"Failed to import ai_rewrite: {e}")

def load_config():
    try:
        with open(CONFIG_PATH, "r") as f:
            return json.load(f).get("model", "groq")
    except:
        return "groq"

def save_config(model):
    with open(CONFIG_PATH, "w") as f:
        json.dump({"model": model}, f)
    global current_model
    current_model = model

current_model = load_config()

def run_rewrite_flow(style, custom_prompt=None):
    """Background worker for rewrite flow."""
    def worker():
        logging.info(f"Starting Windows rewrite: style={style}")
        
        try:
            # Step 1: Backup clipboard and Copy
            original_clipboard = pyperclip.paste()
            
            if keyboard:
                keyboard.press_and_release('ctrl+c')
            
            # Wait for clipboard to change
            time.sleep(0.4)
            input_text = pyperclip.paste()
            
            if not input_text or input_text == original_clipboard:
                # Retry copy once
                if keyboard: keyboard.press_and_release('ctrl+c')
                time.sleep(0.4)
                input_text = pyperclip.paste()

            if not input_text or not input_text.strip():
                logging.warning("No text detected for rewrite.")
                return

            # Step 2: Rewrite using core logic
            rewritten, provider = ai_rewrite.perform_rewrite(
                input_text, 
                style=style, 
                model=current_model, 
                custom_prompt=custom_prompt
            )

            if rewritten:
                logging.info(f"Rewrite success with {provider}")
                
                # Step 3: Paste result
                pyperclip.copy(rewritten)
                time.sleep(0.4)
                
                if keyboard:
                    keyboard.press_and_release('ctrl+v')
                
                # Step 4: Restore original clipboard
                time.sleep(1.5)
                pyperclip.copy(original_clipboard)
                logging.info("Restored original clipboard.")
            else:
                logging.warning("AI Rewrite failed.")
                
        except Exception as e:
            logging.error(f"Windows rewrite error: {e}")

    threading.Thread(target=worker, daemon=True).start()

def get_custom_prompt():
    """Show a simple popup for custom instructions."""
    root = tk.Tk()
    root.withdraw() # Hide main window
    root.attributes("-topmost", True)
    prompt = simpledialog.askstring("AI Rewrite", "What should I do with the selected text?", parent=root)
    root.destroy()
    if prompt:
        run_rewrite_flow("custom", custom_prompt=prompt)

def on_model_select(icon, item):
    model = str(item).lower().split(" ")[-1].strip("()")
    save_config(model)

# Create Tray Icon
def create_menu():
    return pystray.Menu(
        pystray.MenuItem("⚡ Quick Fix", lambda: run_rewrite_flow("coherent")),
        pystray.MenuItem("✨ Make Professional", lambda: run_rewrite_flow("longer")),
        pystray.MenuItem("📝 Make Coherent", lambda: run_rewrite_flow("coherent")),
        pystray.MenuItem("🔥 Roast & Counter", lambda: run_rewrite_flow("roast")),
        pystray.MenuItem("✏️ Custom Instructions...", get_custom_prompt),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(f"Model: Gemini", lambda icon, item: save_config("gemini"), checked=lambda item: current_model == "gemini"),
        pystray.MenuItem(f"Model: OpenAI", lambda icon, item: save_config("openai"), checked=lambda item: current_model == "openai"),
        pystray.MenuItem(f"Model: Claude", lambda icon, item: save_config("claude"), checked=lambda item: current_model == "claude"),
        pystray.MenuItem(f"Model: Groq", lambda icon, item: save_config("groq"), checked=lambda item: current_model == "groq"),
        pystray.MenuItem(f"Model: Cohere", lambda icon, item: save_config("cohere"), checked=lambda item: current_model == "cohere"),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Exit", lambda icon, item: icon.stop())
    )

try:
    image = Image.open(ICON_PATH)
except:
    image = Image.new('RGB', (64, 64), color=(73, 109, 137))

icon = pystray.Icon("AI Rewrite", image, "AI Rewrite", menu=create_menu())

if __name__ == "__main__":
    logging.info("Starting Windows Tray App")
    icon.run()
