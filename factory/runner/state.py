"""Run status and saved progress, stored as small JSON files.

States: waiting, running, paused, needs_you, done, stopped.
"""
import json
import os
from datetime import datetime

from .. import config


def _write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2))
    os.replace(tmp, path)   # atomic: readers never see a half-written file


def _read_json(path, default):
    try:
        return json.loads(path.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def run_dir(run_id):
    return config.RUNS_DIR / run_id


def save_job_info(run_id, info):
    _write_json(run_dir(run_id) / "job.json", info)


def load_job_info(run_id):
    return _read_json(run_dir(run_id) / "job.json", None)


def set_status(run_id, state, message, **extra):
    data = {
        "run_id": run_id,
        "state": state,
        "message": message,
        "updated": datetime.now().isoformat(timespec="seconds"),
        **extra,
    }
    _write_json(run_dir(run_id) / "status.json", data)
    _write_json(config.CURRENT_FILE, data)


def get_status(run_id=None):
    if run_id:
        return _read_json(run_dir(run_id) / "status.json", None)
    return _read_json(config.CURRENT_FILE, None)


def done_pieces(run_id):
    return _read_json(run_dir(run_id) / "progress.json", {"done": []})["done"]


def mark_done(run_id, piece):
    done = done_pieces(run_id)
    if piece not in done:
        done.append(piece)
    _write_json(run_dir(run_id) / "progress.json", {"done": done})
