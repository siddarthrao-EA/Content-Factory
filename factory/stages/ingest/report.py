"""Ingest outputs: ingest.json (pipeline) + ingest_report.md (Siddarth); model unloaded; saved to Git."""
import json
from datetime import datetime

from ... import config, ollama
from ...gitsave import save as git_save
from ..intake.common import channel_repo, read_yaml, write_yaml
from .common import episode


def _cell(text):
    return " ".join(str(text).split()).replace("|", "/")


def report(job, ctx, log):
    ollama.unload()   # end of the batch: free the ~20 GB the model holds (Rev 5 §5)
    ep = episode(ctx)
    facts, analysis = ctx.data.get("facts", []), ctx.data.get("analysis", [])
    flags = ctx.data.get("ingest_check_flags", [])
    skel = ctx.data.get("skeleton") or {}
    calls = ctx.data.get("model_calls", {})
    model_s = sum(a.get("seconds", 0) for c in calls.values() for a in c["attempts"])
    data = {
        "episode_id": ctx["episode_id"], "run_id": job.run_id, "model": config.MODEL,
        "created": datetime.now().isoformat(timespec="seconds"),
        "exact_tokens": ctx.data.get("exact_tokens"),
        "thesis": skel.get("thesis"), "sections": skel.get("sections", []), "cases": skel.get("cases", []),
        "facts": facts, "analysis": analysis,
        "consistency": ctx.data.get("consistency"), "images": ctx.data.get("ingest_images", []),
        "needs_citation_marker": ctx.data.get("ingest_needs_marker", []),
        "flags": flags, "model_calls": calls, "model_seconds": round(model_s),
    }
    (ep / "ingest.json").write_text(json.dumps(data, indent=2, ensure_ascii=False))

    st = {}
    for f in facts:
        st[f["status"]] = st.get(f["status"], 0) + 1
    r = [f"# Ingest report: {ctx['episode_id']}", "",
         f"- **Thesis:** {data['thesis'] or '(skeleton failed)'}",
         f"- **Exact tokens:** {data['exact_tokens']:,}" if data["exact_tokens"] else "- **Exact tokens:** unknown",
         f"- **Facts:** {len(facts)} ({', '.join(f'{v} {k}' for k, v in st.items()) or 'none'}) · **Analysis:** {len(analysis)}",
         "- **Cases:** " + ("; ".join(f"{c['name']} ({c['tag']})" for c in data["cases"]) or "none"),
         f"- **Model time:** {model_s / 60:.0f} min over {sum(len(c['attempts']) for c in calls.values())} requests",
         "", f"## Flags ({len(flags)})", ""]
    r += [f"- {x}" for x in flags] or ["- None"]
    need = ctx.data.get("ingest_needs_marker", [])
    if need:
        titles = {i + 1: s["title"] for i, s in enumerate(data["sections"])}
        r += ["", f"## Paragraphs that need a citation marker in the article ({len(need)})", "",
              "These facts sit in a section that cites more than one source, and their own paragraph has no marker. "
              "Python does not guess which source is meant.", ""]
        for x in need:
            r.append(f"- **{titles.get(x['section'], 'Section ' + str(x['section']))}**, paragraph beginning \"{x['paragraph']}...\": "
                     f"{', '.join(x['facts'])} (the section cites sources {', '.join(map(str, x['sources']))})")
    r += ["", "## Sections", ""]
    for s in data["sections"]:
        r.append(f"- **{s['title']}**: {s['purpose']}")
    r += ["", "## Facts", "", "| ID | Status | Sources | Statement |", "|---|---|---|---|"]
    for f in facts:
        mark = "" if f.get("quote_found") else " ⚠ quote"
        r.append(f"| {f['id']} | {f['status']}{mark} | {', '.join(map(str, f['sources'])) or '-'} | {_cell(f['statement'])} |")
    r += ["", "## Analysis", "", "| ID | Uses | Statement |", "|---|---|---|"]
    for a in analysis:
        r.append(f"| {a['id']} | {', '.join(a['uses']) or '-'} | {_cell(a['statement'])} |")
    cons = data["consistency"] or {"relations": []}
    r += ["", "## Arithmetic checked by Python", "", "| Expression | Python | Article | Quote |", "|---|---|---|---|"]
    for x in cons["relations"]:
        comp = "-" if x.get("computed") is None else f"{x['computed']:g}"
        stated = "-" if x["stated"] is None else f"{x['stated']:g}"
        r.append(f"| `{x['expression']}` | {comp} | {stated}{'' if x.get('matches', True) else ' ✗'} | {_cell(x['quote'][:70])} |")
    done = [d for d in (cons.get("doubts") or []) if d.get("settled")]
    if done:
        r += ["", "## Model doubts already settled by Python's arithmetic", ""]
        r += [f"- {_cell(d['doubt'])} ({d['settled']})" for d in done]
    r += ["", "## Images", ""]
    for im in data["images"]:
        rd = im.get("reading") or {}
        name = f"Figure {im['figure']}" if im.get("figure") else im["file"]
        r.append(f"- **{name}** ({im['file']}): {im['kind'] or '?'}: {im['decided_by']}. {rd.get('summary', '')}")
        if im.get("numbers_not_in_facts"):
            r.append(f"  - numbers in the figure that no fact states: {', '.join(im['numbers_not_in_facts'])}")
        for m in rd.get("marks", []):
            r.append(f"  - mark: {m['mark']} on {m['where']}: {m['meaning']}")
    (ep / "ingest_report.md").write_text("\n".join(r) + "\n")

    meta = read_yaml(ep / "metadata.yaml")
    meta["stage"] = "ingest-done"
    meta["updated"] = data["created"]
    write_yaml(ep / "metadata.yaml", meta)
    ctx["ingest_counts"] = {"facts": len(facts), "analysis": len(analysis), "flags": len(flags),
                            "minutes": round(model_s / 60)}


def save(job, ctx, log):
    repo = channel_repo(job.info["channel"])
    ep = episode(ctx)
    head = git_save(repo, ep.relative_to(repo).as_posix(), f"{ctx['episode_id']}: Ingest (run {job.run_id})", log)
    c = ctx["ingest_counts"]
    ctx["summary"] = (f"{ctx['episode_id']} Ingest done: {c['facts']} facts, {c['analysis']} analysis, "
                      f"{c['flags']} flags, {c['minutes']} min of model time. Report: {ep.name}/ingest_report.md "
                      f"(saved to GitHub, {head})")
