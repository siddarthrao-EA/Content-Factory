"""Try a smaller model on work the main model has already done, and compare (Rev 8 speed work, 2026-10-13).

    factory-hp modeltest <model> <epNN> <section> [<section> ...]       for example:  modeltest gemma4:e4b ep03 3 6

It asks the smaller model for the claims of the named sections of an episode that is already ingested, exactly as Ingest does (the same prompt,
the same schema, the whole article read first), then sets the answer beside the one the main model gave, which is saved in ingest.json. It writes
~/factory/modeltest-<model>-<epNN>.md and prints the summary. Nothing in the episode or in Git is changed.

Never run it while a run is active (one lock, one run): it refuses.
"""
import json
import re
import sys
import time

from . import config, ollama
from .cli import _episode_folder
from .runner.lock import is_busy
from .stages.ingest import model_steps
from .stages.ingest.common import article_prefix, cut_quote, prompt, sections
from .textfix import numbers_in


def _digits(text):
    return {round(n, 6) for n in numbers_in(text)}


def compare(model, ep, n, saved):
    sec = next(s for s in sections(ep) if s["n"] == n)
    task = prompt("claims", title=sec["title"], scope="")
    msgs = [{"role": "system", "content": prompt("system")}, {"role": "user", "content": article_prefix(ep) + task}]
    config.MODEL = model
    try:
        t = time.time()
        answer, stats = ollama.chat(msgs, model_steps.CLAIMS, num_predict=4096)
        ok, note = True, ""
    except ollama.ModelError as e:
        answer, stats, ok, note = {"claims": []}, e.stats, False, str(e)
    seconds = round(time.time() - t)
    got = answer["claims"]
    facts = [c for c in got if c["type"] == "fact"]
    main_f = [f for f in saved["facts"] if f["section"] == n]
    main_a = [a for a in saved["analysis"] if a["section"] == n]
    found = sum(1 for c in got if cut_quote(sec["text"], c["quote_start"], c["quote_end"]) is not None)
    nums = [f for f in main_f if _digits(f["statement"])]
    kept = [f for f in nums if any(_digits(f["statement"]) <= _digits(c["statement"]) for c in facts)]
    return {"section": n, "title": sec["title"], "ok": ok, "note": note, "seconds": seconds, "answer_tokens": stats.get("answer_tokens"),
            "facts": len(facts), "analysis": len(got) - len(facts), "main_facts": len(main_f), "main_analysis": len(main_a),
            "quotes_found": f"{found}/{len(got)}", "number_facts_kept": f"{len(kept)}/{len(nums)}",
            "main_seconds": None, "claims": got, "main": main_f + main_a}


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 1
    model, epname, picks = argv[0], argv[1], [int(x) for x in argv[2:]]
    if is_busy():
        print("Not run: a factory run is active. Stop it first (factory kill).")
        return 3
    ep = _episode_folder("datadomine", epname)
    if not ep:
        print(f"No episode {epname}.")
        return 2
    saved = json.loads((ep / "ingest.json").read_text())
    main_model = config.MODEL
    ollama.unload(main_model)                       # one model in memory at a time
    rows = []
    try:
        for n in picks:
            print(f"{model}: section {n} ...", flush=True)
            rows.append(compare(model, ep, n, saved))
            r = rows[-1]
            print(f"  {r['seconds']} s, {r['answer_tokens']} tokens, {r['facts']} facts and {r['analysis']} analysis "
                  f"(main model: {r['main_facts']} and {r['main_analysis']}), quotes found {r['quotes_found']}, numbered facts kept {r['number_facts_kept']}"
                  + ("" if r["ok"] else f"  UNUSABLE: {r['note']}"), flush=True)
    finally:
        ollama.unload(model)
        config.MODEL = main_model
    saved_calls = saved.get("model_calls", {})
    out = config.FACTORY_HOME / f"modeltest-{re.sub(r'[^A-Za-z0-9.]+', '-', model)}-{epname}.md"
    lines = [f"# {model} against {main_model} on {epname}", ""]
    for r in rows:
        main_s = sum(a["seconds"] for a in saved_calls.get(f"claims-{r['section']:02d}", {}).get("attempts", [])[-1:]) or None
        lines += [f"## Section {r['section']}: {r['title']}", "",
                  f"- {model}: {r['seconds']} s, {r['answer_tokens']} tokens; {main_model}: {round(main_s) if main_s else '?'} s (its last attempt)",
                  f"- claims: {r['facts']} facts, {r['analysis']} analysis; main: {r['main_facts']} facts, {r['main_analysis']} analysis",
                  f"- quotes found in the article: {r['quotes_found']}; facts with numbers that the small model also states: {r['number_facts_kept']}", "",
                  f"### {model}", ""] + [f"- ({c['type']}) {c['statement']}" for c in r["claims"]] + \
                 ["", f"### {main_model}", ""] + [f"- ({'fact' if x['id'].startswith('F') else 'analysis'}) {x['statement']}" for x in r["main"]] + [""]
    out.write_text("\n".join(lines))
    print(f"Written: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
