"""Health checks: free memory and CPU temperature (Rev 5 §4).

For testing, ~/factory/state/simulate.json can override readings, e.g.
    {"temp_c": 85}          -> pretend the HP is at 85 °C
    {"free_gb": 0.5}        -> pretend only 0.5 GB is free
    {"turbo": true}         -> pretend turbo mode is on
Delete the file to return to real readings.
"""
import json
import re
import subprocess

from .. import config


def _simulated() -> dict:
    try:
        return json.loads(config.SIMULATE_FILE.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def free_memory_gb() -> float:
    sim = _simulated()
    if "free_gb" in sim:
        return float(sim["free_gb"])
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / (1024 * 1024)
    raise RuntimeError("Could not read MemAvailable from /proc/meminfo")


TURBO_FILE = "/sys/devices/system/cpu/intel_pstate/no_turbo"


def turbo_on() -> bool | None:
    """True if the processor's turbo mode is on, False if off, None if it can't be read (Rev 6.1 X-08).
    Test override: {"turbo": true} in simulate.json."""
    sim = _simulated()
    if "turbo" in sim:
        return bool(sim["turbo"])
    try:
        with open(TURBO_FILE) as f:
            return f.read().strip() == "0"       # the file holds 1 when turbo is OFF
    except OSError:
        return None


def cpu_temp_c() -> float | None:
    """CPU package temperature, or None if it can't be read."""
    sim = _simulated()
    if "temp_c" in sim:
        return float(sim["temp_c"])
    try:
        out = subprocess.run(["sensors"], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    m = re.search(r"Package id 0:\s*\+?([\d.]+)", out)
    return float(m.group(1)) if m else None
