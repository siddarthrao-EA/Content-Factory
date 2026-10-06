"""Piece 2: episode folder, untouched original, metadata.yaml (Rev 3 §8 naming rules)."""
import re
import shutil
from datetime import datetime
from pathlib import Path

from ...runner.core import StopRun
from .common import channel_settings, episodes_dir, existing_episodes, read_yaml, write_yaml

GENERATED = ["source", "intake.json", "intake_receipt.md"]   # what Intake owns inside an episode


def _slug(name):
    s = re.sub(r"[^a-z0-9]+", "-", Path(name).stem.lower()).strip("-")
    return s[:40].strip("-") or "untitled"


def run(job, ctx, log):
    channel = job.info["channel"]
    settings = channel_settings(channel)
    now = datetime.now().isoformat(timespec="seconds")

    if ctx.get("replace_dir"):
        d = Path(ctx["replace_dir"])
        for name in GENERATED:
            p = d / name
            if p.is_dir():
                shutil.rmtree(p)
            elif p.exists():
                p.unlink()
        meta = read_yaml(d / "metadata.yaml")
        meta.setdefault("history", []).append(
            {"time": now, "event": "Intake redone (--replace)", "run": job.run_id, "source_sha256": ctx["sha256"]})
    else:
        if not ctx.get("new_dir"):
            # Choose once and remember it, so a crash mid-piece can't use up a second number.
            used = {e["number"] for e in existing_episodes(channel)} | set(settings.get("retired_episodes") or [])
            n = max(used, default=0) + 1
            ctx["new_dir"] = str(episodes_dir(channel) / f"ep{n:02d}-{_slug(ctx['source_name'])}")
            ctx["new_number"] = n
            ctx.save()
        d = Path(ctx["new_dir"])
        n = ctx["new_number"]
        if (d / "metadata.yaml").exists() and read_yaml(d / "metadata.yaml").get("created_by_run") != job.run_id:
            raise StopRun(f"{d.name} already exists and belongs to another run. Nothing was changed.")
        meta = {
            "id": f"{settings.get('prefix', channel[:2])}-ep{n:02d}",
            "channel": channel,
            "episode": n,
            "folder": d.name,
            "created": now,
            "created_by_run": job.run_id,
            "history": [{"time": now, "event": "Intake started", "run": job.run_id}],
            "approvals": [],
        }

    src_dir = d / "source"
    src_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ctx["source_path"], src_dir / ctx["source_name"])
    meta.update({"source_name": ctx["source_name"], "source_sha256": ctx["sha256"],
                 "stage": "intake", "updated": now})
    if job.info.get("url"):                       # factory start ... --url=<address> (Rev 6.1 P-14)
        meta["canonical_url"] = job.info["url"]
    write_yaml(d / "metadata.yaml", meta)

    ctx["episode_dir"] = str(d)
    ctx["episode_id"] = meta["id"]
    log.info("Episode %s at %s", meta["id"], d)
