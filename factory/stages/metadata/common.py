"""Shared helpers for the Metadata stage: settings, the episode's files, model calls and the text checks.

Ported from the Spin-offs stage when that stage left the factory (Rev 8 D26): YouTube metadata belongs to the video.
"""
import json
import re
import string
from pathlib import Path

from ... import config, ollama
from ...textfix import a_an, british, british_problems, fact_numbers, numbers_in, percent_style, strip_id_marks, tidy_all
from ..intake.common import channel_settings, read_yaml
from ..scenes.common import DASHES, PATTERNS, PERSON, banned_from_profile, prefix, profile_text

PROMPTS = Path(__file__).parent / "prompts"
SUBSTACK_URL = "[SUBSTACK URL]"
URL = re.compile(r"https?://|www\.", re.I)

DEFAULTS = {"titles": [3, 5], "title_max_chars": 99, "tags": [8, 15], "tags_max_chars": 500, "link_check_timeout_s": 15}


def settings(channel) -> dict:
    s = dict(DEFAULTS)
    s.update(channel_settings(channel).get("metadata", {}))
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
    """What Python repairs in title and hook-line text itself: id marks out, British spelling and date order,
    "95%" not "95 percent", "a"/"an". Returns (text, ids found in it)."""
    text, ids = strip_id_marks(text)
    return a_an(percent_style(british(text), "sign")), ids


def clean_item(item, keys=("text",)):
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
    """Example titles quoted in voice.md's Titles line; a generated title may never equal one."""
    for line in profile.splitlines():
        if line.strip().lower().startswith("- **titles:**"):
            return [q for q in re.findall(r'"([^"]{12,})"', line)]
    return []


def same_text(a, b) -> bool:
    key = lambda t: re.sub(r"[^a-z0-9%]+", " ", t.lower()).strip()
    return key(a) == key(b)


def call(ctx, piece, task, schema, log, channel, num_predict=2500, check=None, fix=None):
    """Up to MODEL_RETRIES retries, each told why the last answer failed. Returns (answer, problems)."""
    system = prompt("system")
    note, best, problems, stats_all = "", None, ["no usable answer"], []
    for attempt in range(1, config.MODEL_RETRIES + 2):
        msgs = [{"role": "system", "content": system}, {"role": "user", "content": prefix(channel) + task + note}]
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


class Rules:
    """Everything the text checks need, loaded once per piece."""

    def __init__(self, channel):
        profile = profile_text(channel)
        self.banned = banned_from_profile(profile)
        self.title_examples = title_examples(profile)
        self.st = settings(channel)


def check_text(text, linked_items, rules):
    """Problems for one YouTube text (fully impersonal). `linked_items` = the facts and analysis it is tagged with."""
    problems = []
    tag = f'"{short(text, 50)}"'
    known = fact_numbers(linked_items)
    for n, shown in numbers_in(text, raw=True):
        if round(n, 6) not in known:
            problems.append(f'{tag} states "{shown}", which is not in the facts it is tagged with')
    m = PERSON.search(text)
    if m:
        problems.append(f'{tag} uses "{m.group(0)}" (fully impersonal)')
    if DASHES.search(text):
        problems.append(f"{tag} uses a dash (use a full stop, comma, colon or brackets)")
    if "!" in text:
        problems.append(f"{tag} uses an exclamation mark")
    problems += british_problems(text)
    if re.search(r"(?<![\w-])[FA]\d{3}(?![\w-])", text):
        problems.append(f"{tag} has an id written in the text; ids go only in the id lists")
    low = text.lower()
    hard, _ = rules.banned
    for b in hard:
        if re.search(rf"\b{re.escape(b.lower())}\b", low):
            problems.append(f'"{b}" is on the banned list')
    for pat, name in PATTERNS:
        if pat.search(text):
            problems.append(f"{name} is a banned pattern")
    if URL.search(text):
        problems.append(f"{tag} contains a link (links are added afterwards, never written)")
    if re.search(r"(^|\s)#\w", text):
        problems.append(f"{tag} uses a hashtag")
    return problems


def linked(item, facts, analysis):
    return [facts[f] for f in item.get("facts", []) if f in facts] + [analysis[a] for a in item.get("analysis", []) if a in analysis]


def used_sources(fact_ids, facts, sources):
    """Source entries for these facts, in order of first use. Unknown numbers are marked missing."""
    by_n, order = {s["n"]: s for s in sources}, []
    for fid in fact_ids:
        for n in facts.get(fid, {}).get("sources", []):
            if n not in order:
                order.append(n)
    return [by_n.get(n) or {"n": n, "text": "missing", "urls": []} for n in order]
