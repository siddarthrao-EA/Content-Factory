"""Ingest model pieces (Rev 5 §7.2): skeleton -> claims per section -> consistency -> images.

Order matters: every article request shares one prefix (read once, reused); images come last
and carry no article, so they never make Ollama forget the article mid-batch.
"""
import base64
import json

from ... import config
from ...runner.core import StopRun
from ..intake.common import blocks, clean_md
from ...textfix import _ids_in
from .common import article_prefix, ask, cut_quote, episode, prompt, sections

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
               "required": ["id", "type", "fact_kind", "statement", "quote_start", "quote_end", "uses"],
               "properties": {"id": S, "type": {"type": "string", "enum": ["fact", "analysis"]},
                              "fact_kind": {"type": "string", "enum": ["number", "date", "named_event", "attribution",
                                                                       "quotation", "other", "none"]},
                              "statement": {**S, "minLength": 3}, "quote_start": {**S, "minLength": 3},
                              "quote_end": {**S, "minLength": 3},
                              "uses": {"type": "array", "items": S}}}}}}
LINKS = {"type": "object", "required": ["links"], "properties": {
    "links": {"type": "array", "items": {"type": "object", "required": ["id", "uses"],
              "properties": {"id": S, "uses": {"type": "array", "items": S}}}}}}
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
        raise StopRun(f"The article used {tokens:,} tokens: too close to the {config.NUM_CTX:,}-token window, "
                      "so the model may not have read all of it. Nothing after Intake was kept.")
    ctx["skeleton"] = answer


def claims(job, ctx, log, n):
    ep = episode(ctx)
    sec = next(s for s in sections(ep) if s["n"] == n)
    answer = ask(ctx, f"claims-{n:02d}", prompt("claims", title=sec["title"]), CLAIMS, log, prefix=article_prefix(ep))
    store = ctx.data.setdefault("sections_claims", {})
    # A piece that runs again replaces its own section's claims; ids are given out again at the end.
    facts = [f for f in ctx.data.get("facts", []) if f["section"] != n]
    analysis = [a for a in ctx.data.get("analysis", []) if a["section"] != n]
    if answer is None:
        store[str(n)] = {"title": sec["title"], "claims": []}
        ctx["facts"], ctx["analysis"] = facts, analysis
        return
    # Python gives every claim its permanent ID (F001 facts, A001 analysis), never the model. Analysis
    # items get a local id as well, so analysis may rest on analysis (Rev 6.1 I-02).
    local, new_f, new_a = {}, [], []
    article = (ep / "source" / "article.txt").read_text()
    for c in answer["claims"]:
        # The model wrote only the first and last words; Python cuts the passage from the article (I-04).
        # A claim the model filed under the wrong section is still found in the whole article: the passage
        # then carries its real source, and the checks flag that it sits in another section (Rev 6.4).
        quote = cut_quote(sec["text"], c["quote_start"], c["quote_end"])
        if quote is None:
            quote = cut_quote(article, c["quote_start"], c["quote_end"])
        item = {"section": n, "statement": c["statement"],
                "quote": quote if quote is not None else f"{c['quote_start']} ... {c['quote_end']}", "local": c["id"]}
        if c["type"] == "fact":
            new_f.append({**item, "kind": c["fact_kind"]})
        else:
            new_a.append({**item, "uses_local": list(c["uses"])})
    facts = sorted(facts + new_f, key=lambda x: x["section"])           # stable: article order
    analysis = sorted(analysis + new_a, key=lambda x: x["section"])
    ctx["facts"], ctx["analysis"] = facts, analysis
    store[str(n)] = {"title": sec["title"], "claims": len(answer["claims"])}


def number_claims(ctx):
    """Permanent ids in article order, and each section's local links turned into them. Runs when all
    claims pieces are done (it is safe to run more than once)."""
    facts, analysis = ctx.data.get("facts", []), ctx.data.get("analysis", [])
    local = {}
    for i, f in enumerate(facts, 1):
        f["id"] = f"F{i:03d}"
        local[(f["section"], f.get("local"))] = f["id"]
    for i, a in enumerate(analysis, 1):
        a["id"] = f"A{i:03d}"
        local[(a["section"], a.get("local"))] = a["id"]
    for a in analysis:
        if "uses_local" in a:                       # translated once; links added later are kept
            uses = [local.get((a["section"], u)) for u in a.pop("uses_local")]
            a["uses"] = [u for u in dict.fromkeys(uses) if u and u != a["id"]]
        a.setdefault("uses", [])
    for x in facts + analysis:
        x.pop("local", None)
    return facts, analysis


def links(job, ctx, log):
    """One request that links analysis to facts and analysis in other sections (Rev 6.1 I-05). The model
    proposes; Python keeps only ids that exist and merges them with the links made inside each section."""
    facts, analysis = number_claims(ctx)
    if not analysis or not facts:
        return
    short = lambda t: " ".join(t.split())[:170]
    task = prompt("links", facts="\n".join(f"{f['id']}: {short(f['statement'])}" for f in facts),
                  analysis="\n".join(f"{a['id']}: {short(a['statement'])} [{', '.join(a['uses']) or 'nothing'}]" for a in analysis))
    approx = len(task) / 3.2
    if approx > config.NUM_CTX - 4500:
        ctx.data.setdefault("ingest_flags", {})["links"] = (
            f"links: the article has too many claims for one linking request (about {approx:,.0f} tokens); "
            "analysis is linked only to facts in its own section.")
        return
    answer = ask(ctx, "links", task, LINKS, log, num_predict=4096)
    if answer is None:
        return
    known = {x["id"] for x in facts} | {x["id"] for x in analysis}
    by_id, added = {a["id"]: a for a in analysis}, 0
    for row in answer["links"]:
        target = next((i for i in _ids_in(row["id"]) if i in by_id), None)
        if not target:
            continue
        for u in _ids_in(row["uses"]):
            if u in known and u != target and u not in by_id[target]["uses"]:
                by_id[target]["uses"].append(u)
                added += 1
    ctx["ingest_links_added"] = added
    log.info("Links: %d added across sections", added)


def consistency(job, ctx, log):
    ep = episode(ctx)
    number_claims(ctx)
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
