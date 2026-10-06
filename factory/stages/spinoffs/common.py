"""Shared helpers for Spin-offs: settings, the episode's files, model calls, and the text checks.

The checks are Script's (numbers traced to tagged facts, British spelling, no dashes, banned list
read from voice.md) with one difference: blog and posts may say "you" but never have a speaker.
"""
import json
import re
import string
from pathlib import Path

from ... import config, ollama
from ...textfix import a_an, british, british_problems, percent_style, strip_id_marks, tidy_all
from ..intake.common import channel_settings, read_yaml
from ..script.common import (DASHES, PATTERNS, PERSON, banned_from_profile, fact_numbers, numbers_in, prefix,
                             profile_text)

PROMPTS = Path(__file__).parent / "prompts"
VIDEO_URL = "[VIDEO URL]"
SUBSTACK_URL = "[SUBSTACK URL]"
SPEAKER = re.compile(r"\b(I|me|my|mine|[Ww]e|us|[Oo]ur|ours)\b")
URL = re.compile(r"https?://|www\.", re.I)

DEFAULTS = {
    "ideas": 8, "posts_per_platform": 4, "idea_overlap": 0.5,
    "linkedin_words": [120, 200], "linkedin_video_words": [60, 150],
    "linkedin_link": "end",                       # end | first_comment
    "link_line": "The full essay: {url}", "video_link_line": "The full video: {url}",
    "x_max_chars": 280, "x_link_chars": 24,       # voice.md: 280 including the link (23 on X, plus a space)
    "hashtags": False,
    "blog_words": [800, 1200], "blog_tag": "Architecture", "blog_tolerance": 0.25, "read_wpm": 230,
    "blog_paragraph_words": 65, "blog_paragraph_sentences": [2, 4],      # P-03, P-04
    "blog_section_facts": 6, "blog_section_analysis": 4,                  # P-03: the cap per section
    "full_essay_line": "This is a shorter version of the full essay.", "full_essay_link": "Read the full essay",
    "titles": [3, 5], "title_max_chars": 99, "tags": [8, 15], "tags_max_chars": 500,
    "link_check_timeout_s": 15,
}


def settings(channel) -> dict:
    s = dict(DEFAULTS)
    s.update(channel_settings(channel).get("spinoffs", {}))
    s["wpm"] = channel_settings(channel).get("script", {}).get("wpm", 140)
    return s


def prompt(_file, **values):
    return string.Template((PROMPTS / f"{_file}.txt").read_text()).substitute(**values)


def episode(ctx) -> Path:
    return Path(ctx["episode_dir"])


def load(ctx, name) -> dict:
    return json.loads((episode(ctx) / name).read_text())


def material(ctx):
    """(facts_by_id, analysis_by_id, ingest) from the Ingest file."""
    ing = load(ctx, "ingest.json")
    return {f["id"]: f for f in ing["facts"]}, {a["id"]: a for a in ing["analysis"]}, ing


def canonical_url(ctx) -> str:
    """The article's own address: `canonical_url` in the episode's metadata.yaml (a placeholder if absent)."""
    return read_yaml(episode(ctx) / "metadata.yaml").get("canonical_url") or SUBSTACK_URL


def short(text, n=160):
    t = " ".join(text.split())
    return t if len(t) <= n else t[:n - 1] + "…"


def lines(ids, by_id, n=220):
    return "\n".join(f"{i}: {short(by_id[i]['statement'], n)}" for i in ids if i in by_id) or "(none)"


def clean(text):
    """What Python repairs in blog, post and title text itself: id marks out (P-01), British spelling and
    date order (X-02, X-03), "95%" not "95 percent" (P-13), "a"/"an" (P-12). Returns (text, ids found in it)."""
    text, ids = strip_id_marks(text)
    return a_an(percent_style(british(text), "sign")), ids


def clean_item(item, keys=("text",)):
    """Clean an item's prose and move any ids found in it to its id lists. Works in place."""
    for k in keys:
        if isinstance(item.get(k), str):
            item[k], ids = clean(item[k])
            for i in ids:
                tag = "facts" if i[0] == "F" else "analysis"
                if tag in item and i not in item[tag]:
                    item[tag].append(i)
    return item


def sentences(text) -> list[str]:
    """A paragraph's sentences. Initials and common short forms do not end a sentence."""
    out, start = [], 0
    for m in re.finditer(r"[.!?][\"”’)]*\s+(?=[A-Z“\"‘'(\d€$£])", text):
        before = text[start:m.start() + 1]
        last = before.split()[-1] if before.split() else ""
        if re.fullmatch(r"(?:[A-Za-z]\.)+|(?:Mr|Mrs|Ms|Dr|Prof|Inc|Ltd|Co|Corp|vs|No|St|Art|Ch|Fig|approx|e\.g|i\.e)\.", last):
            continue
        out.append(text[start:m.end()].strip())
        start = m.end()
    tail = text[start:].strip()
    return out + ([tail] if tail else [])


def title_examples(profile) -> list[str]:
    """Example titles quoted in voice.md's Titles line; a generated title may never equal one (P-07)."""
    for line in profile.splitlines():
        if line.strip().lower().startswith("- **titles:**"):
            return [q for q in re.findall(r'"([^"]{12,})"', line)]
    return []


