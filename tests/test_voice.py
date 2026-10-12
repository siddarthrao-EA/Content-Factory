"""Voice: the comparison fixes on the pilot's own flagged sentences, and the one-process narration with a
stand-in for the voice and the recogniser (Kokoro and faster-whisper cannot run in a test). The stand-in
"speaks" a tone whose level encodes the sentence and "hears" it back with the pilot's real mishearings."""
import json
import os
import sys
import tempfile
from pathlib import Path
from helpers import Job, context, eq, has, hasnt, log, world

ep = world()
fake = Path(tempfile.mkdtemp(prefix="fake-voice-"))
(fake / "kokoro.py").write_text('''
import json, os
import numpy as np
BOOK = os.path.join(os.environ["FAKE_VOICE_DIR"], "book.json")
class _R:
    def __init__(self, audio): self.audio = audio
class KPipeline:
    def __init__(self, lang_code): pass
    def __call__(self, text, voice, speed):
        book = json.load(open(BOOK)) if os.path.exists(BOOK) else {"texts": [], "spoken": 0}
        book["texts"].append(text); book["spoken"] += 1
        json.dump(book, open(BOOK, "w"))
        seconds = max(1.0, len(text.split()) * 0.4)
        yield _R(np.full(int(24000 * seconds), len(book["texts"]) / 1000.0, dtype="float32"))
''')
(fake / "faster_whisper.py").write_text('''
import json, os
import numpy as np
BOOK = os.path.join(os.environ["FAKE_VOICE_DIR"], "book.json")
MISHEARD = [("500 million euros", "€500m"), ("15 million euros", "€15m"), ("3 percent", "3%"), ("304 million dollar", "$304 million"),
            ("write-down", "right down"), ("Knight Capital", "Night Capital"), ("A firm", "Affirm"), ("judgement", "judgment"),
            ("Laisser-Faire", "laissez-faire"), ("three hundred", "300")]
class _W:
    def __init__(self, w, a, b): self.word, self.start, self.end = w, a, b
class _S:
    def __init__(self, text, n):
        self.text = text
        ws = text.split()
        self.words = [_W(w, i * n / len(ws), (i + 1) * n / len(ws)) for i, w in enumerate(ws)]
class WhisperModel:
    def __init__(self, *a, **k): pass
    def transcribe(self, audio, **k):
        text = json.load(open(BOOK))["texts"][int(round(float(np.median(audio)) * 1000)) - 1]
        for a, b in MISHEARD:
            text = text.replace(a, b)
        return [_S(text, len(audio) / 16000)], None
''')
os.environ.update(FAKE_VOICE_DIR=str(fake), PYTHONPATH=str(fake), FACTORY_VOICE_PYTHON=sys.executable)

from factory.stages import voice as stage
from factory.stages.voice import report, steps
from factory.stages.voice.spoken import tokens

# ---- the pilot's flagged sentences, as the recogniser really wrote them
pilot = {r["id"]: r for r in json.loads((ep / "voice.json").read_text())["sentences"]}
accept = steps.pronunciation("datadomine")["accept"]
def same(sid):
    r = pilot[sid]
    return tokens(r["spoken"]) == tokens(r["heard"], accept), tokens(r["spoken"]), tokens(r["heard"], accept)
ok, want, heard = same("S06-10"); assert ok, (want, heard)                 # V-02: "€500m" is 500 million euros
ok, want, heard = same("S07-08"); assert ok, (want, heard)                 # V-03 and the accept list: "$304 million ... right down"
ok, want, heard = same("S02-13"); assert ok, (want, heard)                 # V-04: judgement / judgment
ok, want, heard = same("S06-03"); assert ok, (want, heard)                 # V-04: laisser / laissez
ok, want, heard = same("S04-17"); assert ok, (want, heard)                 # accept list: a firm / affirm
ok, want, heard = same("S08-01"); assert ok, (want, heard)                 # accept list: Knight / night
eq(tokens("It rose to 304, then 1,800 in 2021."), "it rose to three hundred and four then one thousand eight hundred in twenty twenty one".split())
eq(tokens("three hundred and four"), tokens("304"))
assert not same("S04-10")[0] and not same("S08-10")[0]                      # "Nyssian" and "era" stay flagged: for Siddarth's ear (V-07)

# ---- the stage, end to end with the stand-in
job, ctx = Job(), context(ep)
eq(stage.pieces(ctx), ["spoken", "speak", "join", "report", "save"]); eq(stage.kind_for("speak"), "voice")     # Rev 8 D30: a guide track, no hear-check
_orig = steps.settings
steps.settings = lambda ch: {**_orig(ch), "listen": True}
eq(stage.pieces(ctx), ["spoken", "speak", "listen", "join", "report", "save"])                            # the hear-check can be switched on
steps.settings = _orig
script = json.loads((ep / "script.json").read_text())
script["sentences"] = [s for s in script["sentences"] if s["id"] in ("S01-01", "S04-17", "S06-10", "S07-08", "S08-01", "S05-01")]
(ep / "script.json").write_text(json.dumps(script))
steps.spoken(job, ctx, log)
eq(len(ctx["voice_items"]), 5)                                              # "[SPONSOR SLOT]" has nothing to say
steps.speak(job, ctx, log)
folder = steps.media(job, ctx)
book = lambda: json.load(open(fake / "book.json"))
eq(book()["spoken"], 5); eq(len(list(folder.glob("S*.wav"))), 5); eq(len(list(folder.glob("S*.wav.stamp"))), 5)
# a resume: one file is missing and one sentence was reworded; only those two are spoken again
(folder / "S04-17.wav").unlink()
ctx["voice_items"][0]["spoken"] += " Again."
(folder / "S99-01.wav").write_bytes(b"old")                                 # left over from an earlier script
steps.speak(job, ctx, log)
eq(book()["spoken"], 7); eq(sum(1 for v in ctx["voice_audio"].values() if v["reused"]), 3)
assert not (folder / "S99-01.wav").exists()
steps.listen(job, ctx, log)
c = ctx["voice_checks"]
eq(c["S06-10"]["match"], 1.0); eq(c["S07-08"]["match"], 1.0); eq(c["S08-01"]["match"], 1.0); eq(c["S04-17"]["match"], 1.0)
steps.join(job, ctx, log)
report.report(job, ctx, log)
v = json.loads((ep / "voice.json").read_text())
md = (ep / "voice_report.md").read_text()
eq(len(v["sentences"]), 5); assert v["sentences"][2]["words"][0]["start"] >= v["sentences"][2]["start"]
hasnt("\n".join(v["flags"]), "heard differently")
has(md, "Guide track")
sec6 = next(s for s in v["sections"] if s["n"] == 6)
eq(sec6["words"], 20)                                                       # V-01: "500 million euros" is four spoken words, not three
hasnt(md, "—")

# ---- without the hear-check (the default): no words are measured, and the report says it is a guide track
ctx2 = context(ep, "test-run-nolisten")
steps.spoken(job, ctx2, log); steps.speak(job, ctx2, log); steps.join(job, ctx2, log)
report.report(job, ctx2, log)
v2 = json.loads((ep / "voice.json").read_text())
assert all("words" not in s for s in v2["sentences"]) and len(v2["sentences"]) == 5
has("\n".join(v2["flags"]), "never published")
print("voice: all tests pass")
