from setuptools import setup

APP = ['src/app.py']
DATA_FILES = [
    ('assets', ['assets/icon.png']),
    ('src', ['src/ai_rewrite.py', 'src/.env'])
]
OPTIONS = {
    'argv_emulation': False,
    'plist': {
        'LSUIElement': True, # Status bar only
        'CFBundleIconFile': 'assets/icon.png',
        'CFBundleName': 'AI Rewrite',
        'CFBundleDisplayName': 'AI Rewrite',
        'CFBundleIdentifier': 'com.structcrew.airewrite',
        'CFBundleVersion': '3.0.0',
        'CFBundleShortVersionString': '3.0.0',
    },
    'packages': ['rumps', 'openai', 'anthropic', 'groq', 'dotenv', 'AppKit', 'cohere'],
    'includes': ['google.generativeai'],
    'excludes': ['PyInstaller', 'PyQt6', 'PyQt5', 'PySide6', 'PySide2'],
    'iconfile': 'assets/icon.png',
}

setup(
    app=APP,
    data_files=DATA_FILES,
    options={'py2app': OPTIONS},
    setup_requires=['py2app'],
)
