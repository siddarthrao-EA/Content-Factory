"""Social posts (Rev 5 §7.4; fix round Rev 6.1 §4.4): ideas -> pick -> 4 idea posts per platform + 1 video post each.

The model writes the takeaway first by construction (LinkedIn: `opening`, then `rest`). Python picks
the ideas, repairs what it can itself (ids written into a post, spelling, number style), checks every
post against the facts it is tagged with, and adds the links.
"""
from ... import config
from ...runner.core import StopRun
from .common import (Rules, call, check_ids, check_text, clean_item, lines, linked, load, material, profile_text, prompt,
                     settings, short, words)

S = {"type": "string"}
IDS = {"type": "array", "items": S}
FIT = {"type": "integer"}
IDEAS = {"type": "object", "required": ["ideas"], "properties": {"ideas": {"type": "array", "items": {
    "type": "object", "required": ["id", "takeaway", "facts", "analysis", "linkedin_fit", "x_fit"],
    "properties": {"id": S, "takeaway": {**S, "minLength": 10}, "facts": IDS, "analysis": IDS,
                   "linkedin_fit": FIT, "x_fit": FIT}}}}}
LINKEDIN = {"type": "object", "required": ["opening", "rest", "facts", "analysis"],
            "properties": {"opening": {**S, "minLength": 10}, "rest": {**S, "minLength": 10}, "facts": IDS, "analysis": IDS}}
XPOST = {"type": "object", "required": ["text", "facts", "analysis"],
         "properties": {"text": {**S, "minLength": 10}, "facts": IDS, "analysis": IDS}}


def ideas(job, ctx, log):
    ch = job.info["channel"]
    st = settings(ch)
    facts, analysis, ing = material(ctx)
    task = prompt("ideas", count=st["ideas"], thesis=ing.get("thesis") or "(not available)",
                  facts="\n".join(f"{f['id']}: {short(f['statement'])}" for f in ing["facts"]),
                  analysis="\n".join(f"{a['id']}: {short(a['statement'])} [{', '.join(a['uses'])}]" for a in ing["analysis"]))
    approx = len(task + profile_text(ch)) / 3.2
    if approx > config.NUM_CTX - 3500:
        raise StopRun(f"The ideas request would be about {approx:,.0f} tokens, too close to the {config.NUM_CTX:,}-token "
                      "window. Ingest found more facts than one request can hold; this needs a decision.")
    need = st["posts_per_platform"]
    notes = []

    def fix(a):
        notes.clear()
        for i in a["ideas"]:
            clean_item(i, ("takeaway",))
            gone = [x for x in i["facts"] if x not in facts] + [x for x in i["analysis"] if x not in analysis]
            if gone:                                  # ids that don't exist never reach a post, and never cost a retry
                notes.append(f"{i['id']}: ids that do not exist were dropped ({', '.join(gone)})")
            i["facts"] = [x for x in i["facts"] if x in facts]
            i["analysis"] = [x for x in i["analysis"] if x in analysis]
            i["linkedin_fit"], i["x_fit"] = (max(1, min(5, i[k])) for k in ("linkedin_fit", "x_fit"))

    def check(a):
        out, ids = [], [i["id"] for i in a["ideas"]]
        if len(ids) < need + 2 or len(set(ids)) != len(ids):
            out.append(f"there must be about {st['ideas']} ideas (at least {need + 2}) with different ids")
        for i in a["ideas"]:
            if not (i["facts"] or i["analysis"]):
                out.append(f"{i['id']} rests on no fact or analysis that exists in the lists")
        return out

    answer, problems = call(ctx, "spinoffs-ideas", task, IDEAS, log, ch, num_predict=2500, check=check, fix=fix)
    if answer is None or len(answer["ideas"]) < need:
        raise StopRun("The post ideas failed after 3 attempts (" + "; ".join(problems[:3]) + "). Nothing was written.")
    ctx["spin_ideas"] = answer["ideas"]
    ctx["spin_ideas_flags"] = problems + notes
    ctx["spin_posts"] = {}


