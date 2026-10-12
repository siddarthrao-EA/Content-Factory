"""Engine: the --url option (P-14), the turbo check (X-08), and no em dashes in the engine's own words (X-04)."""
import io
import json
import re
import contextlib
from pathlib import Path
from helpers import eq, has, world

ep = world()
import yaml
from factory import cli, config
from factory.runner import health, state

cli._spawn = lambda run_id: None                       # do not start a real run

def start(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = cli.main(["start", *args])
    return rc, out.getvalue()

rc, out = start("datadomine", "ep01", "--from=script", "--url=not a link")
eq(rc, 2); has(out, "--url must be a full web address")
rc, out = start("datadomine", "ep01", "--from=script", "--colour=blue")
eq(rc, 2); has(out, "--url=<address>")
rc, out = start("datadomine", "ep01", "--from=scenes", "--url=https://datadomine.substack.com/p/an-autonomous-enterprise")
eq(rc, 0)
meta = yaml.safe_load((ep / "metadata.yaml").read_text())
eq(meta["canonical_url"], "https://datadomine.substack.com/p/an-autonomous-enterprise"); eq(meta["id"], "dd-ep01")
run_id = re.search(r"RUN_ID=(\S+)", out).group(1)
eq(state.load_job_info(run_id)["url"], meta["canonical_url"])
eq(state.load_job_info(run_id)["from"], "scenes")
rc, out = start("datadomine", "ep01", "--from=script")                       # the old stage name still works
eq(rc, 0); eq(state.load_job_info(re.search(r"RUN_ID=(\S+)", out).group(1))["from"], "scenes")
rc, out = start("datadomine", "ep01", "--from=spinoffs")                     # spin-offs left the factory
eq(rc, 2); has(out, "--from must be one of")

# a new episode: Intake writes the address into the metadata it creates
from factory.stages.intake import episode as intake_episode
src = inspect = Path(intake_episode.__file__).read_text()
has(src, 'meta["canonical_url"] = job.info["url"]')

# X-08: the run says so when turbo is on, and goes on
config.SIMULATE_FILE.parent.mkdir(parents=True, exist_ok=True)
config.SIMULATE_FILE.write_text(json.dumps({"turbo": True, "temp_c": 50, "free_gb": 30}))
eq(health.turbo_on(), True)
from factory.runner.core import Job, run_job
class Two(Job):
    name = "two"
    def pieces(self): return ["a", "b"]
    def run_piece(self, piece, log): pass
eq(run_job(Two("turbo-test", {})), 0)
has((config.LOGS_DIR / "turbo-test.log").read_text(), "Turbo mode is ON", "Done two 2/2")
config.SIMULATE_FILE.write_text(json.dumps({"turbo": False, "temp_c": 50, "free_gb": 30}))
eq(health.turbo_on(), False)
config.SIMULATE_FILE.unlink()

# X-04: no em dash is left in the engine's code or prompts, except the four places that handle the article's own text
root = Path(cli.__file__).parent
allowed = {"textfix.py", "stages/ingest/common.py", "stages/scenes/common.py", "stages/storyboard/steps.py", "stages/storyboard/figures.py",
           "stages/assembly/steps.py"}
left = [str(p.relative_to(root)) for p in list(root.rglob("*.py")) + list(root.rglob("*.txt")) + [root.parent / "bin" / "factory"]
        if "—" in p.read_text() and str(p.relative_to(root)) not in allowed]
eq(left, [])
print("engine: all tests pass")
