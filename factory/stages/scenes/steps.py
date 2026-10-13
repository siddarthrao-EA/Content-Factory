"""Scenes pieces (Rev 8: visual first; from the Script stage of Rev 5 §7.3 and the fix round Rev 6.1 §4.3): plan -> scene-NN -> editor -> apply.

The planner reads the inventory (headings, figures, numbers, quotations, framework signals) before it plans: one scene per heading with text,
the figures assigned to scenes, a hero figure, and the shape of each scene's argument. Each scene's narration is then written to its visuals,
under the rules of the ledger (R-001 the unit follows the claim, R-002 a number is shown only once it has been said).

Each section sees only the facts the plan gave it (decision A). Every sentence carries its fact and
analysis ids (B) and a visual hint chosen from a fixed list (S-11). The editor proposes sentence edits;
Python applies only the edits that pass the same checks (D). What Python can repair itself (ids in the
wrong list, stage notes in the text, spelling, a sponsor "section") it repairs before any check.
"""
import json
import re
from pathlib import Path

from ... import config, rules
from ...runner.core import StopRun
from ...textfix import british, fix_strings, given_dates
from .common import (NEXT, ROLES, banned_from_profile, call, check_sentence, clean_narration, fact_numbers, hint_numbers_ok,
                     numbers_in, profile_text, prompt, settings, spoken_words, support_text, words_of)

S = {"type": "string"}
T = {**S, "minLength": 3}
IDS = {"type": "array", "items": S}
SHOWS = ["statement", "number", "event", "comparison", "chart", "process", "structure", "ranking", "evidence", "slot"]       # the ten visual families (Rev 7)
HOOK = {"type": "object", "required": ["id", "event_date", "event", "opening", "consequence", "ruled_out", "bridge", "facts"],
        "properties": {"id": S, "event_date": S, "event": S, "opening": T, "consequence": S, "ruled_out": S, "bridge": S, "facts": IDS}}
SHAPES = ["definition", "contrast", "cause_chain", "sequence", "escalation", "exception", "analogy", "objection", "case_story", "data"]
# The families that draw each shape best (a hint to the storyboard planner; the family menu stays the only authority).
SHAPE_FAMILIES = {"definition": "statement, evidence or structure", "contrast": "comparison", "cause_chain": "process",
                  "sequence": "event", "escalation": "ranking", "exception": "statement", "analogy": "comparison",
                  "objection": "comparison or statement", "case_story": "event, number or evidence", "data": "chart or number"}
PLAN = {"type": "object", "required": ["hooks", "chosen_hook", "why", "thesis", "title", "promise", "hero_figure", "sections", "order_reason", "sponsor_after"],
        "properties": {"hooks": {"type": "array", "items": HOOK}, "chosen_hook": S, "why": S, "thesis": S, "title": T, "promise": T,
                       "order_reason": S, "hero_figure": {"type": "integer"},
                       "sections": {"type": "array", "items": {"type": "object",
                                    "required": ["name", "chapter", "kind", "purpose", "words", "figures", "shape", "headings"],
                                    "properties": {"name": S, "chapter": T,
                                                   "kind": {"type": "string", "enum": ["hook", "body", "case", "framework", "ending"]},
                                                   "purpose": S, "words": {"type": "integer"}, "figures": {"type": "array", "items": {"type": "integer"}},
                                                   "shape": {"type": "string", "enum": SHAPES}, "headings": {"type": "array", "items": {"type": "integer"}},
                                                   "facts": IDS, "analysis": IDS}}},
                       "sponsor_after": {"type": "integer"}}}
VISUAL = {"type": "object", "required": ["kind", "show", "what"],
          "properties": {"kind": {"type": "string", "enum": ["evidence", "tone"]}, "show": {"type": "string", "enum": SHOWS}, "what": S}}
SENTENCE = {"type": "object", "required": ["text", "facts", "analysis", "beat", "visual"],
            "properties": {"text": {**S, "minLength": 2}, "facts": IDS, "analysis": IDS,
                           "beat": {"type": "string", "enum": ["hook", "promise", "role_question", "next_episode", "none"]},
                           "visual": VISUAL}}
