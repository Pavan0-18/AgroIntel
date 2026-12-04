"""AgroIntel core research and production package."""

import importlib.util
from pathlib import Path
import sys
import types

__version__ = "1.0.0"

# Absolute repository root regardless of whether repo is checked out as 'AgroIntel/' or 'src/' (e.g. Render)
PROJECT_ROOT = Path(__file__).resolve().parents[1]

if __name__ == "src" and "AgroIntel" not in sys.modules:
    if importlib.util.find_spec("AgroIntel") is None:
        _pkg = types.ModuleType("AgroIntel")
        _pkg.__path__ = [str(PROJECT_ROOT)]
        _pkg.__package__ = "AgroIntel"
        sys.modules["AgroIntel"] = _pkg
        sys.modules["AgroIntel.src"] = sys.modules[__name__]
