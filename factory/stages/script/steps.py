"""Script pieces (Rev 5 §7.3; profile v1.1; fix round Rev 6.1 §4.3): plan -> section-NN -> editor -> apply.

Each section sees only the facts the plan gave it (decision A). Every sentence carries its fact and
analysis ids (B) and a visual hint chosen from a fixed list (S-11). The editor proposes sentence edits;
Python applies only the edits that pass the same checks (D). What Python can repair itself (ids in the
wrong list, stage notes in the text, spelling, a sponsor "section") it repairs before any check.
"""
import json
import re
from pathlib import Path

from ... import config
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
PLAN = {"type": "object", "required": ["hooks", "chosen_hook", "why", "thesis", "title", "promise", "sections", "order_reason", "sponsor_after"],
        "properties": {"hooks": {"type": "array", "items": HOOK}, "chosen_hook": S, "why": S, "thesis": S, "title": T, "promise": T,
                       "order_reason": S,
                       "sections": {"type": "array", "items": {"type": "object",
                                    "required": ["name", "chapter", "kind", "purpose", "words", "facts", "analysis"],
                                    "properties": {"name": S, "chapter": T,
                                                   "kind": {"type": "string", "enum": ["hook", "body", "case", "framework", "ending"]},
                                                   "purpose": S, "words": {"type": "integer"}, "facts": IDS, "analysis": IDS}}},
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
MIN_SECTION_WORDS = 40
WORDS_PER_SENTENCE = 17


def _ingest(ctx):
    return json.loads((Path(ctx["episode_dir"]) / "ingest.json").read_text())


def _short(text, n=160):
    t = " ".join(text.split())
    return t if len(t) <= n else t[:n - 1] + "…"


def fix_plan(p, facts, analysis, notes):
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
    ch = job.info["channel"]
    st, ing = settings(ch), _ingest(ctx)
    facts = {f["id"]: f for f in ing["facts"]}
    analysis = {a["id"]: a for a in ing["analysis"]}
    task = prompt("plan", words_min=st["words"][0], words_max=st["words"][1],
                  thesis=ing.get("thesis") or "(not available)",
                  cases="\n".join(f"- {c['name']} ({c['tag']})" for c in ing.get("cases", [])) or "(none listed)",
                  facts="\n".join(f"{f['id']}: {_short(f['statement'])}" for f in ing["facts"]),
                  analysis="\n".join(f"{a['id']}: {_short(a['statement'])} [{', '.join(a['uses'])}]" for a in ing["analysis"]))
    approx = len(task + profile_text(ch)) / 3.2
    if approx > config.NUM_CTX - 3500:
        raise StopRun(f"The plan request would be about {approx:,.0f} tokens, too close to the {config.NUM_CTX:,}-token "
                      "window. Ingest found more facts than one request can hold; this needs a decision.")
    notes = []

    def fix(p):
        notes.clear()
        fix_plan(p, facts, analysis, notes)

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
        known = fact_numbers([facts[x] for s in secs for x in s["facts"] if x in facts] +
                             [facts[x] for h in p["hooks"] for x in h["facts"] if x in facts])
        odd = [raw for n, raw in numbers_in(p["title"], raw=True) if round(n, 6) not in known]
        if odd:
            out.append(f"the title states {', '.join(odd)}, which is not in the facts the plan uses")
        return out

    answer, problems = call(ctx, "script-plan", task, PLAN, log, ch, num_predict=3800, check=check, fix=fix)
    if answer is None:
        raise StopRun("The script plan failed after 3 attempts (" + "; ".join(problems[:3]) + "). Nothing was written.")
    # S-13: the article's order of ideas, unless the plan says why not. Flagged, never retried.
    firsts = [min(s["facts"] + s["analysis"], key=lambda x: (x[0] != "F", x)) for s in answer["sections"][1:-1] if s["facts"] + s["analysis"]]
    f_firsts = [x for x in firsts if x[0] == "F"]
    if f_firsts != sorted(f_firsts) and not answer["order_reason"].strip():
        notes.append("the sections do not follow the article's order of ideas and the plan gives no reason: check the order")
    ctx["script_plan"] = answer
    ctx["script_plan_flags"] = problems + notes
    ctx.data.setdefault("script_sections", {})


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


def section(job, ctx, log, n):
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
    task = prompt("section", n=n, thesis=p["thesis"], promise=p["promise"], hook=opening,
                  outline="; ".join(f"{i + 1}. {s['name']}" for i, s in enumerate(p["sections"])),
                  name=sec["name"], kind=sec["kind"], purpose=sec["purpose"], words=sec["words"],
                  sentences=max(2, round(sec["words"] / WORDS_PER_SENTENCE)), special=special,
                  facts="\n".join(f"{i}: {_short(facts[i]['statement'], 220)}" for i in sorted(allowed_f) if i in facts) or "(none)",
                  analysis="\n".join(f"{i}: {_short(analysis[i]['statement'], 220)}" for i in sorted(allowed_a) if i in analysis) or "(none)",
                  previous=" ".join(s["text"] for s in prev[-2:]) or "(this is the first section)")
    banned = banned_from_profile(profile_text(ch))
    cleared = []

    def linked(s):
        return [facts[f] for f in s["facts"] if f in facts] + [analysis[a] for a in s["analysis"] if a in analysis]

    def fix(ans):
        cleared.clear()
        kept = []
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
            if not hint_numbers_ok(s, linked(s)):                     # S-04
                cleared.append(f'the visual hint "{s["visual"]["what"][:60]}" named a number that is not in the sentence\'s facts; Python cleared the hint')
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

    answer, problems = call(ctx, f"script-section-{n:02d}", task, SECTION, log, ch, num_predict=2500, check=check, fix=fix)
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
    answer, problems = call(ctx, "script-editor", prompt("editor", draft=draft), EDITS, log, ch, num_predict=2500)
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
        linked = [facts[f] for f in new["facts"] if f in facts] + [analysis[a] for a in new["analysis"] if a in analysis]
        if not hint_numbers_ok(new, linked):
            new["visual"]["what"] = ""
            flags.append(f"{key}: the editor's visual hint named a number that is not in the sentence's facts; Python cleared the hint")
        sec["sentences"][i] = new
        sec["flags"] += flags
        accepted.append({**e, "old": old["text"]})
    for k, i in sorted(deletions, reverse=True):
        del ctx["script_sections"][str(k)]["sentences"][i]
    ctx["script_edits"] = {"accepted": accepted, "rejected": rejected}
    log.info("Editor: %d edits applied, %d rejected", len(accepted), len(rejected))