SECTION = {"type": "object", "required": ["sentences"], "properties": {"sentences": {"type": "array", "items": SENTENCE}}}
EDITS = {"type": "object", "required": ["edits"], "properties": {"edits": {"type": "array", "items": {
    "type": "object", "required": ["sentence", "action", "text", "facts", "analysis", "visual", "reason"],
    "properties": {"sentence": S, "action": {"type": "string", "enum": ["replace", "delete"]}, "text": S,
                   "facts": IDS, "analysis": IDS, "visual": VISUAL, "reason": S}}}}}
ASSIGN = {"type": "object", "required": ["assignments"], "properties": {"assignments": {"type": "array", "items": {
    "type": "object", "required": ["id", "scenes"], "properties": {"id": S, "scenes": {"type": "array", "items": {"type": "integer"}}}}}}}
ASSIGN_CHUNK = 100                 # facts and analysis items in one assignment request (the plan alone would not fit the window)
FACT_CHARS = (160, 110, 80)        # how long a fact line in the plan request may be, tried in this order
MIN_SECTION_WORDS = 40
WORDS_PER_SENTENCE = 17


def _ingest(ctx):
    return json.loads((Path(ctx["episode_dir"]) / "ingest.json").read_text())


def _inventory(ctx):
    """What Python found the article can show (Ingest's inventory piece); empty for an episode ingested before Rev 8."""
    p = Path(ctx["episode_dir"]) / "inventory.json"
    return json.loads(p.read_text()) if p.is_file() else {"scenes": [], "figures": [], "hero_candidates": [], "totals": {}}


def _headings_text(inv):
    out = []
    for s in inv["scenes"]:
        n = s["numbers"]
        out.append(f"{s['n']}. [heading level {s['level']}] {s['title']} ({s['words']} words; figures: "
                   f"{', '.join(map(str, s['figures'])) or 'none'}; numbers: {n['money']} money, {n['percent']} percent, {n['year']} years; "
                   f"{len(s['quotes'])} quotations)")
    return "\n".join(out) or "(not available: plan from the facts and the skeleton's sections)"


def _figures_text(inv):
    return "\n".join(f"- Figure {f['figure']} ({f['kind'] or 'image'}): {f['caption'][:150]}" + (f" Reading: {f['summary'][:200]}" if f["summary"] else "")
                      for f in inv["figures"]) or "(none)"


def _signals_text(inv):
    lines = []
    for s in inv["scenes"]:
        if s["lead_ins"]:
            lines.append(f"- Under \"{s['title'][:60]}\": bold lead-ins {'; '.join(s['lead_ins'][:4])} (a framework with named parts)")
        if s["ordinal_run"]:
            lines.append(f"- Under \"{s['title'][:60]}\": a First, Second, Third sequence (a framework or a method)")
    hero = ", ".join(f"Figure {c['figure']} (score {c['score']})" for c in inv["hero_candidates"])
    return ("FRAMEWORK SIGNALS FOUND IN THE TEXT:\n" + "\n".join(lines) if lines else "FRAMEWORK SIGNALS FOUND IN THE TEXT: none") + \
        (f"\nHERO CANDIDATES (Python's guess; you decide): {hero}" if hero else "")


def _short(text, n=160):
    t = " ".join(text.split())
    return t if len(t) <= n else t[:n - 1] + "…"


