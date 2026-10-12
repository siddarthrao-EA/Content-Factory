"""Prototype of ledger rules R-001 and R-002 as Python checks. Trial only: not part of the engine.

Run from this folder: python3 rules_check.py   (needs ../script.json)
"""
import json
import re
import sys

sys.path.insert(0, "/home/user/Content-Factory")
from factory.stages.script.common import numbers_in  # the engine's own number reader

PRICE_WORDS = re.compile(r"\b(price|priced|pricing|cost|costs|pay|paid|bill|budget|budgets|budgeted|fine|fines)\b", re.I)
TOKEN = re.compile(r"([$€£]?)\s?(\d[\d,]*(?:\.\d+)?)(\s*(?:million|billion|thousand|%|percent))?", re.I)
YEAR = re.compile(r"^(1[5-9]|20)\d\d$")


def r001_unit_follows_claim(claim, numbers_text):
    """R-001. If the claim is about a price or a cost, the numbers shown with it must be money."""
    if not PRICE_WORDS.search(claim):
        return []
    bad = []
    for m in TOKEN.finditer(numbers_text):
        if YEAR.match(m.group(2)) and not m.group(1):
            continue
        if not m.group(1):
            bad.append(m.group(0).strip())
    return [f'the claim is about a price, but "{b}" is not an amount of money' for b in bad]


def r002_number_after_said(steps, sentences):
    """R-002. A number on screen must already have been spoken in this scene, up to and including the step's own sentence.
    Axis ticks and source lines are exempt (marked exempt=True)."""
    order = [s["id"] for s in sentences]
    out = []
    for st in steps:
        if st.get("exempt"):
            continue
        said = {round(n, 6) for s in sentences[: order.index(st["id"]) + 1] for n in numbers_in(s["text"])}
        for n, raw in numbers_in(st["screen"], raw=True):
            if round(n, 6) not in said:
                out.append(f'{st["id"]}: "{raw}" is on screen but has not been said yet')
    return out


if __name__ == "__main__":
    d = json.load(open("../script.json"))
    s1 = [s for s in d["sentences"] if s["section"] == 1]
    promise = d["promise"]
    print("R-001, the title's numbers against the promise:", repr(promise))
    for label, title in [("first title (what was sent)", "66%. 46%. 9%. Why trust in autonomous AI has a price"),
                         ("option A", "$10 billion. $20 billion. Why trust in autonomous AI has a price"),
                         ("option B", "$2.7 billion. $20 billion. Why trust in autonomous AI has a price"),
                         ("option C, scene 1 (no numbers)", "Why trust in an autonomous system carries a price")]:
        r = r001_unit_follows_claim(promise, title)
        print(f"  {label}: {'PASS' if not r else 'FAIL'}", *r, sep="\n    " if r else "")
    # what is on screen at each step of scene 1 (axis ticks and source lines marked exempt)
    common = [("S01-01", "October 2, 2023"), ("S01-01", "Dragged roughly 20 feet"), ("S01-01", "Source: TechCrunch, December 13, 2023", True),
              ("S01-02", "15"), ("S01-02", "9"), ("S01-02", "0 5 10 15 20", True), ("S01-02", "2022"), ("S01-02", "2023"),
              ("S01-04", "October 2, 2023")]
    old = common + [("S01-05", "66%. 46%. 9%.")]
    new = common + [("S01-05", "Why trust in an autonomous system carries a price")]
    for label, spec in [("scene 1 as first sent", old), ("scene 1 with option C", new)]:
        steps = [{"id": a, "screen": b, "exempt": bool(c[0]) if (c := rest) else False} for a, b, *rest in spec]
        r = r002_number_after_said(steps, s1)
        print(f"R-002, {label}: {'PASS' if not r else 'FAIL'}", *r, sep="\n    " if r else "")
