# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['src/app.py'],
    pathex=['src'],
    binaries=[],
    datas=[
        ('assets/icon.png', 'assets'),
    ],
    hiddenimports=['AppKit', 'rumps', 'openai', 'anthropic', 'google.generativeai', 'groq', 'dotenv', 'Quartz', 'ApplicationServices'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='AI Rewrite',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['assets/icon.png'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='AI Rewrite',
)
app = BUNDLE(
    coll,
    name='AI Rewrite.app',
    icon='assets/icon.png',
    bundle_identifier='com.structcrew.airewrite',
    info_plist={
        'LSUIElement': '1',
        'CFBundleDisplayName': 'AI Rewrite',
        'CFBundleName': 'AI Rewrite',
        'CFBundleShortVersionString': '3.5.4',
        'NSHighResolutionCapable': 'True',
        'NSAppleEventsUsageDescription': 'AI Rewrite needs to control System Events to copy and paste text.',
        'NSAccessibilityUsageDescription': 'AI Rewrite needs Accessibility access to simulate keystrokes for copy and paste.',
    },
)
