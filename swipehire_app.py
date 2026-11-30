"""
==============================================================================
SwipeHire Public Mobile Launcher (for Streamlit Community Cloud)
==============================================================================
Why this tiny launcher file lives at the repository root:
  My full SwipeHire app is neatly organised inside:
    Week 09 - Final Project_Job Market for Data Engineers/Part 6 - SwipeHire App/Step 1 - SwipeHire Streamlit App/
  However, Streamlit Community Cloud runs `pip install -r` on the folder path
  unquoted, so spaces and `-` in folder names cause a pip parsing error.
  Putting this 12-line launcher at the repo root (no spaces!) lets Streamlit
  Community Cloud boot cleanly using the root requirements.txt while keeping
  all of my project files cleanly organised inside Week 09!
"""

import os
import runpy
import sys

APP_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "Week 09 - Final Project_Job Market for Data Engineers",
    "Part 6 - SwipeHire App",
    "Step 1 - SwipeHire Streamlit App",
)

# Add my Week 09 app folder to Python's import path so `import backend` resolves cleanly
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

# Execute my main SwipeHire app.py
runpy.run_path(os.path.join(APP_DIR, "app.py"), run_name="__main__")
