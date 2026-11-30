# Windows: double-click this file to start Pickle (no black command window).
# Keep it in the same folder as frog_buddy.py.
import os
import runpy

here = os.path.dirname(os.path.abspath(__file__))
runpy.run_path(os.path.join(here, "frog_buddy.py"), run_name="__main__")
