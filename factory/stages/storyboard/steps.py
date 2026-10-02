"""Storyboard pieces."""
import csv
import json
import math
import re
import string
from datetime import datetime
from pathlib import Path

from ... import config, ollama
from ...gitsave import save as git_save
from ...runner.core import StopRun
from ..intake.common import channel_repo, read_yaml, write_yaml
from ..script.common import DASHES, IZE, IZE_OK, US_SPELL, fact_numbers, numbers_in
from ..voice.spoken import spoken as to_spoken

PROMPTS = Path(__file__).parent / "prompts"
NEEDED = "template_needed"
SPONSOR_S = 60


def prompt(_file, **values):
    return string.Template((PROMPTS / f"{_file}.txt").read_text()).substitute(**values)


def episode(ctx) -> Path:
    return Path(ctx["episode_dir"])


def load(ctx, name) -> dict:
    return json.loads((episode(ctx) / name).read_text())


def load_menu(channel) -> dict:
    p = channel_repo(channel) / "templates" / "menu.yaml"
    if not p.is_file():
        raise StopRun(f"The template menu is missing ({p.name} in {p.parent}). Nothing was planned.")
    m = read_yaml(p)
    problems = []
    for name, t in (m.get("templates") or {}).items():
        if t.get("pick") not in ("model", "python"):
            problems.append(f"{name}: pick must be model or python")
        if t.get("pick") == "model":
            for k in ("use", "needs", "title", "text", "items"):
                if k not in t:
                    problems.append(f"{name}: '{k}' is missing")
            if t.get("items") == [0, 0] and not t.get("max_s"):
                problems.append(f"{name}: a template without items needs max_s")
    if problems or not m.get("templates"):
        raise StopRun("The template menu has problems: " + "; ".join(problems or ["no templates"]) + ". Nothing was planned.")
    return m


def pickable(menu) -> dict:
    return {k: v for k, v in menu["templates"].items() if v["pick"] == "model"}


def menu_text(menu) -> str:
    out = ["TEMPLATE MENU (the only templates that exist):", ""]
    for name, t in pickable(menu).items():
        parts = []
        for k in ("title", "text"):
            if t[k][0] != "none":
                parts.append(f"{k} {t[k][0]}, up to {t[k][1]} characters")
        if t["items"] != [0, 0]:
            lo, hi = t["items"]
            parts.append(f"items: {lo}" + (f" to {hi}" if hi != lo else "") + " short lines")
        else:
            parts.append(f"no items; stays on screen up to {t['max_s']} seconds")
        out.append(f"- {name}: {t['use']} ({'; '.join(parts)})")
    out += [f"- {NEEDED}: only when nothing above fits; text says what should be shown.", "", "TASK:", ""]
    return "\n".join(out)


def menu(job, ctx, log):
    ch = job.info["channel"]
    m = load_menu(ch)
    voice = load(ctx, "voice.json")
    ctx["sb_sections"] = [s["n"] for s in voice["sections"]]
    ctx["sb_beats"] = {}
    log.info("Menu loaded: %d templates the model may pick, %d placed by the engine; %d sections to plan",
             len(pickable(m)), len(m["templates"]) - len(pickable(m)), len(ctx["sb_sections"]))


def _schema(menu):
    s = {"type": "string"}
    return {"type": "object", "required": ["beats", "music_mood"], "properties": {
        "music_mood": s,
        "beats": {"type": "array", "items": {"type": "object", "required": ["sentences", "template", "title", "text", "items"],
                  "properties": {"sentences": {"type": "array", "items": s},
                                 "template": {"type": "string", "enum": list(pickable(menu)) + [NEEDED]},
                                 "title": s, "text": s, "items": {"type": "array", "items": s}}}}}}


def _timed(voice):
    """Sentence id -> (start, end, on_screen): on_screen runs to the next sentence of the same section."""
    rows, out = voice["sentences"], {}
    for i, r in enumerate(rows):
        nxt = rows[i + 1] if i + 1 < len(rows) and rows[i + 1]["section"] == r["section"] else None
        out[r["id"]] = (r["start"], r["end"], (nxt["start"] if nxt else r["end"]) - r["start"])
    return out


