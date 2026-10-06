"""The article's own figures in the storyboard (Rev 6.1 §4.7).

Python decides where each figure belongs, with no model call. One short model request per diagram figure
then describes it as zones, boxes, arrows and stages, and Python checks every label against what was read
from the figure and against the facts. A description that fails becomes the article's original figure in a
frame, never a placeholder. Chart figures are only pointed out to the section planner (bar_chart, numbers
from the facts).
"""
import re

from ...textfix import british, fix_strings
from ..ingest.common import section_of_block
from ..script.common import fact_numbers, numbers_in

STOP = set("the a an and or of to in on for with by at from as is are was were be been that this these those it its not no "
           "which who what when where how than then so such can may must will would should into over under per via about "
           "figure their there have has had more most each all any one two three".split())
S = {"type": "string"}
DIAGRAM = {"type": "object", "required": ["title", "zones", "boxes", "arrows", "boundary", "stages"], "properties": {
    "title": S,
    "zones": {"type": "array", "items": {"type": "object", "required": ["id", "label", "note"], "properties": {"id": S, "label": S, "note": S}}},
    "boxes": {"type": "array", "items": {"type": "object", "required": ["id", "zone", "label"], "properties": {"id": S, "zone": S, "label": S}}},
    "arrows": {"type": "array", "items": {"type": "object", "required": ["from", "to", "label"], "properties": {"from": S, "to": S, "label": S}}},
    "boundary": {"type": "object", "required": ["between", "gate"], "properties": {"between": {"type": "array", "items": S}, "gate": S}},
    "stages": {"type": "array", "items": {"type": "object", "required": ["sentence", "show"],
                                          "properties": {"sentence": S, "show": {"type": "array", "items": S}}}}}}
LIMITS = {"title": 60, "zone": 30, "note": 70, "box": 36, "arrow": 28, "gate": 16}
MAX_ZONES, MAX_IN_ZONE, MAX_OUTSIDE, MAX_ARROWS, MAX_STAGES = 3, 3, 4, 6, 8


def stems(text) -> set:
    """Content words, roughly stemmed, for comparing a figure's wording with the article's."""
    out = set()
    for w in re.findall(r"[a-z][a-z'-]+", str(text).lower().replace("’", "'")):
        w = w.strip("'-")
        if len(w) < 4 or w in STOP:
            continue
        for end in ("ments", "ment", "ations", "ation", "ities", "ity", "ing", "ed", "es", "s", "able", "al"):
            if w.endswith(end) and len(w) - len(end) >= 4:
                w = w[:-len(end)]
                break
        out.add(w)
    return out


def figure_text(im) -> str:
    r = im.get("reading") or {}
    return " ".join([im.get("caption") or ""] + [str(x) for x in r.get("labels", [])])


def is_chart(im) -> bool:
    r = im.get("reading") or {}
    marks = " ".join(str(m.get("mark", "")) for m in r.get("marks", [])).lower()
    return bool(re.search(r"\bbars?\b", marks)) or bool(re.search(r"\b(bar chart|waterfall|line chart|scatter|histogram)\b", str(r.get("summary", "")).lower()))


