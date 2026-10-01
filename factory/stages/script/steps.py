"""Script pieces (Rev 5 §7.3; profile v1.1): plan -> section-NN -> editor -> apply.

Each section sees only the facts the plan gave it (decision A). Every sentence carries its fact and
analysis ids (B) and a visual intent (I). The editor proposes sentence edits; Python applies only
the edits that pass the same checks (D).
"""
import json
from pathlib import Path

from ... import config
from ...runner.core import StopRun
from .common import NEXT, ROLES, banned_from_profile, call, check_sentence, profile_text, prompt, settings, words_of

S = {"type": "string"}
IDS = {"type": "array", "items": S}
HOOK = {"type": "object", "required": ["id", "event_date", "event", "consequence", "ruled_out", "bridge", "facts"],
        "properties": {"id": S, "event_date": S, "event": S, "consequence": S, "ruled_out": S, "bridge": S, "facts": IDS}}
PLAN = {"type": "object", "required": ["hooks", "chosen_hook", "why", "thesis", "promise", "sections", "sponsor_after"],
        "properties": {"hooks": {"type": "array", "items": HOOK}, "chosen_hook": S, "why": S, "thesis": S, "promise": S,
                       "sections": {"type": "array", "items": {"type": "object",
                                    "required": ["name", "kind", "purpose", "words", "facts", "analysis"],
                                    "properties": {"name": S, "kind": {"type": "string", "enum": ["hook", "body", "case", "framework", "ending"]},
                                                   "purpose": S, "words": {"type": "integer"}, "facts": IDS, "analysis": IDS}}},
                       "sponsor_after": {"type": "integer"}}}
VISUAL = {"type": "object", "required": ["kind", "see"],
          "properties": {"kind": {"type": "string", "enum": ["evidence", "tone"]}, "see": {**S, "minLength": 3}}}
SENTENCE = {"type": "object", "required": ["text", "facts", "analysis", "beat", "visual"],
            "properties": {"text": {**S, "minLength": 2}, "facts": IDS, "analysis": IDS,
                           "beat": {"type": "string", "enum": ["hook", "promise", "role_question", "next_episode", "none"]},
                           "visual": VISUAL}}
SECTION = {"type": "object", "required": ["sentences"], "properties": {"sentences": {"type": "array", "items": SENTENCE}}}
EDITS = {"type": "object", "required": ["edits"], "properties": {"edits": {"type": "array", "items": {
    "type": "object", "required": ["sentence", "action", "text", "facts", "analysis", "visual", "reason"],
    "properties": {"sentence": S, "action": {"type": "string", "enum": ["replace", "delete"]}, "text": S,
                   "facts": IDS, "analysis": IDS, "visual": VISUAL, "reason": S}}}}}


def _ingest(ctx):
    return json.loads((Path(ctx["episode_dir"]) / "ingest.json").read_text())


def _short(text, n=160):
    t = " ".join(text.split())
    return t if len(t) <= n else t[:n - 1] + "…"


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

    def check(p):
        out = []
        ids = [h["id"] for h in p["hooks"]]
        if len(p["hooks"]) != 3 or len(set(ids)) != 3:
            out.append("there must be exactly 3 hooks with different ids")
        if p["chosen_hook"] not in ids:
            out.append("chosen_hook must be one of the hook ids")
        secs = p["sections"]
        if len(secs) < 4:
            out.append("the script needs at least 4 sections")
        else:
            if secs[0]["kind"] != "hook":
                out.append("the first section must be the hook")
            if secs[-1]["kind"] != "ending":
                out.append("the last section must be the ending")
        total = sum(s["words"] for s in secs)
        if not st["words"][0] <= total <= st["words"][1]:
            out.append(f"section budgets add up to {total} words; they must total {st['words'][0]} to {st['words'][1]}")
        unknown = sorted({x for s in secs for x in s["facts"] if x not in facts} |
                         {x for s in secs for x in s["analysis"] if x not in analysis} |
                         {x for h in p["hooks"] for x in h["facts"] if x not in facts})
        if unknown:
            out.append("these ids do not exist: " + ", ".join(unknown[:10]))
        k = p["sponsor_after"]
        if not 1 <= k < len(secs):
            out.append("sponsor_after must be a section number before the last section")
        elif total:
            share = sum(s["words"] for s in secs[:k]) / total
            lo, hi = st["sponsor_window"]
            if not lo <= share <= hi:
                out.append(f"the sponsor slot falls {share:.0%} of the way through; it must be {lo:.0%} to {hi:.0%}")
        return out

    answer, problems = call(ctx, "script-plan", task, PLAN, log, ch, num_predict=3500, check=check)
    if answer is None:
        raise StopRun("The script plan failed after 3 attempts (" + "; ".join(problems[:3]) + "). Nothing was written.")
    ctx["script_plan"] = answer
    ctx["script_plan_flags"] = problems
    ctx.data.setdefault("script_sections", {})