def same_text(a, b) -> bool:
    key = lambda t: re.sub(r"[^a-z0-9%]+", " ", t.lower()).strip()
    return key(a) == key(b)


def call(ctx, piece, task, schema, log, channel, num_predict=2500, check=None, fix=None):
    """Up to MODEL_RETRIES retries, each told why the last answer failed. Returns (answer, problems):
    the last structurally valid answer is kept even if checks still fail; those become flags.

    Before any check Python files every id in the right list (X-01) and runs `fix(answer)`, the piece's
    own repairs. A retry is only for what the model must redo."""
    system = prompt("system")
    note, best, problems, stats_all = "", None, ["no usable answer"], []
    for attempt in range(1, config.MODEL_RETRIES + 2):
        msgs = [{"role": "system", "content": system},
                {"role": "user", "content": prefix(channel) + task + note}]
        try:
            answer, stats = ollama.chat(msgs, schema, num_predict=num_predict)
            stats_all.append(stats)
        except ollama.ModelError as e:
            stats_all.append(e.stats)
            reason = str(e)
        else:
            tidy_all(answer)
            if fix:
                fix(answer)
            best, problems = answer, (check(answer) if check else [])
            if not problems:
                break
            reason = "; ".join(problems[:6])
        log.warning("%s: attempt %d needs another pass: %s", piece, attempt, reason)
        note = f"\n\nYour previous answer could not be used as it was: {reason}. Write it again, fixing exactly these points."
    ctx.data.setdefault("model_calls", {})[piece] = {"attempts": stats_all, "problems": problems}
    return best, problems


def cliffhangers(profile) -> list[str]:
    """Cliffhanger phrases, read from voice.md's "Posts and blog" section (one source of truth)."""
    sec = profile.split("## Posts and blog", 1)[-1].split("\n## ", 1)[0]
    for line in sec.splitlines():
        if line.strip().lower().startswith("- no cliffhangers"):
            return [q.strip(" .…") for q in re.findall(r'"([^"]+)"', line) if q.strip(" .…")]
    return ["you won't believe", "here's why", "thread"]


class Rules:
    """Everything the text checks need, loaded once per piece."""

    def __init__(self, channel):
        profile = profile_text(channel)
        self.banned = banned_from_profile(profile)
        self.cliff = cliffhangers(profile)
        self.title_examples = title_examples(profile)
        self.st = settings(channel)


def check_text(text, linked, rules, person="you", cliff=True):
    """(problems, flags) for one text. `linked` = the facts and analysis items it is tagged with.
    person="you": "you" is fine, a speaker is not. person="none": fully impersonal (YouTube)."""
    problems, flags = [], []
    tag = f'"{short(text, 50)}"'
    known = fact_numbers(linked)
    for n, shown in numbers_in(text.replace(VIDEO_URL, ""), raw=True):
        if round(n, 6) not in known:
            problems.append(f'{tag} states "{shown}", which is not in the facts it is tagged with')
    m = (SPEAKER if person == "you" else PERSON).search(text)
    if m:
        problems.append(f'{tag} uses "{m.group(0)}" (' + ('"you" is fine, but there is no speaker: no I, we or our'
                                                          if person == "you" else "fully impersonal") + ")")
    if DASHES.search(text):
        problems.append(f"{tag} uses a dash (use a full stop, comma, colon or brackets)")
    if "!" in text:
        problems.append(f"{tag} uses an exclamation mark")
    problems += british_problems(text)
    if re.search(r"(?<![\w-])[FA]\d{3}(?![\w-])", text):
        problems.append(f"{tag} has an id written in the text; ids go only in the id lists")
    low = text.lower()
    hard, soft = rules.banned
    for b in hard:
        if re.search(rf"\b{re.escape(b.lower())}\b", low):
            problems.append(f'"{b}" is on the banned list')
    for pat, name in PATTERNS:
        if pat.search(text):
            problems.append(f"{name} is a banned pattern")
    if cliff:
        for c in rules.cliff:
            if re.search(rf"\b{re.escape(c.lower())}\b", low):
                problems.append(f'"{c}" is a cliffhanger phrase')
    if URL.search(text):
        problems.append(f"{tag} contains a link (links are added afterwards, never written)")
    if not rules.st["hashtags"] and re.search(r"(^|\s)#\w", text):
        problems.append(f"{tag} uses a hashtag")
    for b in soft:
        if re.search(rf"\b{re.escape(b.lower())}", low):
            flags.append(f'"{b}" appears; check it is literal, not figurative')
    return problems, flags


def check_ids(item, allowed_f, allowed_a):
    bad = [f for f in item.get("facts", []) if f not in allowed_f] + [a for a in item.get("analysis", []) if a not in allowed_a]
    return [f"it uses facts/analysis it was not given: {', '.join(bad)}"] if bad else []


def linked(item, facts, analysis):
    return [facts[f] for f in item.get("facts", []) if f in facts] + [analysis[a] for a in item.get("analysis", []) if a in analysis]


def words(text) -> int:
    return len(text.split())
