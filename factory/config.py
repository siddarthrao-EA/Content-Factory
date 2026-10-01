"""Paths and safety thresholds (Rev 5 §4). HP side."""
import os
from pathlib import Path

HOME = Path.home()
FACTORY_HOME = Path(os.environ.get("FACTORY_HOME", HOME / "factory"))
REPOS_DIR = Path(os.environ.get("FACTORY_REPOS", HOME / "repos"))

STATE_DIR = FACTORY_HOME / "state"
RUNS_DIR = STATE_DIR / "runs"
LOCK_FILE = STATE_DIR / "factory.lock"
CURRENT_FILE = STATE_DIR / "current.json"
SIMULATE_FILE = STATE_DIR / "simulate.json"   # test-only: fake temperature / memory
LOGS_DIR = FACTORY_HOME / "logs"
INBOX_DIR = FACTORY_HOME / "inbox"            # Siddarth's drops — never moved or deleted by the system
MEDIA_DIR = FACTORY_HOME / "media"            # working media (never in Git)

# Channel repos (Rev 5 §11). Each holds channel.yaml, profile, theme and episodes/.
CHANNEL_REPOS = {
    "datadomine": REPOS_DIR / "DataDomine",
}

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
    "model": 22.0,          # loading the model from scratch
    "model-loaded": 2.0,    # the model is already in memory (later pieces of the same batch)
}

WAIT_POLL_S = 15             # how often a waiting job re-checks health

# Git (Rev 5 §11): only the recipe and images up to 10 MB each.
GIT_MAX_FILE_MB = 10

# Model context (Rev 5 §5). Intake estimates tokens; Ingest gets the exact count free.
NUM_CTX = 16384
TOKENS_PER_WORD_ESTIMATE = 1.45   # measured on the pilot: ~6,300 tokens / 4,502 words
TOKEN_WARN = 12000                # leaves room in NUM_CTX for instructions and answers

# Ollama (Rev 5 §5): the only text model, called locally on the HP.
OLLAMA_URL = os.environ.get("FACTORY_OLLAMA_URL", "http://localhost:11434")
MODEL = "gemma4:26b"
MODEL_OPTIONS = {"num_ctx": NUM_CTX, "num_gpu": 0, "temperature": 0.2}
BATCH_KEEP_ALIVE = "30m"          # stay loaded between pieces of one batch; unloaded at the end
MODEL_TIMEOUT_S = 3600            # a cold read of a long article can take ~15 min plus writing
MODEL_RETRIES = 2                 # then flag and continue (Rev 3 rule)
