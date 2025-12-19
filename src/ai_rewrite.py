#!/usr/bin/env python3
import sys
import os
import argparse
import subprocess
import logging

# --- Configuration ---
# set these env vars in your ~/.zshrc or replace them with strings here if you want to hardcode them.
OPENAI_API_KEY = "YOUR_OPENAI_API_KEY"
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY") 
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"

# Default Models
MODEL_OPENAI = "gpt-4o"
MODEL_CLAUDE = "claude-3-5-sonnet-20240620"
MODEL_GEMINI = "gemini-flash-latest"

CONFIG_PATH = os.path.expanduser("~/.ai_rewrite_config.json")

def load_model_from_config():
    """Load the selected model from the menu bar app config."""
    try:
        import json
        with open(CONFIG_PATH, "r") as f:
            config = json.load(f)
            return config.get("model", "gemini")
    except (FileNotFoundError, json.JSONDecodeError):
        return "gemini"  # Default

import platform

def get_clipboard():
    """Read text from system clipboard."""
    try:
        import pyperclip
        return pyperclip.paste()
    except ImportError:
        if platform.system() == "Darwin":
            try:
                result = subprocess.check_output(['pbpaste'], text=True)
                return result
            except: return ""
        return ""

def set_clipboard(text):
    """Write text to system clipboard."""
    try:
        import pyperclip
        pyperclip.copy(text)
        return True
    except ImportError:
        if platform.system() == "Darwin":
            try:
                process = subprocess.Popen(['pbcopy'], stdin=subprocess.PIPE)
                process.communicate(input=text.encode('utf-8'))
                return True
            except: return False
        return False

def show_notification(title, message):
    """Show cross-platform notification."""
    if platform.system() == "Darwin":
        applescript = f'display notification "{message}" with title "{title}"'
        subprocess.run(['osascript', '-e', applescript], capture_output=True)
    elif platform.system() == "Windows":
        try:
            from win10toast import ToastNotifier
            toaster = ToastNotifier()
            toaster.show_toast(title, message, duration=5, threaded=True)
        except ImportError:
            # Fallback to simple print or tkinter message if needed
            print(f"Notification: {title} - {message}")

def get_instruction(style):
    prompts = {
        "coherent": "Rewrite the following text to be more clear, coherent, and well-structured. Fix any grammar issues. Keep it concise.",
        "longer": "Rewrite the following text to be more detailed, professional, and comprehensive. Expand on the key points while keeping it well-organized.",
        "professional": "Rewrite the following text to be professional, polite, and corporate-appropriate.",
        "casual": "Rewrite the following text to be casual, friendly, and conversational.",
        "reply": "Read the following message and generate a helpful, appropriate reply. The reply should be natural and address the key points in the message.",
        "shorter": "Shorten the following text while retaining the core message.",
        "email": "Rewrite this as a professional email. Be polite, clear, and appropriately formal. Fix grammar.",
        "chat": "Rewrite this as a casual, friendly message suitable for chat apps. Keep it concise and natural."
    }
    return prompts.get(style, prompts["coherent"])

def detect_app_context():
    """Detects the frontmost application and returns the appropriate style."""
    applescript = 'tell application "System Events" to get name of first application process whose frontmost is true'
    try:
        result = subprocess.check_output(['osascript', '-e', applescript], text=True, stderr=subprocess.DEVNULL).strip()
        logging.info(f"Detected app: {result}")
        
        # Map apps to context
        email_apps = ["Mail", "Outlook", "Spark", "Gmail", "Mailspring", "Airmail"]
        chat_apps = ["WhatsApp", "Messages", "Slack", "Telegram", "Discord", "Signal", "Microsoft Teams"]
        
        for app in email_apps:
            if app.lower() in result.lower():
                return "email"
        for app in chat_apps:
            if app.lower() in result.lower():
                return "chat"
        
        return "coherent"
    except Exception as e:
        logging.error(f"App detection failed: {e}")
        return "coherent"

def show_style_dialog():
    """Shows a native macOS dialog to select the rewrite style."""
    temp_script = "/tmp/ai_rewrite_style_dialog.applescript"
    applescript_content = """
    tell application "System Events"
        activate
        try
            set myOptions to {"✨ Coherent (Fix & Clean)", "📝 Longer + Professional", "💬 Reply to This", "⚡ Shorter", "📧 Email Style", "🎯 Casual Chat"}
            set myChoice to choose from list myOptions with title "AI Rewrite" with prompt "What do you want to do?" default items {"✨ Coherent (Fix & Clean)"} OK button name "Go" cancel button name "Cancel"
            if myChoice is false then
                return "Cancel"
            else
                return item 1 of myChoice
            end if
        on error errMsg number errNum
            if errNum is -128 then
                return "Cancel"
            else
                return "Error: " & errMsg
            end if
        end try
    end tell
    """
    
    try:
        with open(temp_script, "w") as f:
            f.write(applescript_content)
            
        result = subprocess.check_output(['osascript', temp_script], text=True, stderr=subprocess.STDOUT).strip()
        
        if result == "Cancel" or result.startswith("Error"):
            return None
        
        # Map display name to style key
        if "Coherent" in result: return "coherent"
        elif "Longer" in result: return "longer"
        elif "Reply" in result: return "reply"
        elif "Shorter" in result: return "shorter"
        elif "Email" in result: return "email"
        elif "Casual" in result: return "chat"
        return "coherent"
    except Exception as e:
        logging.error(f"Style dialog error: {e}")
        return None

