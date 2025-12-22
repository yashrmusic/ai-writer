#!/usr/bin/env python3
import sys
import os
import argparse
import subprocess
import logging

# --- Configuration ---
# API Keys: Set these as environment variables or in a .env file in the same directory as this script.
def get_gopass_key(path):
    """Retrieve key from gopass without prompts."""
    try:
        # Use absolute path to gopass since Finder-launched apps have limited PATH
        gopass_path = '/opt/homebrew/bin/gopass'
        # Pass HOME so gopass can find its config
        env = os.environ.copy()
        env['HOME'] = os.path.expanduser('~')
        result = subprocess.run(
            [gopass_path, 'show', '--password', path], 
            capture_output=True, text=True, timeout=10, env=env
        )
        if result.returncode == 0:
            return result.stdout.strip()
        else:
            logging.warning(f"gopass failed for {path}: {result.stderr}")
    except Exception as e:
        logging.error(f"gopass exception for {path}: {e}")
    return None

def load_keys(force_refresh=False):
    """Load keys from Cache, Env, .env, or Gopass."""
    cache_path = os.path.expanduser("~/.ai_rewrite_keys.json")
    
    # Try Cache first if not forcing refresh
    if not force_refresh and os.path.exists(cache_path):
        try:
            with open(cache_path, "r") as f:
                import json
                cache = json.load(f)
                return (
                    cache.get("openai"),
                    cache.get("anthropic"),
                    cache.get("gemini"),
                    cache.get("groq"),
                    cache.get("cohere")
                )
        except:
            pass

    # Ensure env is loaded
    try:
        from dotenv import load_dotenv
        load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
    except ImportError:
        pass

    openai = os.getenv("OPENAI_API_KEY")
    anthropic = os.getenv("ANTHROPIC_API_KEY")
    gemini = os.getenv("GEMINI_API_KEY")
    groq = os.getenv("GROQ_API_KEY")
    cohere = os.getenv("COHERE_API_KEY")
    
    # Check Gopass for missing keys if we are refreshing or they are empty
    if force_refresh or not any([openai, anthropic, gemini, groq, cohere]):
        logging.info("Refreshing keys from Gopass...")
        if not gemini: gemini = get_gopass_key("api/gemini")
        if not openai: openai = get_gopass_key("api/openai")
        if not anthropic: anthropic = get_gopass_key("api/anthropic")
        if not groq: groq = get_gopass_key("api/groq")
        if not cohere: cohere = get_gopass_key("api/cohere")
        
        # Save to cache
        try:
            with open(cache_path, "w") as f:
                import json
                json.dump({
                    "openai": openai,
                    "anthropic": anthropic,
                    "gemini": gemini,
                    "groq": groq,
                    "cohere": cohere
                }, f)
        except:
            pass
    
    return openai, anthropic, gemini, groq, cohere

def test_all_keys(force_refresh=True):
    """Tests all available keys and returns a report."""
    results = {}
    test_prompt = "Say 'OK'"
    system_prompt = "Test mode."
    
    # Reload keys (force refresh only when requested)
    global OPENAI_API_KEY, ANTHROPIC_API_KEY, GEMINI_API_KEY, GROQ_API_KEY, COHERE_API_KEY
    OPENAI_API_KEY, ANTHROPIC_API_KEY, GEMINI_API_KEY, GROQ_API_KEY, COHERE_API_KEY = load_keys(force_refresh=force_refresh)
    
    providers = {
        "gemini": call_gemini,
        "openai": call_openai,
        "groq": call_groq,
        "claude": call_anthropic,
        "cohere": call_cohere
    }
    
    for name, func in providers.items():
        try:
            logging.info(f"Testing {name}...")
            res = func(test_prompt, system_prompt)
            if res and "Error" not in res:
                results[name] = "Working"
                logging.info(f"{name} test passed.")
            else:
                results[name] = f"Failed: {res[:50]}..."
                logging.warning(f"{name} test failed: {res}")
        except Exception as e:
            results[name] = f"Exception: {str(e)[:50]}"
            logging.error(f"{name} test exception: {e}")
            
    return results

try:
    OPENAI_API_KEY, ANTHROPIC_API_KEY, GEMINI_API_KEY, GROQ_API_KEY, COHERE_API_KEY = load_keys()
except Exception:
    OPENAI_API_KEY = ANTHROPIC_API_KEY = GEMINI_API_KEY = GROQ_API_KEY = COHERE_API_KEY = None