def _text_problems(text):
    out = []
    if DASHES.search(text):
        out.append(f'"{text[:40]}" uses a dash')
    for us, uk in US_SPELL.items():
        if re.search(rf"\b{us}", text, re.I):
            out.append(f'"{us}" should be "{uk}" (British spelling)')
    for m in IZE.finditer(text):
        if m.group(1).lower() not in IZE_OK:
            out.append(f'"{m.group(0)}" should use -ise (British spelling)')
    return out


def check_beat(b, menu, times, linked):
    """Problems for one beat (content and timing). `linked` = facts and analysis of its sentences."""
    out, label = [], f"beat {b['sentences'][0]}" if b["sentences"] else "a beat"
    dur = sum(times[s][2] for s in b["sentences"] if s in times)
    if dur < menu["min_beat_s"]:
        out.append(f"timing: {label} lasts {dur:.1f} s; the minimum is {menu['min_beat_s']} s, so join it with a neighbour")
    if b["template"] == NEEDED:
        if not b["text"].strip():
            out.append(f"{label}: template_needed must say in text what should be shown")
        return out
    t = pickable(menu)[b["template"]]
    for k in ("title", "text"):
        rule, limit = t[k]
        val = b[k].strip()
        if rule == "required" and not val:
            out.append(f"{label}: {b['template']} needs a {k}")
        if rule == "none" and val:
            out.append(f"{label}: {b['template']} has no {k}; leave it empty")
        if val and limit and len(val) > limit:
            out.append(f"{label}: the {k} is {len(val)} characters; {b['template']} allows {limit}")
    lo, hi = t["items"]
    n = len([x for x in b["items"] if x.strip()])
    if not lo <= n <= hi:
        out.append(f"{label}: {b['template']} needs {lo}" + (f" to {hi}" if hi != lo else "") + f" items, not {n}")
    hold = n * menu["per_item_s"] if hi else t["max_s"]
    if n >= lo and dur > hold + 1:
        fix = "add items or split the beat" if hi else "use a template with items or split the beat"
        out.append(f"timing: {label} lasts {dur:.0f} s but {b['template']} can hold about {hold} s here; {fix}")
    shown = " | ".join([b["title"], b["text"]] + b["items"])
    known = fact_numbers(linked)
    for num, raw in numbers_in(shown, raw=True):
        if round(num, 6) not in known:
            out.append(f'{label} shows "{raw}", which is not in the facts of its sentences')
    return out + _text_problems(shown)


def _call(ctx, piece, prefix_text, task, schema, log, check):
    system = prompt("system")
    note, best, problems, stats_all = "", None, ["no usable answer"], []
    for attempt in range(1, config.MODEL_RETRIES + 2):
        msgs = [{"role": "system", "content": system}, {"role": "user", "content": prefix_text + task + note}]
        try:
            answer, stats = ollama.chat(msgs, schema, num_predict=2500)
            stats_all.append(stats)
        except ollama.ModelError as e:
            stats_all.append(e.stats)
            reason = str(e)
        else:
            best, problems = answer, check(answer)
            if not problems:
                break
            reason = "; ".join(problems[:6])
        log.warning("%s: attempt %d needs another pass: %s", piece, attempt, reason)
        note = f"\n\nYour previous answer could not be used as it was: {reason}. Plan the section again, fixing exactly these points."
    ctx.data.setdefault("model_calls", {})[piece] = {"attempts": stats_all, "problems": problems}
    return best, problems