def section(job, ctx, log, n):
    ch = job.info["channel"]
    st, ing, p = settings(ch), _ingest(ctx), ctx["script_plan"]
    facts = {f["id"]: f for f in ing["facts"]}
    analysis = {a["id"]: a for a in ing["analysis"]}
    sec = p["sections"][n - 1]
    hook = next(h for h in p["hooks"] if h["id"] == p["chosen_hook"])
    allowed_f = set(sec["facts"]) | (set(hook["facts"]) if n == 1 else set())
    allowed_a = set(sec["analysis"])
    prev = ctx["script_sections"].get(str(n - 1), {}).get("sentences", [])
    special = ""
    if n == 1:
        special = (f"- This is the opening. Use this hook: {hook['event_date']}: {hook['event']}. Consequence: "
                   f"{hook['consequence']}. Ruled out: {hook['ruled_out']}. Bridge: {hook['bridge']}.\n"
                   f"- State the promise (\"{p['promise']}\") within the first {st['promise_within_words']} words; tag that sentence beat \"promise\".\n")
    if sec["kind"] == "ending":
        special = (f"- Bookend: return to the opening event ({hook['event_date']}: {hook['event']}), reframed.\n"
                   f"- Then one question each for {', '.join(ROLES)} (beat \"role_question\"), in the third person.\n"
                   f"- End with one sentence that contains exactly {NEXT} where the next episode will be named (beat \"next_episode\").\n")
    task = prompt("section", n=n, thesis=p["thesis"], promise=p["promise"],
                  hook=f"{hook['event_date']}: {hook['event']}",
                  outline="; ".join(f"{i + 1}. {s['name']}" for i, s in enumerate(p["sections"])),
                  name=sec["name"], kind=sec["kind"], purpose=sec["purpose"], words=sec["words"], special=special,
                  facts="\n".join(f"{i}: {_short(facts[i]['statement'], 220)}" for i in sorted(allowed_f) if i in facts) or "(none)",
                  analysis="\n".join(f"{i}: {_short(analysis[i]['statement'], 220)}" for i in sorted(allowed_a) if i in analysis) or "(none)",
                  previous=" ".join(s["text"] for s in prev[-2:]) or "(this is the first section)")
    banned = banned_from_profile(profile_text(ch))

    def check(ans):
        out = []
        for s in ans["sentences"]:
            out += check_sentence(s, facts, analysis, allowed_f, allowed_a, banned, st)[0]
        w = words_of(ans["sentences"])
        tol = st["section_tolerance"]
        if not (1 - tol) * sec["words"] <= w <= (1 + tol) * sec["words"]:
            out.append(f"the section is {w} words; it should be about {sec['words']} (within {tol:.0%})")
        beats = [s["beat"] for s in ans["sentences"]]
        if n == 1:
            upto, found = 0, False
            for s in ans["sentences"]:
                upto += len(s["text"].split())
                if s["beat"] == "promise":
                    found = upto <= st["promise_within_words"]
                    break
            if not found:
                out.append(f"the promise must be stated (beat \"promise\") within the first {st['promise_within_words']} words")
        if sec["kind"] == "ending":
            text = " ".join(s["text"] for s in ans["sentences"] if s["beat"] == "role_question")
            missing = [r for r in ROLES if r not in text]
            if missing:
                out.append("the ending needs a question for " + ", ".join(missing))
            if NEXT not in " ".join(s["text"] for s in ans["sentences"]) or "next_episode" not in beats:
                out.append(f"the ending must end with a sentence containing {NEXT}")
        return out

    answer, problems = call(ctx, f"script-section-{n:02d}", task, SECTION, log, ch, num_predict=2500, check=check)
    if answer is None:
        answer, problems = {"sentences": []}, problems
    flags = []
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
    st, ing = settings(ch), _ingest(ctx)
    facts = {f["id"]: f for f in ing["facts"]}
    analysis = {a["id"]: a for a in ing["analysis"]}
    banned = banned_from_profile(profile_text(ch))
    ids = {sid: (k, i) for sid, k, _ in _draft(ctx) for i in [int(sid.split("-")[1]) - 1]}
    accepted, rejected, deletions = [], [], []
    for e in ctx.get("script_edits_proposed", []):
        if e["sentence"] not in ids:
            rejected.append({**e, "why": "no such sentence"})
            continue
        k, i = ids[e["sentence"]]
        sec = ctx["script_sections"][str(k)]
        old = sec["sentences"][i]
        if e["action"] == "delete":
            if old["beat"] != "none":
                rejected.append({**e, "why": f"it would delete the {old['beat']} sentence"})
                continue
            deletions.append((k, i))
            accepted.append({**e, "old": old["text"]})
            continue
        new = {"text": e["text"], "facts": e["facts"], "analysis": e["analysis"], "beat": old["beat"], "visual": e["visual"]}
        problems, flags = check_sentence(new, facts, analysis, set(sec["allowed_facts"]), set(sec["allowed_analysis"]), banned, st)
        if old["beat"] == "next_episode" and NEXT not in new["text"]:
            problems.append(f"it drops {NEXT}")
        if problems:
            rejected.append({**e, "why": "; ".join(problems[:3])})
            continue
        sec["sentences"][i] = new
        sec["flags"] += flags
        accepted.append({**e, "old": old["text"]})
    for k, i in sorted(deletions, reverse=True):
        del ctx["script_sections"][str(k)]["sentences"][i]
    ctx["script_edits"] = {"accepted": accepted, "rejected": rejected}
    log.info("Editor: %d edits applied, %d rejected", len(accepted), len(rejected))
