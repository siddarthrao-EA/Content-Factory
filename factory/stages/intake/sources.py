"""Piece 4: match every body citation to the source list (Rev 5 §7.1).

Supports superscript numbers + a numbered list (^3^, ^12,13^, ^4–6^) and real Word footnotes ([^3]).
"""
import re
from pathlib import Path

from ...runner.core import StopRun
from .common import blocks, body_and_rest, channel_settings, clean_md

SUP = re.compile(r"\^([\d][\d,\s–-]*)\^")
FOOTREF = re.compile(r"\[\^(\d+)\](?!:)")
FOOTDEF = re.compile(r"^\[\^(\d+)\]:\s*(.*)$")
ITEM = re.compile(r"^(\d+)[.)]\s+(.*)$")
URL = re.compile(r"https?://[^\s)\]>]+")


def _numbers(spec):
    out = []
    for part in re.split(r"\s*,\s*", spec.strip()):
        m = re.match(r"^(\d+)\s*[–-]\s*(\d+)$", part)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            out += list(range(a, b + 1)) if a <= b else [a, b]
        elif part.isdigit():
            out.append(int(part))
    return out


def _list_items(lines, pattern):
    """Numbered items with their indented continuation lines."""
    items, cur = [], None
    for line in lines:
        m = pattern.match(line)
        if m:
            cur = {"n": int(m.group(1)), "raw": [m.group(2)]}
            items.append(cur)
        elif cur and (line.startswith((" ", "\t")) or not line.strip()):
            cur["raw"].append(line.strip().lstrip(">").strip())
        elif line.strip():
            cur = None
    return items


def has_sources(md: str) -> bool:
    """Quick pre-check used by Intake's first piece, before any episode folder exists."""
    lines = md.splitlines()
    if FOOTREF.search(md):
        return any(FOOTDEF.match(l) for l in lines)
    return bool(_list_items(lines[body_and_rest(lines):], ITEM))


def run(job, ctx, log):
    settings = channel_settings(job.info["channel"]).get("intake", {})
    md = (Path(ctx["episode_dir"]) / "source" / "article.md").read_text()
    lines = md.splitlines()
    warnings = []

    footnote_mode = bool(FOOTREF.search(md))
    if footnote_mode:
        first_def = next((i for i, l in enumerate(lines) if FOOTDEF.match(l)), len(lines))
        cut = min(first_def, body_and_rest(lines))
        items = _list_items(lines[cut:], FOOTDEF)
        cite_re = FOOTREF
    else:
        cut = body_and_rest(lines)
        items = _list_items(lines[cut:], ITEM)
        cite_re = SUP

    sources = []
    for it in items:
        raw = " ".join(x for x in it["raw"] if x)
        if SUP.search(raw):
            warnings.append(f"Source {it['n']} contains a stray superscript number.")
        sources.append({"n": it["n"], "text": clean_md(raw), "urls": list(dict.fromkeys(u.rstrip(".,;") for u in URL.findall(raw)))})

    if not sources:
        if settings.get("require_sources", False):
            raise StopRun("No sources found in the article (no numbered source list or footnotes). "
                          "DataDomine requires sources. Add them and drop the file again.")
        warnings.append("No sources found in the article.")

    citations = []
    for p_index, block in enumerate(blocks("\n".join(lines[:cut]))):
        for m in cite_re.finditer(block):
            nums = _numbers(m.group(1))
            if not nums:
                continue
            before = clean_md(block[:m.start()])[-140:]
            citations.append({"numbers": nums, "paragraph": p_index, "context": before})

    listed = [s["n"] for s in sources]
    dupes = sorted({n for n in listed if listed.count(n) > 1})
    if dupes:
        warnings.append(f"Source list repeats number(s): {', '.join(map(str, dupes))}.")
    cited_order = []
    for c in citations:
        for n in c["numbers"]:
            if n not in cited_order:
                cited_order.append(n)
    for n in cited_order:
        if n not in listed:
            warnings.append(f"Citation {n} has no matching source — marked \"missing\" in source lists.")
    for n in listed:
        if n not in cited_order:
            warnings.append(f"Source {n} is listed but never cited.")
    if cited_order != sorted(cited_order):
        warnings.append("Citations first appear out of order: " + " ".join(map(str, cited_order)) + ".")

    ctx["sources"] = sources
    ctx["citations"] = citations
    ctx["source_format"] = "footnotes" if footnote_mode else "superscript + numbered list"
    ctx.set_warnings("sources", warnings)
    log.info("Sources: %d listed, %d citations, %d warnings", len(sources), len(citations), len(warnings))