def fix_plan(p, facts, analysis, notes, figures=None, headings=None):
    """What Python repairs in a plan before it is checked. `notes` collects what was changed, for the report."""
    fix_strings(p, british)
    # S-02: the sponsor slot is a position, not a section. Remove a section made for it and keep the position.
    secs, at = [], None
    for s in p["sections"]:
        if "sponsor" in (s["name"] + " " + s.get("chapter", "")).lower() or s["words"] <= 0:
            if at is None:
                at = len(secs)
            notes.append(f"the plan made a section for the sponsor slot (\"{s['name']}\"); Python removed it and kept its position")
        else:
            secs.append(s)
    if at is not None:
        p["sections"] = secs
        p["sponsor_after"] = at if 1 <= at < len(secs) else p["sponsor_after"]
    # A day or month the facts do not give is removed from a hook's date, in the plan and in the sentence that
    # will open the video: the facts decide how exact a date may be (Rev 6.4).
    for h in p["hooks"]:
        support = support_text([facts[x] for x in h["facts"] if x in facts])
        for key in ("event_date", "event", "opening", "consequence"):
            if h.get(key):
                fixed = given_dates(h[key], support)
                if fixed != h[key]:
                    notes.append(f"hook {h['id']}: the date in \"{h[key][:60]}\" was more exact than the facts; Python used the facts' own precision")
                    h[key] = fixed
    # Figures that do not exist, and a shape outside the list, are Python's to settle (a retry could not do better).
    if figures is not None:
        for s in p["sections"]:
            gone = [x for x in s.get("figures", []) if x not in figures]
            s["figures"] = [x for x in s.get("figures", []) if x in figures]
            if gone:
                notes.append(f"figures that do not exist were dropped from \"{s['name']}\": {', '.join(map(str, gone))}")
        if p.get("hero_figure") not in figures:
            p["hero_figure"] = 0
    for s in p["sections"]:
        if s.get("shape") not in SHAPES:
            s["shape"] = "data"
    # Which headings a scene covers decides which facts it gets (Python does that filing). A heading that does not exist is dropped; a
    # heading no scene covers goes to the scene of the heading before it.
    if headings:
        for s in p["sections"]:
            s["headings"] = sorted({x for x in s.get("headings", []) if x in headings})
        for h in sorted(headings):
            if not any(h in s["headings"] for s in p["sections"]):
                before = [i for i, s in enumerate(p["sections"]) if s["headings"] and max(s["headings"]) < h]
                target = p["sections"][before[-1] if before else 0]
                target["headings"] = sorted(target["headings"] + [h])
                notes.append(f"heading {h} was in no scene; Python put it in \"{target['name']}\"")
    # Ids that do not exist never reach a section; they are dropped, not sent back for a retry (X-01).
    for group in p["sections"] + p["hooks"]:
        for key, known in (("facts", facts), ("analysis", analysis)):
            if key in group:
                gone = [x for x in group[key] if x not in known]
                if gone:
                    group[key] = [x for x in group[key] if x in known]
                    notes.append(f"ids that do not exist were dropped from \"{group.get('name') or group.get('id')}\": {', '.join(gone)}")
    return p