def assign(ep, ing, intake, script, voice, max_s, min_s=8.0):
    """Which sentences each figure belongs to. Returns ({figure number: {...}}, flags).

    A figure often sits at the end of the section before the one it illustrates, so two sections are
    considered: the one the figure sits in and the next. The one whose facts and analysis share more
    words with the figure's own labels wins (Siddarth's choice A, 2026-10-06); a tie goes to its own section."""
    facts = {f["id"]: f for f in ing["facts"]}
    analysis = {a["id"]: a for a in ing["analysis"]}
    both = {**facts, **analysis}
    by_id = {s["id"]: s for s in script["sentences"]}
    rows = [r for r in voice["sentences"] if r["id"] in by_id]
    order = [r["id"] for r in rows]
    on_screen = {}
    for i, r in enumerate(rows):
        nxt = rows[i + 1] if i + 1 < len(rows) and rows[i + 1]["section"] == r["section"] else None
        on_screen[r["id"]] = (nxt["start"] if nxt else r["end"]) - r["start"]
    sec_words = {}
    for item in both.values():
        sec_words.setdefault(item["section"], set()).update(stems(item["statement"]))
    blocks = {i["file"]: i.get("block") for i in intake.get("images", [])}
    tags = lambda sid: [x for x in by_id[sid].get("facts", []) + by_id[sid].get("analysis", []) if x in both]
    all_numbers = fact_numbers(list(facts.values()))
    out, flags, taken = {}, [], set()
    for im in ing.get("images", []):
        if not im.get("figure") or im.get("kind") != "diagram" or not im.get("reading"):
            continue
        n, fw = im["figure"], stems(figure_text(im))
        own = im.get("section") or (section_of_block(ep, blocks[im["file"]]) if blocks.get(im["file"]) is not None else None)
        if own is None:
            flags.append(f"Figure {n} could not be placed: its position in the article is not known.")
            continue
        score = {s: len(fw & sec_words.get(s, set())) for s in (own, own + 1)}
        part = own + 1 if score[own + 1] > score[own] else own
        weight = {sid: len(fw & stems(by_id[sid]["text"] + " " + " ".join(both[x]["statement"] for x in tags(sid)))) for sid in order}
        hit = [sid for sid in order if sid not in taken and any(both[x]["section"] == part for x in tags(sid))]
        runs, cur = [], []
        for sid in hit:
            if cur and by_id[sid]["section"] == by_id[cur[-1]]["section"] and order.index(sid) - order.index(cur[-1]) <= 2:
                gap = order[order.index(cur[-1]) + 1:order.index(sid)]
                if not any(g in taken for g in gap):
                    cur += gap + [sid]
                    continue
            if cur:
                runs.append(cur)
            cur = [sid]
        if cur:
            runs.append(cur)
        if not runs:
            flags.append(f"Figure {n} is not in the video: no sentence of the script draws on the part of the article it belongs to.")
            continue
        run = max(runs, key=lambda r: sum(weight[s] for s in r))
        row = {"figure": n, "file": im["file"], "caption": im.get("caption") or "", "article_section": part,
               "sat_in_section": own, "chart": is_chart(im)}
        if row["chart"]:
            # A chart is drawn by bar_chart from the facts. If the facts do not hold its numbers (an illustrative
            # chart, for example), there is nothing to point the planner to.
            shown = {round(x, 6) for label in im["reading"].get("labels", []) for x in numbers_in(str(label))
                     if not re.fullmatch(r"\s*\d[\d,]*\s*", str(label))}
            held = shown & all_numbers
            if len(held) < 2 or len(held) * 2 < len(shown):
                flags.append(f"Figure {n} (a chart) is not in the video: the facts do not state most of its numbers.")
                continue
            out[str(n)] = {**row, "sentences": run}
            continue
        while len(run) > 1 and sum(on_screen[s] for s in run) > max_s:        # keep the stretch that talks about the figure most
            run = run[1:] if weight[run[0]] < weight[run[-1]] else run[:-1]
        seconds = sum(on_screen[s] for s in run)
        if seconds < min_s:
            flags.append(f"Figure {n} is not in the video: the sentences it belongs to last only {seconds:.0f} s.")
            continue
        taken.update(run)
        out[str(n)] = {**row, "sentences": run, "seconds": round(seconds, 1)}
    return out, flags


def _clip(text, n):
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[:n - 1].rsplit(" ", 1)[0] + "…"


def fix_diagram(d, sentence_ids):
    """Everything Python can put right in a diagram description, so a retry is only for its content."""
    fix_strings(d, british, skip=("id", "zone", "from", "to", "between", "sentence", "show"))
    d["title"] = re.sub(r"^\s*(figure|fig\.?)\s*\d+\s*[:.,-]*\s*", "", d["title"], flags=re.I)
    zones, seen = [], set()
    for z in d["zones"]:
        if z["id"] and z["id"] not in seen and len(zones) < MAX_ZONES:
            seen.add(z["id"])
            zones.append(z)
    boxes, count = [], {}
    for b in d["boxes"]:
        if not b["id"] or b["id"] in seen or not b["label"].strip():
            continue
        zone = b["zone"] if b["zone"] in {z["id"] for z in zones} else ""
        if count.get(zone, 0) >= (MAX_IN_ZONE if zone else MAX_OUTSIDE):
            continue
        count[zone] = count.get(zone, 0) + 1
        seen.add(b["id"])
        boxes.append({**b, "zone": zone})
    arrows, pairs = [], set()
    for a in d["arrows"]:
        if a["from"] in seen and a["to"] in seen and a["from"] != a["to"] and (a["from"], a["to"]) not in pairs and len(arrows) < MAX_ARROWS:
            pairs.add((a["from"], a["to"]))
            arrows.append(a)
    zid = [z["id"] for z in zones]
    bt = [x for x in d["boundary"]["between"] if x in zid]
    ok = len(bt) == 2 and abs(zid.index(bt[0]) - zid.index(bt[1])) == 1
    d["boundary"] = {"between": sorted(bt, key=zid.index) if ok else [], "gate": d["boundary"]["gate"].strip() if ok else ""}
    names = seen | {f"{a['from']}>{a['to']}" for a in arrows} | ({"boundary"} if ok else set())
    stages = {}
    for st in d["stages"]:
        m = re.search(r"S\d{2}-\d{2}", st["sentence"])
        if m and m.group(0) in sentence_ids:
            show = [re.sub(r"\s*(->|→|>)\s*", ">", x.strip()) for x in st["show"]]
            stages.setdefault(m.group(0), []).extend(x for x in show if x in names)
    done, ordered = set(), []
    for sid in sentence_ids:
        if sid in stages:
            show = [x for x in dict.fromkeys(stages[sid]) if x not in done]
            done.update(show)
            if show:
                ordered.append({"sentence": sid, "show": show})
    ordered = ordered[:MAX_STAGES]
    done = {x for st in ordered for x in st["show"]}
    left = [x for x in list(zid) + [b["id"] for b in boxes] + (["boundary"] if ok else []) + sorted(n for n in names if ">" in n) if x not in done]
    if left and ordered:
        ordered[-1]["show"] += left                                        # nothing is described and then never drawn
    d.update(zones=zones, boxes=boxes, arrows=arrows, stages=ordered)
    return d


