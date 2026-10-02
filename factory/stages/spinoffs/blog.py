"""Blog (Rev 5 §7.5): blog-plan -> blog-NN (one per section, then the action box) -> blog-page.

The model fills content only. Python builds the page from the site's own parts (theme/cab-article.html):
everything above the hero and everything from the CTA band down is kept exactly as the site has it.
"""
import html
import re
import shutil
from datetime import datetime

from ... import config
from ...runner.core import StopRun
from ..intake.common import channel_repo
from .common import (VIDEO_URL, Rules, call, canonical_url, check_ids, check_text, episode, fact_numbers, lines, linked, load,
                     material, numbers_in, profile_text, prompt, settings, short, words)

S = {"type": "string"}
T = {**S, "minLength": 3}
IDS = {"type": "array", "items": S}
N = {"type": "integer"}
PLAN = {"type": "object",
        "required": ["title", "deck", "sections", "stats", "stats_after", "finding", "finding_after", "action", "figure", "figure_after"],
        "properties": {
            "title": T, "deck": T,
            "sections": {"type": "array", "items": {"type": "object", "required": ["heading", "purpose", "words", "facts", "analysis"],
                                                    "properties": {"heading": T, "purpose": S, "words": N, "facts": IDS, "analysis": IDS}}},
            "stats": {"type": "array", "items": {"type": "object", "required": ["number", "label", "fact"],
                                                 "properties": {"number": {**S, "minLength": 1}, "label": T, "fact": S}}},
            "stats_after": N, "finding_after": N, "figure_after": N,
            "finding": {"type": "object", "required": ["text", "source_label", "fact"], "properties": {"text": T, "source_label": T, "fact": S}},
            "action": {"type": "object", "required": ["header", "words", "facts", "analysis"],
                       "properties": {"header": T, "words": N, "facts": IDS, "analysis": IDS}},
            "figure": {"type": "object", "required": ["label", "describes"], "properties": {"label": T, "describes": T}}}}
PART = {"type": "object", "required": ["paragraphs"], "properties": {"paragraphs": {"type": "array", "items": {
    "type": "object", "required": ["text", "facts", "analysis"], "properties": {"text": {**S, "minLength": 20}, "facts": IDS, "analysis": IDS}}}}}

HERO_MARK = '<header class="article-hero"'
CTA_MARK = '<section class="article-cta"'


def plan(job, ctx, log):
    ch = job.info["channel"]
    rules = Rules(ch)
    st = rules.st
    facts, analysis, ing = material(ctx)
    lo, hi = st["blog_words"]
    task = prompt("blog_plan", words_min=lo, words_max=hi, thesis=ing.get("thesis") or "(not available)",
                  facts="\n".join(f"{f['id']}: {short(f['statement'])}" for f in ing["facts"]),
                  analysis="\n".join(f"{a['id']}: {short(a['statement'])} [{', '.join(a['uses'])}]" for a in ing["analysis"]))
    approx = len(task + profile_text(ch)) / 3.2
    if approx > config.NUM_CTX - 3500:
        raise StopRun(f"The blog plan request would be about {approx:,.0f} tokens, too close to the {config.NUM_CTX:,}-token "
                      "window. Ingest found more facts than one request can hold; this needs a decision.")

    def check(p):
        out, secs = [], p["sections"]
        if not 3 <= len(secs) <= 5:
            out.append("the blog needs 3 to 5 sections")
        total = sum(s["words"] for s in secs) + p["action"]["words"]
        if not lo <= total <= hi:
            out.append(f"the budgets add up to {total} words; they must total {lo} to {hi}")
        groups = secs + [p["action"]]
        unknown = sorted({x for g in groups for x in g["facts"] if x not in facts} |
                         {x for g in groups for x in g["analysis"] if x not in analysis} |
                         {x["fact"] for x in p["stats"] + [p["finding"]] if x["fact"] not in facts})
        if unknown:
            out.append("these ids do not exist: " + ", ".join(unknown[:10]))
        if len(p["stats"]) != 3:
            out.append("the stat row needs exactly 3 numbers")
        for x in p["stats"]:
            f = facts.get(x["fact"])
            if f and not numbers_in(x["number"]):
                out.append(f'stat "{x["number"]}" is not a number')
            elif f and any(round(n, 6) not in fact_numbers([f]) for n in numbers_in(x["number"])):
                out.append(f'stat "{x["number"]}" is not in fact {x["fact"]}')
            if f:
                out += check_text(x["label"], [f], rules, cliff=False)[0]
        f = facts.get(p["finding"]["fact"])
        if f:
            out += check_text(p["finding"]["text"], [f], rules, cliff=False)[0]
        for k in ("stats_after", "finding_after", "figure_after"):
            if not 1 <= p[k] <= max(len(secs), 1):
                out.append(f"{k} must be a section number")
        everything = [facts[x] for g in groups for x in g["facts"] if x in facts] + \
                     [facts[x["fact"]] for x in p["stats"] if x["fact"] in facts]
        for text in [p["title"], p["deck"]]:
            out += check_text(text, everything, rules)[0]
        for text in [s["heading"] for s in secs] + [p["action"]["header"], p["figure"]["label"]]:
            out += check_text(text, everything, rules, cliff=False)[0]
        return out

    answer, problems = call(ctx, "spinoffs-blog-plan", task, PLAN, log, ch, num_predict=3000, check=check)
    if answer is None or len(answer["sections"]) < 1:
        raise StopRun("The blog plan failed after 3 attempts (" + "; ".join(problems[:3]) + "). Nothing was written.")
    ctx["spin_blog_plan"] = answer
    ctx["spin_blog_plan_flags"] = problems
    ctx["spin_blog_parts"] = {}