# Default Models
MODEL_OPENAI = "gpt-4o"
MODEL_CLAUDE = "claude-3-5-sonnet-20240620"
MODEL_GEMINI = "gemini-2.0-flash-lite"
MODEL_GROQ = "llama-3.3-70b-versatile"
MODEL_COHERE = "command-r-plus-08-2024"

CONFIG_PATH = os.path.expanduser("~/.ai_rewrite_config.json")
HISTORY_PATH = os.path.expanduser("~/.ai_rewrite_history.json")

class HistoryManager:
    """Manages internal log of rewrites."""
    @staticmethod
    def log(original, rewritten, style, model):
        try:
            import json
            import time
            os.makedirs(os.path.dirname(HISTORY_PATH), exist_ok=True)
            
            entry = {
                "timestamp": time.time(),
                "time_human": time.ctime(),
                "style": style,
                "model": model,
                "original": original,
                "rewritten": rewritten
            }
            
            history = []
            if os.path.exists(HISTORY_PATH):
                with open(HISTORY_PATH, "r") as f:
                    history = json.load(f)
            
            history.insert(0, entry)  # Newest first
            history = history[:100]  # Keep last 100
            
            with open(HISTORY_PATH, "w") as f:
                json.dump(history, f, indent=2)
        except Exception as e:
            logging.error(f"History logging failed: {e}")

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
    """Read text from system clipboard using pbpaste on macOS."""
    if platform.system() == "Darwin":
        try:
            result = subprocess.check_output(['pbpaste'], text=True, timeout=2)
            return result
        except: return ""
    try:
        import pyperclip
        return pyperclip.paste()
    except: return ""

def set_clipboard(text):
    """Write text to system clipboard using pbcopy on macOS."""
    if platform.system() == "Darwin":
        try:
            process = subprocess.Popen(['pbcopy'], stdin=subprocess.PIPE)
            process.communicate(input=text.encode('utf-8'))
            return True
        except: return False
    try:
        import pyperclip
        pyperclip.copy(text)
        return True
    except: return False

def activate_front_app():
    """Focuses the previously active application."""
    applescript = 'tell application "System Events" to set frontmost of first process whose frontmost is true to true'
    # More specifically, if we know the app name we could use that. 
    # But often the goal is just to "switch back" after the menu closes.
    try:
        subprocess.run(['osascript', '-e', 'tell application "System Events" to key code 48 using {command down}'], capture_output=True) # Cmd+Tab
    except:
        pass

def applescript_copy():
    """Send Cmd+C via AppleScript."""
    script = 'tell application "System Events" to keystroke "c" using command down'
    subprocess.run(['osascript', '-e', script])

def applescript_paste():
    """Send Cmd+V via AppleScript."""
    script = 'tell application "System Events" to keystroke "v" using command down'
    subprocess.run(['osascript', '-e', script])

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
        "chat": "Rewrite this as a casual, friendly message suitable for chat apps. Keep it concise and natural.",
        "roast": "Counter-argue the following text. Identify the main points and provide strong, witty, and sharp rebuttals for each. Support the opposing side of the debate with persuasive language and style. Roast the logic of the original text."
    }
    return prompts.get(style, prompts["coherent"])

def detect_app_context():
    """Detects the frontmost application and returns the appropriate style."""
    applescript = 'tell application "System Events" to get name of first application process whose frontmost is true'
    try:
        result = subprocess.check_output(['osascript', '-e', applescript], text=True, stderr=subprocess.DEVNULL).strip()
        logging.info(f"Detected app: {result}")
        
        # Map apps to context
        email_apps = ["Mail", "Outlook", "Spark", "Gmail", "Mailspring", "Airmail", "Superhuman"]
        chat_apps = ["WhatsApp", "Messages", "Slack", "Telegram", "Discord", "Signal", "Microsoft Teams", "Slack"]
        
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

def call_groq(text, system_prompt):
    try:
        from groq import Groq
    except ImportError:
        return "Error: 'groq' module not found. Run: pip3 install groq"

    if not GROQ_API_KEY:
        return "Error: GROQ_API_KEY not found."

    client = Groq(api_key=GROQ_API_KEY)
    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt + "\n\nIMPORTANT: Output ONLY the rewritten text. No quotes/preamble."},
                {"role": "user", "content": text}
            ],
            model=MODEL_GROQ,
        )
        return chat_completion.choices[0].message.content.strip()
    except Exception as e:
        return f"Groq Error: {str(e)}"

