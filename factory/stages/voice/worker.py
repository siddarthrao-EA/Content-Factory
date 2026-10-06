"""Voice worker. Run ONLY with the voice environment: ~/voice-env/bin/python worker.py <command> <job.json>

Standalone on purpose (no factory imports): the engine starts it, it does one job, writes
<job>.result.json and exits, which frees the voice model's memory.

Commands:
  speak   {"lang","voice","speed","items":[{"id","text","out"}]}            -> {id: {"seconds", "reused"}}
          One process for every sentence: the voice model is loaded once. Each sentence is written as its own
          file with a small stamp beside it (<file>.stamp: text, voice, speed). A sentence whose file and stamp
          already match is not spoken again, so a stopped run picks up where it left off.
  listen  {"model","items":[{"id","wav"}]}                                  -> {id: {"heard","words":[[w,start,end]]}}
  join    {"out","rate","items":[{"id","wav","gap_after"}]}                 -> {"seconds", "starts": {id: [start,end]}}
"""
import json
import subprocess
import sys
import tempfile
import warnings

warnings.filterwarnings("ignore")
RATE = 24000   # Kokoro's output rate


def speak(job):
    import os
    import numpy as np
    import soundfile as sf
    stamp_of = lambda it: json.dumps({"text": it["text"], "voice": job["voice"], "speed": job["speed"], "lang": job["lang"]}, sort_keys=True)
    out, todo = {}, []
    for it in job["items"]:
        mark = it["out"] + ".stamp"
        try:
            if open(mark).read() == stamp_of(it):
                out[it["id"]] = {"seconds": round(sf.info(it["out"]).duration, 3), "reused": True}
                continue
        except (OSError, RuntimeError):
            pass
        todo.append(it)
    if not todo:
        return out
    from kokoro import KPipeline
    pipe = KPipeline(lang_code=job["lang"])
    for it in todo:
        parts = [np.asarray(r.audio) for r in pipe(it["text"], voice=job["voice"], speed=job["speed"])]
        if not parts:
            out[it["id"]] = {"seconds": 0.0, "error": "the voice returned no audio"}
            continue
        audio = np.concatenate(parts)
        tmp = it["out"] + ".part.wav"
        sf.write(tmp, audio, RATE)
        os.replace(tmp, it["out"])                    # never a half-written sentence file
        with open(it["out"] + ".stamp", "w") as f:
            f.write(stamp_of(it))
        out[it["id"]] = {"seconds": round(len(audio) / RATE, 3), "reused": False}
    return out


def listen(job):
    import soundfile as sf
    from faster_whisper import WhisperModel
    model = WhisperModel(job["model"], device="cpu", compute_type="int8")
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        for it in job["items"]:
            # FFmpeg makes the 16 kHz mono the recogniser wants; the sound is passed in memory,
            # so the PyAV library (whose versions disagree with faster-whisper) is never used.
            f16 = f"{tmp}/a.wav"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", it["wav"], "-ar", "16000", "-ac", "1", f16], check=True)
            audio, _ = sf.read(f16, dtype="float32")
            segs, _ = model.transcribe(audio, word_timestamps=True, language="en")
            segs = list(segs)
            out[it["id"]] = {"heard": " ".join(s.text.strip() for s in segs),
                             "words": [[w.word.strip(), round(w.start, 3), round(w.end, 3)] for s in segs for w in (s.words or [])]}
    return out


def join(job):
    import numpy as np
    import soundfile as sf
    chunks, starts, t = [], {}, 0.0
    for it in job["items"]:
        audio, rate = sf.read(it["wav"], dtype="float32")
        if rate != job["rate"]:
            raise SystemExit(f"{it['wav']} is {rate} Hz, expected {job['rate']}")
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        dur = len(audio) / rate
        starts[it["id"]] = [round(t, 3), round(t + dur, 3)]
        gap = np.zeros(int(round(it["gap_after"] * rate)), dtype="float32")
        chunks += [audio, gap]
        t += dur + len(gap) / rate
    sf.write(job["out"], np.concatenate(chunks), job["rate"])
    return {"seconds": round(t, 3), "starts": starts}


if __name__ == "__main__":
    command, path = sys.argv[1], sys.argv[2]
    job = json.load(open(path))
    result = {"speak": speak, "listen": listen, "join": join}[command](job)
    json.dump(result, open(path + ".result.json", "w"))
