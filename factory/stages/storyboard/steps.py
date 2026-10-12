"""Storyboard pieces."""
import csv
import json
import math
import re
import string
from datetime import datetime
from pathlib import Path

from ... import config, ollama, rules
from ...gitsave import save as git_save
from ...runner.core import StopRun
from ...textfix import british, british_problems, fact_numbers, fix_strings, given_dates, numbers_in, source_dashes, tidy_all
from ..ingest.common import norm
from ..intake.common import channel_repo, read_yaml, write_yaml
from ..scenes.common import DASHES, ROLES
from ..scenes.steps import SHAPE_FAMILIES
from ..voice.spoken import spoken as to_spoken
from . import figures as fig

PROMPTS = Path(__file__).parent / "prompts"
RENDERER = {"statement": "statement", "number": "number", "event": "event", "comparison": "comparison", "chart": "chart",
            "process": "diagram", "structure": "diagram", "ranking": "ranking", "evidence": "evidence", "slot": "slot"}
COUNTABLE = {"person", "team", "users", "vehicle", "truck", "aircraft", "building", "factory", "hospital", "school", "bank", "document", "phone", "email"}
CONCEPTS = json.loads((Path(__file__).parent.parent / "visuals" / "icons" / "concepts.json").read_text())
TEXT_CARD_LINES, TEXT_CARD_CHARS = 3, 190


def narration_lines(ids, by_id, limit=TEXT_CARD_CHARS):
    """What a text card shows when no template fits a beat: its own narration, a few sentences, whole where
    they fit. Nothing is written for the screen, so every number on it is one the narrator says."""
    out = []
    for sid in ids:
        t = " ".join(by_id.get(sid, {}).get("text", "").replace("[NEXT EPISODE]", "").split())
        if not t:
            continue
        if len(t) > limit:
            t = t[:limit].rsplit(" ", 1)[0].rstrip(",;: ") + "..."
        out.append(t)
        if len(out) == TEXT_CARD_LINES:
            break
    return out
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
        if t.get("pick") is False:                 # YAML reads a bare `off` as "false"
            t["pick"] = "off"
        if t.get("pick") not in ("model", "python", "off"):
            problems.append(f"{name}: pick must be model, python or off")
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
    out = ["VISUAL FAMILIES (the only ones that exist; the template field of a beat names one of them):", ""]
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
    out += ["", "TASK:", ""]
    return "\n".join(out)


def menu(job, ctx, log):
    ch = job.info["channel"]
    m = load_menu(ch)
    voice = load(ctx, "voice.json")
    ctx["sb_sections"] = [s["n"] for s in voice["sections"]]
    ctx["sb_beats"] = {}
    ctx["sb_figures"] = {}
    ctx["sb_diagrams"] = []
    log.info("Menu loaded: %d templates the model may pick, %d placed by the engine; %d sections to plan",
             len(pickable(m)), len(m["templates"]) - len(pickable(m)), len(ctx["sb_sections"]))


def chapter_names(script) -> dict:
    """Section number -> the name a viewer sees (Rev 6.1 S-15); the working name if the plan has none."""
    return {s["n"]: (s.get("chapter") or s["name"]) for s in script["sections"]}


def figures(job, ctx, log):
    """Python gives each of the article's figures its place in the narration (no model call)."""
    m = load_menu(job.info["channel"])
    found, flags = fig.assign(episode(ctx), load(ctx, "ingest.json"), load(ctx, "intake.json"), load(ctx, "script.json"),
                              load(ctx, "voice.json"), m.get("figure_max_s", 60))
    ctx["sb_figures"] = found
    ctx["sb_figure_flags"] = flags
    ctx["sb_diagrams"] = [k for k, v in found.items() if not v["chart"]]       # one model request each
    for k, v in found.items():
        log.info("Figure %s: %s, article section %s, sentences %s to %s", k, "chart (for the planner)" if v["chart"] else "diagram",
                 v["article_section"], v["sentences"][0], v["sentences"][-1])


def _linked(sent_ids, by_id, facts, analysis):
    out = []
    for sid in sent_ids:
        s = by_id.get(sid, {})
        ids = s.get("facts", []) + s.get("analysis", [])
        out += [facts[x] for x in ids if x in facts] + [analysis[x] for x in ids if x in analysis]
    return out