def call_cohere(text, system_prompt):
    try:
        import cohere
    except ImportError:
        return "Error: 'cohere' module not found. Run: pip3 install cohere"

    if not COHERE_API_KEY:
        return "Error: COHERE_API_KEY not found."

    client = cohere.ClientV2(api_key=COHERE_API_KEY)
    try:
        response = client.chat(
            model=MODEL_COHERE,
            messages=[
                {"role": "system", "content": system_prompt + "\n\nIMPORTANT: Output ONLY the rewritten text. No quotes/preamble."},
                {"role": "user", "content": text}
            ]
        )
        return response.message.content[0].text.strip()
    except Exception as e:
        return f"Cohere Error: {str(e)}"

import logging
import subprocess

# Setup logging
log_file = os.path.join(os.path.expanduser("~"), "ai_rewrite_debug.log")
logging.basicConfig(filename=log_file, level=logging.DEBUG, 
                    format='%(asctime)s - %(levelname)s - %(message)s')

# ... (Configuration block remains, assume Imports are at top)

def perform_rewrite(input_text, style="coherent", model=None, custom_prompt=None):
    """Core rewrite logic, returns (rewritten_text, used_provider) or (None, None)."""
    if not input_text or not input_text.strip():
        logging.error("No input text provided")
        return None, None

    # Get provider from config if not forced
    provider = model if model else load_model_from_config()
    logging.info(f"Using provider: {provider}")

    # Get prompt
    if custom_prompt:
        system_prompt = f"Follow this instruction for the text: {custom_prompt}"
    else:
        system_prompt = get_instruction(style)
    
    # Add output instruction
    system_prompt += "\n\nIMPORTANT: Output ONLY the result. No quotes, preambles, or explanations."
    
    rewritten_text = ""
    
    # Priority list for fallback (Groq first since Gemini has quota issues)
    providers = ["groq", "gemini", "cohere", "openai", "claude"]
    if provider in providers:
        providers.remove(provider)
        providers.insert(0, provider)
    
    for current_provider in providers:
        logging.info(f"Attempting rewrite with {current_provider}")
        try:
            if current_provider == "openai":
                res = call_openai(input_text, system_prompt)
            elif current_provider == "claude":
                res = call_anthropic(input_text, system_prompt)
            elif current_provider == "gemini":
                res = call_gemini(input_text, system_prompt)
            elif current_provider == "groq":
                res = call_groq(input_text, system_prompt)
            elif current_provider == "cohere":
                res = call_cohere(input_text, system_prompt)
            else:
                res = ""
            
            if res and not res.startswith("Error"):
                rewritten_text = res
                provider = current_provider
                logging.info(f"Success with {current_provider}")
                break
            else:
                logging.warning(f"{current_provider} failed: {res}")
        except Exception as e:
            logging.error(f"{current_provider} exception: {e}")
            continue

    if rewritten_text:
        HistoryManager.log(input_text, rewritten_text, style, provider)
        return rewritten_text, provider
    
    return None, None

def main():
    logging.info("Script started via CLI")
    parser = argparse.ArgumentParser(description="AI Rewrite - Universal")
    parser.add_argument("text", nargs="?", help="Text to rewrite.")
    parser.add_argument("--quick", "-q", action="store_true", help="Quick fix mode (no popup)")
    parser.add_argument("--menu", action="store_true", help="Menu mode (show options)")
    parser.add_argument("--test-keys", action="store_true", help="Test all API keys and exit")
    parser.add_argument("--clipboard", "-c", action="store_true", help="Clipboard mode (read/write clipboard)")
    parser.add_argument("--style", "-s", default="coherent", help="Rewrite style.")
    parser.add_argument("--model", "-m", choices=["openai", "claude", "gemini", "groq", "cohere"], help="Force specific model.")
    parser.add_argument("--custom-prompt", help="Custom instruction for AI.")
    args = parser.parse_args()

    if args.test_keys:
        import json
        results = test_all_keys()
        print(json.dumps(results, indent=2))
        return

    # Get input text
    input_text = args.text
    
    if args.clipboard:
        input_text = get_clipboard()
    elif not input_text and not sys.stdin.isatty():
        input_text = sys.stdin.read()
    
    if not input_text:
        return

    style = args.style
    custom_prompt = args.custom_prompt
    
    if args.menu:
        style, custom_prompt = show_menu_with_custom_prompt()
        if not style: return

    rewritten, provider = perform_rewrite(input_text, style, args.model, custom_prompt)
    
    if rewritten:
        if args.clipboard:
            set_clipboard(rewritten)
            show_notification("AI Rewrite", f"✓ Done with {provider}! Paste with ⌘V")
        else:
            sys.stdout.write(rewritten)
    else:
        if args.clipboard:
            show_notification("AI Rewrite", "Failed to rewrite text.")
        else:
            sys.stdout.write(input_text)

if __name__ == "__main__":
    main()
