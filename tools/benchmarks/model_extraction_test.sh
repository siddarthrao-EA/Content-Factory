#!/bin/bash
cd ~/factory/handoff/pilot-test
python3 - << 'PY'
import json
article = open("article.txt", encoding="utf-8").read()
prompt = ("You are extracting the structure of an article. Use only what the article says; never add facts.\n"
"Return JSON with keys: thesis (one sentence), sections (list of {heading, purpose}), "
"claims (list of {claim, evidence, sources}) where sources is the list of reference numbers cited for that claim, or [] if none.\n\n"
"ARTICLE:\n" + article)
req = {"model": "gemma4:26b", "prompt": prompt, "stream": False, "think": False, "format": "json",
       "options": {"num_ctx": 16384, "num_gpu": 0, "temperature": 0.2}}
json.dump(req, open("request.json", "w"))
PY
( while true; do echo "$(date +%T) $(sensors | grep 'Package id 0' | awk '{print $4}') $(free -m | awk '/Mem:/{print "used_MB="$3" avail_MB="$7}')"; sleep 10; done ) > monitor.log &
MON=$!
( sleep 120; ollama ps > ollama_ps.txt ) &
date +%T > started.txt
curl -s http://localhost:11434/api/generate -d @request.json > response.json
kill $MON
date +%T > finished.txt
python3 - << 'PY'
import json
r = json.load(open("response.json"))
if "error" in r:
    print("ERROR:", r["error"]); raise SystemExit
s = lambda ns: ns / 1e9
print("load_s", round(s(r["load_duration"]), 1))
print("prompt_tokens", r["prompt_eval_count"], "prompt_s", round(s(r["prompt_eval_duration"]), 1),
      "prompt_tok_per_s", round(r["prompt_eval_count"] / s(r["prompt_eval_duration"]), 1))
print("output_tokens", r["eval_count"], "output_s", round(s(r["eval_duration"]), 1),
      "output_tok_per_s", round(r["eval_count"] / s(r["eval_duration"]), 1))
print("total_s", round(s(r["total_duration"]), 1))
open("result.json", "w").write(r["response"])
PY