def plan(job, ctx, log):
    """Part 1 of the plan: hooks, title, promise, hero figure and the scenes (name, chapter, kind, words, figures, shape). It reads the facts
    (a hook and the title must stand on them) but not the analysis, and it does not say which facts each scene may use: that is part 2
    (`assign`), in chunks, so the request fits the model's window whatever the size of the article."""
    ch = job.info["channel"]
    st, ing, inv = settings(ch), _ingest(ctx), _inventory(ctx)
    facts = {f["id"]: f for f in ing["facts"]}
    analysis = {a["id"]: a for a in ing["analysis"]}
    figures = {f["figure"] for f in inv["figures"]}
    for chars in FACT_CHARS:
        task = prompt("plan", words_min=st["words"][0], words_max=st["words"][1],
                      headings=_headings_text(inv), figures=_figures_text(inv), signals=_signals_text(inv),
                      thesis=ing.get("thesis") or "(not available)",
                      cases="\n".join(f"- {c['name']} ({c['tag']})" for c in ing.get("cases", [])) or "(none listed)",
                      facts="\n".join(f"{f['id']}: {_short(f['statement'], chars)}" for f in ing["facts"]))
        approx = len(task + profile_text(ch)) / 3.2
        if approx <= config.NUM_CTX - 3500:
            break
    else:
        raise StopRun(f"The plan request would be about {approx:,.0f} tokens, too close to the {config.NUM_CTX:,}-token "
                      f"window even with the facts cut to {FACT_CHARS[-1]} characters. This needs a decision.")
    notes = []

    def fix(p):
        notes.clear()
        fix_plan(p, facts, analysis, notes, figures, {s['n'] for s in inv['scenes']})

    def check(p):
        out = []
        ids = [h["id"] for h in p["hooks"]]
        if len(p["hooks"]) != 3 or len(set(ids)) != 3:
            out.append("there must be exactly 3 hooks with different ids")
        if p["chosen_hook"] not in ids:
            out.append("chosen_hook must be one of the hook ids")
        for h in p["hooks"]:
            if not re.search(r"\b(1[5-9]|20)\d\d\b", h["event_date"]):
                out.append(f"hook {h['id']}: event_date must contain the year the event happened")
        secs = p["sections"]
        if len(secs) < 4:
            out.append("the script needs at least 4 sections")
        else:
            if secs[0]["kind"] != "hook":
                out.append("the first section must be the hook")
            if secs[-1]["kind"] != "ending":
                out.append("the last section must be the ending")
        small = [s["name"] for s in secs if s["words"] < MIN_SECTION_WORDS]
        if small:
            out.append(f"every section needs a budget of at least {MIN_SECTION_WORDS} words: {', '.join(small[:4])}")
        total = sum(s["words"] for s in secs)
        if not st["words"][0] <= total <= st["words"][1]:
            out.append(f"section budgets add up to {total} words; they must total {st['words'][0]} to {st['words'][1]}")
        chapters = [s["chapter"].strip().lower() for s in secs]
        if len(set(chapters)) != len(chapters):
            out.append("every section needs its own chapter name")
        long = [s["chapter"] for s in secs if len(s["chapter"]) > 45]
        if long:
            out.append(f"chapter names must be short (45 characters at most): {long[0]}")
        k = p["sponsor_after"]
        if not 1 <= k < len(secs):
            out.append("sponsor_after must be a section number before the last section")
        elif total:
            share = sum(s["words"] for s in secs[:k]) / total
            lo, hi = st["sponsor_window"]
            if not lo <= share <= hi:
                out.append(f"the sponsor slot falls {share:.0%} of the way through; it must be {lo:.0%} to {hi:.0%}")
        # S-10: the title is for the screen, the promise is a spoken sentence.
        if " ".join(p["promise"].lower().split()).strip(" .?") == " ".join(p["title"].lower().split()).strip(" .?") \
                or len(numbers_in(p["promise"])) > 1:
            out.append("the promise must be one plain spoken sentence, not the title and not a stack of numbers")
        unassigned = sorted(f for f in figures if not any(f in s["figures"] for s in secs))
        if unassigned:                                            # visual first: nothing the article drew is left out
            out.append("every figure of the article must be assigned to a scene (the figures field); not assigned: " + ", ".join(map(str, unassigned)))
        out += rules.r001_unit_follows_claim(p["promise"] + " " + p["title"], p["title"])           # R-001
        known = fact_numbers(list(facts.values()))
        odd = [raw for n, raw in numbers_in(p["title"], raw=True) if round(n, 6) not in known]
        if odd:
            out.append(f"the title states {', '.join(odd)}, which is not in the facts")
        return out

    answer, problems = call(ctx, "scenes-plan", task, PLAN, log, ch, num_predict=3800, check=check, fix=fix)
    if answer is None:
        raise StopRun("The scene plan failed after 3 attempts (" + "; ".join(problems[:3]) + "). Nothing was written.")
    for s in answer["sections"]:                                  # part 2 fills these
        s["facts"], s["analysis"] = [], []
    ids = [f["id"] for f in ing["facts"]] + [a["id"] for a in ing["analysis"]]
    ctx["script_chunks"] = [ids[i:i + ASSIGN_CHUNK] for i in range(0, len(ids), ASSIGN_CHUNK)]
    ctx["script_plan"] = answer
    ctx["script_plan_flags"] = problems + notes
    ctx.data.setdefault("script_sections", {})


def section_scenes(p, inv_scenes):
    """{article section number: [scene numbers (1-based)]}. From each scene's `headings`; a plan without them (made before this field existed) is
    read as one scene per heading when the counts agree, else each heading goes to the scene whose name is closest to its title."""
    secs = p["sections"]
    out = {}
    if all(s.get("headings") for s in secs):
        for i, s in enumerate(secs, 1):
            for h in s["headings"]:
                out.setdefault(h, []).append(i)
        return out
    if len(secs) == len(inv_scenes):
        return {h["n"]: [i] for i, h in enumerate(inv_scenes, 1)}
    from difflib import SequenceMatcher
    for h in inv_scenes:
        score = lambda s: SequenceMatcher(None, h["title"].lower(), f"{s['name']} {s.get('chapter', '')}".lower()).ratio()
        best = max(range(len(secs)), key=lambda i: score(secs[i]))
        if score(secs[best]) >= 0.35:
            out[h["n"]] = [best + 1]
    return out


