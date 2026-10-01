"""Piece 6: intake.json (for the pipeline) + intake_receipt.md (for Siddarth)."""
import json
import re
from datetime import datetime
from pathlib import Path

from ... import config
from ...gitsave import ignored_files
from .common import body_and_rest, channel_repo, channel_settings, clean_md, read_yaml, write_yaml


def _words(text):
    return len(re.findall(r"\S+", text))


def run(job, ctx, log):
    channel = job.info["channel"]
    settings = channel_settings(channel).get("intake", {})
    d = Path(ctx["episode_dir"])
    src = d / "source"
    md_lines = (src / "article.md").read_text().splitlines()
    txt_lines = (src / "article.txt").read_text().splitlines()

    words_total = _words("\n".join(txt_lines))
    words_body = _words("\n".join(txt_lines[:body_and_rest(txt_lines)]))
    headings = []
    for line in md_lines:
        if line.startswith("#"):
            t = clean_md(line)
            headings.append(t if t else "(image heading)")
    tokens = round(words_total * config.TOKENS_PER_WORD_ESTIMATE)

    warnings = []
    lo, hi = settings.get("usual_words", [0, 10**9])
    if words_body < lo:
        warnings.append(f"Article body is {words_body:,} words; this channel's articles are usually {lo:,}–{hi:,}.")
    elif words_body > hi:
        warnings.append(f"Article body is {words_body:,} words; this channel's articles are usually {lo:,}–{hi:,}.")
    if tokens > config.NUM_CTX:
        warnings.append(f"Estimated {tokens:,} tokens — won't fit the {config.NUM_CTX:,}-token model window.")
    elif tokens > config.TOKEN_WARN:
        warnings.append(f"Estimated {tokens:,} tokens — tight for the {config.NUM_CTX:,}-token model window.")

    repo = channel_repo(channel)
    rel = d.relative_to(repo).as_posix()
    left_out = ignored_files(repo, rel)
    if left_out:
        warnings.append(".gitignore would leave these out of Git: " + ", ".join(left_out) + ".")
    ctx.set_warnings("receipt", warnings)

    all_w = ctx.all_warnings()
    data = {
        "episode_id": ctx["episode_id"],
        "run_id": job.run_id,
        "created": datetime.now().isoformat(timespec="seconds"),
        "source_name": ctx["source_name"],
        "source_sha256": ctx["sha256"],
        "words_total": words_total,
        "words_body": words_body,
        "token_estimate": tokens,
        "headings": headings,
        "source_format": ctx.get("source_format"),
        "sources": ctx.get("sources", []),
        "citations": ctx.get("citations", []),
        "images": ctx.get("images", []),
        "figure_refs": ctx.get("figure_refs", []),
        "warnings": all_w,
    }
    (d / "intake.json").write_text(json.dumps(data, indent=2, ensure_ascii=False))

    r = [f"# Intake receipt — {ctx['episode_id']}", "",
         f"- **File:** {ctx['source_name']}",
         f"- **Words:** {words_body:,} body · {words_total:,} total · ≈ {tokens:,} tokens (estimate; exact count at Ingest)",
         f"- **Headings:** {len(headings)}",
         f"- **Sources:** {len(data['sources'])} listed · {len(data['citations'])} citation markers ({data['source_format']})",
         f"- **Images:** {len(data['images'])} · with captions: {sum(1 for i in data['images'] if i['figure'])}",
         "", f"## Warnings ({len(all_w)})", ""]
    r += [f"- [{w['piece']}] {w['text']}" for w in all_w] or ["- None"]
    r += ["", "## Images", "", "| File | Size | Figure | Caption |", "|---|---|---|---|"]
    for im in data["images"]:
        cap = (im.get("caption") or "—")[:90]
        r.append(f"| {im['file']} | {im.get('width', '?')}×{im.get('height', '?')} | {im['figure'] or '—'} | {cap} |")
    r += ["", "## Sources", ""]
    r += [f"{s['n']}. {s['text'][:140]}" for s in data["sources"]]
    r += ["", "## Headings", ""] + [f"- {h}" for h in headings]
    (d / "intake_receipt.md").write_text("\n".join(r) + "\n")

    meta = read_yaml(d / "metadata.yaml")
    meta["stage"] = "intake-done"
    meta["updated"] = data["created"]
    write_yaml(d / "metadata.yaml", meta)

    ctx["summary_counts"] = {"words": words_body, "sources": len(data["sources"]),
                             "images": len(data["images"]), "warnings": len(all_w)}
    log.info("Receipt written: %d warnings", len(all_w))
