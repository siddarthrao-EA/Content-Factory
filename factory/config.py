"""Paths and safety thresholds (Rev 5 §4). HP side."""
import os
from pathlib import Path

HOME = Path.home()
FACTORY_HOME = Path(os.environ.get("FACTORY_HOME", HOME / "factory"))

STATE_DIR = FACTORY_HOME / "state"
RUNS_DIR = STATE_DIR / "runs"
LOCK_FILE = STATE_DIR / "factory.lock"
CURRENT_FILE = STATE_DIR / "current.json"
SIMULATE_FILE = STATE_DIR / "simulate.json"   # test-only: fake temperature / memory
LOGS_DIR = FACTORY_HOME / "logs"

# Heat rules
START_MAX_TEMP_C = 80.0      # don't start a piece at or above this
PAUSE_TEMP_C = 90.0          # sustained at or above this ...
PAUSE_AFTER_S = 60           # ... for this long -> pause at the next save point
TEMP_SAMPLE_S = 10           # how often the heat monitor samples

# Minimum free memory (GB) before a piece of each kind may start.
# Tuned as stages are built; "model" reflects the 26b measurement (~19.6 GB resident).
MIN_FREE_GB = {
    "test": 1.0,
    "light": 2.0,
    "render": 6.0,
    "voice": 8.0,
    "model": 22.0,
}

WAIT_POLL_S = 15             # how often a waiting job re-checks health
