"""Runs one job piece by piece, under the lock, with health gates (Rev 5 §4).

- Before every piece: wait until free memory and temperature allow it.
- During the run: a background heat monitor; if the HP stays at or above
  PAUSE_TEMP_C for PAUSE_AFTER_S, the job pauses at the next save point.
- After every piece: progress is saved, so a restart skips finished pieces.
"""
import logging
import threading
import time
import traceback

from .. import config
from . import health, state
from .lock import FactoryLock, LockBusy


class StopRun(Exception):
    """A deliberate stop with a plain-English reason (e.g. a duplicate article)."""


class Job:
    """Base class. Subclasses set `kind` and implement pieces() and run_piece().

    kind_for(piece) lets a job use different memory rules per piece
    (e.g. "light" for Intake, "model" for Ingest). summary() may return the
    final status message.
    """
    kind = "light"
    name = "job"

    def __init__(self, run_id, info):
        self.run_id = run_id
        self.info = info

    def pieces(self) -> list[str]:
        raise NotImplementedError

    def run_piece(self, piece: str, log: logging.Logger) -> None:
        raise NotImplementedError

    def kind_for(self, piece: str) -> str:
        return self.kind

    def summary(self) -> str | None:
        return None


class HeatMonitor(threading.Thread):
    def __init__(self, log):
        super().__init__(daemon=True)
        self.log = log
        self.too_hot = threading.Event()
        self._halt = threading.Event()
        self._hot_since = None

    def run(self):
        while not self._halt.is_set():
            t = health.cpu_temp_c()
            now = time.monotonic()
            if t is not None and t >= config.PAUSE_TEMP_C:
                if self._hot_since is None:
                    self._hot_since = now
                elif now - self._hot_since >= config.PAUSE_AFTER_S and not self.too_hot.is_set():
                    self.log.warning("HP at %.0f °C for %ds: will pause at next save point", t, config.PAUSE_AFTER_S)
                    self.too_hot.set()
            else:
                self._hot_since = None
            self._halt.wait(config.TEMP_SAMPLE_S)

    def reset(self):
        self._hot_since = None
        self.too_hot.clear()

    def stop(self):
        self._halt.set()


def _wait_until_healthy(job, log, label, kind):
    """Block until memory and temperature allow the next piece. Returns once healthy."""
    need = config.MIN_FREE_GB.get(kind, config.MIN_FREE_GB["light"])
    announced = None
    while True:
        free = health.free_memory_gb()
        temp = health.cpu_temp_c()
        reasons = []
        if free < need:
            reasons.append(f"only {free:.1f} GB memory free; this step needs {need:.0f} GB")
        if temp is not None and temp >= config.START_MAX_TEMP_C:
            reasons.append(f"HP at {temp:.0f} °C; steps start below {config.START_MAX_TEMP_C:.0f} °C")
        if not reasons:
            if temp is None and not getattr(job, "_warned_temp", False):
                log.warning("Temperature unreadable: continuing without the heat check")
                job._warned_temp = True
            return
        msg = f"Waiting before {label}: " + "; ".join(reasons)
        if msg != announced:
            log.info(msg)
            state.set_status(job.run_id, "waiting", msg)
            announced = msg
        time.sleep(config.WAIT_POLL_S)


def _logger(run_id):
    config.LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log = logging.getLogger(f"factory.{run_id}")
    log.setLevel(logging.INFO)
    if not log.handlers:
        h = logging.FileHandler(config.LOGS_DIR / f"{run_id}.log")
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%Y-%m-%d %H:%M:%S"))
        log.addHandler(h)
    return log


def run_job(job: Job) -> int:
    log = _logger(job.run_id)
    lock = FactoryLock()
    try:
        lock.acquire()
    except LockBusy:
        msg = "Another run is already in progress; this one was not started."
        log.error(msg)
        state.set_status(job.run_id, "stopped", msg)
        return 3

    monitor = HeatMonitor(log)
    monitor.start()
    try:
        done = set(state.done_pieces(job.run_id))
        log.info("Run %s started: %s (%d pieces already done)", job.run_id, job.name, len(done))
        if health.turbo_on():
            # Said, never enforced: the run goes on, and the heat gates still guard it (Rev 6.1 X-08).
            msg = ("Turbo mode is ON on the HP, so renders will run hot and may wait to cool. "
                   "The no-turbo service should keep it off: sudo systemctl enable --now no-turbo")
            log.warning(msg)
            state.set_status(job.run_id, "running", msg)
        while True:
            # Re-read the list every time: later stages add pieces once earlier ones
            # have revealed the article's shape (e.g. one Ingest piece per section).
            pieces = job.pieces()
            todo = [p for p in pieces if p not in done]
            if not todo:
                break
            piece = todo[0]
            total = len(pieces)
            label = f"{job.name} {pieces.index(piece) + 1}/{total} ({piece})"
            if monitor.too_hot.is_set():
                msg = f"Paused for heat before {label}; resumes below {config.START_MAX_TEMP_C:.0f} °C"
                log.info(msg)
                state.set_status(job.run_id, "paused", msg)
                monitor.reset()
            _wait_until_healthy(job, log, label, job.kind_for(piece))
            monitor.reset()   # the gate already enforced the heat rule for this piece
            state.set_status(job.run_id, "running", f"Working on {label}", done=len(done), total=total)
            log.info("Start %s", label)
            job.run_piece(piece, log)
            state.mark_done(job.run_id, piece)
            done.add(piece)
            log.info("Done %s", label)
        total = len(done)
        msg = job.summary() or f"{job.name} finished ({total} pieces)"
        state.set_status(job.run_id, "done", msg, done=total, total=total)
        log.info(msg)
        return 0
    except StopRun as e:
        log.error("Stopped: %s", e)
        state.set_status(job.run_id, "stopped", str(e))
        return 1
    except Exception as e:
        log.error("Stopped: %s\n%s", e, traceback.format_exc())
        state.set_status(job.run_id, "stopped", f"Stopped with an error: {e}. Details in the run log.")
        return 1
    finally:
        monitor.stop()
        lock.release()
