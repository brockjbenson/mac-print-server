# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_dynamic_libs, collect_all

# --- Bundle resources into the macOS .app ---
datas = [
    ("icons/*.png", "icons"),   # just "icons", NOT "Resources/icons"
    ("config.json", "."),       # root of Resources, not "Resources"
]

binaries = []
hiddenimports = []

# ✅ Collect playwright’s dynamic libs & resources
binaries += collect_dynamic_libs("playwright")
tmp_ret = collect_all("playwright")
datas += tmp_ret[0]
binaries += tmp_ret[1]
hiddenimports += tmp_ret[2]

a = Analysis(
    ["app.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="HTW Print Server",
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
    icon=["app_icon.icns"],  # ✅ your main app icon
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="HTW Print Server",
)

app = BUNDLE(
    coll,
    name="HTW Print Server.app",
    icon="app_icon.icns",
    bundle_identifier="com.htw.printserver",
    info_plist={
        "NSHighResolutionCapable": True,
        "LSUIElement": True,  # ✅ menu bar only
    },
)
