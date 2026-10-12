"""Inventory (Rev 8 D27: visual first). What the article can show, found by Python alone (no model):
the headings (the scenes), the figures, the numbers by kind, the quotations, the framework signals and the
figure most likely to be the hero. The scene planner reads it before it plans anything.

Written to inventory.json in the episode folder."""
import json
import re

from ... import rules
from ...textfix import numbers_in
from ..intake.common import blocks, body_and_rest, clean_md
from .common import episode, norm

FIGCAP = re.compile(r"^(?:Figure|Fig\.?)\s*(\d+)\b", re.I)
LEADIN = re.compile(r"^\*\*([^*]{6,110}?)\*\*")
ORDINAL = re.compile(r"^(First|Second|Third|Fourth|Fifth|Finally|Last)\b[,:]?\s", re.I)
QUOTED = re.compile(r"[“\"]([^“”\"]{20,200})[”\"]")
STOP = set("the and for are was were with that this from into over than then have has had not but its their which what when how why who".split())


def _tokens(text):
    return {w for w in re.findall(r"[a-z]{4,}", (text or "").lower()) if w not in STOP}


def _kind_counts(text):
    out = {"money": 0, "percent": 0, "year": 0, "other": 0}
    for m in rules.TOKEN.finditer(text):
        if rules.YEAR.match(m.group(2)) and not m.group(1) and not m.group(3):
            out["year"] += 1
        elif m.group(1):
            out["money"] += 1
        elif m.group(3) and m.group(3).strip().lower() in ("%", "percent"):
            out["percent"] += 1
        else:
            out["other"] += 1
    return out


def build(ep, ing, intake) -> dict:
    md = (ep / "source" / "article.md").read_text().splitlines()
    body = "\n".join(md[:body_and_rest(md)])
    heads, cur = [], None
    for i, b in enumerate(blocks(body)):
        s = b.lstrip()
        if s.startswith("#"):
            level = len(s) - len(s.lstrip("#"))
            cur = {"level": level, "title": clean_md(b), "first": i, "last": i, "text": [], "raw": []}
            heads.append(cur)
        elif cur is not None:
            cur["text"].append(clean_md(b))
            cur["raw"].append(b)
            cur["last"] = i
    figures = []
    for im in intake.get("images", []):
        if im.get("figure") is None:
            continue
        read = next((x for x in ing.get("images", []) if x.get("file") == im["file"]), {})
        figures.append({"figure": im["figure"], "file": im["file"], "block": im.get("block"), "caption": clean_md(im.get("caption") or ""),
                        "kind": read.get("kind") or "", "summary": (read.get("reading") or {}).get("summary", "")})
    scenes, n = [], 0
    for h in heads:
        words = [t for t in h["text"] if t and not FIGCAP.match(t)]
        if not words:
            continue
        n += 1
        text = " ".join(words)
        raw = "\n".join(h["raw"])
        own = [f["figure"] for f in figures if f.get("block") is not None and h["first"] < f["block"] <= h["last"]]
        scenes.append({"n": n, "level": h["level"], "title": h["title"], "words": len(text.split()), "figures": own,
                       "numbers": _kind_counts(re.sub(r"\^[\d,]+\^", "", text)),
                       "quotes": [q for q in QUOTED.findall(raw)][:6],
                       "lead_ins": [m.group(1).strip(" .") for l in raw.splitlines() if (m := LEADIN.match(l.strip())) and not FIGCAP.match(m.group(1))],
                       "ordinal_run": sum(1 for t in words if ORDINAL.match(t)) >= 2})
    thesis = " ".join([ing.get("thesis") or "", heads[0]["title"] if heads else ""])
    goal = _tokens(thesis)
    cand = []
    for f in figures:
        toks = _tokens(f["caption"] + " " + f["summary"])
        overlap = len(toks & goal)
        shared = sum(1 for g in figures if g is not f and len(toks & _tokens(g["caption"] + " " + g["summary"])) >= 2)
        cand.append({"figure": f["figure"], "score": overlap * 2 + shared, "overlap_with_title_and_thesis": overlap, "shares_terms_with": shared})
    cand.sort(key=lambda c: (-c["score"], c["figure"]))
    return {"scenes": scenes, "figures": figures, "hero_candidates": cand[:3],
            "totals": {"headings": len(scenes), "figures": len(figures), "body_words": sum(s["words"] for s in scenes),
                       "numbers": _kind_counts(body), "quotes": sum(len(s["quotes"]) for s in scenes),
                       "framework_signals": sum(len(s["lead_ins"]) + (1 if s["ordinal_run"] else 0) for s in scenes)}}


def run(job, ctx, log):
    ep = episode(ctx)
    ing = json.loads((ep / "ingest.json").read_text())
    intake = json.loads((ep / "intake.json").read_text())
    inv = build(ep, ing, intake)
    (ep / "inventory.json").write_text(json.dumps(inv, indent=2, ensure_ascii=False))
    ctx["inventory"] = inv["totals"]
    t = inv["totals"]
    log.info("Inventory: %d headings, %d figures, %d framework signals, hero candidates %s", t["headings"], t["figures"],
             t["framework_signals"], [c["figure"] for c in inv["hero_candidates"]])