def check_diagram(d, image, linked, said):
    """What only the model can put right: too little to draw, labels too long, or wording and numbers
    that come from neither the figure nor the facts."""
    out = []
    if not d["zones"] and len(d["boxes"]) < 2:
        out.append("the diagram needs at least one zone, or two boxes")
    if len(d["stages"]) < 2:
        out.append("the diagram needs at least 2 stages, each tied to one of the sentence ids listed")
    texts = [("title", d["title"], LIMITS["title"])]
    texts += [("zone label", z["label"], LIMITS["zone"]) for z in d["zones"]] + [("zone note", z["note"], LIMITS["note"]) for z in d["zones"]]
    texts += [("box label", b["label"], LIMITS["box"]) for b in d["boxes"]] + [("arrow label", a["label"], LIMITS["arrow"]) for a in d["arrows"]]
    texts += [("gate label", d["boundary"]["gate"], LIMITS["gate"])]
    if not d["title"].strip() or any(not z["label"].strip() for z in d["zones"]):
        out.append("the title and every zone need a label")
    r = image.get("reading") or {}
    source = " ".join([figure_text(image), str(r.get("summary", ""))] + [" ".join(str(v) for v in m.values()) for m in r.get("marks", [])] +
                      [" ".join(str(v) for v in c.values()) for c in r.get("connections", [])])
    vocab = stems(british(source) + " " + source + " " + said + " " + " ".join(x.get("statement", "") + " " + x.get("quote", "") for x in linked))
    # A number the figure itself shows is the article's own; only numbers from nowhere are the model's.
    known = fact_numbers(linked + [{"statement": said, "quote": ""}, {"statement": source, "quote": ""}])
    for what, text, limit in texts:
        if len(text) > limit:
            out.append(f'the {what} "{text[:30]}…" is {len(text)} characters; the limit is {limit}')
        words = stems(text)
        if words and len(words & vocab) / len(words) < 0.75:
            out.append(f'the {what} "{text[:40]}" uses words that are in neither the figure nor the facts: {", ".join(sorted(words - vocab)[:4])}')
        for num, raw in numbers_in(text, raw=True):
            if round(num, 6) not in known:
                out.append(f'the {what} "{text[:40]}" shows "{raw}", which the facts do not give and the narrator does not say')
    return out


def stage_times(d, starts, beat_start):
    """Each stage with the moment it appears, in seconds from the start of the beat."""
    out = []
    for i, st in enumerate(d["stages"]):
        at = 0.0 if i == 0 else max(0.0, starts[st["sentence"]] - beat_start)
        out.append({"at": round(at, 3), "show": st["show"]})
    return out


def clean_caption(caption):
    """The article's caption for the screen: its em dash becomes a colon (no em dashes in generated output)."""
    c = re.sub(r"^\s*((?:Figure|Fig\.?)\s*\d+)\s*[—–-]\s*", r"\1: ", " ".join(str(caption).split()))
    c = re.sub(r"\s+[—–]\s+", ", ", c)
    first = re.split(r"(?<=[.!?])\s", c)[0]
    return _clip(first, 200)