def beats(job, ctx, log, n):
    ch = job.info["channel"]
    m = load_menu(ch)
    script, voice, ing = load(ctx, "script.json"), load(ctx, "voice.json"), load(ctx, "ingest.json")
    facts = {f["id"]: f for f in ing["facts"]}
    analysis = {a["id"]: a for a in ing["analysis"]}
    by_id = {s["id"]: s for s in script["sentences"]}
    times = _timed(voice)
    ids = [r["id"] for r in voice["sentences"] if r["section"] == n]
    name = next((s["name"] for s in voice["sections"] if s["n"] == n), "")

    def linked(sent_ids):
        out = []
        for sid in sent_ids:
            s = by_id.get(sid, {})
            out += [facts[x] for x in s.get("facts", []) if x in facts] + [analysis[x] for x in s.get("analysis", []) if x in analysis]
            out += [facts[x] for x in s.get("analysis", []) if x in facts] + [analysis[x] for x in s.get("facts", []) if x in analysis]
        return out

    lines, used = [], []
    for sid in ids:
        s = by_id[sid]
        hint = (s.get("visual") or {}).get("see", "")
        lines.append(f"{sid} ({times[sid][2]:.1f} s): {to_spoken(s['text'])}  [hint: {hint[:110]}]")
        for x in s.get("facts", []) + s.get("analysis", []):
            if x not in used:
                used.append(x)
    both = {**facts, **analysis}
    fact_lines = "\n".join(f"{x}: {' '.join(both[x]['statement'].split())[:170]}" for x in used if x in both) or "(none)"
    task = prompt("beats", n=n, name=name, min_s=m["min_beat_s"], per_item=m["per_item_s"], max_row=m["max_in_a_row"],
                  sentences="\n".join(lines), facts=fact_lines)

    def check(a):
        out = []
        flat = [s for b in a["beats"] for s in b["sentences"]]
        if flat != ids:
            missing = [s for s in ids if s not in flat]
            extra = [s for s in flat if s not in ids]
            out.append("every sentence must be used exactly once, in order"
                       + (f"; missing: {', '.join(missing[:6])}" if missing else "")
                       + (f"; not in this section: {', '.join(extra[:6])}" if extra else "")
                       + ("" if missing or extra else "; the order or grouping is wrong"))
            return out
        run = 1
        for i, b in enumerate(a["beats"]):
            out += check_beat(b, m, times, linked(b["sentences"]))
            run = run + 1 if i and b["template"] == a["beats"][i - 1]["template"] else 1
            if run == m["max_in_a_row"] + 1:
                out.append(f"{b['template']} is used more than {m['max_in_a_row']} times in a row")
        return out

    answer, problems = _call(ctx, f"storyboard-beats-{n:02d}", menu_text(m), task, _schema(m), log, check)
    flat = [s for b in (answer or {}).get("beats", []) for s in b["sentences"]]
    if answer is None or flat != ids:
        # No usable plan: one placeholder beat for the whole section, never improvised (Rev 3 rule).
        answer = {"music_mood": "", "beats": [{"sentences": ids, "template": NEEDED, "title": "", "items": [],
                                              "text": "The planner could not produce a valid plan for this section."}]}
        problems = problems or ["no valid plan"]
    for b in answer["beats"]:
        b["problems"] = check_beat(b, m, times, linked(b["sentences"]))
    ctx["sb_beats"][str(n)] = {"name": name, "music_mood": answer.get("music_mood", ""), "beats": answer["beats"], "problems": problems}
    log.info("Section %d: %d beats", n, len(answer["beats"]))


def _source_label(nums, sources):
    for n in nums:
        s = sources.get(n)
        if s:
            text = re.split(r"\s[—–-]\s|https?://", s["text"])[0].strip(" .,;")
            return text if len(text) <= 70 else text[:69].rsplit(" ", 1)[0] + "…"
    return None


