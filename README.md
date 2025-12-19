# AI Rewrite Tool ✍️✨

A powerful, system-wide AI text rewriting tool for Mac and Windows. Rewrite, professionalize, or fix grammar in any app (WhatsApp, Mail, Slack, etc.) with a single click or keyboard shortcut.

![Logo](assets/logo.png)

## Features
- **One-Click Fix**: Select text and click "Quick Fix" to instantly improve grammar and clarity.
- **Context Aware**: Automatically detects the app you're in (Mail, WhatsApp, etc.) to match the tone.
- **Custom Prompts**: Tell the AI exactly what to do with your text.
- **Multi-Model Support**: Switch between Google Gemini, OpenAI (GPT-4), and Anthropic Claude.
- **Universal Clipboard Mode**: Works in apps that block standard macOS services (like WhatsApp Desktop).

## Installation (macOS)
1. **Prerequisites**: Python 3.9+ installed.
2. **Setup**:
   - Run `pip install openai anthropic google-generativeai rumps`
   - Move `AI Rewrite.app` to your `/Applications` folder.
3. **Shortcuts**:
   - Standard Service: `⌘/` (Command + /)
   - Clipboard Mode: `⌘⇧X` (Command + Shift + X)

## Installation (Windows)
1. Install Python 3.9+.
2. Run `pip install openai anthropic google-generativeai pystray pyperclip keyboard`
3. Launch `src/app_windows.py`.

## Configuration
Add your API keys to `src/ai_rewrite.py`. Use the Menu Bar icon to switch models.

## License
MIT
