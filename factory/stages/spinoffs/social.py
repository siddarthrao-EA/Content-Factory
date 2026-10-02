"""Social posts (Rev 5 §7.4): ideas -> pick -> 4 idea posts per platform + 1 video post per platform.

The model writes the takeaway first by construction (LinkedIn: `opening`, then `rest`). Python picks
the ideas, checks every post against the facts it is tagged with, and adds the links.
"""
from ... import config
from ...runner.core import StopRun
from .common import (Rules, call, check_ids, check_text, lines, linked, load, material, profile_text, prompt,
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

    def check(a):
        out, ids = [], [i["id"] for i in a["ideas"]]
        if len(ids) < need + 2 or len(set(ids)) != len(ids):
            out.append(f"there must be about {st['ideas']} ideas (at least {need + 2}) with different ids")
        for i in a["ideas"]:
            if not (i["facts"] or i["analysis"]):
                out.append(f"{i['id']} rests on no fact or analysis")
            if not (1 <= i["linkedin_fit"] <= 5 and 1 <= i["x_fit"] <= 5):
                out.append(f"{i['id']}: fit ratings must be 1 to 5")
        unknown = sorted({x for i in a["ideas"] for x in i["facts"] if x not in facts} |
                         {x for i in a["ideas"] for x in i["analysis"] if x not in analysis})
        if unknown:
            out.append("these ids do not exist: " + ", ".join(unknown[:10]))
        return out

    answer, problems = call(ctx, "spinoffs-ideas", task, IDEAS, log, ch, num_predict=2500, check=check)
    if answer is None or len(answer["ideas"]) < need:
        raise StopRun("The post ideas failed after 3 attempts (" + "; ".join(problems[:3]) + "). Nothing was written.")
    for i in answer["ideas"]:     # ids that don't exist never reach a post
        i["facts"] = [x for x in i["facts"] if x in facts]
        i["analysis"] = [x for x in i["analysis"] if x in analysis]
    ctx["spin_ideas"] = answer["ideas"]
    ctx["spin_ideas_flags"] = problems
    ctx["spin_posts"] = {}


def pick(job, ctx, log):
    """Each platform takes its own best 4, skipping ideas that rest on mostly the same material."""
    st = settings(job.info["channel"])
    need, limit = st["posts_per_platform"], st["idea_overlap"]
    picks, flags = {}, []
    for platform in ("linkedin", "x"):
        ranked = sorted(enumerate(ctx["spin_ideas"]), key=lambda p: (-p[1][f"{platform}_fit"], p[0]))
        chosen = []
        for _, idea in ranked:
            mine = set(idea["facts"]) | set(idea["analysis"])
            clash = any(len(mine & other) / (len(mine | other) or 1) > limit
                        for other in (set(c["facts"]) | set(c["analysis"]) for c in chosen))
            if not clash:
                chosen.append(idea)
            if len(chosen) == need:
                break
        if len(chosen) < need:
            extra = [i for _, i in ranked if i not in chosen][:need - len(chosen)]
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


def post(job, ctx, log, platform, n):
    ch = job.info["channel"]
    rules = Rules(ch)
    st = rules.st
    facts, analysis, _ = material(ctx)
    idea = next(i for i in ctx["spin_ideas"] if i["id"] == ctx["spin_picks"][platform][n - 1])
    allowed_f, allowed_a = set(idea["facts"]), set(idea["analysis"])
    common = dict(takeaway=idea["takeaway"], facts=lines(sorted(allowed_f), facts), analysis=lines(sorted(allowed_a), analysis))
    key = f"{platform}-{n:02d}"
    if platform == "linkedin":
        lo, hi = st["linkedin_words"]
        check = lambda a: check_ids(a, allowed_f, allowed_a) + _check_linkedin(a, linked(a, facts, analysis), rules, lo, hi)
        answer, problems = call(ctx, f"spinoffs-{key}", prompt("linkedin", words_min=lo, words_max=hi, **common),
                                LINKEDIN, log, ch, num_predict=1200, check=check)
        text = (answer["opening"].strip() + "\n\n" + answer["rest"].strip()) if answer else ""
    else:
        room = st["x_max_chars"] - st["x_link_chars"]
        check = lambda a: check_ids(a, allowed_f, allowed_a) + _check_x(a, linked(a, facts, analysis), rules, room)
        answer, problems = call(ctx, f"spinoffs-{key}", prompt("x", max_chars=room, **common),
                                XPOST, log, ch, num_predict=500, check=check)
        text = answer["text"].strip() if answer else ""
    flags = check_text(text, linked(answer or {}, facts, analysis), rules)[1] if text else []
    _store(ctx, key, platform, "idea", text, answer, problems, flags, idea["id"])


def video_post(job, ctx, log, platform):
    """The "+1" post that carries the square clip. Built from the script, limited to the hook's facts."""
    ch = job.info["channel"]
    rules = Rules(ch)
    st = rules.st
    facts, analysis, _ = material(ctx)
    script = load(ctx, "script.json")
    hook = next(h for h in script["hooks"] if h["id"] == script["chosen_hook"])
    allowed_f = set(hook["facts"])
    key = f"{platform}-video"
    common = dict(promise=script["promise"], thesis=script["thesis"], hook=f"{hook['event_date']}: {hook['event']}",
                  facts=lines(sorted(allowed_f), facts))
    if platform == "linkedin":
        lo, hi = st["linkedin_video_words"]
        shape = (f"- opening: what the video establishes, in one sentence.\n- rest: why it matters to the people who sign off "
                 f"systems, in short paragraphs.\n- Length: {lo} to {hi} words in total.")
        check = lambda a: check_ids(a, allowed_f, set()) + _check_linkedin(a, linked(a, facts, analysis), rules, lo, hi)
        answer, problems = call(ctx, f"spinoffs-{key}", prompt("video", platform="LinkedIn", shape=shape, **common),
                                LINKEDIN, log, ch, num_predict=1000, check=check)
        text = (answer["opening"].strip() + "\n\n" + answer["rest"].strip()) if answer else ""
    else:
        room = st["x_max_chars"] - st["x_link_chars"]
        shape = f"- text: the post. At most {room} characters, counting spaces."
        check = lambda a: check_ids(a, allowed_f, set()) + _check_x(a, linked(a, facts, analysis), rules, room)
        answer, problems = call(ctx, f"spinoffs-{key}", prompt("video", platform="X", shape=shape, **common),
                                XPOST, log, ch, num_predict=500, check=check)
        text = answer["text"].strip() if answer else ""
    flags = check_text(text, linked(answer or {}, facts, analysis), rules)[1] if text else []
    _store(ctx, key, platform, "video", text, answer, problems, flags)
