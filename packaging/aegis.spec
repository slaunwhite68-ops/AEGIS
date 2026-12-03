# PyInstaller spec for AEGIS (Windows and Linux). Build from the repository root:
#   pyinstaller --noconfirm --clean packaging/aegis.spec
# Produces dist/AEGIS/ (one-folder build; faster start-up and easier to inspect than one-file).
import os, sys
ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
block_cipher = None
a = Analysis(
    [os.path.join(ROOT, "packaging", "aegis_launcher.py")],
    pathex=[ROOT, os.path.join(ROOT, "SOURCE")],
    binaries=[],
    datas=[(os.path.join(ROOT, "docs", "aegis"), "docs")],
    hiddenimports=["rsalab", "rsalab.keygen", "rsalab.verify", "rsalab.special", "rsalab.ecm", "rsalab.primality",
                   "rsalab.schnorr_bkz", "aegis.ui.app", "aegis.ui.pages", "matplotlib.backends.backend_qtagg",
                   "reportlab.graphics.barcode.common", "reportlab.graphics.barcode.code128"],
    excludes=["tkinter", "PyQt5", "PyQt6", "PySide2", "IPython", "jupyter", "pkg_resources", "setuptools",
              "scipy", "pandas", "pytest", "sympy",
              "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineQuick", "PySide6.QtWebView",
              "PySide6.QtWebChannel", "PySide6.QtWebSockets", "PySide6.QtQuick", "PySide6.QtQuick3D", "PySide6.QtQml",
              "PySide6.QtQuickWidgets", "PySide6.QtQuickControls2", "PySide6.Qt3DCore", "PySide6.Qt3DRender",
              "PySide6.Qt3DExtras", "PySide6.Qt3DInput", "PySide6.Qt3DLogic", "PySide6.Qt3DAnimation",
              "PySide6.QtMultimedia", "PySide6.QtMultimediaWidgets", "PySide6.QtCharts", "PySide6.QtDataVisualization",
              "PySide6.QtGraphs", "PySide6.QtPdf", "PySide6.QtPdfWidgets", "PySide6.QtBluetooth", "PySide6.QtNfc",
              "PySide6.QtPositioning", "PySide6.QtLocation", "PySide6.QtSensors", "PySide6.QtSerialPort",
              "PySide6.QtSql", "PySide6.QtTest", "PySide6.QtDesigner", "PySide6.QtHelp", "PySide6.QtSpatialAudio",
              "PySide6.QtRemoteObjects", "PySide6.QtScxml", "PySide6.QtStateMachine", "PySide6.QtTextToSpeech",
              "PySide6.QtHttpServer", "PySide6.QtNetworkAuth", "PySide6.QtOpenGL", "PySide6.QtOpenGLWidgets",
              "PySide6.QtSvgWidgets", "PySide6.QtUiTools", "PySide6.QtAxContainer", "PySide6.QtConcurrent"],
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="AEGIS", debug=False, strip=False, upx=False,
          console=False if sys.platform == "win32" else True,
          version=os.path.join(ROOT, "packaging", "version_info.txt") if sys.platform == "win32" else None)
coll = COLLECT(exe, a.binaries, a.zipfiles, a.datas, strip=False, upx=False, name="AEGIS")
