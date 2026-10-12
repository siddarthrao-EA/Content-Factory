"""Metadata pieces: the model writes titles, hook lines and tags; Python builds chapters, sources and the description."""
import requests

from ... import rules
from ...textfix import numbers_in, source_dashes
from .common import (SUBSTACK_URL, Rules, call, canonical_url, check_text, clean_item, episode, lines, linked, load, material,
                     prompt, same_text, sentences, used_sources)

S = {"type": "string"}
IDS = {"type": "array", "items": S}
LINE = {"type": "object", "required": ["text", "facts"], "properties": {"text": {**S, "minLength": 5}, "facts": IDS}}
META = {"type": "object", "required": ["titles", "hook_lines", "tags"],
        "properties": {"titles": {"type": "array", "items": LINE}, "hook_lines": {"type": "array", "items": LINE},
                       "tags": {"type": "array", "items": {**S, "minLength": 2}}}}


def _script_facts(script):
    order = []
    for s in script["sentences"]:
        for f in s["facts"]:
            if f not in order:
                order.append(f)
    return order


def titles(job, ctx, log):
    ch = job.info["channel"]
    rl = Rules(ch)
    st = rl.st
    facts, analysis, _ = material(ctx)
    script = load(ctx, "script.json")
    hook = next(h for h in script["hooks"] if h["id"] == script["chosen_hook"])
    used = _script_facts(script)
    (t_lo, t_hi), (g_lo, g_hi) = st["titles"], st["tags"]
    task = prompt("metadata", titles_min=t_lo, titles_max=t_hi, title_max=st["title_max_chars"] + 1, tags_min=g_lo, tags_max=g_hi,
                  title=script.get("title") or "(none)", promise=script["promise"], thesis=script["thesis"],
                  hook=hook.get("opening") or f"{hook['event_date']}: {hook['event']}",
                  outline="; ".join(f"{s['n']}. {s.get('chapter') or s['name']}" for s in script["sections"]), facts=lines(used, facts, 160))

    def fix(a):
        for x in a["titles"] + a["hook_lines"]:
            clean_item(x)                               # ids out of the text, "95%", British spelling
            x["facts"] = [f for f in x["facts"] if f in facts]
        # The model often writes the hook lines as one block. Python splits it by sentence and keeps at most three
        # lines, so the count is never a reason to ask again (Rev 6.4).
        ls = a["hook_lines"]
        if len(ls) < 2:
            split = [{"text": t, "facts": list(x["facts"])} for x in ls for t in sentences(x["text"])]
            if len(split) >= 2:
                ls = split
        a["hook_lines"] = ls[:3]

    def check(a):
        out = []
        for x in a["titles"]:
            if any(same_text(x["text"], ex) for ex in rl.title_examples):
                out.append(f'title "{x["text"][:50]}" is the example from the voice profile; write a new one')
            out += rules.r001_unit_follows_claim(script["promise"] + " " + x["text"], x["text"])          # R-001, R-003
        stacks = [tuple(numbers_in(x["text"])) for x in a["titles"]]
        if len(a["titles"]) > 1 and len(set(stacks)) == 1:
            out.append("every title uses the same numbers; give titles with different numbers so there is a real choice")
        if not t_lo <= len(a["titles"]) <= t_hi:
            out.append(f"there must be {t_lo} to {t_hi} titles")
        if not 2 <= len(a["hook_lines"]) <= 3:
            out.append("there must be 2 or 3 hook lines")
        for x in a["titles"] + a["hook_lines"]:
            bad = [f for f in x["facts"] if f not in used]
            if bad:
                out.append(f"it uses facts the video does not use: {', '.join(bad)}")
            out += check_text(x["text"], linked(x, facts, analysis), rl)
        for x in a["titles"]:
            if len(x["text"]) > st["title_max_chars"]:
                out.append(f'title "{x["text"][:40]}…" is {len(x["text"])} characters; the limit is {st["title_max_chars"]}')
        if not g_lo <= len(a["tags"]) <= g_hi:
            out.append(f"there must be {g_lo} to {g_hi} tags")
        if len(", ".join(a["tags"])) > st["tags_max_chars"]:
            out.append(f"the tags are longer than {st['tags_max_chars']} characters in total")
        return out

    answer, problems = call(ctx, "metadata-titles", task, META, log, ch, num_predict=1500, check=check, fix=fix)
    ctx["meta_titles"] = {"answer": answer or {"titles": [], "hook_lines": [], "tags": []}, "problems": problems}


