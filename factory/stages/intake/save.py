"""Piece 7: commit and push the episode folder (10 MB rule enforced first)."""
from pathlib import Path

from ...gitsave import save as git_save
from .common import channel_repo


def run(job, ctx, log):
    repo = channel_repo(job.info["channel"])
    d = Path(ctx["episode_dir"])
    rel = d.relative_to(repo).as_posix()
    head = git_save(repo, rel, f"{ctx['episode_id']}: Intake (run {job.run_id})", log)
    c = ctx["summary_counts"]
    ctx["summary"] = (f"{ctx['episode_id']} Intake done: {c['words']:,} words, {c['sources']} sources, "
                      f"{c['images']} images, {c['warnings']} warnings. Receipt: {d.name}/intake_receipt.md "
                      f"(saved to GitHub, {head})")
