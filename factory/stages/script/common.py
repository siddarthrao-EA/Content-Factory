"""Shared helpers for the Script stage: the profile prefix, model calls that keep the best answer,
and the Python checks every sentence must pass (Rev 5 §7.3; profile v1.1)."""
import re
import string
from pathlib import Path

from ... import config, ollama
from ...textfix import british, british_problems, percent_style, spoken_word_count, strip_brackets, strip_id_marks, tidy_all
from ..intake.common import channel_repo, channel_settings
from ..voice.spoken import spoken as to_spoken

PROMPTS = Path(__file__).parent / "prompts"
ROLES = ["The Architect", "The Engineer", "The Principal"]
NEXT = "[NEXT EPISODE]"


def prompt(_file, **values):
    return string.Template((PROMPTS / f"{_file}.txt").read_text()).substitute(**values)


def profile_text(channel) -> str:
    return (channel_repo(channel) / "profile" / "voice.md").read_text()


def settings(channel) -> dict:
    s = {"words": [1260, 1680], "wpm": 140, "sponsor_window": [0.40, 0.55], "promise_within_words": 105,
         "max_sentence_words": 30, "section_tolerance": 0.25}
    s.update(channel_settings(channel).get("script", {}))
    return s


def prefix(channel) -> str:
    """Byte-identical in every Script request: Ollama reads the profile once per batch."""
    return ("CHANNEL VOICE PROFILE (follow it exactly):\n<<<\n" + profile_text(channel).strip() +
            "\n>>>\n\nTASK:\n")


def call(ctx, piece, task, schema, log, channel, num_predict=3000, check=None, fix=None):
    """Up to MODEL_RETRIES retries. Returns (answer, problems): the last structurally valid answer
    is kept even if Python's checks still find problems; those become flags for review.

    Before any check, Python makes the fixes it can make itself (Rev 6.1 X-01 to X-03): ids are filed in
    the right list, then `fix(answer)` does the stage's own repairs. A retry is only for what the model must redo."""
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


def support_text(items):
    """What the facts and analysis items say, for checks that ask whether the facts give a detail."""
    return " ".join(f"{it.get('statement', '')} {it.get('quote', '')}" for it in items)


def clean_narration(text):
    """What Python repairs in a narration sentence itself: stage notes and id marks out (S-01), British
    spelling and date order (X-02, X-03), percentages written as words (P-13). Returns (text, ids found in it)."""
    text, ids = strip_id_marks(strip_brackets(text, keep=[NEXT]))
    return percent_style(british(text), "word"), ids


# ---------- sentence checks ----------

PERSON = re.compile(r"\b(I|me|my|mine|[Ww]e|us|[Oo]ur|ours|[Yy]ou|[Yy]our|yours)\b")
DASHES = re.compile(r"—| – |--")
CERTAIN = re.compile(r"\b(always|never|proves?|proven|certainly|undoubtedly|undeniably)\b", re.I)
US_SPELL = {"color": "colour", "behavior": "behaviour", "labor": "labour", "center": "centre",
            "modeling": "modelling", "judgment": "judgement", "analyze": "analyse", "favor": "favour",
            "honor": "honour", "defense": "defence", "catalog": "catalogue", "traveled": "travelled"}
IZE = re.compile(r"\b([a-z]+)iz(e|es|ed|ing|ation|ations|er|ers)\b", re.I)
IZE_OK = {"s", "se", "pr", "caps", "res", "downs", "overs", "outs"}   # size, seize, prize, capsize, resize, downsize...
PATTERNS = [(re.compile(r"\bit'?s not just\b", re.I), '"It\'s not just X, it\'s Y"'),
            (re.compile(r"\bhere'?s the thing\b", re.I), '"Here\'s the thing"'),
            (re.compile(r"\bmight surprise you\b", re.I), '"the answer might surprise you"')]


def banned_from_profile(text):
    """Banned words, openers and reference phrases read from voice.md (decision E: one source of truth).
    Items with a qualifier in brackets ("landscape (figurative)") are only flagged, never failed."""
    hard, soft = [], []
    sec = text.split("## Banned words and habits", 1)[-1].split("\n## ", 1)[0]
    for line in sec.splitlines():
        m = re.match(r"-\s*(Words|Openers|Reference-channel phrases)[^:]*:\s*(.*)", line.strip())
        if not m:
            continue
        if m.group(1) == "Words":
            for item in m.group(2).rstrip(".").split(","):
                item = item.strip()
                word = re.sub(r"\s*\(.*\)", "", item).strip()
                (soft if "(" in item else hard).append(word)
        else:
            hard += [q.strip(" .") for q in re.findall(r'"([^"]+)"', m.group(2))]
    return [h for h in hard if h], [s for s in soft if s]


NUM = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(million|billion|bn|m)?\b", re.I)