def show_menu_with_custom_prompt():
    """Shows menu with style options + custom prompt input."""
    temp_script = "/tmp/ai_rewrite_menu.applescript"
    applescript_content = """
    tell application "System Events"
        activate
        try
            set myOptions to {"✨ Coherent (Fix & Clean)", "📝 Longer + Professional", "💬 Reply to This", "⚡ Shorter", "📧 Email Style", "🎯 Casual Chat", "✏️ Custom Prompt..."}
            set myChoice to choose from list myOptions with title "AI Rewrite" with prompt "What do you want to do?" default items {"✨ Coherent (Fix & Clean)"} OK button name "Go" cancel button name "Cancel"
            if myChoice is false then
                return "CANCEL"
            else
                return item 1 of myChoice
            end if
        on error errMsg number errNum
            return "CANCEL"
        end try
    end tell
    """
    
    try:
        with open(temp_script, "w") as f:
            f.write(applescript_content)
            
        result = subprocess.check_output(['osascript', temp_script], text=True, stderr=subprocess.STDOUT).strip()
        
        if result == "CANCEL":
            return None, None
        
        # If custom prompt, show text input dialog
        if "Custom" in result:
            prompt_script = """
            tell application "System Events"
                activate
                set userPrompt to text returned of (display dialog "What should I do with the selected text?" default answer "" with title "Custom AI Prompt" buttons {"Cancel", "Go"} default button "Go")
                return userPrompt
            end tell
            """
            temp_prompt = "/tmp/ai_rewrite_prompt.applescript"
            with open(temp_prompt, "w") as f:
                f.write(prompt_script)
            try:
                custom = subprocess.check_output(['osascript', temp_prompt], text=True, stderr=subprocess.STDOUT).strip()
                return "custom", custom
            except:
                return None, None
        
        # Map display name to style key
        if "Coherent" in result: return "coherent", None
        elif "Longer" in result: return "longer", None
        elif "Reply" in result: return "reply", None
        elif "Shorter" in result: return "shorter", None
        elif "Email" in result: return "email", None
        elif "Casual" in result: return "chat", None
        return "coherent", None
    except Exception as e:
        logging.error(f"Menu error: {e}")
        return None, None

def show_selection_dialog():
    """Shows a native macOS dialog to select the model."""
    # Write to a fresh temp file every time to ensure no quoting issues via CLI/Stdin
    temp_script = "/tmp/ai_rewrite_dialog.applescript"
    # Using 'System Events' ensures the dialog gets focus
    applescript_content = """
    tell application "System Events"
        activate
        try
            set myOptions to {"GPT-4o (OpenAI)", "Claude 3.5 Sonnet (Anthropic)", "Gemini 1.5 Pro (Google)"}
            set myChoice to choose from list myOptions with title "Rewrite with AI" with prompt "Select AI Model:" default items {"GPT-4o (OpenAI)"} OK button name "Rewrite" cancel button name "Cancel"
            if myChoice is false then
                return "Cancel"
            else
                return item 1 of myChoice
            end if
        on error errMsg number errNum
            if errNum is -128 then
                return "Cancel"
            else
                return "Error: " & errMsg
            end if
        end try
    end tell
    """
    
    try:
        with open(temp_script, "w") as f:
            f.write(applescript_content)
            
        # Run it
        result = subprocess.check_output(['osascript', temp_script], text=True, stderr=subprocess.STDOUT).strip()
        
        if result == "Cancel" or result.startswith("Error"):
            logging.info(f"Dialog cancelled or error: {result}")
            return None
            
        return result
    except subprocess.CalledProcessError as e:
        logging.error(f"Osascript failed: {e.output}")
        return None
    except Exception as e:
        logging.error(f"Dialog exception: {e}")
        return None

