"""Metadata outputs: youtube.json, youtube_description.txt and youtube_report.md in the episode folder."""
import json
from datetime import datetime

from ...gitsave import save as git_save
from ..intake.common import channel_repo
from .common import episode


def report(job, ctx, log):
    ep = episode(ctx)
    m = ctx["meta_titles"]
    ans = m["answer"]
    created = datetime.now().isoformat(timespec="seconds")
    data = {"episode_id": ctx["episode_id"], "run_id": job.run_id, "created": created, "titles": ans["titles"],
            "hook_lines": ans["hook_lines"], "tags": ans["tags"], "chapters": m["chapters"], "sources": m["sources"],
            "description": m["description"], "flags": m["flags"]}
    (ep / "youtube.json").write_text(json.dumps(data, indent=2, ensure_ascii=False))
    (ep / "youtube_description.txt").write_text(m["description"] + "\n")
    md = [f"# YouTube metadata: {ctx['episode_id']}", "", f"## Flags ({len(m['flags'])})", ""]
    md += [f"- {x}" for x in m["flags"]] or ["- None"]
    md += ["", "## Title options", ""] + [f"{i}. {t['text']}" for i, t in enumerate(ans["titles"], 1)]
    md += ["", "## Chapters (provisional)", ""] + [f"- {c['time']} {c['name']}" for c in m["chapters"]]
    md += ["", "## Tags", "", ", ".join(ans["tags"]), "", "## Description", "", "```", m["description"], "```", ""]
    (ep / "youtube_report.md").write_text("\n".join(md))
    ctx["meta_summary"] = {"titles": len(ans["titles"]), "chapters": len(m["chapters"]), "flags": len(m["flags"])}


def save(job, ctx, log):
    repo = channel_repo(job.info["channel"])
    ep = episode(ctx)
    head = git_save(repo, ep.relative_to(repo).as_posix(), f"{ctx['episode_id']}: Metadata (run {job.run_id})", log)
    c = ctx["meta_summary"]
    ctx["summary"] = (f"{ctx['episode_id']} Metadata done: {c['titles']} title options, {c['chapters']} chapters, {c['flags']} flags. "
                      f"Review: {ep.name}/youtube_report.md (saved to GitHub, {head})")