def numbers_in(text, raw=False):
    """Numbers in a text, with "35 million" read as 35,000,000. raw=True also returns the matched text."""
    out = []
    for m in NUM.finditer(text):
        n = float(m.group(1).replace(",", ""))
        n *= {"million": 1e6, "m": 1e6, "billion": 1e9, "bn": 1e9}.get((m.group(2) or "").lower(), 1)
        out.append((n, m.group(0).strip()) if raw else n)
    return out


def fact_numbers(items):
    nums = set()
    for it in items:
        for n in numbers_in(it.get("statement", "") + " " + it.get("quote", "")):
            nums |= {n, n / 1e6, n / 1e9}
    return {round(n, 6) for n in nums}


def check_sentence(s, facts_by_id, analysis_by_id, allowed_facts, allowed_analysis, banned, settings):
    """(problems, flags) for one sentence. Problems trigger a rewrite; flags go to review."""
    text, problems, flags = s["text"], [], []
    bad_f = [f for f in s.get("facts", []) if f not in allowed_facts]
    bad_a = [a for a in s.get("analysis", []) if a not in allowed_analysis]
    if bad_f or bad_a:
        problems.append(f'"{text[:50]}…" uses facts/analysis not given to this section: {", ".join(bad_f + bad_a)}')
    linked = [facts_by_id[f] for f in s.get("facts", []) if f in facts_by_id] + \
             [analysis_by_id[a] for a in s.get("analysis", []) if a in analysis_by_id]
    known = fact_numbers(linked)
    for n, shown in numbers_in(text.replace(NEXT, ""), raw=True):
        if round(n, 6) not in known:
            problems.append(f'"{text[:50]}…" states "{shown}", which is not in the facts it is tagged with')
    m = PERSON.search(text)
    if m:
        problems.append(f'"{text[:50]}…" uses "{m.group(0)}" (the script is fully impersonal)')
    if DASHES.search(text):
        problems.append(f'"{text[:50]}…" uses a dash (use a full stop, comma, colon or brackets)')
    if "!" in text:
        problems.append(f'"{text[:50]}…" uses an exclamation mark')
    problems += british_problems(text)
    if re.search(r"\[(?!NEXT EPISODE\])", text):
        problems.append(f'"{text[:50]}…" has a note in square brackets; the text is only what the narrator says')
    low = text.lower()
    hard, soft = banned
    for b in hard:
        if re.search(rf"\b{re.escape(b.lower())}\b", low):
            problems.append(f'"{b}" is on the banned list')
    for pat, name in PATTERNS:
        if pat.search(text):
            problems.append(f"{name} is a banned pattern")
    for b in soft:
        if re.search(rf"\b{re.escape(b.lower())}", low):
            flags.append(f'"{b}" appears; check it is literal, not figurative')
    words = spoken_word_count(to_spoken(text))
    if words > settings["max_sentence_words"]:
        flags.append(f"{words}-word sentence (longer than one breath)")
    c = CERTAIN.search(text)
    if c:
        flags.append(f'certainty word "{c.group(0)}": warranted by the evidence?')
    names, prev = set(), "."
    for tok in re.findall(r"[A-Za-z][\w'’-]*|[.!?:]", text):
        if tok[0].isupper() and prev not in ".!?:" and len(tok) > 2 and not tok.isupper():
            names.add(tok.strip("'’"))
        prev = tok
    context = " ".join(it.get("statement", "") + " " + it.get("quote", "") for it in linked)
    for nm in sorted(names):
        if nm in " ".join(ROLES) or nm in {"The", "This", "That", "These", "Those", "Article"}:
            continue
        if any(len(stem) >= 3 and stem in context for stem in name_stems(nm)):
            continue
        flags.append(f'name "{nm}" is not in the facts this sentence is tagged with')
    return problems, flags


def name_stems(name):
    """A name and the plain forms behind it: "MIT's" -> MIT, "Kantian" -> Kant (Rev 6.1 S-05)."""
    base = re.sub(r"['’]s?$", "", name)
    out = [name, base]
    for end in ("ians", "ian", "ean", "ists", "ist", "ism", "an", "s"):
        if base.endswith(end) and len(base) - len(end) >= 3:
            out.append(base[:-len(end)])
    return out


def spoken_words(text):
    """Words as the voice says them: a figure counts as the words it takes to say it (Rev 6.1 V-01)."""
    return spoken_word_count(to_spoken(text))


def words_of(sentences):
    return sum(spoken_words(s["text"]) for s in sentences)


def hint_numbers_ok(sentence, linked):
    """S-04: every number in the visual hint is in the sentence itself or in the facts it is tagged with."""
    known = fact_numbers(linked) | {round(n, 6) for n in numbers_in(sentence["text"])}
    what = (sentence.get("visual") or {}).get("what", "")
    what = re.sub(r"(^|[;,]\s*)\d{1,2}[.)]\s+", r"\1", what)       # list numbering ("1. Eliminate") is not a figure
    return all(round(n, 6) in known for n in numbers_in(what))