def assign(job, ctx, log, k):
    """Part 2 of the plan: which scenes may use each fact and analysis item. Python files every item under the scene (or scenes) that cover its
    own section, and an analysis point also takes the facts it rests on. Only items whose section no scene covers go to the model, a chunk at a
    time; usually that is none, and the piece takes no model time. The last chunk also settles what the whole list shows."""
    ch = job.info["channel"]
    ing, p = _ingest(ctx), ctx["script_plan"]
    inv = _inventory(ctx)
    where = section_scenes(p, inv["scenes"])
    rows = {x["id"]: x for x in ing["facts"] + ing["analysis"]}
    chunk = ctx["script_chunks"][k - 1]
    n_scenes = len(p["sections"])

    def put(i, n):
        lst = p["sections"][n - 1]["facts" if i.startswith("F") else "analysis"]
        if i not in lst:
            lst.append(i)

    left = []
    for i in chunk:
        scenes = where.get(rows[i]["section"], [])
        if not scenes:
            left.append(i)
        for n in scenes:
            put(i, n)
            for u in rows[i].get("uses", []):          # an analysis point comes with the facts and points it rests on
                if u in rows:
                    put(u, n)
    log.info("assign-%02d: Python filed %d of %d items; %d left for the model", k, len(chunk) - len(left), len(chunk), len(left))
    if left:
        task = prompt("assign", n=n_scenes,
                      scenes="\n".join(f"{i}. {s['name']} ({s['kind']}, {s['shape'].replace('_', ' ')}): {_short(s['purpose'], 140)}"
                                       for i, s in enumerate(p["sections"], 1)),
                      items="\n".join(f"{i}: {_short(rows[i]['statement'], 200)}" for i in left))

        def fix(ans):
            seen = {}
            for a in ans["assignments"]:
                if a["id"] in left:
                    seen.setdefault(a["id"], [])
                    seen[a["id"]] += [x for x in a["scenes"] if 1 <= x <= n_scenes and x not in seen[a["id"]]]
            ans["assignments"] = [{"id": i, "scenes": seen[i]} for i in left if i in seen]

        def check(ans):
            missing = [i for i in left if i not in {a["id"] for a in ans["assignments"]}]
            return [f"every item must appear once in assignments (scenes may be empty when an item belongs to no scene); missing: {', '.join(missing[:8])}"] if missing else []

        answer, problems = call(ctx, f"scenes-assign-{k:02d}", task, ASSIGN, log, ch, num_predict=3000, check=check, fix=fix)
        if answer is None:
            raise StopRun(f"Assigning facts to scenes failed after 3 attempts (chunk {k}: " + "; ".join(problems[:3]) + "). Nothing was written.")
        for a in answer["assignments"]:
            for n in a["scenes"]:
                put(a["id"], n)
        if problems:
            ctx["script_plan_flags"] = ctx["script_plan_flags"] + [f"Assignment chunk {k}: {x}" for x in problems]
    if k == len(ctx["script_chunks"]):
        _settle(ctx, ing, p)
    ctx["script_plan"] = p


def _settle(ctx, ing, p):
    """After the last chunk: ids in order, items no scene uses, scenes left with nothing, and the article's order of ideas (S-13)."""
    notes = []
    for s in p["sections"]:
        s["facts"], s["analysis"] = sorted(s["facts"]), sorted(s["analysis"])
    used = {i for s in p["sections"] for i in s["facts"] + s["analysis"]} | {i for h in p["hooks"] for i in h["facts"]}
    left = [x["id"] for x in ing["facts"] + ing["analysis"] if x["id"] not in used]
    if left:
        notes.append(f"{len(left)} of the article's {len(ing['facts']) + len(ing['analysis'])} facts and analysis points are in no scene: {', '.join(left[:10])}"
                     + (" ..." if len(left) > 10 else ""))
    for n, s in enumerate(p["sections"], 1):
        if not s["facts"] and not s["analysis"]:
            notes.append(f"scene {n} ({s['name']}) was given no facts and no analysis: check it before it is written")
    firsts = [min(s["facts"] + s["analysis"], key=lambda x: (x[0] != "F", x)) for s in p["sections"][1:-1] if s["facts"] + s["analysis"]]
    f_firsts = [x for x in firsts if x[0] == "F"]
    if f_firsts != sorted(f_firsts) and not p["order_reason"].strip():
        notes.append("the sections do not follow the article's order of ideas and the plan gives no reason: check the order")
    ctx["script_plan_flags"] = ctx["script_plan_flags"] + notes