def call_openai(text, system_prompt):
    try:
        from openai import OpenAI
    except ImportError:
        return "Error: 'openai' module not found. Run: pip3 install openai"
    
    if not OPENAI_API_KEY:
        return "Error: OPENAI_API_KEY not found."

    client = OpenAI(api_key=OPENAI_API_KEY)
    try:
        response = client.chat.completions.create(
            model=MODEL_OPENAI,
            messages=[
                {"role": "system", "content": system_prompt + "\n\nIMPORTANT: Output ONLY the rewritten text. No quotes/preamble."},
                {"role": "user", "content": text}
            ],
            temperature=0.7,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"OpenAI Error: {str(e)}"

def call_anthropic(text, system_prompt):
    try:
        import anthropic
    except ImportError:
        return "Error: 'anthropic' module not found. Run: pip3 install anthropic"

    if not ANTHROPIC_API_KEY:
        return "Error: ANTHROPIC_API_KEY not found."

    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    try:
        message = client.messages.create(
            model=MODEL_CLAUDE,
            max_tokens=1024,
            system=system_prompt + "\n\nIMPORTANT: Output ONLY the rewritten text. No quotes/preamble.",
            messages=[
                {"role": "user", "content": text}
            ]
        )
        return message.content[0].text.strip()
    except Exception as e:
        return f"Anthropic Error: {str(e)}"

def call_gemini(text, system_prompt):
    try:
        import google.generativeai as genai
    except ImportError:
        return "Error: 'google-generativeai' module not found. Run: pip3 install google-generativeai"

    if not GEMINI_API_KEY:
        return "Error: GEMINI_API_KEY not found."

    genai.configure(api_key=GEMINI_API_KEY)
    try:
        model = genai.GenerativeModel(MODEL_GEMINI)
        # Gemini often chats better if the system prompt is part of the flow or strict instruction
        full_prompt = f"{system_prompt}\n\nIMPORTANT: Output ONLY the rewritten text. No quotes/preamble.\n\nText to rewrite:\n{text}"
        response = model.generate_content(full_prompt)
        return response.text.strip()
    except Exception as e:
        return f"Gemini Error: {str(e)}"

import logging
import subprocess

# Setup logging
log_file = os.path.join(os.path.expanduser("~"), "ai_rewrite_debug.log")
logging.basicConfig(filename=log_file, level=logging.DEBUG, 
                    format='%(asctime)s - %(levelname)s - %(message)s')

# ... (Configuration block remains, assume Imports are at top)

def main():
    logging.info("Script started")
    parser = argparse.ArgumentParser(description="AI Rewrite - Universal")
    parser.add_argument("text", nargs="?", help="Text to rewrite.")
    parser.add_argument("--quick", "-q", action="store_true", help="Quick fix mode (no popup)")
    parser.add_argument("--menu", action="store_true", help="Menu mode (show options)")
    parser.add_argument("--clipboard", "-c", action="store_true", help="Clipboard mode (read/write clipboard)")
    parser.add_argument("--style", "-s", default="coherent", help="Rewrite style.")
    parser.add_argument("--model", "-m", choices=["openai", "claude", "gemini"], help="Force specific model.")
    parser.add_argument("--custom-prompt", help="Custom instruction for AI.")
    args = parser.parse_args()

    # Get input text
    input_text = args.text
    
    if args.clipboard:
        # Clipboard mode: read from clipboard
        input_text = get_clipboard()
        logging.info("Clipboard mode: reading from clipboard")
    elif not input_text and not sys.stdin.isatty():
        input_text = sys.stdin.read()
    
    if not input_text or not input_text.strip():
        logging.error("No input text provided")
        if args.clipboard:
            show_notification("AI Rewrite", "No text in clipboard!")
        else:
            print("Error: No text selected") 
        return

    logging.info(f"Input text length: {len(input_text)}")

    # Get provider from config
    provider = args.model if args.model else load_model_from_config()
    logging.info(f"Provider: {provider}")

    # Determine mode and style
    custom_prompt = None
    
    if args.quick:
        # Quick mode: instant grammar/coherence fix, no popup
        style = "coherent"
        logging.info("Quick mode: coherent fix")
    elif args.menu:
        # Menu mode: show options + custom prompt
        style, custom_prompt = show_menu_with_custom_prompt()
        if not style:
            sys.stdout.write(input_text)  # User cancelled
            return
        logging.info(f"Menu mode: style={style}, custom={custom_prompt}")
    else:
        # Default: use provided style or coherent
        style = args.style
        if args.custom_prompt:
            custom_prompt = args.custom_prompt
    
    # Get prompt
    if custom_prompt:
        system_prompt = f"Follow this instruction for the text: {custom_prompt}"
    else:
        system_prompt = get_instruction(style)
    
    # Add output instruction
    system_prompt += "\n\nIMPORTANT: Output ONLY the result. No quotes, preambles, or explanations."
    
    rewritten_text = ""
    if provider == "openai":
        rewritten_text = call_openai(input_text, system_prompt)
    elif provider == "claude":
        rewritten_text = call_anthropic(input_text, system_prompt)
    elif provider == "gemini":
        rewritten_text = call_gemini(input_text, system_prompt)
    
    logging.info(f"Result length: {len(rewritten_text) if rewritten_text else 0}")

    if not rewritten_text:
         logging.warning("Rewritten text was empty, falling back to original")
         if args.clipboard:
             show_notification("AI Rewrite", "Failed - text unchanged")
         else:
             sys.stdout.write(input_text)
    else:
         if args.clipboard:
             set_clipboard(rewritten_text)
             show_notification("AI Rewrite", "✓ Done! Paste with ⌘V")
         else:
             sys.stdout.write(rewritten_text)

if __name__ == "__main__":
    main()
