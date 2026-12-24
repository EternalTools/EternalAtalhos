# -*- mode: python ; coding: utf-8 -*-
# SPDX-License-Identifier: MIT
# EternalAtalhos.spec - receita do PyInstaller.
#
#   pyinstaller EternalAtalhos.spec --noconfirm --clean     ->  dist\EternalAtalhos\EternalAtalhos.exe
#
# No Windows basta dar dois cliques em Gerar_EXE.bat. Só vão os pedaços do Qt que ele usa (janelas e QtNetwork,
# que garante um EternalAtalhos ligado por vez).
import sys

ICONE = "EternalAtalhos.ico" if sys.platform == "win32" else None

a = Analysis(
    ["EternalAtalhos.py"],
    pathex=["."],
    binaries=[],
    datas=[("EternalAtalhos.ico", "."), ("icone.png", "."), ("LICENSE", "."), ("README.pt-BR.md", "."),
           ("CHANGELOG.md", ".")],
    hiddenimports=["EternalAtalhos_idioma", "EternalAtalhos_en"],
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "scipy", "pandas", "numpy", "IPython", "pytest", "PIL",
              "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtQml", "PySide6.QtQuick",
              "PySide6.QtMultimedia", "PySide6.QtPdf", "PySide6.Qt3DCore", "PySide6.QtCharts",
              "PySide6.QtDataVisualization", "PyQt5", "PyQt6", "PySide2"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="EternalAtalhos", debug=False, strip=False, upx=False,
          console=False, icon=ICONE)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="EternalAtalhos")
