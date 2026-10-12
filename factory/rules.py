"""The rules ledger in code (docs/rules-ledger.md).

One small function per rule that Python can check. Each takes plain text and returns what is wrong, so the stage
that calls it decides what to do (CLAUDE.md: a check the model cannot satisfy wastes hours, so a rule the model
cannot fix is never a retry: Python repairs it, drops the item to a safer form, or flags it).

  R-001  The unit follows the claim: a price is shown in money, not as a share of people.
  R-002  A number is shown only once it has been said (in the same scene, by the end of its sentence).
  R-003  A price is an absolute amount, not a percentage.
  R-004  A screen that only repeats the sentence is allowed only for an anchor (flag only, until Siddarth confirms it).
"""
import re

from .textfix import numbers_in

RULES = {
    "R-001": "the unit follows the claim",
    "R-002": "a number is shown only once it has been said",
    "R-003": "a price is an absolute amount, not a percentage",
    "R-004": "a screen that only repeats the sentence is allowed only for an anchor (flag only)",
}

PRICE_WORDS = re.compile(r"\b(price|priced|pricing|cost|costs|costly|pay|pays|paid|bill|budget|budgets|budgeted|fine|fines|fined)\b", re.I)
TOKEN = re.compile(r"([$€£]?)\s?(\d[\d,]*(?:\.\d+)?)(\s*(?:million|billion|thousand|bn|m|%|percent))?", re.I)
YEAR = re.compile(r"^(1[5-9]|20)\d\d$")
CURRENCY = re.compile(r"[$€£]\s?\d")
PERCENT = re.compile(r"\d\s?(%|percent\b)", re.I)

# Small numbers written as words ("three to six months"), so the screen may show them as digits.
SMALL = {w: float(i) for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
                                           "fifteen sixteen seventeen eighteen nineteen twenty".split())}
SMALL.update({w: float(n) for w, n in zip("thirty forty fifty sixty seventy eighty ninety".split(), range(30, 100, 10))})


def word_numbers(text) -> set:
    return {SMALL[w] for w in re.findall(r"[a-z]+", text.lower()) if w in SMALL}


def said_numbers(spoken_text) -> set:
    """Every number a narrator has said in a text, digits and small words, with the usual scale readings
    ("2.5 billion" is also 2,500 million)."""
    out = set()
    for n in numbers_in(spoken_text):
        out |= {n, n / 1e6, n / 1e9}
    out |= word_numbers(spoken_text)
    return {round(n, 6) for n in out}


def r001_unit_follows_claim(claim, numbers_text):
    """R-001. If the claim is about a price or a cost, the numbers shown with it must be amounts of money.
    Returns a list of problems (empty when fine). Years are not amounts and are ignored."""
    if not PRICE_WORDS.search(claim or ""):
        return []
    bad = []
    for m in TOKEN.finditer(numbers_text or ""):
        if YEAR.match(m.group(2)) and not m.group(1) and not m.group(3):
            continue
        if not m.group(1):
            bad.append(m.group(0).strip())
    return [f'the claim is about a price, but "{b}" is not an amount of money (R-001)' for b in bad]


def r002_unsaid_numbers(screen_text, spoken_so_far):
    """R-002. The numbers on screen that the narrator has not said yet. Axis ticks, source lines and the intro card
    are the caller's to leave out. Returns the raw texts of the numbers (empty when fine)."""
    said = said_numbers(spoken_so_far)
    return [raw for n, raw in numbers_in(screen_text or "", raw=True) if round(n, 6) not in said]


def r003_price_as_percent(text):
    """R-003. Text about a price or cost that gives a percentage and no amount of money."""
    if PRICE_WORDS.search(text or "") and PERCENT.search(text or "") and not CURRENCY.search(text or ""):
        return ["a price or cost is given only as a percentage; show the amount of money (R-003)"]
    return []


def _tokens(text):
    return [w for w in re.findall(r"[a-z0-9']+", (text or "").lower()) if len(w) > 2]


def r004_restates(sentence, screen_text, threshold=0.8):
    """R-004 (flag only). True when the screen text is the sentence again: most of the screen's words are the sentence's."""
    s, t = set(_tokens(sentence)), _tokens(screen_text)
    if len(t) < 4:
        return False
    return sum(1 for w in t if w in s) / len(t) >= threshold
