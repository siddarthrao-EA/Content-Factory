"""Fixes Python makes itself, so the model is never asked to retry for them (Rev 6.1 §4).

A check the model cannot satisfy wastes hours. Everything here is deterministic: IDs filed in the
right list, British spelling and month-first dates, stray ID marks and stage notes removed, "a"/"an",
number style, and numbers turned into the words that are actually spoken.
"""
import re

# ---------- ids (X-01) ----------

ID = re.compile(r"\b([FA])0*(\d{1,3})\b")


def _ids_in(value):
    """Every fact or analysis id found in a string or list of strings, normalised to F001 / A001."""
    out = []
    for v in value if isinstance(value, list) else [value]:
        for m in ID.finditer(str(v)):
            i = f"{m.group(1)}{int(m.group(2)):03d}"
            if i not in out:
                out.append(i)
    return out


def tidy_ids(item, fact_key="facts", analysis_key="analysis"):
    """Sort an item's ids into the right list by their letter, drop repeats and anything that is not an id.
    Works in place on a dict that has a facts list, an analysis list, or both; returns it."""
    if not isinstance(item, dict):
        return item
    found = _ids_in(item.get(fact_key, []) or []) + _ids_in(item.get(analysis_key, []) or [])
    found = list(dict.fromkeys(found))
    if fact_key in item:
        item[fact_key] = [i for i in found if i[0] == "F"]
    if analysis_key in item:
        item[analysis_key] = [i for i in found if i[0] == "A"]
    return item


def single_fact(value):
    """A slot that must hold one fact id ("fact": "F012"): the first fact id found, else ""."""
    return next((i for i in _ids_in(value) if i[0] == "F"), "")


def tidy_all(obj):
    """Walk any answer and tidy every dict that carries id lists."""
    if isinstance(obj, dict):
        if isinstance(obj.get("facts"), list) or isinstance(obj.get("analysis"), list):
            tidy_ids(obj)
        for v in obj.values():
            tidy_all(v)
    elif isinstance(obj, list):
        for v in obj:
            tidy_all(v)
    return obj


# ---------- id marks and stage notes inside prose (P-01, S-01) ----------

ID_MARK = re.compile(r"\s*[\(\[]\s*(?:[FA]\d{3}\s*[,;.]?\s*)+[\)\]]|\s*(?<![\w-])[FA]\d{3}(?![\w-])[.,;]?")
BRACKET = re.compile(r"\s*\[[^\]]*\]")


def strip_id_marks(text):
    """Remove "(F005)" or "F096. A076." from prose. Returns (clean text, ids that were in it)."""
    ids = _ids_in(text) if ID_MARK.search(text) else []
    clean = ID_MARK.sub("", text)
    clean = re.sub(r"\(\s*\)", "", clean)
    clean = re.sub(r"\s+([.,;:!?])", r"\1", clean)
    clean = re.sub(r"([.!?])\s*[.,;](?=\s|$)", r"\1", clean)
    return " ".join(clean.split()) if "\n" not in clean else re.sub(r"[ \t]+", " ", clean).strip(), ids


def strip_brackets(text, keep=()):
    """Remove square-bracket notes ("[visual: ...]") from narration; `keep` lists marks that stay."""
    held = {}
    for n, k in enumerate(keep):
        held[f"\x00{n}\x00"] = k
        text = text.replace(k, f"\x00{n}\x00")
    text = BRACKET.sub("", text)
    for token, k in held.items():
        text = text.replace(token, k)
    text = re.sub(r"\s+([.,;:!?])", r"\1", text)
    return " ".join(text.split())


# ---------- British spelling and dates (X-02, X-03) ----------

SPELLING = {"color": "colour", "behavior": "behaviour", "labor": "labour", "center": "centre",
            "modeling": "modelling", "judgment": "judgement", "analyze": "analyse", "favor": "favour",
            "honor": "honour", "defense": "defence", "catalog": "catalogue", "traveled": "travelled",
            "modeled": "modelled", "analyzing": "analysing", "analyzed": "analysed", "program": None}
