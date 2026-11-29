"""Launch Study Assistant with:  python run.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from qtui.main import run

if __name__ == "__main__":
    sys.exit(run())
