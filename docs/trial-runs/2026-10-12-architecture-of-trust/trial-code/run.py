"""Trial run: write the files the stages would write, then run the factory's own Python checks on them."""
import json, os, re, sys
sys.path.insert(0, "/home/user/Content-Factory")
os.environ["FACTORY_REPOS"] = os.path.abspath("repos")
os.environ["FACTORY_HOME"] = os.path.abspath("home")
from factory.stages.script import common as c
from factory.stages.script.steps import _checks_for
from factory.stages.ingest.common import norm
import content as K
import scenes
K.S = scenes.S

st = c.settings("datadomine")
banned = c.banned_from_profile(c.profile_text("datadomine"))
article = norm(open("article.md").read())

facts = [{"id": i, "kind": k, "statement": s, "quote": q, "quote_found": norm(q) in article} for i, k, s, q in K.FACTS]
analysis = [{"id": i, "statement": s, "quote": q, "quote_found": norm(q) in article} for i, s, q in K.ANALYSIS]
F = {f["id"]: f for f in facts}; A = {a["id"]: a for a in analysis}
out = {"ingest": {"quotes_not_found": [x["id"] for x in facts + analysis if not x["quote_found"]], "facts": len(facts), "analysis": len(analysis)}}

sections, sentences, problems_all, flags_all, repairs = [], [], [], [], []
for n, name, chapter, kind, budget, purpose in K.SECTIONS:
    rows = []
    for i, (text, fids, aids, beat, vis) in enumerate(K.S[n], 1):
        fixed, ids = c.clean_narration(text)
        if fixed != text:
            repairs.append((f"S{n:02d}-{i:02d}", text, fixed))
        rows.append({"id": f"S{n:02d}-{i:02d}", "section": n, "text": fixed, "facts": fids, "analysis": aids, "beat": beat,
                     "visual": {"kind": vis[0], "show": vis[1], "what": vis[2]}, "words": c.spoken_words(fixed)})
    allowed_f = {x for r in rows for x in r["facts"]}; allowed_a = {x for r in rows for x in r["analysis"]}
    for r in rows:
        p, f = c.check_sentence(r, F, A, allowed_f, allowed_a, banned, st)
        problems_all += [(r["id"], x) for x in p]; flags_all += [(r["id"], x) for x in f]
        linked = [F[x] for x in r["facts"] if x in F] + [A[x] for x in r["analysis"] if x in A]
        if not c.hint_numbers_ok(r, linked):
            problems_all.append((r["id"], "the visual hint shows a number that is not in the sentence or its facts"))
    w = c.words_of(rows)
    tol = st["section_tolerance"]
    if not (1 - tol) * budget <= w <= (1 + tol) * budget:
        problems_all.append((f"section {n}", f"{w} spoken words; budget {budget} (limit {int((1-tol)*budget)} to {int((1+tol)*budget)})"))
    for x in _checks_for(kind, rows, n, st):
        problems_all.append((f"section {n}", x))
    sections.append({"n": n, "name": name, "chapter": chapter, "kind": kind, "purpose": purpose, "words": budget, "actual_words": w,
                     "facts": sorted(allowed_f), "analysis": sorted(allowed_a)})
    sentences += rows

total = sum(s["actual_words"] for s in sections)
budget_total = sum(s["words"] for s in sections)
plan_problems = []
if len({s["chapter"].lower() for s in sections}) != len(sections): plan_problems.append("duplicate chapter names")
if not st["words"][0] <= total <= st["words"][1]: plan_problems.append(f"total {total} outside {st['words']}")
if not st["words"][0] <= budget_total <= st["words"][1]: plan_problems.append(f"budgets {budget_total} outside {st['words']}")
k = K.PLAN["sponsor_after"]
share = sum(s["actual_words"] for s in sections[:k]) / total
lo, hi = st["sponsor_window"]
if not lo <= share <= hi: plan_problems.append(f"sponsor at {share:.0%}")
known = c.fact_numbers([F[x] for s in sections for x in s["facts"]])
odd = [raw for n_, raw in c.numbers_in(K.PLAN["title"], raw=True) if round(n_, 6) not in known]
if odd: plan_problems.append(f"title numbers not in facts: {odd}")
if len(c.numbers_in(K.PLAN["promise"])) > 1 or " ".join(K.PLAN["promise"].lower().split()) == " ".join(K.PLAN["title"].lower().split()):
    plan_problems.append("promise is not one plain spoken sentence")
for h in K.HOOKS:
    if not re.search(r"\b(1[5-9]|20)\d\d\b", h["event_date"]): plan_problems.append(f"hook {h['id']} has no year")
    for x in h["facts"]:
        if x not in F: plan_problems.append(f"hook {h['id']} uses unknown fact {x}")
longest = max(len(s["chapter"]) for s in sections)

# the share of sentences with a visual, and which families the script asks for
fam = {}
for r in sentences:
    fam[r["visual"]["show"]] = fam.get(r["visual"]["show"], 0) + 1

used_f = {x for r in sentences for x in r["facts"]}; used_a = {x for r in sentences for x in r["analysis"]}
script = {"episode_id": "dd-ep03 (trial)", "title": K.PLAN["title"], "promise": K.PLAN["promise"], "thesis": K.PLAN["thesis"],
          "order_reason": K.PLAN["order_reason"], "hooks": K.HOOKS, "chosen_hook": K.PLAN["chosen_hook"], "why": K.PLAN["why"],
          "sections": sections, "sponsor_after": k, "sentences": sentences, "words": total, "minutes": round(total / st["wpm"], 1)}
json.dump(script, open("script.json", "w"), indent=1)
json.dump({"facts": facts, "analysis": analysis}, open("facts.json", "w"), indent=1)

print("INGEST: facts", len(facts), "analysis", len(analysis), "quotes not found in the essay:", out["ingest"]["quotes_not_found"])
print("facts unused by the script:", sorted(set(F) - used_f), "| analysis unused:", sorted(set(A) - used_a))
print("PLAN problems:", plan_problems or "none", "| longest chapter name:", longest)
print("WORDS: total", total, "budget", budget_total, "->", round(total / st["wpm"], 1), "min at", st["wpm"], "wpm; sponsor after scene", k, f"at {share:.0%}")
for s in sections: print(f"  scene {s['n']:2d} {s['name'][:26]:26s} budget {s['words']:3d} actual {s['actual_words']:3d}")
print("SENTENCE/SECTION PROBLEMS:", len(problems_all))
for p in problems_all: print("  P", p)
print("FLAGS:", len(flags_all))
for p in flags_all: print("  F", p)
print("PYTHON REPAIRS (clean_narration changed the text):", len(repairs))
for r in repairs: print("  R", r)
print("visual families asked for:", fam)
