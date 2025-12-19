import pystray
from PIL import Image
import os
import subprocess
import json
import time
import pyperclip
try:
    import keyboard
except ImportError:
    keyboard = None

# Constants
CONFIG_PATH = os.path.expanduser("~/.ai_rewrite_config.json")
SCRIPT_PATH = os.path.join(os.path.dirname(__file__), "ai_rewrite.py")
ICON_PATH = os.path.join(os.path.dirname(__file__), "..", "assets", "logo.png")

def load_config():
    try:
        with open(CONFIG_PATH, "r") as f:
            return json.load(f).get("model", "gemini")
    except:
        return "gemini"

def save_config(model):
    with open(CONFIG_PATH, "w") as f:
        json.dump({"model": model}, f)

def run_rewrite(style, custom_prompt=None):
    # Simulate Copy
    if keyboard:
        keyboard.press_and_release('ctrl+c')
    time.sleep(0.3)

    # Call script
    cmd = ["python", SCRIPT_PATH, "--clipboard"]
    if style == "custom" and custom_prompt:
        cmd += ["--style", "custom", "--custom-prompt", custom_prompt]
    else:
        cmd += ["--style", style]
    
    subprocess.run(cmd, capture_output=True)

    # Simulate Paste
    time.sleep(0.3)
    if keyboard:
        keyboard.press_and_release('ctrl+v')

def on_clicked(icon, item):
    model = str(item).lower()
    if "gemini" in model: save_config("gemini")
    elif "openai" in model: save_config("openai")
    elif "claude" in model: save_config("claude")

# Create Menu
menu = pystray.Menu(
    pystray.MenuItem("⚡ Quick Fix", lambda: run_rewrite("coherent")),
    pystray.MenuItem("✨ Make Professional", lambda: run_rewrite("longer")),
    pystray.MenuItem("📝 Make Coherent", lambda: run_rewrite("coherent")),
    pystray.Menu.SEPARATOR,
    pystray.MenuItem("Model: Gemini", on_clicked, checked=lambda item: load_config() == "gemini"),
    pystray.MenuItem("Model: OpenAI", on_clicked, checked=lambda item: load_config() == "openai"),
    pystray.MenuItem("Model: Claude", on_clicked, checked=lambda item: load_config() == "claude"),
    pystray.Menu.SEPARATOR,
    pystray.MenuItem("Exit", lambda icon, item: icon.stop())
)

# Load Icon
try:
    image = Image.open(ICON_PATH)
except:
    image = Image.new('RGB', (64, 64), color=(73, 109, 137))

icon = pystray.Icon("AI Rewrite", image, "AI Rewrite", menu)

# Register Hotkeys if supported
if keyboard:
    keyboard.add_hotkey('ctrl+shift+x', lambda: run_rewrite("coherent"))

if __name__ == "__main__":
    icon.run()