IZE = re.compile(r"\b([A-Za-z]+?)iz(e|es|ed|ing|ation|ations|er|ers)\b")
IZE_OK = {"s", "se", "pr", "caps", "res", "downs", "overs", "outs"}     # size, seize, prize, capsize, resize...
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
DAY_FIRST = re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)? ({MONTHS}),? (\d{{4}})\b")        # "1 August 2012"
ORDINAL_US = re.compile(rf"\b({MONTHS}) (\d{{1,2}})(?:st|nd|rd|th)\b")                     # "August 1st"


def _case(like, word):
    return word.capitalize() if like[:1].isupper() else word


def british(text):
    """Correct the fixed list of American spellings and -ize endings, and put dates in month-first order (October 2, 2025)."""
    for us, uk in SPELLING.items():
        if uk:
            text = re.sub(rf"\b{us}(?=(s|ed|ing|al|ally|able|ful|ite|ites|ing)?\b)", lambda m: _case(m.group(0), uk), text, flags=re.I)
    text = re.sub(r"\b(catalogue)ue", r"\1", text, flags=re.I)
    text = re.sub(r"\b(centr|catalogu)ee(d)\b", r"\1e\2", text, flags=re.I)        # centered -> centred
    text = re.sub(r"\b(centr|catalogu)eing\b", r"\1ing", text, flags=re.I)         # centering -> centring

    def ize(m):
        if m.group(1).lower() in IZE_OK:
            return m.group(0)
        return m.group(1) + "is" + m.group(2)
    text = IZE.sub(ize, text)
    text = DAY_FIRST.sub(lambda m: f"{m.group(2)} {int(m.group(1))}, {m.group(3)}", text)       # dates are month first (D25)
    text = ORDINAL_US.sub(lambda m: f"{m.group(1)} {int(m.group(2))}", text)
    return text


def british_problems(text):
    """What british() would still change (used where Python must not rewrite, only report)."""
    if british(text) == text:
        return []
    changed = [f'"{a}" should be "{b}"' for a, b in zip(text.split(), british(text).split()) if a != b]
    return [(", ".join(changed[:4]) or "American spelling or date order") + " (British spelling, dates month first)"]


