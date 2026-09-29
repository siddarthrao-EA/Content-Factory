"""Phase 0 test job: six 10-second pieces (about one minute in total)."""
import time

from ..runner.core import Job


class TestJob(Job):
    kind = "test"
    name = "Test job"

    def pieces(self):
        return [f"piece-{n}" for n in range(1, 7)]

    def run_piece(self, piece, log):
        time.sleep(10)
        log.info("%s complete", piece)
