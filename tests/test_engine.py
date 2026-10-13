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


# ---- factory kill and approve (modelled on `clips kill` and `clips approve`)
import os, subprocess, sys, time
from factory.runner.lock import is_busy
from factory.stages.context import Context
def run_cli(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = cli.main(list(args))
    return rc, out.getvalue()
eq(run_cli("kill"), (0, "NONE No run is active.\n"))                            # nothing running: it says so
eq(run_cli("approve")[0], 1)
state.save_job_info("kill-test", {"job": "datadomine"}); state.set_status("kill-test", "running", "Working on a piece")
child = subprocess.Popen([sys.executable, "-c", "from factory.runner.lock import FactoryLock; l = FactoryLock(); l.acquire(); import time; time.sleep(120)",
                          "-m", "factory.cli", "_run", "kill-test"], start_new_session=True, env={**os.environ, "PYTHONPATH": str(Path(cli.__file__).parent.parent)})
for _ in range(50):                                                              # the child takes the lock
    if is_busy():
        break
    time.sleep(0.2)
assert is_busy()
rc, out = run_cli("kill")
eq(rc, 0); has(out, "KILLED kill-test")
assert not is_busy(); assert child.wait(timeout=5) is not None                    # the process and the lock are gone
st = state.get_status("kill-test"); eq(st["state"], "stopped"); has(st["message"], "Stopped by factory kill while: Working on a piece", "factory resume kill-test")
# approve: only a run that stopped at the scene-list gate goes on
ctx = Context("kill-test"); ctx["scenes_gate_open"] = True; ctx.save()
rc, out = run_cli("approve")
eq(rc, 0); has(out, "Resuming on the HP"); eq(state.get_status("kill-test")["state"], "waiting")
state.set_status("kill-test", "stopped", "x"); state.mark_done("kill-test", "approve")     # already approved: nothing waits
eq(run_cli("approve")[0], 1)

# X-04: no em dash is left in the engine's code or prompts, except the four places that handle the article's own text
root = Path(cli.__file__).parent
allowed = {"textfix.py", "stages/ingest/common.py", "stages/scenes/common.py", "stages/storyboard/steps.py", "stages/storyboard/figures.py",
           "stages/assembly/steps.py"}
left = [str(p.relative_to(root)) for p in list(root.rglob("*.py")) + list(root.rglob("*.txt")) + [root.parent / "bin" / "factory"]
        if "—" in p.read_text() and str(p.relative_to(root)) not in allowed]
eq(left, [])
print("engine: all tests pass")
