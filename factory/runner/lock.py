"""The factory lock: only one run at a time (Rev 5 §4)."""
import fcntl

from .. import config


class LockBusy(Exception):
    """Another run already holds the lock."""


class FactoryLock:
    def __init__(self, path=config.LOCK_FILE):
        self.path = path
        self._fh = None

    def acquire(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fh = open(self.path, "a+")
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            fh.close()
            raise LockBusy()
        self._fh = fh

    def release(self):
        if self._fh:
            fcntl.flock(self._fh, fcntl.LOCK_UN)
            self._fh.close()
            self._fh = None


def is_busy() -> bool:
    lock = FactoryLock()
    try:
        lock.acquire()
    except LockBusy:
        return True
    lock.release()
    return False