def _checks_for(sec_kind, sentences, n, st):
    """Checks on a section as a whole (the opening's promise, the ending's questions and last line)."""
    out = []
    if n == 1:
        upto, found = 0, False
        for s in sentences:
            upto += spoken_words(s["text"])
            if s["beat"] == "promise":
                found = upto <= st["promise_within_words"]
                break
        if not found:
            out.append(f"the promise must be stated (beat \"promise\") within the first {st['promise_within_words']} words")
    if sec_kind == "ending":
        asked = [s["text"] for s in sentences if s["beat"] == "role_question"]
        missing = [r for r in ROLES if r not in " ".join(asked)]
        if missing:
            out.append("the ending needs a question for " + ", ".join(missing))
        if any(not t.rstrip().endswith("?") for t in asked):          # S-06
            out.append("each role_question sentence must be a real question ending in a question mark")
        last = [s["text"] for s in sentences if s["beat"] == "next_episode"]
        if not last or NEXT not in last[-1]:
            out.append(f"the ending must end with a sentence containing {NEXT}")
        else:                                                         # S-12
            before = last[-1].replace(NEXT, "").rstrip()
            if not last[-1].rstrip().endswith(NEXT) or not before or before[-1] not in ".?:":
                out.append(f"the last sentence must be complete on its own, with {NEXT} standing alone after its full stop or colon")
    return out


def _put_marker_last(sentences):
    """The model leaves the ending's marker out. Python adds it after the last sentence's own end
    (Rev 6.2 section 4). A marker the model wrote itself is left alone: if it sits mid-sentence the
    model must redo that line, because Python cannot know how the sentence should read."""
    last = next((s for s in reversed(sentences) if s["beat"] == "next_episode"), None)
    if last is None or NEXT in last["text"]:
        return
    body = " ".join(last["text"].split())
    if body:
        last["text"] = f"{body if body[-1] in '.?:' else body.rstrip(',;') + '.'} {NEXT}"