def fix_strings(obj, fn, skip=("facts", "analysis", "id", "sentence", "sentences", "template", "kind", "beat", "show",
                               "action", "fact", "chosen_hook", "uses", "zone", "from", "to")):
    """Apply fn to every piece of prose in a model answer, in place. Keys that hold ids or fixed choices are left alone."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in skip:
                continue
            obj[k] = fn(v) if isinstance(v, str) else fix_strings(v, fn, skip)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            obj[i] = fn(v) if isinstance(v, str) else fix_strings(v, fn, skip)
    return obj


# ---------- dates the facts do not give (Rev 6.4) ----------

FULL_DATE = re.compile(rf"\b(On |on )?({MONTHS}) (\d{{1,2}}), (\d{{4}})\b")
MONTH_YEAR = re.compile(rf"\b((?:in|In|since|Since|from|From|by|By|until|Until) )?({MONTHS}) (\d{{4}})\b")


def given_dates(text, support):
    """A day or month the facts do not give is taken out of a date; the year stays. "On January 1, 2021" becomes
    "In 2021" when the facts say only "in 2021". Only a date whose year the facts do give is changed: the
    model cannot be made to know a day the article never states, so Python removes the invention."""
    sup = support.lower()

    def full(m):
        on, month, day, year = m.groups()
        if year not in support:
            return m.group(0)
        if re.search(rf"\b{day}(?:st|nd|rd|th)?\s+{month.lower()}\b|\b{month.lower()}\s+{day}\b", sup):
            return m.group(0)                                        # the facts give this day and month
        lead = ("In " if on[0].isupper() else "in ") if on else ""
        return lead + (f"{month} {year}" if month.lower() in sup else year)

    def month_year(m):
        lead, month, year = m.groups()
        if year not in support or month.lower() in sup:
            return m.group(0)
        return (lead or "") + year

    return MONTH_YEAR.sub(month_year, FULL_DATE.sub(full, text))


# ---------- a / an (P-12) ----------

AN_SOUND_CONSONANT = re.compile(r"^(uni|use|usu|usa|util|euro|eu[a-z]|one\b|once\b|ubiq|uk\b|us\b|u-)", re.I)
A_SOUND_VOWEL = re.compile(r"^(hour|honest|honou?r|heir|sec\b|mri\b|nda\b|llm\b|sla\b|hr\b|fda\b|8\d*\b|11\b|18\b|80\b)", re.I)


def a_an(text):
    """Correct "a approximately" and "an user". Conservative: only clear cases are changed."""
    def fix(m):
        art, gap, nxt = m.group(1), m.group(2), m.group(3)
        vowel = (nxt[0].lower() in "aeiou" and not AN_SOUND_CONSONANT.match(nxt)) or bool(A_SOUND_VOWEL.match(nxt))
        want = "an" if vowel else "a"
        if art.lower() == want:
            return m.group(0)
        return (want.capitalize() if art[0].isupper() else want) + gap + nxt
    return re.sub(r"\b(a|an|A|An)(\s+)([A-Za-z0-9][\w'-]*)", fix, text)


# ---------- number style per destination (P-13) ----------

def percent_style(text, style):
    """style "sign": 95 percent -> 95%.  style "word": 95% -> 95 percent."""
    if style == "sign":
        return re.sub(r"(\d)\s?(?:percent|per cent)\b", r"\1%", text)
    return re.sub(r"(\d)\s?%", r"\1 percent", text)


# ---------- dashes in the author's source entries (X-05) ----------

def source_dashes(text):
    """" — " in a source entry becomes ", " in generated outputs. The article itself is never changed."""
    text = re.sub(r"\s+[—–]\s+|\s+--\s+", ", ", text)
    text = re.sub(r"(?<=[A-Za-z)])—(?=[A-Za-z(])", ", ", text)
    return re.sub(r",\s*,", ",", text)


# ---------- numbers as spoken words (V-01, V-03) ----------

ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
        "sixteen seventeen eighteen nineteen").split()
TENS = "zero ten twenty thirty forty fifty sixty seventy eighty ninety".split()
SCALES = [(10 ** 12, "trillion"), (10 ** 9, "billion"), (10 ** 6, "million"), (1000, "thousand")]


def _below_thousand(n):
    words = []
    if n >= 100:
        words += [ONES[n // 100], "hundred"]
        n %= 100
        if n:
            words.append("and")
    if n >= 20:
        words.append(TENS[n // 10] + (f"-{ONES[n % 10]}" if n % 10 else ""))
    elif n or not words:
        words.append(ONES[n])
    return words


def int_words(n):
    """304 -> three hundred and four (British). Hyphenated tens count as one word, as they are heard."""
    if n == 0:
        return ["zero"]
    words = []
    for size, name in SCALES:
        if n >= size:
            words += _below_thousand(n // size) + [name]
            n %= size
    if n:
        if words and n < 100:
            words.append("and")
        words += _below_thousand(n)
    return words


def year_words(n):
    """1848 -> eighteen forty-eight; 2012 -> twenty twelve; 2005 -> two thousand and five."""
    if 2000 <= n <= 2009:
        return int_words(n)
    hi, lo = divmod(n, 100)
    if lo == 0:
        return _below_thousand(hi) + ["hundred"]
    return _below_thousand(hi) + (["oh"] if lo < 10 else []) + _below_thousand(lo)


NUMBER = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?(?![\w]|\.\d)")


def number_words(text):
    """Replace every figure in spoken text with its words: "2021" -> "twenty twenty-one"."""
    def say(m):
        whole = int(m.group(1).replace(",", ""))
        after = m.string[m.end():m.end() + 12].lower()
        plain_year = "," not in m.group(1) and not m.group(2) and 1100 <= whole <= 2099 and len(m.group(1)) == 4 \
            and not re.match(r"\s*(percent|million|billion|thousand|euros?|dollars?|pounds?)", after)
        words = year_words(whole) if plain_year else int_words(whole)
        if m.group(2):
            words += ["point"] + [ONES[int(d)] for d in m.group(2)]
        return " ".join(words)
    return NUMBER.sub(say, text)


def spoken_word_count(spoken_text):
    """How many words the voice actually says (figures counted as their words)."""
    return len(number_words(spoken_text).split())


# ---------- numbers (shared by the scenes, storyboard and the rules) ----------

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