def checks(job, ctx, log):
    """Build the full timeline: model beats timed to the narration, plus the cards and tags Python places."""
    ch = job.info["channel"]
    m = load_menu(ch)
    script, voice, ing = load(ctx, "script.json"), load(ctx, "voice.json"), load(ctx, "ingest.json")
    sources = {s["n"]: s for s in load(ctx, "intake.json").get("sources", [])}
    facts = {f["id"]: f for f in ing["facts"]}
    by_id = {s["id"]: s for s in script["sentences"]}
    vs = {r["id"]: r for r in voice["sentences"]}
    sponsor_after = script.get("sponsor_after")
    timeline, flags, k = [], [], 0

    def add(**b):
        nonlocal k
        k += 1
        timeline.append({"beat": f"B{k:03d}", **b})

    add(template="brand_intro_outro", placed_by="python", start=None, end=None, seconds=None, section=None,
        note="Intro, before the narration starts (added at assembly).")
    prev_end, prev_section = None, None
    for n in ctx["sb_sections"]:
        sec = ctx["sb_beats"][str(n)]
        flags += [f"Section {n} ({sec['name']}): still failing a check after 3 attempts: {x}" for x in sec["problems"]
                  if not x.startswith("timing:")]      # timing problems are listed once, on their beat
        first = vs[sec["beats"][0]["sentences"][0]]["start"]
        if prev_end is not None:
            if prev_section == sponsor_after:
                add(template="sponsor_card", placed_by="python", start=round(prev_end, 3), end=round(prev_end, 3), seconds=SPONSOR_S,
                    section=None, note=f"Sponsor slot: a {SPONSOR_S}-second insert at this point (added at assembly; not in narration time).")
            gap = first - prev_end
            add(template="chapter_card", placed_by="python", start=round(prev_end, 3), end=round(first, 3), seconds=round(gap, 3),
                section=n, title=sec["name"])
            if gap < m["min_beat_s"]:
                flags.append(f"Chapter card before section {n} has only {gap:.1f} s; it needs {m['min_beat_s']} s (raise gap_section_s in the voice settings and rerun Voice).")
        for i, b in enumerate(sec["beats"]):
            ids = b["sentences"]
            start = vs[ids[0]]["start"]
            nxt = sec["beats"][i + 1]["sentences"][0] if i + 1 < len(sec["beats"]) else None
            end = vs[nxt]["start"] if nxt else vs[ids[-1]]["end"]
            f_ids, a_ids = [], []
            for sid in ids:
                for x in by_id[sid].get("facts", []) + by_id[sid].get("analysis", []):
                    (f_ids if x in facts else a_ids).append(x) if x not in f_ids + a_ids else None
            nums = [x for f in f_ids for x in facts[f].get("sources", [])]
            label = _source_label(nums, sources)
            if label:
                tag = f"Source: {label}"
            elif f_ids:
                tag = "Unsourced"
                flags.append(f"Beat at {ids[0]} rests on facts with no source ({', '.join(f_ids[:4])}); its tag reads \"Unsourced\" until that is settled.")
            else:
                tag = "Analysis" if a_ids else None
            # Content problems make a placeholder; a timing problem keeps the visual and is flagged.
            failed = any(not p.startswith("timing:") for p in b.get("problems", [])) or b["template"] == NEEDED
            add(template="placeholder_card" if failed else b["template"], placed_by="model", wanted=b["template"],
                start=round(start, 3), end=round(end, 3), seconds=round(end - start, 3), section=n, sentences=ids,
                title=b["title"], text=b["text"], items=[x for x in b["items"] if x.strip()], facts=f_ids, analysis=a_ids,
                provenance_tag=tag, problems=b.get("problems", []))
            if b["template"] == NEEDED:
                flags.append(f"Beat at {ids[0]}: template needed: {b['text'][:140]}")
            flags += [f"Beat at {ids[0]} ({b['template']}): {p}" for p in b.get("problems", []) if not failed and p.startswith("timing:")]
            prev_end = vs[ids[-1]]["end"]
        prev_section = n
    add(template="source_card", placed_by="python", start=None, end=None, seconds=None, section=None, note="Sources, after the narration (added at assembly).")
    add(template="end_screen", placed_by="python", start=None, end=None, seconds=None, section=None, note="End screen (added at assembly).")

    spoken_ids = [r["id"] for r in voice["sentences"]]
    covered = [s for b in timeline for s in b.get("sentences", [])]
    if covered != spoken_ids:
        flags.append("Coverage: the beats do not cover every spoken sentence exactly once, in order.")
    model_beats = [b for b in timeline if b["placed_by"] == "model"]
    counts = {}
    for b in model_beats:
        counts[b["template"]] = counts.get(b["template"], 0) + 1
    placeholders = counts.get("placeholder_card", 0)
    if model_beats and placeholders / len(model_beats) > 0.2:
        flags.append(f"{placeholders} of {len(model_beats)} beats are placeholders: the plan needs another pass before Visuals.")
    ctx["sb_timeline"] = timeline
    ctx["sb_flags"] = flags
    ctx["sb_counts"] = counts
    log.info("Timeline: %d beats (%d planned by the model, %d placeholders), %d flags", len(timeline), len(model_beats), placeholders, len(flags))


