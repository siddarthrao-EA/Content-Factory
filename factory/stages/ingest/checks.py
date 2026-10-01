"""Ingest Python checks (Rev 5 §7.2) — no model.

- every quote exists word for word in the article (and in the claimed section)
- sources attached by Python at paragraph level: sourced / sourced (paragraph) / unsourced
- facts containing cause-and-effect words are flagged for splitting
- every number in an analysis traces to a fact it links to
- consistency: Python does the arithmetic the model only wrote down
"""
import ast
import json
import operator
import re

from ..intake.common import blocks, body_and_rest, clean_md
from ..intake.sources import _numbers
from .common import episode, norm, sections

CAUSAL = re.compile(r"\b(because|due to|caused|causes|causing|as a result|led to|leading to|resulted in)\b", re.I)
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
MARK = re.compile(r"\^([\d,\s–-]+)\^")
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def _paragraphs(ep):
    """Body paragraphs with their citation numbers, per sentence and per paragraph."""
    md = (ep / "source" / "article.md").read_text().splitlines()
    out = []
    for b in blocks("\n".join(md[:body_and_rest(md)])):
        b = re.sub(r"([.!?][\"”’']?)(\^[\d,\s–-]+\^)", r"\2\1", b)          # marker before its full stop
        b = MARK.sub(lambda m: f" ⟦{m.group(1)}⟧ ", b)
        text = clean_md(b)
        sents = []
        for s in re.split(r"(?<=[.!?])\s+|(?<=[.!?][\"”’'])\s+", text):
            nums = [n for spec in re.findall(r"⟦([^⟧]*)⟧", s) for n in _numbers(spec)]
            sents.append((norm(re.sub(r"⟦[^⟧]*⟧", "", s)), nums))
        para_nums = sorted({n for _, ns in sents for n in ns})
        out.append({"norm": norm(re.sub(r"⟦[^⟧]*⟧", "", text)), "sentences": sents, "numbers": para_nums})
    return out


class _Body:
    """All body paragraphs joined, so a quote may span a paragraph break."""

    def __init__(self, paras):
        self.paras, self.spans, pos, parts = paras, [], 0, []
        for p in paras:
            self.spans.append((pos, pos + len(p["norm"])))
            parts.append(p["norm"])
            pos += len(p["norm"]) + 1
        self.text = " ".join(parts)

    def find(self, q):
        i = self.text.find(q) if q else -1
        if i < 0:
            return None
        return [p for p, (a, b) in zip(self.paras, self.spans) if a < i + len(q) and i < b]

    def status(self, q):
        hit = self.find(q)
        if hit is None:
            return "quote not found", []
        nums = [n for p in hit for s, ns in p["sentences"] if s and (s in q or q in s) for n in ns]
        if nums:
            return "sourced", sorted(set(nums))
        para = sorted({n for p in hit for n in p["numbers"]})
        return ("sourced (paragraph)", para) if para else ("unsourced", [])


def _eval(expr):
    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -ev(node.operand)
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            return OPS[type(node.op)](ev(node.left), ev(node.right))
        raise ValueError("not plain arithmetic")
    return ev(ast.parse(expr.replace(",", ""), mode="eval"))


def _nums(text):
    return {n.replace(",", "").rstrip(".") for n in NUMBER.findall(text)}


def run(job, ctx, log):
    ep = episode(ctx)
    body = _Body(_paragraphs(ep))
    secs = {s["n"]: norm(s["text"]) for s in sections(ep)}
    flags = []

    facts = ctx.data.get("facts", [])
    by_id = {f["id"]: f for f in facts}
    for f in facts:
        q = norm(f["quote"])
        f["quote_found"] = body.find(q) is not None
        f["in_section"] = q in secs.get(f["section"], "")
        f["status"], f["sources"] = body.status(q)
        f["split"] = bool(CAUSAL.search(f["statement"]))
        if not f["quote_found"]:
            flags.append(f"{f['id']}: quote not found word for word in the article — check it.")
        elif not f["in_section"]:
            flags.append(f"{f['id']}: quote found, but not in the section it was listed under.")
        if f["status"] == "sourced (paragraph)":
            flags.append(f"{f['id']}: sourced only at paragraph level (sources {f['sources']}) — please confirm.")
        if f["status"] == "unsourced":
            flags.append(f"{f['id']}: unsourced fact — add a source, mark as own analysis, or cut.")
        if f["split"]:
            flags.append(f"{f['id']}: a fact with a cause-and-effect word — split into fact + analysis.")

    for a in ctx.data.get("analysis", []):
        q = norm(a["quote"])
        a["quote_found"] = body.find(q) is not None
        if not a["quote_found"]:
            flags.append(f"{a['id']}: quote not found word for word in the article — check it.")
        missing_ids = [u for u in a["uses"] if u not in by_id]
        if missing_ids:
            flags.append(f"{a['id']}: links to facts that don't exist ({', '.join(missing_ids)}).")
        linked = set()
        for u in a["uses"]:
            if u in by_id:
                linked |= _nums(by_id[u]["statement"] + " " + by_id[u]["quote"])
        untraced = sorted(_nums(a["statement"]) - linked)
        a["untraced_numbers"] = untraced
        if untraced:
            flags.append(f"{a['id']}: number(s) {', '.join(untraced)} don't trace to a linked fact.")

    cons = ctx.data.get("consistency") or {"relations": [], "doubts": []}
    for r in cons["relations"]:
        r["quote_found"] = body.find(norm(r["quote"])) is not None
        try:
            r["computed"] = round(_eval(r["expression"]), 6)
        except (ValueError, SyntaxError, ZeroDivisionError, TypeError):
            r["computed"] = None
            flags.append(f"Couldn't calculate \"{r['expression']}\" (from: \"{r['quote'][:80]}\").")
            continue
        if r["stated"] is not None:
            ok = abs(r["computed"] - r["stated"]) <= max(0.5, abs(r["stated"]) * 0.005)
            r["matches"] = ok
            if not ok:
                flags.append(f"Arithmetic: {r['expression']} = {r['computed']:g}, but the article says "
                             f"{r['stated']:g} (\"{r['quote'][:80]}\").")
    for d in cons["doubts"]:
        flags.append(f"Doubt — verify: {d['doubt']} (\"{d['quote'][:80]}\")")

    intake = json.loads((ep / "intake.json").read_text())
    readings = ctx.data.get("image_readings", {})
    images = []
    for im in intake["images"]:
        rule = image_by_rule(im)
        reading = readings.get(im["file"])
        images.append({"file": im["file"], "figure": im.get("figure"), "caption": im.get("caption"),
                       "width": im.get("width"), "height": im.get("height"),
                       "kind": rule or (reading or {}).get("kind"),
                       "decided_by": "rule (small, no caption)" if rule else ("model (vision)" if reading else "failed"),
                       "reading": reading})
        if not rule and not reading:
            flags.append(f"{im['file']}: the image reading failed — classify it in review.")

    flags += list(ctx.data.get("ingest_flags", {}).values())
    ctx["ingest_images"] = images
    ctx["ingest_check_flags"] = flags
    log.info("Checks: %d facts, %d analysis, %d flags", len(facts), len(ctx.data.get("analysis", [])), len(flags))


def image_by_rule(im):
    """Decision B: small uncaptioned images are decorative without asking the model."""
    if not im.get("figure") and min(im.get("width") or 0, im.get("height") or 0) < 300:
        return "decorative"
    return None
