"""Jobs the runner can execute. Phase 0 has only the test job."""
from .test_job import TestJob

JOBS = {"test": TestJob}

from .datadomine import DataDomineJob  # Phase 1
JOBS["datadomine"] = DataDomineJob