def lists(job, ctx, log):
    """What the visuals need: document captures and images (assets.csv), data, figures to re-draw."""
    ch = job.info["channel"]
    m = load_menu(ch)
    ing = load(ctx, "ingest.json")
    sources = {s["n"]: s for s in load(ctx, "intake.json").get("sources", [])}
    facts = {f["id"]: f for f in ing["facts"]}
    assets, data, k = [], [], 0
    for b in ctx["sb_timeline"]:
        if b["placed_by"] != "model" or b["template"] == "placeholder_card":
            continue
        needs = m["templates"][b["template"]].get("needs")
        if needs in ("document", "image"):
            k += 1
            link = ""
            if needs == "document":
                for f in b["facts"]:
                    urls = [u for n in facts[f].get("sources", []) for u in sources.get(n, {}).get("urls", [])]
                    if urls:
                        link = urls[0]
                        break
            assets.append({"asset_id": f"A{k:02d}", "beat": b["beat"], "kind": "document capture" if needs == "document" else "image",
                           "description": b["title"], "source_link": link, "licence": "", "credit": "",
                           "status": "capture automatically" if link else "to supply"})
        if needs == "facts" and b["template"] in ("bar_chart", "timeline", "cost_accumulator"):
            data.append({"beat": b["beat"], "template": b["template"], "title": b["title"], "items": b["items"], "facts": b["facts"],
                         "complete": not any("not in the facts" in p for p in b["problems"])})
    figures = [{"figure": im.get("figure"), "file": im["file"], "kind": im.get("kind"), "summary": (im.get("reading") or {}).get("summary", "")}
               for im in ing.get("images", []) if im.get("figure")]
    diagram = [b["beat"] for b in ctx["sb_timeline"] if b["template"] in ("architecture_evolve", "concept_diagram", "process_flow", "bar_chart")]
    ctx["sb_lists"] = {"assets": assets, "data": data, "figures": figures, "diagram_beats": diagram}
    with open(episode(ctx) / "assets.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["asset_id", "beat", "kind", "description", "source_link", "licence", "credit", "status"])
        w.writeheader()
        w.writerows(assets)
    log.info("Lists: %d assets, %d data-driven visuals, %d figures to re-draw", len(assets), len(data), len(figures))


def _clock(s):
    return "" if s is None else f"{int(s) // 60}:{int(s) % 60:02d}"


def report(job, ctx, log):
    ollama.unload()
    ep = episode(ctx)
    tl, flags, counts, ls = ctx["sb_timeline"], ctx["sb_flags"], ctx["sb_counts"], ctx["sb_lists"]
    if any(a["kind"] == "image" for a in ls["assets"]):
        flags.append("Images are on the shopping list: no licence recorded means no final render for those beats (licence gate).")
    calls = {k: v for k, v in ctx.data.get("model_calls", {}).items() if k.startswith("storyboard-")}
    model_s = sum(a.get("seconds", 0) for c in calls.values() for a in c["attempts"])
    created = datetime.now().isoformat(timespec="seconds")
    moods = {n: ctx["sb_beats"][str(n)]["music_mood"] for n in ctx["sb_sections"]}
    data = {"episode_id": ctx["episode_id"], "run_id": job.run_id, "created": created, "timeline": tl,
            "music_moods": moods, "data": ls["data"], "figures": ls["figures"], "diagram_beats": ls["diagram_beats"],
            "template_counts": counts, "flags": flags, "model_calls": calls, "model_seconds": round(model_s)}
    (ep / "storyboard.json").write_text(json.dumps(data, indent=2, ensure_ascii=False))

    planned = [b for b in tl if b["placed_by"] == "model"]
    md = [f"# Storyboard: {ctx['episode_id']}", "",
          f"- **Beats:** {len(tl)} ({len(planned)} planned by the model, {len(tl) - len(planned)} cards placed by the engine)",
          "- **Templates used:** " + ", ".join(f"{k} ×{v}" for k, v in sorted(counts.items(), key=lambda x: -x[1])),
          f"- **Assets to get:** {len(ls['assets'])} (see `assets.csv`) · **Data-driven visuals:** {len(ls['data'])} · **Figures to re-draw:** {len(ls['figures'])}",
          f"- **Model time:** {model_s / 60:.0f} min over {sum(len(c['attempts']) for c in calls.values())} requests",
          "", f"## Flags ({len(flags)})", ""]
    md += [f"- {x}" for x in flags] or ["- None"]
    md += ["", "## Timeline", ""]
    section = object()
    for b in tl:
        if b["placed_by"] == "python":
            what = b.get("title") or b.get("note", "")
            md += [f"**{b['beat']}** · {_clock(b['start'])} · `{b['template']}` · {what}", ""]
            continue
        if b["section"] != section:
            section = b["section"]
            md += [f"### Section {section}: {ctx['sb_beats'][str(section)]['name']}  ", f"*music: {moods.get(section) or 'none suggested'}*", ""]
        head = f"**{b['beat']}** · {_clock(b['start'])} to {_clock(b['end'])} ({b['seconds']:.0f} s) · `{b['template']}`"
        if b["template"] == "placeholder_card":
            head += f" (wanted: {b['wanted']})"
        md.append(head + f" · {', '.join(b['sentences'])}  ")
        if b["title"]:
            md.append(f"title: {b['title']}  ")
        if b["text"]:
            md.append(f"text: {b['text']}  ")
        for x in b["items"]:
            md.append(f"- {x}")
        md.append(f"<small>{b['provenance_tag'] or 'no tag'} · {', '.join(b['facts'] + b['analysis']) or 'no facts'}</small>")
        md += [f"> problem: {p}" for p in b["problems"]] + [""]
    md += ["## Data-driven visuals", "", "| Beat | Template | Title | Values | From facts |", "|---|---|---|---|---|"]
    md += [f"| {d['beat']} | {d['template']} | {d['title']} | {'; '.join(d['items'])} | {', '.join(d['facts'])}{'' if d['complete'] else ' (a value is not in the facts: data request)'} |"
           for d in ls["data"]] or ["| none | | | | |"]
    md += ["", "## Assets (`assets.csv`)", "", "| ID | Beat | Kind | What | Link | Status |", "|---|---|---|---|---|---|"]
    md += [f"| {a['asset_id']} | {a['beat']} | {a['kind']} | {a['description']} | {a['source_link']} | {a['status']} |" for a in ls["assets"]] or ["| none | | | | | |"]
    md += ["", "## Figures in the article, to re-draw in the channel's look", ""]
    md += [f"- **Figure {f['figure']}** ({f['file']}, {f['kind'] or 'unknown kind'}): {f['summary']}" for f in ls["figures"]] or ["- None"]
    md += ["", "Diagram and chart beats that could carry them: " + (", ".join(ls["diagram_beats"]) or "none")]
    (ep / "storyboard.md").write_text("\n".join(md) + "\n")

    meta = read_yaml(ep / "metadata.yaml")
    meta["stage"] = "storyboard-done"
    meta["updated"] = created
    write_yaml(ep / "metadata.yaml", meta)
    ctx["sb_summary"] = {"beats": len(tl), "placeholders": counts.get("placeholder_card", 0), "assets": len(ls["assets"]),
                         "flags": len(flags), "minutes": round(model_s / 60)}


def save(job, ctx, log):
    repo = channel_repo(job.info["channel"])
    ep = episode(ctx)
    head = git_save(repo, ep.relative_to(repo).as_posix(), f"{ctx['episode_id']}: Storyboard (run {job.run_id})", log)
    c = ctx["sb_summary"]
    ctx["summary"] = (f"{ctx['episode_id']} Storyboard done: {c['beats']} beats ({c['placeholders']} placeholders), {c['assets']} assets to get, "
                      f"{c['flags']} flags, {c['minutes']} min of model time. Review: {ep.name}/storyboard.md (saved to GitHub, {head})")
