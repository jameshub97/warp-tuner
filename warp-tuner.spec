# -*- mode: python ; coding: utf-8 -*-
# PyInstaller build for a single-file Warp Tuner app.
#
#   pip install -r requirements.txt pyinstaller
#   pyinstaller warp-tuner.spec
#
# The app appears in dist/. Build on each operating system you want to support:
# PyInstaller can't build a Windows app on a Mac, or the other way round.

a = Analysis(
    ["run.py"],
    pathex=[],
    binaries=[],
    # The page templates must be bundled with the app (see BASE_DIR in app.py).
    datas=[("templates", "templates")],
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=["pytest", "playwright"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="WarpTuner",
    debug=False,
    strip=False,
    upx=False,
    # Keep a console window: it shows the address and closing it stops the app.
    console=True,
)