def scene(job, ctx, log, n):
    ch = job.info["channel"]
    st, ing, p = settings(ch), _ingest(ctx), ctx["script_plan"]
    facts = {f["id"]: f for f in ing["facts"]}
    analysis = {a["id"]: a for a in ing["analysis"]}
    sec = p["sections"][n - 1]
    hook = next(h for h in p["hooks"] if h["id"] == p["chosen_hook"])
    opening = hook.get("opening") or f"{hook['event_date']}: {hook['event']}"
    ending = sec["kind"] == "ending"
    # The opening and the ending (which returns to the opening) may both use the hook's facts (S-03).
    allowed_f = set(sec["facts"]) | (set(hook["facts"]) if n == 1 or ending else set())
    allowed_a = set(sec["analysis"])
    prev = ctx["script_sections"].get(str(n - 1), {}).get("sentences", [])
    special = ""
    if n == 1:
        special = (f"- This is the opening. Begin with this event, told as action in a full sentence: {opening} Then its consequence: "
                   f"{hook['consequence']} Then what does not fully explain it: {hook['ruled_out']} Then the bridge: {hook['bridge']}\n"
                   f"- Never start a sentence with a date and a colon.\n"
                   f"- Within the first {st['promise_within_words']} words, say the promise as one plain sentence in your own words "
                   f"(\"{p['promise']}\"); tag that sentence beat \"promise\". Do not read out the title.\n")
    if ending:
        special = (f"- Bookend: return to the opening event ({opening}) and say what it means now that the argument has been made. "
                   "Reframe it; do not repeat the opening sentence.\n"
                   f"- Then one real question each for {', '.join(ROLES)} (beat \"role_question\"), in the third person, each ending "
                   "in a question mark.\n"
                   f"- The last sentence (beat \"next_episode\") is complete on its own and is followed by exactly {NEXT}, standing alone "
                   f"after the full stop. Do not say what the next episode covers: the placeholder is replaced by its title later.\n")
    inv = _inventory(ctx)
    fig_by_n = {f["figure"]: f for f in inv["figures"]}
    shape = sec.get("shape") or "data"
    visuals = ""
    for f in sec.get("figures", []):
        info = fig_by_n.get(f, {})
        visuals += (f"- Figure {f} of the article is shown in this scene: {info.get('caption', '')[:160]}"
                    + (f" It shows: {info['summary'][:200]}" if info.get("summary") else "") + " Say every number it shows that you want on screen.\n")
    if p.get("hero_figure") and p["hero_figure"] in sec.get("figures", []):
        visuals += f"- Figure {p['hero_figure']} is the video's hero figure: this is a scene that builds it.\n"
    if not sec.get("figures"):
        visuals += "- The article has no figure here. Show the argument as a " + shape.replace("_", " ") + f" ({SHAPE_FAMILIES[shape]}).\n"
    task = prompt("scene", n=n, thesis=p["thesis"], promise=p["promise"], hook=opening,
                  outline="; ".join(f"{i + 1}. {s['name']}" for i, s in enumerate(p["sections"])),
                  shape=f"{shape.replace('_', ' ')} (it draws best as: {SHAPE_FAMILIES[shape]})", visuals=visuals,
                  name=sec["name"], kind=sec["kind"], purpose=sec["purpose"], words=sec["words"],
                  sentences=max(2, round(sec["words"] / WORDS_PER_SENTENCE)), special=special,
                  facts="\n".join(f"{i}: {_short(facts[i]['statement'], 220)}" for i in sorted(allowed_f) if i in facts) or "(none)",
                  analysis="\n".join(f"{i}: {_short(analysis[i]['statement'], 220)}" for i in sorted(allowed_a) if i in analysis) or "(none)",
                  previous=" ".join(s["text"] for s in prev[-2:]) or "(this is the first scene)")
    banned = banned_from_profile(profile_text(ch))
    cleared = []

    def linked(s):
        return [facts[f] for f in s["facts"] if f in facts] + [analysis[a] for a in s["analysis"] if a in analysis]

    def fix(ans):
        cleared.clear()
        kept, said = [], ""
        for s in ans["sentences"]:
            s["text"], ids = clean_narration(s["text"])
            s["text"] = given_dates(s["text"], support_text(linked(s)))      # no day or month the facts do not give
            for i in ids:                                             # an id written into the sentence becomes a tag
                key = "facts" if i[0] == "F" else "analysis"
                if i not in s[key]:
                    s[key].append(i)
            s["visual"]["what"] = british(s["visual"]["what"])
            if not re.search(r"[A-Za-z0-9]", s["text"].replace(NEXT, "")) and s["beat"] != "next_episode":
                continue                                              # nothing left to say (for example "[SPONSOR SLOT]")
            said = f"{said} {s['text']}".strip()
            if not hint_numbers_ok(s, said):                          # R-002: a number is shown only once it has been said
                cleared.append(f'the visual hint "{s["visual"]["what"][:60]}" named a number the narrator has not said yet (R-002); Python cleared the hint')
                s["visual"]["what"] = ""
            kept.append(s)
        ans["sentences"] = kept
        if sec["kind"] == "ending":
            _put_marker_last(kept)

    def check(ans):
        out = []
        for s in ans["sentences"]:
            out += check_sentence(s, facts, analysis, allowed_f, allowed_a, banned, st)[0]
        w = words_of(ans["sentences"])
        tol = st["section_tolerance"]
        if not (1 - tol) * sec["words"] <= w <= (1 + tol) * sec["words"]:
            count = max(2, round(sec["words"] / WORDS_PER_SENTENCE))
            out.append(f"the section is {w} spoken words in {len(ans['sentences'])} sentences; it should be about {sec['words']} words, "
                       f"about {count} sentences (within {tol:.0%})")
        return out + _checks_for(sec["kind"], ans["sentences"], n, st)

    answer, problems = call(ctx, f"scenes-scene-{n:02d}", task, SECTION, log, ch, num_predict=2500, check=check, fix=fix)
    if answer is None:
        answer, problems = {"sentences": []}, problems
    flags = list(cleared)
    for s in answer["sentences"]:
        flags += check_sentence(s, facts, analysis, allowed_f, allowed_a, banned, st)[1]
    ctx["script_sections"][str(n)] = {"sentences": answer["sentences"], "problems": problems, "flags": flags,
                                      "allowed_facts": sorted(allowed_f), "allowed_analysis": sorted(allowed_a)}


def _draft(ctx):
    rows = []
    for k in sorted(ctx["script_sections"], key=int):
        for i, s in enumerate(ctx["script_sections"][k]["sentences"], 1):
            rows.append((f"S{int(k):02d}-{i:02d}", int(k), s))
    return rows


