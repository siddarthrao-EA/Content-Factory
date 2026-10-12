"""Scenes outputs: script.json (pipeline: every sentence with its facts, analysis and visual intent, and the scenes with their figures and
shape), script.md (Siddarth: hooks, scenes with timings, inline flags, sponsor slot) and scenes.txt (the scene list, one line a scene). Then saved to Git."""
import json
from datetime import datetime
from pathlib import Path

from ... import ollama
from ...gitsave import save as git_save
from ..intake.common import channel_repo, read_yaml, write_yaml
from .common import NEXT, settings, spoken_words, words_of

SPONSOR = "[SPONSOR SLOT · about 60 seconds · not counted in the word budget]"


def report(job, ctx, log):
    ollama.unload()
    ch = job.info["channel"]
    st, p = settings(ch), ctx["script_plan"]
    ep = Path(ctx["episode_dir"])
    secs = [ctx["script_sections"][str(i + 1)] for i in range(len(p["sections"]))]
    flags = [f"Plan: {x}" for x in ctx.get("script_plan_flags", []) if x]

    sentences, words_before_sponsor = [], 0
    for n, (meta, sec) in enumerate(zip(p["sections"], secs), 1):
        for x in sec["problems"]:
            flags.append(f"Scene {n} ({meta['name']}): still failing a check after 3 attempts: {x}")
        for x in sec["flags"]:
            flags.append(f"Scene {n} ({meta['name']}): {x}")
        w = words_of(sec["sentences"])
        if n <= p["sponsor_after"]:
            words_before_sponsor += w
        for i, s in enumerate(sec["sentences"], 1):
            sentences.append({"id": f"S{n:02d}-{i:02d}", "section": n, **s, "words": spoken_words(s["text"])})
    total = sum(s["words"] for s in sentences) or 1          # spoken words: a figure counts as the words it takes to say
    share = words_before_sponsor / total
    lo, hi = st["sponsor_window"]
    if not st["words"][0] <= total <= st["words"][1]:
        flags.append(f"Total length {total} spoken words (~{total / st['wpm']:.1f} min); the target is {st['words'][0]} to {st['words'][1]}.")
    if not lo <= share <= hi:
        flags.append(f"The sponsor slot now falls {share:.0%} of the way through (target {lo:.0%} to {hi:.0%}).")

    data = {"episode_id": ctx["episode_id"], "run_id": job.run_id, "created": datetime.now().isoformat(timespec="seconds"),
            "thesis": p["thesis"], "title": p.get("title", ""), "promise": p["promise"], "hero_figure": p.get("hero_figure", 0), "order_reason": p.get("order_reason", ""), "hooks": p["hooks"], "chosen_hook": p["chosen_hook"],
            "why": p["why"], "sections": [{"n": i + 1, **{k: v for k, v in s.items() if k != "facts"},
                                           "facts": s["facts"]} for i, s in enumerate(p["sections"])],
            "sponsor_after": p["sponsor_after"], "sentences": sentences, "words": total,
            "minutes": round(total / st["wpm"], 1), "edits": ctx.get("script_edits", {}), "flags": flags,
            "model_calls": {k: v for k, v in ctx.data.get("model_calls", {}).items() if k.startswith("scenes-")}}
    (ep / "script.json").write_text(json.dumps(data, indent=2, ensure_ascii=False))

    md = [f"# Script: {ctx['episode_id']}", "",
          f"- **Title (screen):** {p.get('title', '')}", f"- **Promise (spoken):** {p['promise']}", f"- **Thesis:** {p['thesis']}",
          f"- **Length:** {total:,} spoken words, about {total / st['wpm']:.1f} minutes at {st['wpm']} wpm (sponsor slot extra). "
          "Figures are counted as the words it takes to say them.",
          f"- **Edits by the editor pass:** {len(data['edits'].get('accepted', []))} applied, "
          f"{len(data['edits'].get('rejected', []))} rejected", "", "## Hooks", ""]
    for h in p["hooks"]:
        chosen = " **(used)**" if h["id"] == p["chosen_hook"] else ""
        md.append(f"- **{h['id']}**{chosen}: {h.get('opening') or h['event_date'] + ': ' + h['event']} Consequence: {h['consequence']} "
                  f"Ruled out: {h['ruled_out']} Bridge: {h['bridge']}")
    md += ["", f"Why {p['chosen_hook']}: {p['why']}", ""]
    md += [f"- **Hero figure:** {p.get('hero_figure') or 'none chosen'}", "", f"## Flags ({len(flags)})", ""]
    md += [f"- {x}" for x in flags] or ["- None"]
    for n, (meta, sec) in enumerate(zip(p["sections"], secs), 1):
        w = words_of(sec["sentences"])
        md += ["", f"## {n}. {meta['name']} (chapter: {meta.get('chapter', meta['name'])}; {w} words, ~{w / st['wpm'] * 60:.0f} s; budget {meta['words']})", "",
               f"*{meta['purpose']}*  \nshape: {meta.get('shape', '')} · figures: {', '.join(map(str, meta.get('figures', []))) or 'none'}", ""]
        for s in [x for x in sentences if x["section"] == n]:
            tags = ", ".join(s["facts"] + s["analysis"]) or "no facts"
            v = s["visual"]
            hint = f"{v.get('show', 'hint')}: {v.get('what') or v.get('see') or '(no hint)'}"
            md.append(f"**{s['id']}** {s['text']}  \n<small>{v['kind']} · {hint} · {tags}</small>")
            md.append("")
        if n == p["sponsor_after"]:
            md += [f"> {SPONSOR}", ""]
    if data["edits"].get("rejected"):
        md += ["## Editor suggestions not applied", ""]
        md += [f"- {e['sentence']}: {e['reason']} (rejected: {e['why']})" for e in data["edits"]["rejected"]]
    (ep / "script.md").write_text("\n".join(md) + "\n")
    lines = [f"# Scene list: {ctx['episode_id']} (one line a scene; the narration is in script.md)", "",
             "# n | scene | chapter | kind | words | seconds | figures | shape | hero"]
    for n, (meta, sec) in enumerate(zip(p["sections"], secs), 1):
        w = words_of(sec["sentences"])
        figs = ", ".join(map(str, meta.get("figures", []))) or "-"
        hero = "hero" if p.get("hero_figure") and p["hero_figure"] in meta.get("figures", []) else ""
        lines.append(f"S{n:02d} | {meta['name']} | {meta.get('chapter', '')} | {meta['kind']} | {w} | {w / st['wpm'] * 60:.0f} | {figs} | {meta.get('shape', '')} | {hero}")
        if n == p["sponsor_after"]:
            lines.append("--- sponsor slot (60 s) ---")
    (ep / "scenes.txt").write_text("\n".join(lines) + "\n")

    meta = read_yaml(ep / "metadata.yaml")
    meta["stage"] = "scenes-done"
    meta["updated"] = data["created"]
    write_yaml(ep / "metadata.yaml", meta)
    ctx["script_counts"] = {"words": total, "minutes": data["minutes"], "flags": len(flags)}


def save(job, ctx, log):
    repo = channel_repo(job.info["channel"])
    ep = Path(ctx["episode_dir"])
    head = git_save(repo, ep.relative_to(repo).as_posix(), f"{ctx['episode_id']}: Scenes (run {job.run_id})", log)
    c = ctx["script_counts"]
    ctx["summary"] = (f"{ctx['episode_id']} Scenes done: {c['words']:,} words (~{c['minutes']} min), {c['flags']} flags. "
                      f"Review: {ep.name}/scenes.txt and script.md (saved to GitHub, {head})")
