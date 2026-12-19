"""Compatibility entry. Keep the repository examples/graphics directory."""
import sys
from pathlib import Path

_examples = Path(__file__).resolve().parents[3] / "examples"
if not (_examples / "graphics" / "sprites.py").is_file():
    raise ImportError("Restore examples/graphics from the same Library checkout")
sys.path.insert(0, str(_examples))
from graphics.sprites import *  # re-export the historical scripting API

if __name__ == "__main__":
    main()
