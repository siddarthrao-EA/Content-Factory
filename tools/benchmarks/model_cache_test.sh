#!/bin/bash
cd ~/factory/handoff/pilot-test
python3 - << 'PY'
import json
article = open("article.txt", encoding="utf-8").read()
base = "ARTICLE:\n" + article + "\n\nTASK:\n"
tasks = ["List the section headings only.", "State the article's thesis in one sentence."]
for i, task in enumerate(tasks, 1):
    req = {"model": "gemma4:26b", "prompt": base + task, "stream": False, "think": False,
           "keep_alive": "10m",
           "options": {"num_ctx": 16384, "num_gpu": 0, "temperature": 0.2, "num_predict": 80}}
    json.dump(req, open(f"req{i}.json", "w"))
PY
for i in 1 2; do
  echo "request $i started $(date +%T)"
  curl -s http://localhost:11434/api/generate -d @req$i.json > resp$i.json
  python3 -c "import json; r=json.load(open('resp$i.json')); print(r['error'] if 'error' in r else 'prompt_tokens %d, reading %.1f s, total %.1f s' % (r['prompt_eval_count'], r['prompt_eval_duration']/1e9, r['total_duration']/1e9))"
done
curl -s http://localhost:11434/api/generate -d '{"model":"gemma4:26b","keep_alive":0}' > /dev/null
echo "model unloaded $(date +%T)"