def editor(job, ctx, log):
    ch = job.info["channel"]
    draft = "\n".join(f"{sid} | {k} | {s['text']} | {', '.join(s['facts']) or '-'} | {', '.join(s['analysis']) or '-'}"
                      for sid, k, s in _draft(ctx))
    answer, problems = call(ctx, "scenes-editor", prompt("editor", draft=draft), EDITS, log, ch, num_predict=2500)
    ctx["script_edits_proposed"] = (answer or {}).get("edits", [])


def apply(job, ctx, log):
    """Python applies only edits that pass every check; the rest are listed as rejected."""
    ch = job.info["channel"]
    st, ing, p = settings(ch), _ingest(ctx), ctx["script_plan"]
    facts = {f["id"]: f for f in ing["facts"]}
    analysis = {a["id"]: a for a in ing["analysis"]}
    banned = banned_from_profile(profile_text(ch))
    ids = {sid: (k, i) for sid, k, _ in _draft(ctx) for i in [int(sid.split("-")[1]) - 1]}
    accepted, rejected, deletions = [], [], []
    for e in ctx.get("script_edits_proposed", []):
        m = re.search(r"S\d{2}-\d{2}", e["sentence"])
        key = m.group(0) if m else e["sentence"]
        if key not in ids:
            rejected.append({**e, "why": "no such sentence"})
            continue
        k, i = ids[key]
        sec = ctx["script_sections"][str(k)]
        old = sec["sentences"][i]
        if e["action"] == "delete":
            if old["beat"] != "none":
                rejected.append({**e, "why": f"it would delete the {old['beat']} sentence"})
                continue
            deletions.append((k, i))
            accepted.append({**e, "old": old["text"]})
            continue
        # Python's own repairs first (S-01: a stage note inside the text is removed, never spoken).
        text, found = clean_narration(e["text"])
        text = given_dates(text, support_text([facts[x] for x in e["facts"] + found if x in facts] +
                                              [analysis[x] for x in e["analysis"] + found if x in analysis]))
        new = {"text": text, "facts": list(e["facts"]), "analysis": list(e["analysis"]), "beat": old["beat"],
               "visual": {**e["visual"], "what": british(e["visual"].get("what", ""))}}
        for x in found:
            tag = "facts" if x[0] == "F" else "analysis"
            if x not in new[tag]:
                new[tag].append(x)
        e = {**e, "text": text, "facts": new["facts"], "analysis": new["analysis"]}
        problems, flags = check_sentence(new, facts, analysis, set(sec["allowed_facts"]), set(sec["allowed_analysis"]), banned, st)
        if not re.search(r"[A-Za-z0-9]", text.replace(NEXT, "")):
            problems.append("nothing is left of the sentence")
        trial = [new if j == i else s for j, s in enumerate(sec["sentences"])]
        problems += _checks_for(p["sections"][k - 1]["kind"], trial, k, st)
        if problems:
            rejected.append({**e, "why": "; ".join(problems[:3])})
            continue
        said = " ".join([x["text"] for x in sec["sentences"][:i]] + [new["text"]])
        if not hint_numbers_ok(new, said):
            new["visual"]["what"] = ""
            flags.append(f"{key}: the editor's visual hint named a number the narrator has not said yet (R-002); Python cleared the hint")
        sec["sentences"][i] = new
        sec["flags"] += flags
        accepted.append({**e, "old": old["text"]})
    for k, i in sorted(deletions, reverse=True):
        del ctx["script_sections"][str(k)]["sentences"][i]
    ctx["script_edits"] = {"accepted": accepted, "rejected": rejected}
    log.info("Editor: %d edits applied, %d rejected", len(accepted), len(rejected))


def approve(job, ctx, log):
    """The scene list stop (off by default). The first time this piece runs it ends the run with a plain message; resuming the run
    is the approval. Whatever Siddarth changed in script.json meanwhile is what the next stages use."""
    if ctx.get("scenes_gate_open"):
        log.info("Scene list approved by resuming the run")
        return
    ctx["scenes_gate_open"] = True
    ctx.save()
    ep = Path(ctx["episode_dir"])
    raise StopRun(f"The scene list is ready for your review: {ep.name}/scenes.txt and script.md (saved to GitHub). "
                  f"Type `factory approve` to go on to Metadata and Voice.")