def part(job, ctx, log, n):
    ch = job.info["channel"]
    rules = Rules(ch)
    st = rules.st
    facts, analysis, _ = material(ctx)
    p = ctx["spin_blog_plan"]
    is_action = n == len(p["sections"]) + 1
    sec = p["action"] if is_action else p["sections"][n - 1]
    allowed_f, allowed_a = set(sec["facts"]), set(sec["analysis"])
    prev = ctx["spin_blog_parts"].get(str(n - 1), {}).get("paragraphs", [])
    if is_action:
        name = f'The closing box: "{sec["header"]}"'
        purpose = "Give the reader one thing to use: a question to ask or a check to run, drawn from the article's argument."
        special = "- This is the last part. End on what the reader should do or decide, not on a teaser.\n"
    else:
        name = f'Section: "{sec["heading"]}"'
        purpose = sec["purpose"]
        special = "- This is the opening. Its heading is not shown, so start with the point, not an introduction.\n" if n == 1 else ""
    task = prompt("blog_part", n=n, title=p["title"], deck=p["deck"],
                  outline="; ".join(f"{i + 1}. {s['heading']}" for i, s in enumerate(p["sections"])) + f"; closing box: {p['action']['header']}",
                  name=name, purpose=purpose, words=sec["words"], special=special,
                  facts=lines(sorted(allowed_f), facts), analysis=lines(sorted(allowed_a), analysis),
                  previous=short(prev[-1]["text"], 300) if prev else "(this is the first part)")
    tol = st["blog_tolerance"]

    def check(a):
        out = []
        for para in a["paragraphs"]:
            out += check_ids(para, allowed_f, allowed_a)
            out += check_text(para["text"], linked(para, facts, analysis), rules)[0]
        w = sum(words(x["text"]) for x in a["paragraphs"])
        if not (1 - tol) * sec["words"] <= w <= (1 + tol) * sec["words"]:
            out.append(f"the part is {w} words; it should be about {sec['words']} (within {tol:.0%})")
        return out

    answer, problems = call(ctx, f"spinoffs-blog-{n:02d}", task, PART, log, ch, num_predict=1800, check=check)
    if answer is None:
        answer = {"paragraphs": []}
    flags = []
    for para in answer["paragraphs"]:
        flags += check_text(para["text"], linked(para, facts, analysis), rules)[1]
    ctx["spin_blog_parts"][str(n)] = {"paragraphs": answer["paragraphs"], "problems": problems, "flags": flags}


def used_sources(fact_ids, facts, sources):
    """Source entries for these facts, in order of first use. Unknown numbers are marked missing."""
    by_n, order = {s["n"]: s for s in sources}, []
    for fid in fact_ids:
        for n in facts.get(fid, {}).get("sources", []):
            if n not in order:
                order.append(n)
    return [by_n.get(n) or {"n": n, "text": "missing", "urls": []} for n in order]