def parts_of(idea, facts, analysis) -> set:
    """The parts of the article (Ingest section numbers) an idea draws on."""
    return {facts[x]["section"] for x in idea["facts"] if x in facts} | {analysis[x]["section"] for x in idea["analysis"] if x in analysis}


def pick(job, ctx, log):
    """Each platform takes its own best 4, skipping ideas that rest on mostly the same material.

    Among equally rated ideas, the one from a part of the article the posts chosen so far have not covered
    wins (Rev 6.1 P-11). LinkedIn takes only ideas that rest on at least one fact and one analysis item (P-15)."""
    st = settings(job.info["channel"])
    facts, analysis, _ = material(ctx)
    need, limit = st["posts_per_platform"], st["idea_overlap"]
    picks, flags, covered = {}, [], set()
    order = {i["id"]: n for n, i in enumerate(ctx["spin_ideas"])}
    for platform in ("linkedin", "x"):
        pool = list(ctx["spin_ideas"])
        if platform == "linkedin":
            grounded = [i for i in pool if i["facts"] and i["analysis"]]
            if len(grounded) < need:
                flags.append(f"linkedin: only {len(grounded)} ideas rest on both a fact and an analysis item; others were used to reach {need}")
            else:
                pool = grounded
        chosen = []
        while len(chosen) < need:
            free = [i for i in pool if i not in chosen and not any(
                len(m & o) / (len(m | o) or 1) > limit
                for m in [set(i["facts"]) | set(i["analysis"])] for o in (set(c["facts"]) | set(c["analysis"]) for c in chosen))]
            if not free:
                break
            best = max(i[f"{platform}_fit"] for i in free)
            top = [i for i in free if i[f"{platform}_fit"] == best]
            nxt = max(top, key=lambda i: (len(parts_of(i, facts, analysis) - covered), -order[i["id"]]))
            chosen.append(nxt)
            covered |= parts_of(nxt, facts, analysis)
        if len(chosen) < need:
            ranked = sorted(ctx["spin_ideas"], key=lambda i: (-i[f"{platform}_fit"], order[i["id"]]))
            extra = [i for i in ranked if i not in chosen][:need - len(chosen)]
            flags.append(f"{platform}: only {len(chosen)} clearly different ideas; {len(extra)} overlapping one(s) used to reach {need}")
            chosen += extra
        picks[platform] = [c["id"] for c in chosen]
    ctx["spin_picks"] = picks
    ctx["spin_pick_flags"] = flags
    log.info("Picked: LinkedIn %s; X %s", picks["linkedin"], picks["x"])


def _store(ctx, key, platform, kind, text, answer, problems, flags, idea=None):
    ctx["spin_posts"][key] = {"platform": platform, "kind": kind, "idea": idea, "text": text,
                              "facts": (answer or {}).get("facts", []), "analysis": (answer or {}).get("analysis", []),
                              "problems": problems, "flags": flags}


def _check_linkedin(a, lk, rules, lo, hi):
    text = a["opening"].strip() + "\n\n" + a["rest"].strip()
    out = check_text(text, lk, rules)[0]
    if not lo <= words(text) <= hi:
        out.append(f"the post is {words(text)} words; it must be {lo} to {hi}")
    if len(a["opening"].split(". ")) > 2:
        out.append("the opening must be the takeaway alone: one sentence")
    return out


def _check_x(a, lk, rules, room):
    out = check_text(a["text"], lk, rules)[0]
    if len(a["text"]) > room:
        out.append(f"the post is {len(a['text'])} characters; it must be at most {room}")
    return out