def diagram(job, ctx, log, number):
    """One request: the figure described as zones, boxes, arrows and stages. Python checks every label
    against the figure's reading and the facts; if it still fails, the beat shows the article's own figure."""
    script, voice, ing = load(ctx, "script.json"), load(ctx, "voice.json"), load(ctx, "ingest.json")
    facts = {f["id"]: f for f in ing["facts"]}
    analysis = {a["id"]: a for a in ing["analysis"]}
    by_id = {s["id"]: s for s in script["sentences"]}
    times = _timed(voice)
    f = ctx["sb_figures"][str(number)]
    image = next(i for i in ing["images"] if i.get("figure") == f["figure"])
    r = image["reading"]
    ids = f["sentences"]
    linked = _linked(ids, by_id, facts, analysis)
    said = " ".join(by_id[s]["text"] for s in ids)
    used = list(dict.fromkeys(x for s in ids for x in by_id[s].get("facts", []) + by_id[s].get("analysis", [])))
    both = {**facts, **analysis}
    task = prompt("diagram", caption=fig.clean_caption(f["caption"]) or "(none)",
                  labels="; ".join(str(x) for x in r.get("labels", [])) or "(none)",
                  marks="; ".join(f"{x['mark']} on {x['where']}: {x['meaning']}" for x in r.get("marks", [])) or "(none)",
                  connections="; ".join(f"{x['from']} to {x['to']}" + (f" ({x['label']})" if x.get("label") else "") for x in r.get("connections", [])) or "(none drawn)",
                  summary=r.get("summary", ""),
                  sentences="\n".join(f"{s} ({times[s][2]:.1f} s): {to_spoken(by_id[s]['text'])}" for s in ids),
                  facts="\n".join(f"{x}: {' '.join(both[x]['statement'].split())[:170]}" for x in used if x in both) or "(none)")
    answer, problems = _call(ctx, f"storyboard-diagram-{number}", "", task, fig.DIAGRAM, log,
                             check=lambda d: fig.check_diagram(d, image, linked, said), fix=lambda d: fig.fix_diagram(d, ids))
    if answer is None or problems:
        f["fallback"] = "; ".join((problems or ["no usable answer"])[:3])
        f.pop("diagram", None)
        log.warning("Figure %s: the diagram description failed its checks; the article's figure will be shown framed", number)
    else:
        f["diagram"] = answer
        f.pop("fallback", None)
    ctx["sb_figures"][str(number)] = f