def page(job, ctx, log):
    """Assemble the ready-to-upload page from the theme's own parts."""
    ch = job.info["channel"]
    st = settings(ch)
    facts, _, _ = material(ctx)
    p, parts = ctx["spin_blog_plan"], ctx["spin_blog_parts"]
    e = html.escape
    theme = (channel_repo(ch) / "theme" / "cab-article.html").read_text()
    if HERO_MARK not in theme or CTA_MARK not in theme:
        raise StopRun("The theme page (theme/cab-article.html) no longer has the hero and CTA parts the blog is built "
                      "around. The blog page was not built; this needs a look.")
    head, tail = theme.split(HERO_MARK, 1)[0], CTA_MARK + theme.split(CTA_MARK, 1)[1]
    url = canonical_url(ctx)
    head = re.sub(r"<title>.*?</title>", lambda m: f"<title>{e(p['title'])} · DataDomine</title>", head, count=1, flags=re.S)
    head = re.sub(r'<meta name="description" content=".*?">',
                  lambda m: f'<meta name="description" content="{e(p["deck"])}">\n  <link rel="canonical" href="{e(url)}">',
                  head, count=1, flags=re.S)

    body_words = sum(words(x["text"]) for k in parts for x in parts[k]["paragraphs"])
    minutes = max(1, round(body_words / st["read_wpm"]))
    out = [f'{HERO_MARK} role="banner">', '      <div class="article-hero__inner">', "",
           '        <a href="../field-notes.html" class="article-hero__back">Field Notes</a>', "",
           '        <div class="article-hero__meta">',
           f'          <span class="article-hero__tag">{e(st["blog_tag"])}</span>',
           f'          <span class="article-hero__date">{datetime.now():%B %Y} · {minutes} min read</span>',
           "        </div>", "",
           f'        <h1 class="article-hero__title">{e(p["title"])}</h1>', "",
           f'        <p class="article-hero__deck">{e(p["deck"])}</p>', "",
           '        <div class="article-hero__rule" aria-hidden="true"></div>', "", "      </div>", "    </header>", "",
           f"    <!-- VIDEO EMBED: add once the video is live: {VIDEO_URL} -->", "",
           '    <article class="article-body" aria-label="Article body">', ""]
    used = []
    for n, sec in enumerate(p["sections"], 1):
        if n > 1:
            out += ["      <hr>", "", f"      <h2>{e(sec['heading'])}</h2>", ""]
        for para in parts.get(str(n), {}).get("paragraphs", []):
            out += [f"      <p>{e(para['text'])}</p>", ""]
            used += para["facts"]
        if n == p["stats_after"]:
            out.append('      <div class="stat-row" role="region" aria-label="Key numbers">')
            for x in p["stats"]:
                out += ['        <div class="stat-cell">', f'          <span class="stat-cell__number">{e(x["number"])}</span>',
                        f'          <span class="stat-cell__label">{e(x["label"])}</span>', "        </div>"]
                used.append(x["fact"])
            out += ["      </div>", ""]
        if n == p["finding_after"]:
            out += ['      <div class="finding-block" role="note" aria-label="Research finding">',
                    f'        <div class="finding-block__label">Finding · {e(p["finding"]["source_label"])}</div>',
                    f'        <p class="finding-block__text">{e(p["finding"]["text"])}</p>', "      </div>", ""]
            used.append(p["finding"]["fact"])
        if n == p["figure_after"]:
            out += [f'      <div class="diagram-block" role="img" aria-label="{e(p["figure"]["label"])}">',
                    f'        <div class="diagram-block__label">{e(p["figure"]["label"])}</div>',
                    '        <div class="diagram-block__body">',
                    f'          <p>[FIGURE PLACEHOLDER: {e(p["figure"]["describes"])}]</p>', "        </div>",
                    '        <div class="diagram-block__caption">[CAPTION: added with the redrawn figure]</div>', "      </div>", ""]
    action = parts.get(str(len(p["sections"]) + 1), {}).get("paragraphs", [])
    out += ["      <hr>", "", '      <div class="action-block" role="note" aria-label="One usable thing">',
            f'        <div class="action-block__header">{e(p["action"]["header"])}</div>', '        <div class="action-block__body">']
    for para in action:
        out.append(f"          <p>{e(para['text'])}</p>")
        used += para["facts"]
    out += ["        </div>", "      </div>", "",
            f'      <p>{e(st["full_essay_line"])} <a href="{e(url)}">{e(st["full_essay_link"])}</a>.</p>', "",
            "    </article>", "", '    <section class="article-references" aria-label="References and sources">',
            '      <div class="article-references__label">References</div>']
    sources = used_sources(used, facts, load(ctx, "intake.json").get("sources", []))
    for s in sources:
        link = f' <a href="{e(s["urls"][0])}">{e(s["urls"][0])}</a>' if s["urls"] else ""
        text = s["text"]
        for u in s["urls"]:
            text = text.replace(u, "").strip()
        out.append(f"      <p><strong>{e(text)}</strong>{link}</p>")
    out += ["    </section>", "", "    "]
    page_html = head + "\n".join(out) + tail

    folder = episode(ctx) / "spinoffs"
    folder.mkdir(exist_ok=True)
    (folder / "blog.html").write_text(page_html)
    outbox = config.FACTORY_HOME / "outbox" / ctx["episode_id"]
    outbox.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(folder / "blog.html", outbox / "blog.html")

    lo, hi = st["blog_words"]
    flags = []
    if not lo <= body_words <= hi:
        flags.append(f"The blog is {body_words} words; the target is {lo} to {hi}.")
    if not sources:
        flags.append("The blog uses no sourced fact, so its reference list is empty.")
    if any(s["text"] == "missing" for s in sources):
        flags.append("The blog cites a source number that is not in the article's source list (shown as \"missing\").")
    fs = facts.get(p["finding"]["fact"], {})
    if not fs.get("sources"):
        flags.append(f"The finding callout rests on {p['finding']['fact']}, which has no source attached; check its label.")
    flags.append("The blog page has a figure placeholder: it is not ready to upload until the redrawn figure is in.")
    ctx["spin_blog"] = {"words": body_words, "minutes": minutes, "sources": [s["n"] for s in sources],
                        "facts": sorted(set(used)), "flags": flags, "outbox": str(outbox / "blog.html")}
    log.info("Blog page built: %d words, %d sources", body_words, len(sources))
