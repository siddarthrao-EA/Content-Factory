"""HP-side command line. Called by bin/factory-hp (and, over SSH, by the Mac's `factory`).

  factory-hp start <channel> <file.docx | test> [--replace] [--url=<address of the essay>]
                                                  hand a run to the background, return at once
                                                  (--replace: redo Intake into the existing episode
                                                  for this file name, keeping its number;
                                                  --url: the essay's own address, used in posts,
                                                  blog and description; works with --from as well)
  factory-hp start <channel> <epNN> --from=<stage>
                                                  rerun an existing episode from <stage> onward
                                                  (ingest, scenes, metadata, voice, storyboard, visuals or assembly), reusing earlier stages' files
  factory-hp status [--short] [run_id]            what's happening (short = "state|message")
  factory-hp resume <run_id>                      restart a stopped run; finished pieces are skipped
"""
import re
import subprocess
import sys
from datetime import datetime

import yaml

from . import config
from .jobs import JOBS
from .runner import state
from .runner.core import run_job
from .runner.lock import is_busy
from .stages.context import Context

# The file each stage needs from the stage before it (for --from=<stage>).
NEEDS = {"ingest": "intake.json", "scenes": "ingest.json", "metadata": "script.json", "voice": "script.json", "storyboard": "voice.json",
         "visuals": "storyboard.json", "assembly": "visuals.json"}
ALIASES = {"script": "scenes"}                    # the old name of the stage still works

BUILT_CHANNELS = {"test", "datadomine"}   # grows as channels are built


def _spawn(run_id):
    """Start the run in its own background process so SSH returns immediately."""
    config.LOGS_DIR.mkdir(parents=True, exist_ok=True)
    out = open(config.LOGS_DIR / f"{run_id}.stdout", "a")
    subprocess.Popen(
        [sys.executable, "-m", "factory.cli", "_run", run_id],
        stdin=subprocess.DEVNULL, stdout=out, stderr=out,
        start_new_session=True,
    )


def _episode_folder(channel, source):
    root = config.CHANNEL_REPOS.get(channel)
    m = re.fullmatch(r"ep(\d+)", source)
    if not (root and m):
        return None
    hits = sorted((root / "episodes").glob(f"ep{int(m.group(1)):02d}-*"))
    return hits[0] if hits else None


def cmd_start(channel, source, flags):
    if channel not in BUILT_CHANNELS:
        print(f"Channel '{channel}' isn't built yet. Available now: {', '.join(sorted(BUILT_CHANNELS))}.")
        return 2
    start_from = next((f.split("=", 1)[1] for f in flags if f.startswith("--from=")), None)
    start_from = ALIASES.get(start_from, start_from)
    url = next((f.split("=", 1)[1].strip() for f in flags if f.startswith("--url=")), None)
    unknown = [f for f in flags if f != "--replace" and not f.startswith(("--from=", "--url="))]
    if unknown:
        print(f"Unknown option: {' '.join(unknown)}. Options: --replace, --from=<stage>, --url=<address>.")
        return 2
    if url is not None and not re.match(r"^https?://\S+$", url):
        print("Not started: --url must be a full web address starting with http:// or https://, with no spaces.")
        return 2
    episode = None
    if start_from is not None:
        if start_from not in NEEDS:
            print(f"--from must be one of: {', '.join(NEEDS)}.")
            return 2
        episode = _episode_folder(channel, source)
        if not episode:
            print(f"Not started: no episode '{source}' in the {channel} repo (use the number, e.g. ep01).")
            return 2
        if not (episode / NEEDS[start_from]).is_file():
            print(f"Not started: {episode.name} has no {NEEDS[start_from]} yet, so it can't start from {start_from}.")
            return 2
    elif channel != "test":
        path = config.INBOX_DIR / channel / source
        if not path.is_file():
            print(f"Not started: can't find '{source}' in factory/inbox/{channel}/.")
            return 2
    if is_busy():
        cur = state.get_status() or {}
        print(f"Not started: another run is in progress ({cur.get('run_id', 'unknown')}: {cur.get('message', '')}).")
        return 3
    run_id = datetime.now().strftime("%Y%m%d-%H%M%S") + f"-{channel}"
    job_name = "test" if channel == "test" else channel
    state.save_job_info(run_id, {"channel": channel, "source": source, "job": job_name,
                                 "replace": "--replace" in flags, "from": start_from, "url": url})
    if episode:
        if url:                                   # an existing episode: record the address at once
            meta_path = episode / "metadata.yaml"
            meta = yaml.safe_load(meta_path.read_text()) or {}
            meta["canonical_url"] = url
            meta_path.write_text(yaml.safe_dump(meta, sort_keys=False, allow_unicode=True, width=100))
        ctx = Context(run_id)
        ctx["episode_dir"] = str(episode)
        ctx["episode_id"] = yaml.safe_load((episode / "metadata.yaml").read_text())["id"]
        ctx.save()
    state.set_status(run_id, "waiting", "Queued on the HP")
    _spawn(run_id)
    print(f"Started on the HP. RUN_ID={run_id}")
    return 0


def _detect_interrupted(st):
    """A run that says it's active but no longer holds the lock was interrupted (crash, reboot)."""
    if st["state"] in ("waiting", "running", "paused") and not is_busy():
        age = (datetime.now() - datetime.fromisoformat(st["updated"])).total_seconds()
        if age > 30:   # grace period: a just-started run may not hold the lock yet
            st = {**st, "state": "stopped",
                  "message": f"Interrupted while: {st['message']}. Resume with: factory-hp resume {st['run_id']}"}
    return st


def cmd_status(args):
    short = "--short" in args
    ids = [a for a in args if not a.startswith("--")]
    st = state.get_status(ids[0] if ids else None)
    if not st:
        print("idle|Nothing has run yet" if short else "Nothing has run yet.")
        return 0
    st = _detect_interrupted(st)
    if short:
        print(f"{st['state']}|{st['message']}")
        return 0
    busy = "yes" if is_busy() else "no"
    progress = f"  ({st['done']}/{st['total']} pieces)" if "total" in st else ""
    print(f"Run:      {st['run_id']}\nState:    {st['state']}{progress}\nMessage:  {st['message']}\n"
          f"Updated:  {st['updated']}\nLock held: {busy}")
    return 0


def cmd_resume(run_id):
    info = state.load_job_info(run_id)
    if not info:
        print(f"No run called {run_id}.")
        return 2
    if is_busy():
        print("Not resumed: another run is in progress.")
        return 3
    state.set_status(run_id, "waiting", "Resuming on the HP")
    _spawn(run_id)
    print(f"Resuming on the HP. RUN_ID={run_id}")
    return 0


def cmd_run(run_id):
    info = state.load_job_info(run_id)
    job = JOBS[info["job"]](run_id, info)
    return run_job(job)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print(__doc__)
        return 1
    cmd, rest = argv[0], argv[1:]
    if cmd == "start" and len(rest) >= 2:
        return cmd_start(rest[0], rest[1], rest[2:])
    if cmd == "status":
        return cmd_status(rest)
    if cmd == "resume" and len(rest) == 1:
        return cmd_resume(rest[0])
    if cmd == "_run" and len(rest) == 1:
        return cmd_run(rest[0])
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
