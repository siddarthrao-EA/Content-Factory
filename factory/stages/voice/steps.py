"""Voice pieces. Python decides what is said and checks what was heard; the worker makes the sound."""
import difflib
import json
import os
import re
import subprocess
from pathlib import Path

from ... import config
from ...runner.core import StopRun
from ..intake.common import channel_repo, channel_settings, read_yaml
from .spoken import spoken as to_spoken, tokens

VOICE_PYTHON = Path(os.environ.get("FACTORY_VOICE_PYTHON", config.HOME / "voice-env" / "bin" / "python"))
WORKER = Path(__file__).parent / "worker.py"
RATE = 24000

DEFAULTS = {
    "engine": "kokoro", "voice": "bm_fable", "lang": "b", "speed": 0.91,   # 154 wpm measured at 1.0 -> about 140
    "wpm": 140, "pace_tolerance": 0.10,
    "gap_sentence_s": 0.35, "gap_section_s": 1.0, "gap_sponsor_s": 1.5,
    "listen": False, "listen_model": "small.en", "check_min_match": 0.85,
    "loudness_lufs": -16, "true_peak_db": -1.5, "sample_rate": 48000,
    "worker_timeout_s": 3600,
}


def settings(channel) -> dict:
    s = dict(DEFAULTS)
    s.update(channel_settings(channel).get("voice", {}))
    return s


def pronunciation(channel) -> dict:
    p = channel_repo(channel) / "profile" / "pronunciation.yaml"
    data = read_yaml(p) if p.is_file() else {}
    return {"say": data.get("say") or {}, "accept": data.get("accept") or []}


def episode(ctx) -> Path:
    return Path(ctx["episode_dir"])


def media(job, ctx) -> Path:
    d = config.MEDIA_DIR / job.info["channel"] / episode(ctx).name / "voice"
    d.mkdir(parents=True, exist_ok=True)
    return d