def _schema(menu):
    s = {"type": "string"}
    return {"type": "object", "required": ["beats", "music_mood"], "properties": {
        "music_mood": s,
        "beats": {"type": "array", "items": {"type": "object", "required": ["sentences", "template", "title", "text", "items"],
                  "properties": {"sentences": {"type": "array", "items": s},
                                 "template": {"type": "string", "enum": list(pickable(menu))},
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
    return out + british_problems(text)


NUMBERING = re.compile(r"^\s*\(?\d{1,2}[.):]\s+")                                          # "1. " at the start of an item
ORDINAL = re.compile(r"\b(component|step|stage|question|condition|part|phase|option|point|no\.?|number)\s+\d{1,2}\b", re.I)


def shown_numbers(b):
    """Numbers a beat puts on screen as figures. List numbering ("1.", "2.") and ordinals ("Component 1")
    are not figures (Rev 6.1 SB-02)."""
    parts = [b["title"], b["text"]] + [NUMBERING.sub("", x) for x in b["items"]]
    return numbers_in(ORDINAL.sub(" ", " | ".join(parts)), raw=True)


word_numbers = rules.word_numbers


def quotations(linked):
    """Passages a beat may show word for word (Rev 6.1 SB-05): the quote of a fact that is itself a
    quotation, and anything the article puts inside quotation marks in a linked fact's passage."""
    out = []
    for f in linked:
        q = f.get("quote", "")
        if f.get("kind") == "quotation" and q:
            out.append(q)
        out += [m for m in re.findall(r"[“\"]([^“”\"]{20,})[”\"]", q)]
    return list(dict.fromkeys(" ".join(x.split()) for x in out))


def _unit(value):
    """What a bar's value is measured in, for the one-unit rule (SB-08)."""
    v = value.lower()
    if "%" in v or "percent" in v:
        return "percent"
    for sign, name in (("€", "euros"), ("$", "dollars"), ("£", "pounds")):
        if sign in v or name[:-1] in v:
            return name
    return "number"


CHANGE = re.compile(r"^\s*[+\-\u2212\u2013]\s*\d")


def check_beat(b, menu, times, linked, said="", said_upto=None):
    """Problems for one beat. `linked` = facts and analysis of its sentences; `said` = the sentences themselves;
    `said_upto` = the scene's narration up to the end of the beat (R-002: a number is shown only once it has been said).

    Four kinds, told apart by their first word:
      "timing:"  under the minimum length: worth a retry, and the visual is kept.
      "hold:"    more than hold_over past the family's hold time: a flag only, never a retry (SB-04).
      "drop:"    something the model cannot fix (a number that is not in the facts, a quotation that is not word for
                 word, a chart without two real values): never a retry. Python drops the beat to Statement and flags it.
      anything else is a shape problem the model can fix (a length, a count): a retry, then the drop."""
    out, label = [], f"beat {b['sentences'][0]}" if b["sentences"] else "a beat"
    dur = sum(times[s][2] for s in b["sentences"] if s in times)
    if dur < menu["min_beat_s"]:
        out.append(f"timing: {label} lasts {dur:.1f} s; the minimum is {menu['min_beat_s']} s, so join it with a neighbour")
    if b["template"] not in pickable(menu):
        return out + [f"{label}: {b['template']} is not one of the visual families"]
    t = pickable(menu)[b["template"]]
    name = b["template"]
    for k in ("title", "text"):
        rule, limit = t[k]
        val = b[k].strip()
        if rule == "required" and not val:
            out.append(f"{label}: {name} needs a {k}")
        if rule == "none" and val:
            out.append(f"{label}: {name} has no {k}; leave it empty")
        if val and limit and len(val) > limit:
            out.append(f"{label}: the {k} is {len(val)} characters; {name} allows {limit}")
    lo, hi = t["items"]
    items = [x for x in b["items"] if x.strip()]
    n = len(items)
    if not lo <= n <= hi:
        out.append(f"{label}: {name} needs {lo}" + (f" to {hi}" if hi != lo else "") + f" items, not {n}")
    hold = max(t.get("max_s") or 0, n * menu["per_item_s"])
    if n >= lo and dur > hold * (1 + menu.get("hold_over", 0.25)):
        out.append(f"hold: {label} lasts {dur:.0f} s; {name} holds about {hold} s here")
    # R-002 (was SB-03): a number is on screen only once the narrator has said it in this scene, by the end of this beat.
    spoken = said_upto if said_upto is not None else said
    known = rules.said_numbers(spoken + " " + to_spoken(spoken))
    for num, raw in shown_numbers(b):
        if round(num, 6) not in known:
            out.append(f'drop: {label} shows "{raw}", which the narrator has not said yet (R-002)')
    # SB-05: Evidence shows only words the article quotes.
    if name == "evidence":
        want = norm(b["text"]).strip(' ."\'')
        if not any(want and want in norm(q) for q in quotations(linked)):
            out.append(f"drop: {label}: evidence may only show a quotation listed for the section, copied word for word")
    # SB-08: a chart's values carry a number and share one unit; an event sequence's items carry a date.
    if name == "chart" and lo <= n <= hi:
        vals = [x.rpartition(":")[2] for x in items]
        if sum(1 for v in vals if numbers_in(v)) < 2:
            out.append(f"drop: {label}: a chart needs at least two items with a real number after the colon")
        elif len({_unit(v) for v in vals if numbers_in(v)}) > 1:
            out.append(f"drop: {label}: the values of one chart must all measure the same thing in the same unit")
    if name == "event" and n:
        if b["text"].strip():
            out.append(f"{label}: an event with a date in text has no items; leave them empty, or leave text empty for a sequence")
        elif n < 2:
            out.append(f"{label}: a sequence needs at least two dated items; for one event give the date in text")
        elif any(not numbers_in(x.partition(":")[0]) for x in items):
            out.append(f"drop: {label}: every dated item needs a date before the colon, taken from the facts")
    # The Economist rule: a change needs a baseline and a period.
    if name == "number" and CHANGE.match(b["text"]) and not any(not pair_of(x) for x in items):
        out.append(f'drop: {label}: "{b["text"]}" is a change with no baseline; a change needs a baseline and a period')
    # A structure is zones with parts; a comparison is sides with rows.
    if name == "structure" and any(":" not in x or not x.partition(":")[2].strip() for x in items):
        out.append(f'{label}: every structure item is "Zone name: part, part, part"')
    return out + _text_problems(" | ".join([b["title"], b["text"]] + b["items"]))


def pair_of(item):
    """ "233: 2024" -> a pair (a number before the colon); a baseline such as "on 2024" is not."""
    a, sep, _ = item.partition(":")
    return bool(sep and any(c.isdigit() for c in a))


def icon_for(text):
    """The icon concept a label points to ("regulator", "model" -> ai, "document"), or None: a plain labelled box then."""
    for w in re.findall(r"[a-z]+", text.lower()):
        for cand in (w, w[:-1] if w.endswith("s") else w):
            if cand in CONCEPTS:
                return cand
    return None


def compose(family, title, text, items):
    """Python picks the variant and the details a family needs, from the shape of the beat's own fields.
    Returns (renderer template, title, text, items, extra data for the renderer). Nothing here is written for the
    screen: it only arranges what the planner gave."""
    items = [NUMBERING.sub("", x).strip() for x in items]
    extra = {}
    if family == "number":
        m = re.match(r"^\s*(\w+) in (\w+)\s*$", text, re.I)
        if m:
            top = lambda w: float(w) if w.isdigit() else SMALL.get(w.lower())
            count, total = top(m.group(1)), top(m.group(2))
            if count is not None and total and 1 <= total <= 20 and count <= total:
                extra["pictogram"] = {"count": int(count), "of": int(total), "icon": next((i for i in [icon_for(title)] if i in COUNTABLE), "person")}
    elif family == "process":
        steps = []
        for it in items:
            label, _, tag = it.partition("|")
            steps.append((label.strip(), tag.strip()))
        items = [f"{a} | {b}" if b else a for a, b in steps]
        extra = {"icons": [icon_for(a + " " + b) for a, b in steps], "numbered": True}
        g = re.search(r"gate after (\d+)\s*:\s*([^;]+)", text, re.I)
        if g and 1 <= int(g.group(1)) < len(items):
            extra["gate"] = {"after": int(g.group(1)) - 1, "text": g.group(2).strip()}
        y = re.search(r"bypass (\d+) to (\d+)\s*:\s*([^;]+)", text, re.I)
        if y and 1 <= int(y.group(1)) <= len(items) and 1 <= int(y.group(2)) <= len(items) and y.group(1) != y.group(2):
            extra["bypass"] = {"from": int(y.group(1)) - 1, "to": int(y.group(2)) - 1, "label": y.group(3).strip()}
        text = ""
    elif family == "structure":
        zones, boxes = [], []
        for i, it in enumerate(items[:3]):
            name, _, parts = it.partition(":")
            zones.append({"id": f"z{i + 1}", "label": name.strip(), "note": ""})
            for j, part in enumerate([x.strip() for x in parts.split(",") if x.strip()][:4]):
                boxes.append({"id": f"z{i + 1}b{j + 1}", "zone": f"z{i + 1}", "label": part, "icon": icon_for(part)})
        g = re.search(r"gate:\s*(.+)", text, re.I)
        extra = {"diagram": {"title": title, "zones": zones, "boxes": boxes, "arrows": [],
                             "boundary": {"between": ["z1", "z2"] if len(zones) > 1 else [], "gate": g.group(1).strip() if g else ""}}}
        items, text = [], ""
    elif family == "comparison":
        heads = [x.partition("|")[0] for x in items]
        extra = {"icons": [icon_for(h) for h in heads], "active": len(items) - 1}
    elif family == "ranking":
        top, _, bottom = text.partition("|")
        extra = {"top_label": top.strip(), "bottom_label": bottom.strip(), "active": len(items) - 1}
        text = ""
    return RENDERER[family], title, text, items, {k: v for k, v in extra.items() if v not in (None, "", [], {})}


def retry_worthy(problems):
    return [p for p in problems if not p.startswith(("hold:", "drop:"))]


def soft(problem):
    """Timing and hold problems keep the visual; everything else drops the beat to Statement."""
    return problem.startswith(("timing:", "hold:"))


def _call(ctx, piece, prefix_text, task, schema, log, check, fix=None):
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
            tidy_all(answer)                         # X-01
            if fix:
                fix(answer)                          # Python's own repairs come before any check
            best, problems = answer, check(answer)
            if not problems:
                break
            reason = "; ".join(problems[:6])
        log.warning("%s: attempt %d needs another pass: %s", piece, attempt, reason)
        note = f"\n\nYour previous answer could not be used as it was: {reason}. Answer again, fixing exactly these points."
    ctx.data.setdefault("model_calls", {})[piece] = {"attempts": stats_all, "problems": problems}
    return best, problems


def _figure_beat(f, ctx):
    """The timeline beat for one of the article's figures: the redrawn diagram, or the framed original."""
    d = f.get("diagram")
    return {"sentences": f["sentences"], "template": "figure_diagram" if d else "figure_frame",
            "title": d["title"] if d else fig.clean_caption(f["caption"]), "text": "", "items": [],
            "figure": f["figure"], "image": f["file"], "caption": fig.clean_caption(f["caption"]),
            **({"diagram": d} if d else {"fallback": f.get("fallback", "")}), "problems": []}


def beats(job, ctx, log, n):
    ch = job.info["channel"]
    m = load_menu(ch)
    script, voice, ing = load(ctx, "script.json"), load(ctx, "voice.json"), load(ctx, "ingest.json")
    facts = {f["id"]: f for f in ing["facts"]}
    analysis = {a["id"]: a for a in ing["analysis"]}
    by_id = {s["id"]: s for s in script["sentences"]}
    times = _timed(voice)
    all_ids = [r["id"] for r in voice["sentences"] if r["section"] == n]
    name = chapter_names(script).get(n) or next((s["name"] for s in voice["sections"] if s["n"] == n), "")
    # Sentences one of the article's figures already covers are not planned again (Rev 6.1 §4.7).
    figs = [f for f in ctx.get("sb_figures", {}).values() if f["sentences"][0] in all_ids]
    covered = {s for f in figs if not f["chart"] for s in f["sentences"]}
    ids = [s for s in all_ids if s not in covered]
    notes = []
    for f in sorted(figs, key=lambda f: all_ids.index(f["sentences"][0])):
        span = f["sentences"][0] + (f" to {f['sentences'][-1]}" if len(f["sentences"]) > 1 else "")
        if f["chart"]:
            notes.append(f"- Figure {f['figure']} of the article is a chart and belongs with {span}. Use the chart family there, with values "
                         "from the facts only; if the facts do not hold its numbers, plan those sentences another way.")
        else:
            notes.append(f"- Figure {f['figure']} of the article is already placed as a diagram over {span}. Those sentences are not "
                         "in the list below. Do not join a sentence from before them with a sentence from after them.")

    linked = lambda sent_ids: _linked(sent_ids, by_id, facts, analysis)
    said = lambda sent_ids: " ".join(by_id[s]["text"] for s in sent_ids if s in by_id)
    said_to = lambda b: " ".join(by_id[s]["text"] for s in all_ids[: all_ids.index(b["sentences"][-1]) + 1] if s in by_id) if b["sentences"] else ""

    lines, used = [], []
    for sid in ids:
        s = by_id[sid]
        v = s.get("visual") or {}
        hint = f"{v['show']}: {v.get('what', '')}" if v.get("show") else v.get("see", "")       # S-11 (older scripts: free text)
        lines.append(f"{sid} ({times[sid][2]:.1f} s): {to_spoken(s['text'])}  [hint: {hint.strip(' :')[:110] or 'none'}]")
        for x in s.get("facts", []) + s.get("analysis", []):
            if x not in used:
                used.append(x)
    both = {**facts, **analysis}
    fact_lines = "\n".join(f"{x}: {' '.join(both[x]['statement'].split())[:170]}" for x in used if x in both) or "(none)"
    quotes = quotations(linked(ids))
    meta = script["sections"][n - 1] if 0 < n <= len(script["sections"]) else {}
    shape = meta.get("shape") or "data"
    task = prompt("beats", n=n, name=name, min_s=m["min_beat_s"], per_item=m["per_item_s"], max_row=m["max_in_a_row"],
                  shape=shape.replace("_", " "), families=SHAPE_FAMILIES.get(shape, "any family"),
                  sentences="\n".join(lines), facts=fact_lines, figures="\n".join(notes) or "(none in this section)",
                  quotes="\n".join(f'- "{q}"' for q in quotes) or "(none: do not use the evidence family in this section)")

    def fix(a):
        for b in a["beats"]:
            fix_strings(b, british, skip=("sentences", "template"))
            if b["template"] != "evidence":                         # a dash in a label is Python's to replace, never a retry
                b["title"], b["text"] = source_dashes(b["title"]), source_dashes(b["text"])
                b["items"] = [source_dashes(x) for x in b["items"]]
            b["sentences"] = [x for s in b["sentences"] for x in re.findall(r"S\d{2}-\d{2}", s)]
            b["items"] = [x for x in b["items"] if x.strip()]
            if b["template"] == "event":                            # a day or month the facts do not give is Python's to remove
                support = " ".join(said(b["sentences"]) + " " + x.get("statement", "") + " " + x.get("quote", "") for x in linked(b["sentences"]))
                b["text"] = given_dates(b["text"], support)
                b["items"] = [given_dates(x, support) for x in b["items"]]

    def check(a):
        out = []
        flat = [s for b in a["beats"] for s in b["sentences"]]
        if flat != ids:
            missing = [s for s in ids if s not in flat]
            extra = [s for s in flat if s not in ids]
            out.append("every sentence in the list must be used exactly once, in order"
                       + (f"; missing: {', '.join(missing[:6])}" if missing else "")
                       + (f"; not in the list: {', '.join(extra[:6])}" if extra else "")
                       + ("" if missing or extra else "; the order or grouping is wrong"))
            return out
        run = 1
        for i, b in enumerate(a["beats"]):
            where = [all_ids.index(s) for s in b["sentences"]]
            if where and where[-1] - where[0] != len(where) - 1:
                out.append(f"beat {b['sentences'][0]} joins sentences from both sides of a figure; split it there")
            out += retry_worthy(check_beat(b, m, times, linked(b["sentences"]), said(b["sentences"]), said_to(b)))
            run = run + 1 if i and b["template"] == a["beats"][i - 1]["template"] else 1
            if run == m["max_in_a_row"] + 1:
                out.append(f"{b['template']} is used more than {m['max_in_a_row']} times in a row")
        return out

    if ids:
        answer, problems = _call(ctx, f"storyboard-beats-{n:02d}", menu_text(m), task, _schema(m), log, check, fix=fix)
    else:
        answer, problems = {"music_mood": "", "beats": []}, []          # a figure covers the whole section
    flat = [s for b in (answer or {}).get("beats", []) for s in b["sentences"]]
    if answer is None or flat != ids:
        # No usable plan: Statement beats of the section's own narration (Python fills them in checks), never improvised.
        answer = {"music_mood": "", "beats": []}
        group = []
        for s in ids + [None]:
            if s is None or (group and all_ids.index(s) != all_ids.index(group[-1]) + 1):
                answer["beats"].append({"sentences": group, "template": "statement", "title": "", "items": [],
                                        "text": ""})
                group = []
            if s:
                group.append(s)
        problems = problems or ["no valid plan"]
    for b in answer["beats"]:
        b["problems"] = check_beat(b, m, times, linked(b["sentences"]), said(b["sentences"]), said_to(b))
    merged = answer["beats"] + [_figure_beat(f, ctx) for f in figs if not f["chart"]]
    merged.sort(key=lambda b: all_ids.index(b["sentences"][0]))
    ctx["sb_beats"][str(n)] = {"name": name, "music_mood": answer.get("music_mood", ""), "beats": merged,
                               "problems": retry_worthy(problems)}
    log.info("Section %d: %d beats", n, len(merged))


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
    timeline, flags, k = [], list(ctx.get("sb_figure_flags", [])), 0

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
                  if not soft(x)]                      # timing problems are listed once, on their beat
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
            # A content problem drops the beat to Statement; a timing problem keeps the visual and is flagged.
            failed = any(not soft(p) for p in b.get("problems", []))
            extra = {}
            if b.get("figure"):                        # one of the article's figures (Rev 6.1 §4.7)
                extra = {"figure": b["figure"], "image": b["image"], "caption": b["caption"]}
                if b.get("diagram"):
                    extra["diagram"] = b["diagram"]
                    extra["stages"] = fig.stage_times(b["diagram"], {x: vs[x]["start"] for x in ids}, start)
                else:
                    flags.append(f"Figure {b['figure']} is shown as the article's own image, framed: its diagram description "
                                 f"failed the checks ({b.get('fallback') or 'no usable answer'}).")
            title, text, items = b["title"], b["text"], [x for x in b["items"] if x.strip()]
            family = b["template"] if b["template"] in RENDERER else None
            template, extra_data = (family and RENDERER[family]) or b["template"], {}
            if b.get("figure"):
                template = b["template"]
            elif failed:
                # A beat that fails a check the model cannot fix is shown as Statement, in the beat's own narration
                # (a person or place stays Slot, which is always valid); never a placeholder card.
                lines = narration_lines(ids, by_id)
                if family == "slot" and title:
                    # a person or place stays a slot; the label loses numbers the facts do not hold ("Name, 1885 to 1972" -> "Name")
                    failed, template, extra_data = False, "slot", {}
                    title = re.sub(r"[\s,(]*\d.*$", "", title).strip() or title
                else:
                    template, title, text, items = "statement", "", (lines[0] if lines else ""), []
                    why = [p.split(": ", 1)[-1] for p in b.get("problems", []) if not soft(p)]
                    flags.append(f"Beat at {ids[0]} ({b['template']}) fell back to Statement: {'; '.join(why[:2]) or 'no usable plan'}")
            elif family:
                template, title, text, items, extra_data = compose(family, title, text, items)
            if extra_data:
                extra["extra"] = extra_data
            add(template=template, family=("statement" if failed else family or b["template"]), placed_by="model", wanted=b["template"],
                fell_back=bool(failed and not b.get("figure")),
                start=round(start, 3), end=round(end, 3), seconds=round(end - start, 3), section=n, sentences=ids,
                title=title, text=text, items=items, facts=f_ids, analysis=a_ids,
                provenance_tag=tag, problems=b.get("problems", []), **extra)
            flags += [f"Beat at {ids[0]} ({b['template']}): {p.split(': ', 1)[1]}" for p in b.get("problems", []) if not failed and soft(p)]
            if not failed and not b.get("figure"):
                anchor = any(by_id[s].get("beat") in ("promise", "role_question", "next_episode") for s in ids)
                if family == "statement" and not anchor and rules.r004_restates(" ".join(by_id[s]["text"] for s in ids), text):
                    flags.append(f"Beat at {ids[0]} repeats its sentence on screen (R-004, a flag only: it is fine for a title, a quotation or an end card)")
                for msg in rules.r003_price_as_percent(" ".join([title, text] + items)):
                    flags.append(f"Beat at {ids[0]}: {msg}")
            prev_end = vs[ids[-1]]["end"]
        prev_section = n
    # Source cards: every source behind a beat's facts, in order of first use, at most sources_per_card
    # to a card so they can be read; more sources make more cards (Rev 6.1 VZ-01).
    cited = []
    for b in timeline:
        for f in b.get("facts", []):
            for num in facts[f].get("sources", []):
                if num in sources and num not in cited:
                    cited.append(num)
    entries = []
    for num in cited:
        text = sources[num]["text"]
        for u in sources[num].get("urls", []):
            text = text.replace(u, "")
        entries.append(source_dashes(" ".join(text.split()).strip(" .,;")))        # X-05
    per = max(1, int(m.get("sources_per_card", 7)))
    cards = [entries[i:i + per] for i in range(0, len(entries), per)] or [[]]
    for i, chunk in enumerate(cards):
        add(template="source_card", placed_by="python", start=None, end=None, seconds=None, section=None,
            title="Sources" + (f" ({i + 1} of {len(cards)})" if len(cards) > 1 else ""), items=chunk, first=i * per + 1,
            note="Sources, after the narration (added at assembly).")
    add(template="end_screen", placed_by="python", start=None, end=None, seconds=None, section=None, note="End screen (added at assembly).")

    spoken_ids = [r["id"] for r in voice["sentences"]]
    covered = [s for b in timeline for s in b.get("sentences", [])]
    if covered != spoken_ids:
        flags.append("Coverage: the beats do not cover every spoken sentence exactly once, in order.")
    model_beats = [b for b in timeline if b["placed_by"] == "model"]
    counts = {}
    for b in model_beats:
        counts[b.get("family") or b["template"]] = counts.get(b.get("family") or b["template"], 0) + 1
    fallbacks = sum(1 for b in model_beats if b.get("fell_back"))
    if model_beats and fallbacks / len(model_beats) > 0.2:
        flags.append(f"{fallbacks} of {len(model_beats)} beats fell back to Statement: the plan needs another pass before Visuals.")
    ctx["sb_timeline"] = timeline
    ctx["sb_flags"] = flags
    ctx["sb_counts"] = counts
    ctx["sb_fallbacks"] = fallbacks
    log.info("Timeline: %d beats (%d planned by the model, %d fell back to Statement), %d flags", len(timeline), len(model_beats), fallbacks, len(flags))


STEP_KEYS = ("beat", "template", "family", "title", "text", "items", "extra", "figure", "image", "caption", "diagram", "stages",
             "provenance_tag", "start", "end", "sentences", "facts", "analysis")


def split_points(group, limit):
    """Where to cut a scene's beats into clips (Rev 8 D28): the fewest clips that each fit within `limit` seconds, cut at beat boundaries,
    with the longest clip as short as it can be. A single beat longer than the limit stays whole (it cannot be split). Returns the groups."""
    n = len(group)
    dur = [b["end"] - b["start"] for b in group]
    if n == 1 or sum(dur) <= limit + 1e-9:
        return [group]
    pre = [0.0]
    for d in dur:
        pre.append(pre[-1] + d)
    parts = [group]
    for k in range(max(2, math.ceil(pre[-1] / limit - 1e-9)), n + 1):
        INF = float("inf")
        best = [[INF] * (n + 1) for _ in range(k + 1)]        # best[j][i]: the shortest possible longest clip for the first i beats in j clips
        cut = [[0] * (n + 1) for _ in range(k + 1)]
        best[0][0] = 0.0
        for j in range(1, k + 1):
            for i in range(j, n + 1):
                for s in range(j - 1, i):
                    v = max(best[j - 1][s], pre[i] - pre[s])
                    if v < best[j][i] - 1e-9:
                        best[j][i], cut[j][i] = v, s
        edges, i = [n], n
        for j in range(k, 0, -1):
            i = cut[j][i]
            edges.append(i)
        edges.reverse()
        parts = [group[a:b] for a, b in zip(edges, edges[1:])]
        longest = best[k][n]
        if longest <= limit + 1e-9 or any(len(p) == 1 and p[0]["end"] - p[0]["start"] == longest for p in parts):
            break
    return parts


def clips(job, ctx, log):
    """The render units (Rev 8 D28): each scene's model beats become one clip of steps, or several when the scene is longer than
    `clip_max_s` (menu.yaml, 60 s). The cards Python places (intro, chapter, sponsor, sources, end) stay as they are. Visuals draws one
    clip at a time and Assembly lays clips on the timeline, so the beat-level timeline stays for review and the lists."""
    m = load_menu(job.info["channel"])
    limit = float(m.get("clip_max_s", 60))
    tl, out, i = ctx["sb_timeline"], [], 0
    while i < len(tl):
        b = tl[i]
        if b["placed_by"] != "model":
            out.append(dict(b))
            i += 1
            continue
        j = i
        while j < len(tl) and tl[j]["placed_by"] == "model" and tl[j]["section"] == b["section"]:
            j += 1
        n = b["section"]
        parts = split_points(tl[i:j], limit)
        for k, part in enumerate(parts):
            letter = "abcdefgh"[k] if len(parts) > 1 else ""
            name = ctx["sb_beats"][str(n)]["name"]
            f_ids = list(dict.fromkeys(x for s in part for x in s.get("facts", [])))
            a_ids = list(dict.fromkeys(x for s in part for x in s.get("analysis", [])))
            out.append({"beat": f"C{n:02d}{letter}", "template": "scene_clip", "family": "scene_clip", "placed_by": "model", "wanted": "scene_clip",
                        "fell_back": False, "start": part[0]["start"], "end": part[-1]["end"], "seconds": round(part[-1]["end"] - part[0]["start"], 3),
                        "section": n, "scene": n, "part": letter, "sentences": [x for s in part for x in s["sentences"]],
                        "title": f"{name}" + (f" ({letter})" if letter else ""), "text": "", "items": [], "facts": f_ids, "analysis": a_ids,
                        "provenance_tag": None, "problems": [], "steps": [{k2: s[k2] for k2 in STEP_KEYS if k2 in s} for s in part]})
        i = j
    ctx["sb_clips"] = out
    ctx["sb_clip_limit"] = limit
    scene_clips = [c for c in out if c["template"] == "scene_clip"]
    long = [c for c in scene_clips if c["seconds"] > limit + 0.5]
    if long:
        ctx["sb_flags"] += [f"Clip {c['beat']} is {c['seconds']:.0f} s: one beat is longer than the {limit:.0f} s clip limit, so it could not be split." for c in long]
    log.info("Clips: %d scene clips (%d scenes), limit %.0f s", len(scene_clips), len({c["scene"] for c in scene_clips}), limit)


def lists(job, ctx, log):
    """What the visuals need: document captures and images (assets.csv), data, figures to re-draw."""
    ch = job.info["channel"]
    m = load_menu(ch)
    ing = load(ctx, "ingest.json")
    sources = {s["n"]: s for s in load(ctx, "intake.json").get("sources", [])}
    facts = {f["id"]: f for f in ing["facts"]}
    assets, data, k = [], [], 0
    for b in ctx["sb_timeline"]:
        if b["placed_by"] != "model" or b.get("fell_back"):
            continue
        needs = m["templates"].get(b.get("family") or b["template"], {}).get("needs")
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
        if needs == "facts" and (b.get("family") or b["template"]) in ("chart", "event", "number") and (b["items"] or b.get("family") != "event"):
            data.append({"beat": b["beat"], "template": b.get("family") or b["template"], "title": b["title"], "items": b["items"], "facts": b["facts"],
                         "complete": not any("not in the facts" in p for p in b["problems"])})
    placed = {b["figure"]: b for b in ctx["sb_timeline"] if b.get("figure")}
    noted = ctx.get("sb_figures", {})
    figures = []
    for im in ing.get("images", []):
        if not im.get("figure"):
            continue
        b, f = placed.get(im["figure"]), noted.get(str(im["figure"]))
        how = (f"{b['beat']}: " + ("redrawn as a staged diagram" if b["template"] == "figure_diagram" else "the article's image, framed")) if b else (
            f"a chart: pointed out to the planner for {f['sentences'][0]}" if f and f.get("chart") else "not in the video")
        figures.append({"figure": im.get("figure"), "file": im["file"], "kind": im.get("kind"),
                        "summary": (im.get("reading") or {}).get("summary", ""), "used": how})
    diagram = [b["beat"] for b in ctx["sb_timeline"] if (b.get("family") or b["template"]) in ("process", "structure", "chart", "comparison", "ranking")]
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
    cl = ctx.get("sb_clips") or tl
    data = {"episode_id": ctx["episode_id"], "run_id": job.run_id, "created": created, "timeline": tl, "clips": cl,
            "clip_max_s": ctx.get("sb_clip_limit"),
            "music_moods": moods, "data": ls["data"], "figures": ls["figures"], "diagram_beats": ls["diagram_beats"],
            "template_counts": counts, "flags": flags, "model_calls": calls, "model_seconds": round(model_s)}
    (ep / "storyboard.json").write_text(json.dumps(data, indent=2, ensure_ascii=False))

    planned = [b for b in tl if b["placed_by"] == "model"]
    md = [f"# Storyboard: {ctx['episode_id']}", "",
          f"- **Beats:** {len(tl)} ({len(planned)} planned by the model, {len(tl) - len(planned)} cards placed by the engine)",
          "- **Families used (share of planned beats):** " + ", ".join(
              f"{k} ×{v} ({v / max(1, len(planned)):.0%})" for k, v in sorted(counts.items(), key=lambda x: -x[1])),
          f"- **Clips:** {sum(1 for c in cl if c['template'] == 'scene_clip')} scene clips in {len({c['scene'] for c in cl if c['template'] == 'scene_clip'})} scenes (limit {ctx.get('sb_clip_limit') or 60:.0f} s each)",
          f"- **Assets to get:** {len(ls['assets'])} (see `assets.csv`) · **Data-driven visuals:** {len(ls['data'])} · **Figures in the article:** {len(ls['figures'])}",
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
        if b.get("fell_back"):
            head += f" (fell back from: {b['wanted']})"
        elif b.get("family") and b["family"] != b["template"]:
            head += f" (family: {b['family']})"
        md.append(head + f" · {', '.join(b['sentences'])}  ")
        if b["title"]:
            md.append(f"title: {b['title']}  ")
        if b["text"]:
            md.append(f"text: {b['text']}  ")
        for x in b["items"]:
            md.append(f"- {x}")
        if b.get("diagram"):
            d = b["diagram"]
            md.append("zones: " + "; ".join(z["label"] for z in d["zones"]) + "  ")
            md.append("parts: " + "; ".join(x["label"] for x in d["boxes"]) + "  ")
            md.append(f"stages: {len(b['stages'])}, at " + ", ".join(f"{x['at']:.0f} s" for x in b["stages"]) + "  ")
        md.append(f"<small>{b['provenance_tag'] or 'no tag'} · {', '.join(b['facts'] + b['analysis']) or 'no facts'}</small>")
        md += [f"> problem: {p}" for p in b["problems"]] + [""]
    md += ["## Clips (what Visuals draws)", "", "A scene is one clip, or several when it runs longer than "
           f"{ctx.get('sb_clip_limit') or 60:.0f} s. Each clip builds its steps in order, one beat after another.", ""]
    for c in cl:
        if c["template"] == "scene_clip":
            md.append(f"- **{c['beat']}** · scene {c['scene']} · {_clock(c['start'])} to {_clock(c['end'])} ({c['seconds']:.0f} s) · "
                      f"{len(c['steps'])} steps: " + ", ".join(f"{s['beat']} `{s.get('family') or s['template']}`" for s in c["steps"]))
        else:
            md.append(f"- **{c['beat']}** · `{c['template']}` · {c.get('title') or c.get('note', '')}")
    md += ["", "## Data-driven visuals", "", "| Beat | Template | Title | Values | From facts |", "|---|---|---|---|---|"]
    md += [f"| {d['beat']} | {d['template']} | {d['title']} | {'; '.join(d['items'])} | {', '.join(d['facts'])}{'' if d['complete'] else ' (a value is not in the facts: data request)'} |"
           for d in ls["data"]] or ["| none | | | | |"]
    md += ["", "## Assets (`assets.csv`)", "", "| ID | Beat | Kind | What | Link | Status |", "|---|---|---|---|---|---|"]
    md += [f"| {a['asset_id']} | {a['beat']} | {a['kind']} | {a['description']} | {a['source_link']} | {a['status']} |" for a in ls["assets"]] or ["| none | | | | | |"]
    md += ["", "## The article's figures", ""]
    md += [f"- **Figure {f['figure']}** ({f['file']}): {f.get('used', '')}. {f['summary']}" for f in ls["figures"]] or ["- None"]
    (ep / "storyboard.md").write_text("\n".join(md) + "\n")

    meta = read_yaml(ep / "metadata.yaml")
    meta["stage"] = "storyboard-done"
    meta["updated"] = created
    write_yaml(ep / "metadata.yaml", meta)
    ctx["sb_summary"] = {"beats": len(tl), "clips": sum(1 for c in cl if c["template"] == "scene_clip"), "fallbacks": ctx.get("sb_fallbacks", 0), "assets": len(ls["assets"]),
                         "flags": len(flags), "minutes": round(model_s / 60)}


def save(job, ctx, log):
    repo = channel_repo(job.info["channel"])
    ep = episode(ctx)
    head = git_save(repo, ep.relative_to(repo).as_posix(), f"{ctx['episode_id']}: Storyboard (run {job.run_id})", log)
    c = ctx["sb_summary"]
    ctx["summary"] = (f"{ctx['episode_id']} Storyboard done: {c['beats']} beats in {c['clips']} scene clips ({c['fallbacks']} fell back to Statement), {c['assets']} assets to get, "
                      f"{c['flags']} flags, {c['minutes']} min of model time. Review: {ep.name}/storyboard.md (saved to GitHub, {head})")