def _write(ctx, log, ch, rules, key, platform, task_values, allowed_f, allowed_a, facts, analysis, template, video=False):
    """One post: ask, let Python repair what it can, check, keep the text."""
    st = rules.st
    if platform == "linkedin":
        lo, hi = st["linkedin_video_words"] if video else st["linkedin_words"]
        fix = lambda a: clean_item(a, ("opening", "rest"))
        check = lambda a: check_ids(a, allowed_f, allowed_a) + _check_linkedin(a, linked(a, facts, analysis), rules, lo, hi)
        if video:
            task_values["shape"] = ("- opening: what the video establishes, in one sentence.\n- rest: why it matters to the people who "
                                    f"sign off systems, in short paragraphs.\n- Length: {lo} to {hi} words in total.")
            task_values["platform"] = "LinkedIn"
        else:
            task_values.update(words_min=lo, words_max=hi)
        answer, problems = call(ctx, f"spinoffs-{key}", prompt(template, **task_values), LINKEDIN, log, ch,
                                num_predict=1000 if video else 1200, check=check, fix=fix)
        text = (answer["opening"].strip() + "\n\n" + answer["rest"].strip()) if answer else ""
    else:
        room = st["x_max_chars"] - st["x_link_chars"]
        fix = lambda a: clean_item(a, ("text",))
        check = lambda a: check_ids(a, allowed_f, allowed_a) + _check_x(a, linked(a, facts, analysis), rules, room)
        if video:
            task_values["shape"] = f"- text: the post. At most {room} characters, counting spaces."
            task_values["platform"] = "X"
        else:
            task_values["max_chars"] = room
        answer, problems = call(ctx, f"spinoffs-{key}", prompt(template, **task_values), XPOST, log, ch, num_predict=500, check=check, fix=fix)
        text = answer["text"].strip() if answer else ""
    flags = check_text(text, linked(answer or {}, facts, analysis), rules)[1] if text else []
    return text, answer, problems, flags


def post(job, ctx, log, platform, n):
    ch = job.info["channel"]
    rules = Rules(ch)
    facts, analysis, _ = material(ctx)
    idea = next(i for i in ctx["spin_ideas"] if i["id"] == ctx["spin_picks"][platform][n - 1])
    allowed_f, allowed_a = set(idea["facts"]), set(idea["analysis"])
    values = dict(takeaway=idea["takeaway"], facts=lines(sorted(allowed_f), facts), analysis=lines(sorted(allowed_a), analysis))
    key = f"{platform}-{n:02d}"
    text, answer, problems, flags = _write(ctx, log, ch, rules, key, platform, values, allowed_f, allowed_a, facts, analysis, platform)
    _store(ctx, key, platform, "idea", text, answer, problems, flags, idea["id"])


def video_post(job, ctx, log, platform):
    """The "+1" post that carries the square clip. Built from the script: its opening, and what it ends on.
    It may use the hook's facts and the ending section's facts and analysis (Rev 6.1 P-10)."""
    ch = job.info["channel"]
    rules = Rules(ch)
    facts, analysis, _ = material(ctx)
    script = load(ctx, "script.json")
    hook = next(h for h in script["hooks"] if h["id"] == script["chosen_hook"])
    ending = script["sections"][-1]
    closing = " ".join(s["text"].replace("[NEXT EPISODE]", "").strip() for s in script["sentences"] if s["section"] == ending["n"])
    allowed_f = set(hook["facts"]) | set(ending.get("facts", []))
    allowed_a = set(ending.get("analysis", []))
    key = f"{platform}-video"
    values = dict(promise=script["promise"], thesis=script["thesis"], hook=hook.get("opening") or f"{hook['event_date']}: {hook['event']}",
                  closing=short(closing, 700) or "(not written)", facts=lines(sorted(allowed_f), facts), analysis=lines(sorted(allowed_a), analysis))
    text, answer, problems, flags = _write(ctx, log, ch, rules, key, platform, values, allowed_f, allowed_a, facts, analysis, "video", video=True)
    _store(ctx, key, platform, "video", text, answer, problems, flags)
