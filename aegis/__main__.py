import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
_src = os.path.join(_here, "..", "SOURCE")
if os.path.isdir(_src) and _src not in sys.path:
    sys.path.insert(0, os.path.abspath(_src))
if getattr(sys, "frozen", False):  # PyInstaller bundle: rsalab is bundled at top level
    pass

from aegis.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