def worker(command, job, folder, timeout, log):
    """Run one worker job in the voice environment. A failure is a clean, resumable stop."""
    if not VOICE_PYTHON.exists():
        raise StopRun(f"The voice environment is missing ({VOICE_PYTHON}). Nothing was changed; install it and resume.")
    path = folder / f"job-{command}.json"
    path.write_text(json.dumps(job))
    result = Path(str(path) + ".result.json")
    result.unlink(missing_ok=True)
    try:
        r = subprocess.run([str(VOICE_PYTHON), str(WORKER), command, str(path)], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise StopRun(f"The voice worker ({command}) did not finish within {timeout // 60} minutes. Resume the run to try again.")
    if r.returncode != 0 or not result.exists():
        tail = [l for l in (r.stderr or r.stdout).splitlines() if l.strip()][-3:]
        log.error("Voice worker (%s) failed:\n%s", command, r.stderr[-3000:])
        raise StopRun(f"The voice worker ({command}) stopped with an error: {' | '.join(tail)[:300]}. Details in the run log.")
    out = json.loads(result.read_text())
    path.unlink(missing_ok=True)
    result.unlink(missing_ok=True)
    return out


def spoken(job, ctx, log):
    """Decide the spoken text for every sentence; sentences with nothing to say are skipped."""
    script = json.loads((episode(ctx) / "script.json").read_text())
    say = pronunciation(job.info["channel"])["say"]
    items = []
    for s in script["sentences"]:
        text = to_spoken(s["text"], say)
        if not re.search(r"[A-Za-z0-9]", text):
            continue
        items.append({"id": s["id"], "section": s["section"], "written": s["text"], "spoken": text})
    if not items:
        raise StopRun("The script has no sentence to speak. Nothing was generated.")
    ctx["voice_items"] = items
    ctx["voice_sections"] = sorted({i["section"] for i in items})
    ctx["voice_audio"] = {}
    ctx["voice_sponsor_after"] = script.get("sponsor_after")
    ctx["voice_section_names"] = {str(s["n"]): s["name"] for s in script["sections"]}
    log.info("Spoken text ready: %d sentences in %d sections", len(items), len(ctx["voice_sections"]))


def speak(job, ctx, log):
    """Speak the whole narration in one voice process (the model is loaded once). The worker saves each
    sentence as it goes and skips any sentence whose file already matches its text, voice and speed."""
    st = settings(job.info["channel"])
    folder = media(job, ctx)
    todo = ctx["voice_items"]
    wanted = {f"{i['id']}.wav" for i in todo}
    for old in folder.glob("S*-*.wav"):               # sentences that are no longer in the script
        if old.name not in wanted:
            old.unlink()
            Path(str(old) + ".stamp").unlink(missing_ok=True)
    out = worker("speak", {"lang": st["lang"], "voice": st["voice"], "speed": st["speed"],
                           "items": [{"id": i["id"], "text": i["spoken"], "out": str(folder / f"{i['id']}.wav")} for i in todo]},
                 folder, st["worker_timeout_s"], log)
    ctx["voice_audio"] = out
    kept = sum(1 for v in out.values() if v.get("reused"))
    log.info("Narration spoken: %d sentences (%d already had their file), %.1f s of audio",
             len(todo), kept, sum(v["seconds"] for v in out.values()))


def listen(job, ctx, log):
    """Round trip: the recogniser hears every sentence back; Python compares it with the spoken text."""
    ch = job.info["channel"]
    st = settings(ch)
    accept = pronunciation(ch)["accept"]
    folder = media(job, ctx)
    have = [i for i in ctx["voice_items"] if ctx["voice_audio"].get(i["id"], {}).get("seconds")]
    out = worker("listen", {"model": st["listen_model"], "items": [{"id": i["id"], "wav": str(folder / f"{i['id']}.wav")} for i in have]},
                 folder, st["worker_timeout_s"], log)
    checks = {}
    for i in have:
        got = out[i["id"]]
        want, heard = tokens(i["spoken"]), tokens(got["heard"], accept)
        sm = difflib.SequenceMatcher(None, want, heard, autojunk=False)
        diffs = [f"\"{' '.join(want[a:b]) or '(nothing)'}\" heard as \"{' '.join(heard[c:d]) or '(nothing)'}\""
                 for op, a, b, c, d in sm.get_opcodes() if op != "equal"]
        checks[i["id"]] = {"heard": got["heard"], "words": got["words"], "match": round(sm.ratio(), 3), "diffs": diffs}
    ctx["voice_checks"] = checks
    low = sum(1 for c in checks.values() if c["match"] < st["check_min_match"])
    log.info("Listened to %d sentences: %d below the %.0f%% match line", len(have), low, st["check_min_match"] * 100)


def _loudnorm(src, dst, st, log):
    """Two passes: measure, then apply evenly (no pumping). Length is unchanged, so timings hold."""
    base = f"loudnorm=I={st['loudness_lufs']}:TP={st['true_peak_db']}:LRA=11"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(src), "-af", base + ":print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True, timeout=1800)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    af, two_pass = base, False
    if r.returncode == 0 and m:
        v = json.loads(m.group(0))
        if all(k in v for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")) and "inf" not in str(v["input_i"]):
            af = (f"{base}:measured_I={v['input_i']}:measured_TP={v['input_tp']}:measured_LRA={v['input_lra']}:"
                  f"measured_thresh={v['input_thresh']}:offset={v['target_offset']}:linear=true")
            two_pass = True
    r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-af", af,
                        "-ar", str(st["sample_rate"]), "-ac", "1", "-c:a", "pcm_s24le", str(dst)],
                       capture_output=True, text=True, timeout=1800)
    if r.returncode != 0:
        raise StopRun(f"FFmpeg could not level the narration: {(r.stderr.strip().splitlines() or ['no message'])[-1][:200]}")
    log.info("Narration levelled to %s LUFS (%s)", st["loudness_lufs"], "two passes" if two_pass else "one pass")
    return two_pass


def join(job, ctx, log):
    st = settings(job.info["channel"])
    folder = media(job, ctx)
    have = [i for i in ctx["voice_items"] if ctx["voice_audio"].get(i["id"], {}).get("seconds")]
    sponsor_after = ctx.get("voice_sponsor_after")
    items = []
    for k, i in enumerate(have):
        nxt = have[k + 1] if k + 1 < len(have) else None
        if nxt is None:
            gap = 0.0
        elif nxt["section"] != i["section"]:
            gap = st["gap_sponsor_s"] if i["section"] == sponsor_after else st["gap_section_s"]
        else:
            gap = st["gap_sentence_s"]
        items.append({"id": i["id"], "wav": str(folder / f"{i['id']}.wav"), "gap_after": gap})
    raw = folder / "narration-24k.wav"
    out = worker("join", {"out": str(raw), "rate": RATE, "items": items}, folder, st["worker_timeout_s"], log)
    final = folder / "narration.wav"
    two_pass = _loudnorm(raw, final, st, log)
    raw.unlink(missing_ok=True)
    sponsor_at = None
    last = [i for i in have if i["section"] == sponsor_after]
    if last:
        sponsor_at = out["starts"][last[-1]["id"]][1]
    ctx["voice_join"] = {"seconds": out["seconds"], "starts": out["starts"], "file": str(final),
                         "sponsor_at": sponsor_at, "two_pass": two_pass}
    log.info("Narration joined: %.1f s -> %s", out["seconds"], final)
