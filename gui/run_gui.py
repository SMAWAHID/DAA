"""DAA Project Part 4: launch the Divide & Conquer Visualizer.

Run from the project folder:  python gui/run_gui.py [optional/path/to/dataset.txt]
"""
import os
import sys

# This file lives inside the gui package, so put the project folder on the path
# to make "python gui/run_gui.py" work as well as "python -m gui.run_gui".
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gui.app import main  # noqa: E402

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
