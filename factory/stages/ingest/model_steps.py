"""Ingest model pieces (Rev 5 §7.2): skeleton -> claims per section -> consistency -> images.

Order matters: every article request shares one prefix (read once, reused); images come last
and carry no article, so they never make Ollama forget the article mid-batch.
"""
import base64
import json

from ... import config
from ...runner.core import StopRun
from ..intake.common import blocks, clean_md
from .common import article_prefix, ask, episode, prompt, sections

S = {"type": "string"}
SKELETON = {"type": "object", "required": ["thesis", "sections", "cases"], "properties": {
    "thesis": {**S, "minLength": 10},
    "sections": {"type": "array", "items": {"type": "object", "required": ["title", "purpose"],
                 "properties": {"title": S, "purpose": S}}},
    "cases": {"type": "array", "items": {"type": "object", "required": ["name", "tag", "section"],
              "properties": {"name": S, "tag": {"type": "string", "enum": ["real", "real-anonymised", "illustrative"]},
                             "section": S}}}}}
CLAIMS = {"type": "object", "required": ["claims"], "properties": {
    "claims": {"type": "array", "items": {"type": "object",
               "required": ["id", "type", "fact_kind", "statement", "quote", "uses"],
               "properties": {"id": S, "type": {"type": "string", "enum": ["fact", "analysis"]},
                              "fact_kind": {"type": "string", "enum": ["number", "date", "named_event", "attribution",
                                                                       "quotation", "other", "none"]},
                              "statement": {**S, "minLength": 3}, "quote": {**S, "minLength": 3},
                              "uses": {"type": "array", "items": S}}}}}}
CONSISTENCY = {"type": "object", "required": ["relations", "doubts"], "properties": {
    "relations": {"type": "array", "items": {"type": "object", "required": ["quote", "expression", "stated"],
                  "properties": {"quote": S, "expression": S, "stated": {"type": ["number", "null"]}}}},
    "doubts": {"type": "array", "items": {"type": "object", "required": ["quote", "doubt"],
               "properties": {"quote": S, "doubt": S}}}}}
IMAGE = {"type": "object", "required": ["kind", "labels", "marks", "connections", "summary"], "properties": {
    "kind": {"type": "string", "enum": ["diagram", "photo", "decorative"]},
    "labels": {"type": "array", "items": S},
    "marks": {"type": "array", "items": {"type": "object", "required": ["mark", "where", "meaning"],
              "properties": {"mark": S, "where": S, "meaning": S}}},
    "connections": {"type": "array", "items": {"type": "object", "required": ["from", "to", "label"],
                    "properties": {"from": S, "to": S, "label": S}}},
    "summary": S}}


def skeleton(job, ctx, log):
    ep = episode(ctx)
    secs = sections(ep)
    titles = [s["title"] for s in secs]

    def check(a):
        got = [s["title"].strip() for s in a["sections"]]
        return [] if got == titles else [f"sections must be exactly these {len(titles)} titles in order"]

    answer = ask(ctx, "skeleton", prompt("skeleton", section_titles="\n".join(f"  - {t}" for t in titles)),
                 SKELETON, log, prefix=article_prefix(ep), check=check)
    attempts = ctx.data["model_calls"]["skeleton"]["attempts"]
    tokens = max((a.get("prompt_tokens") or 0) for a in attempts) if attempts else 0
    ctx["exact_tokens"] = tokens
    if tokens >= config.NUM_CTX - 1024:
        raise StopRun(f"The article used {tokens:,} tokens — too close to the {config.NUM_CTX:,}-token window, "
                      "so the model may not have read all of it. Nothing after Intake was kept.")
    ctx["skeleton"] = answer


def claims(job, ctx, log, n):
    ep = episode(ctx)
    sec = next(s for s in sections(ep) if s["n"] == n)
    facts = ctx.data.setdefault("facts", [])
    known = "\n".join(f"{f['id']}: {f['statement']}" for f in facts) or "(none yet)"
    answer = ask(ctx, f"claims-{n:02d}", prompt("claims", title=sec["title"], known_facts=known),
                 CLAIMS, log, prefix=article_prefix(ep))
    store = ctx.data.setdefault("sections_claims", {})
    if answer is None:
        store[str(n)] = {"title": sec["title"], "claims": []}
        return
    # Python gives every claim its permanent ID (F001 facts, A001 analysis), never the model.
    analysis = ctx.data.setdefault("analysis", [])
    local = {}
    for c in answer["claims"]:
        if c["type"] == "fact":
            local[c["id"]] = f"F{len(facts) + 1:03d}"
            facts.append({"id": local[c["id"]], "section": n, "kind": c["fact_kind"],
                          "statement": c["statement"], "quote": c["quote"]})
    for c in answer["claims"]:
        if c["type"] == "analysis":
            uses = [local.get(u, u) for u in c["uses"]]
            analysis.append({"id": f"A{len(analysis) + 1:03d}", "section": n, "statement": c["statement"],
                             "quote": c["quote"], "uses": uses})
    store[str(n)] = {"title": sec["title"], "claims": len(answer["claims"])}


def consistency(job, ctx, log):
    ep = episode(ctx)
    ctx["consistency"] = ask(ctx, "consistency", prompt("consistency"), CONSISTENCY, log,
                             prefix=article_prefix(ep)) or {"relations": [], "doubts": []}


def image(job, ctx, log, file):
    ep = episode(ctx)
    intake = json.loads((ep / "intake.json").read_text())
    intake_img = next(i for i in intake["images"] if i["file"] == file)
    bl = blocks((ep / "source" / "article.md").read_text())
    i = intake_img["block"]

    def text_at(step):
        j = i + step
        while 0 <= j < len(bl):
            t = clean_md(bl[j])
            if t and not t.lower().startswith(("figure", "fig.")) and "![" not in bl[j]:
                return t[:600]
            j += step
        return ""

    data = base64.b64encode((ep / "source" / "images" / file).read_bytes()).decode()
    answer = ask(ctx, f"image-{file}", prompt("image", caption=intake_img.get("caption") or "(no caption)",
                                              before=text_at(-1), after=text_at(1)),
                 IMAGE, log, images=[data])
    ctx.data.setdefault("image_readings", {})[file] = answer
