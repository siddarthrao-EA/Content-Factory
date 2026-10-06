"""Written sentence -> the words said aloud (Rev 5 §8). The written script is never changed.

Fixed rules first, then the channel's pronunciation file (profile/pronunciation.yaml):
  say:     word -> respelling, for words the voice gets wrong
  accept:  heard -> means, for words the voice says correctly but the recogniser mishears
"""
import re

from ...textfix import british, number_words

CURRENCY = {"€": "euros", "$": "dollars", "£": "pounds"}
QUARTER = {"1": "first", "2": "second", "3": "third", "4": "fourth"}
ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
MONEY = re.compile(r"([€$£])\s?(\d[\d,.]*\d|\d)(\s+(?:thousand|million|billion|trillion))?", re.I)


def _roman(s):
    total = 0
    for a, b in zip(s, s[1:] + " "):
        v = ROMAN[a]
        total += -v if b in ROMAN and ROMAN[b] > v else v
    return total


# After an amount, these words mean the amount stands alone ("15 million euros or 3 percent").
# Any other following word means the amount describes it ("a 304 million dollar write-down").
AFTER_AMOUNT = {"or", "and", "in", "of", "for", "to", "by", "at", "per", "from", "on", "is", "was", "were", "are",
                "that", "which", "as", "with", "before", "after", "within", "when", "while", "but", "a", "an", "the"}


def _money(m):
    unit = CURRENCY[m.group(1)]
    nxt = re.match(r"\s+([A-Za-z][\w-]*)", m.string[m.end():])
    if nxt and nxt.group(1).lower() not in AFTER_AMOUNT:
        unit = unit[:-1]                                          # dollars -> dollar
    return f"{m.group(2)}{m.group(3) or ''} {unit}"


def spoken(text, say=None) -> str:
    t = re.sub(r"\[[^\]]*\]", " ", text)                        # stage marks are never spoken
    t = t.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    t = re.sub(r"(^|[\s(])'([^']+)'(?=[\s.,;:!?)]|$)", r"\1\2", t)   # 'autonomous' -> autonomous
    t = t.replace('"', "")
    t = MONEY.sub(_money, t)
    t = re.sub(r"(\d)\s?%", r"\1 percent", t)
    t = re.sub(r"\bQ([1-4])\b", lambda m: f"the {QUARTER[m.group(1)]} quarter", t)
    t = re.sub(r"\b(\d+)\((\d+)\)", r"\1, paragraph \2", t)       # Article 99(4)
    t = re.sub(r"\b(Chapter|Book|Part|Annex|Title) ([IVXLC]+)\b", lambda m: f"{m.group(1)} {_roman(m.group(2))}", t)
    t = re.sub(r"~\s?(?=\d)", "about ", t)
    t = re.sub(r"\b(about|approximately|roughly|around) about\b", r"\1", t)
    t = re.sub(r"(?<=[A-Za-z])/(?=[A-Za-z])", " ", t)            # risk/uncertainty
    t = re.sub(r"(\d)\s?[–-]\s?(\d)", r"\1 to \2", t)            # ranges
    for word, respelling in (say or {}).items():
        t = re.sub(rf"(?<![\w'])" + re.escape(str(word)) + r"(?![\w])", str(respelling), t)
    t = re.sub(r"\s+([.,;:!?])", r"\1", t)
    return " ".join(t.split())


# The recogniser writes amounts in short form ("€500m", "$1.2bn", "$40k"); read them as they were said (V-02).
SHORT_AMOUNT = re.compile(r"([€$£]\s?\d[\d,.]*)\s?(bn|mn|m|k)\b", re.I)
SHORT_SCALE = {"bn": "billion", "mn": "million", "m": "million", "k": "thousand"}
# Spellings of one word that sound the same (V-04). Same-sounding different words (Knight / night) are the
# channel's business: they go under `accept:` in profile/pronunciation.yaml.
VARIANTS = {"laisser": "laissez", "per cent": "percent", "okay": "ok", "programme": "program", "licence": "license",
            "practise": "practice", "grey": "gray", "towards": "toward", "whilst": "while", "amongst": "among"}


def tokens(text, accept=None) -> list[str]:
    """Words for comparing what was meant with what was heard: the same rules on both sides. Case and
    punctuation are ignored, every figure becomes the words it is said with (V-03), and spelling variants
    of one word count as the same word (V-04)."""
    t = SHORT_AMOUNT.sub(lambda m: f"{m.group(1)} {SHORT_SCALE[m.group(2).lower()]}", text)
    t = " " + british(spoken(t)).lower() + " "
    t = number_words(t)                              # reads "1,800" as one thousand eight hundred
    t = " " + " ".join(re.sub(r"[^\w\s']", " ", t).split()) + " "
    for a, b in VARIANTS.items():
        t = t.replace(f" {a} ", f" {b} ")
    for pair in accept or []:
        heard = " ".join(re.sub(r"[^\w\s']", " ", str(pair["heard"]).lower()).split())
        means = " ".join(re.sub(r"[^\w\s']", " ", str(pair["means"]).lower()).split())
        t = t.replace(f" {heard} ", f" {means} ")
    return [w.strip("'") for w in t.split() if w.strip("'")]