def _stamp(seconds):
    seconds = int(round(seconds))
    return f"{seconds // 60}:{seconds % 60:02d}"


def _check_link(url, timeout):
    try:
        r = requests.get(url, timeout=timeout, stream=True, headers={"User-Agent": "Mozilla/5.0 (link check)"})
        r.close()
        return "ok" if r.status_code < 400 else f"couldn't check (the site answered {r.status_code})"
    except requests.RequestException:
        return "couldn't check (no answer)"


def build(job, ctx, log):
    """Chapters at the script's pace (final times come from Siddarth's own timeline) and the show-notes sources."""
    ch = job.info["channel"]
    st = Rules(ch).st
    facts, _, _ = material(ctx)
    script = load(ctx, "script.json")
    m = ctx["meta_titles"]["answer"]

    chapters, t = [], 0.0
    for sec in script["sections"]:
        length = sum(s["words"] for s in script["sentences"] if s["section"] == sec["n"]) / st["wpm"] * 60
        if length > 0:                                   # a scene with nothing said is not a chapter
            chapters.append({"time": _stamp(t), "name": sec.get("chapter") or sec["name"]})
        t += length
        if sec["n"] == script["sponsor_after"]:
            t += 60
    sources = []
    for s in used_sources(_script_facts(script), facts, load(ctx, "intake.json").get("sources", [])):
        status = "missing" if s["text"] == "missing" else (_check_link(s["urls"][0], st["link_check_timeout_s"]) if s["urls"] else "no link")
        sources.append({**s, "link": status})
        log.info("Source %s: %s", s["n"], status)

    url = canonical_url(ctx)
    d = [x["text"] for x in m["hook_lines"]] + ["", f"The full essay: {url}", "", "CHAPTERS (provisional; final times come from the finished video)"]
    d += [f"{c['time']} {c['name']}" for c in chapters] + ["", "SOURCES"]
    for i, s in enumerate(sources, 1):
        mark = "" if s["link"] == "ok" or s["link"].startswith("couldn't check") else f" [{s['link']}]"
        text = s["text"]
        for u in s["urls"]:
            text = text.replace(u, "").strip()
        d.append(f"{i}. {source_dashes(text)}{(' ' + s['urls'][0]) if s['urls'] else ''}{mark}")
    d += ["", "CREDITS", "[CREDITS: filled at publish-prep from assets.csv]", "", "[SPONSOR: placeholder, removed if there is no sponsor]"]

    blocked = [s for s in sources if s["link"].startswith("couldn't check")]
    flags = [f"Source {s['n']}: {s['link']}" for s in sources if s["link"] != "ok" and s not in blocked]
    if blocked:
        flags.append(f"{len(blocked)} source link(s) could not be checked automatically (the sites refuse automatic visits): "
                     f"sources {', '.join(str(s['n']) for s in blocked)}. Open each by hand once.")
    if url == SUBSTACK_URL:
        flags.append("No canonical_url in the episode's metadata.yaml: the essay link is a placeholder.")
    if len(chapters) < 3:
        flags.append("YouTube needs at least 3 chapters.")
    secs = [int(c["time"].split(":")[0]) * 60 + int(c["time"].split(":")[1]) for c in chapters]
    if any(b - a < 10 for a, b in zip(secs, secs[1:])):
        flags.append("A chapter is shorter than 10 seconds; YouTube ignores chapter lists like that.")
    flags += [f"Title: {p}" for p in ctx["meta_titles"]["problems"]]
    ctx["meta_titles"].update({"chapters": chapters, "sources": sources, "description": "\n".join(d), "flags": flags})
