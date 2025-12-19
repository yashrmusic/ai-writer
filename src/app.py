#!/usr/bin/env python3
"""
AI Rewrite Menu Bar App
One-click text rewriting from the menu bar.
"""

import rumps
import json
import os
import subprocess
import time

CONFIG_PATH = os.path.expanduser("~/.ai_rewrite_config.json")
DEFAULT_MODEL = "gemini"
SCRIPT_PATH = "/Users/yashrakhiani/.gemini/antigravity/scratch/ai_rewrite.py"

class AIRewriteMenuBar(rumps.App):
    def __init__(self):
        super(AIRewriteMenuBar, self).__init__("AI", quit_button=None)
        self.current_model = self.load_config()
        self.menu = [
            rumps.MenuItem("⚡ Quick Fix", callback=self.quick_fix),
            rumps.MenuItem("✨ Make Professional", callback=self.make_professional),
            rumps.MenuItem("📝 Make Coherent", callback=self.make_coherent),
            rumps.MenuItem("✏️ Custom Instructions...", callback=self.custom_instructions),
            None,  # Separator
            rumps.MenuItem("Model: " + self.current_model.title(), callback=None),
            rumps.MenuItem("  → Gemini", callback=self.select_gemini),
            rumps.MenuItem("  → OpenAI", callback=self.select_openai),
            rumps.MenuItem("  → Claude", callback=self.select_claude),
            None,  # Separator
            rumps.MenuItem("Quit", callback=rumps.quit_application)
        ]
        self.update_menu_checkmarks()
    
    def load_config(self):
        try:
            with open(CONFIG_PATH, "r") as f:
                config = json.load(f)
                return config.get("model", DEFAULT_MODEL)
        except (FileNotFoundError, json.JSONDecodeError):
            return DEFAULT_MODEL
    
    def save_config(self, model):
        config = {"model": model}
        with open(CONFIG_PATH, "w") as f:
            json.dump(config, f)
        self.current_model = model
        self.update_menu_checkmarks()
    
    def update_menu_checkmarks(self):
        self.menu["  → Gemini"].state = 1 if self.current_model == "gemini" else 0
        self.menu["  → OpenAI"].state = 1 if self.current_model == "openai" else 0
        self.menu["  → Claude"].state = 1 if self.current_model == "claude" else 0
    
    def select_gemini(self, _):
        self.save_config("gemini")
    
    def select_openai(self, _):
        self.save_config("openai")
    
    def select_claude(self, _):
        self.save_config("claude")
    
    def _copy_process_paste(self, style, custom_prompt=None):
        """Copy selection, process with AI, paste result."""
        # Step 1: Copy selected text
        subprocess.run(['osascript', '-e', 'tell application "System Events" to keystroke "c" using command down'], capture_output=True)
        time.sleep(0.3)
        
        # Step 2: Process with AI
        if custom_prompt:
            # Write custom prompt to temp file
            with open("/tmp/ai_custom_prompt.txt", "w") as f:
                f.write(custom_prompt)
            subprocess.run(["/usr/local/bin/python3", SCRIPT_PATH, "--clipboard", "--style", "custom", "--custom-prompt", custom_prompt], capture_output=True, text=True)
        else:
            subprocess.run(["/usr/local/bin/python3", SCRIPT_PATH, "--clipboard", "--style", style], capture_output=True, text=True)
        
        # Step 3: Paste result
        time.sleep(0.2)
        subprocess.run(['osascript', '-e', 'tell application "System Events" to keystroke "v" using command down'], capture_output=True)
    
    def quick_fix(self, _):
        """Quick grammar and coherence fix."""
        self._copy_process_paste("coherent")
    
    def make_professional(self, _):
        """Rewrite as professional, detailed response."""
        self._copy_process_paste("longer")
    
    def make_coherent(self, _):
        """Clean up and make coherent."""
        self._copy_process_paste("coherent")
    
    def custom_instructions(self, _):
        """Show dialog for custom instructions."""
        # Copy first
        subprocess.run(['osascript', '-e', 'tell application "System Events" to keystroke "c" using command down'], capture_output=True)
        time.sleep(0.3)
        
        # Show dialog for custom prompt
        try:
            result = subprocess.check_output([
                'osascript', '-e',
                'tell application "System Events" to display dialog "What should I do with this text?" default answer "" with title "AI Rewrite" buttons {"Cancel", "Go"} default button "Go"'
            ], text=True, stderr=subprocess.STDOUT)
            
            # Extract the answer
            if "text returned:" in result:
                custom_prompt = result.split("text returned:")[1].strip()
                if custom_prompt:
                    # Process with custom prompt
                    subprocess.run(["/usr/local/bin/python3", SCRIPT_PATH, "--clipboard", "--style", "custom", "--custom-prompt", custom_prompt], capture_output=True, text=True)
                    time.sleep(0.2)
                    subprocess.run(['osascript', '-e', 'tell application "System Events" to keystroke "v" using command down'], capture_output=True)
        except:
            pass

if __name__ == "__main__":
    AIRewriteMenuBar().run()
