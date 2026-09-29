"""Jobs the runner can execute. Phase 0 has only the test job."""
from .test_job import TestJob

JOBS = {"test": TestJob}
