"""Assembly pieces. Everything is counted in whole frames, so picture and sound cannot drift apart."""
import json
import re
import shutil
import subprocess
import textwrap
from datetime import datetime
from pathlib import Path

from ... import config
from ...gitsave import save as git_save
from ...runner.core import StopRun
from ..intake.common import channel_repo, channel_settings, read_yaml, write_yaml
from ..visuals.steps import VISUALS_PYTHON, WORKER

DEFAULTS = {"mac_package_dir": "", "caption_line_chars": 42, "caption_min_s": 1.0, "audio_bitrate": "192k"}


def settings(channel) -> dict:
    s = dict(DEFAULTS)
    s.update(channel_settings(channel).get("assembly", {}))
    return s


def episode(ctx) -> Path:
    return Path(ctx["episode_dir"])


def media(channel, ctx) -> Path:
    return config.MEDIA_DIR / channel / episode(ctx).name


def load(ctx, name):
    return json.loads((episode(ctx) / name).read_text())


def ffmpeg(args, what, timeout=3600):
    r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args], capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise StopRun(f"FFmpeg could not {what}: {(r.stderr.strip().splitlines() or ['no message'])[-1][:250]}")


def plan(job, ctx, log):
    """The edit list: where every clip sits, and how the narration is laid under it."""
    ch = job.info["channel"]
    vis, sb, voice = load(ctx, "visuals.json"), load(ctx, "storyboard.json"), load(ctx, "voice.json")
    fps = vis["video"]["fps"]
    units = sb.get("clips") or sb["timeline"]                  # the clips Visuals drew (Rev 8); an older storyboard has beats only
    kinds = {b["beat"]: b["template"] for b in units}
    vdir, edit, at = media(ch, ctx) / "visuals", [], 0
    lead = sponsor = tail = narr = 0
    split = None                                     # frames of narration before the sponsor card
    for c in vis["clips"]:
        if not (vdir / c["file"]).is_file() or not (vdir / c["master"]).is_file():
            raise StopRun(f"The clip for {c['beat']} is missing from {vdir}. Run Visuals again; nothing was assembled.")
        planned = kinds.get(c["beat"], c["planned"])
        if planned == "brand_intro_outro":
            role = "intro"
            lead += c["frames"]
        elif planned == "sponsor_card":
            role, split = "sponsor", narr
            sponsor += c["frames"]
        elif planned in ("source_card", "end_screen"):
            role = "tail"
            tail += c["frames"]
        else:
            role = "narration"
            narr += c["frames"]
        edit.append({"beat": c["beat"], "template": c["template"], "role": role, "file": c["file"], "master": c["master"],
                     "bg": c["bg"], "frames": c["frames"], "at_frame": at,
                     "title": next((b.get("title", "") for b in units if b["beat"] == c["beat"]), "")})
        at += c["frames"]
    flags = []
    spoken = round(voice["narration"]["seconds"] * fps)
    if abs(narr - spoken) > 3:
        flags.append(f"The clips cover {narr / fps:.2f} s of narration but the narration is {spoken / fps:.2f} s long: "
                     "the storyboard was timed to a different narration. Run Storyboard and Visuals again after Voice.")
    narration = config.MEDIA_DIR / ch / episode(ctx).name / "voice" / "narration.wav"
    if not narration.is_file():
        raise StopRun(f"The narration is missing ({narration}). Run Voice first; nothing was assembled.")
    ctx["asm"] = {"fps": fps, "edit": edit, "frames": at, "lead": lead, "sponsor": sponsor, "tail": tail, "narr": narr,
                  "split": split, "narration": str(narration), "video": vis["video"], "flags": flags}
    ctx["asm_order"] = [e["beat"] for e in edit]
    log.info("Edit list: %d clips, %.1f s (intro %.1f s, narration %.1f s, sponsor card %.1f s, closing cards %.1f s)",
             len(edit), at / fps, lead / fps, narr / fps, sponsor / fps, tail / fps)


def _on_timeline(t, a):
    """Narration time (seconds) -> time in the assembled video."""
    fps = a["fps"]
    shift = a["lead"] + (a["sponsor"] if a["split"] is not None and t * fps >= a["split"] - 0.5 else 0)
    return t + shift / fps


# Words a caption should not end on, and words a new caption may well start with (Rev 6.1 AS-02).
WEAK_END = set("a an the of to in on at by for with from as and or but nor so that which who whose when while if than "
               "is are was were be been its their his her our your this these those not no more most very".split())
GOOD_START = set("and but or so because that which who when while where if although though unless until before after "
                 "since than rather with without by for from into to as".split())


def _key(word):
    return re.sub(r"[^a-z0-9]+", "", word.lower().replace("’", "'"))


def word_times(written, heard, start, end):
    """A start and end time for every written word. Written words are matched to the words the recogniser
    heard (which carry times); where they differ ("€500 million" was heard as "500 million euros"), the
    time is shared out evenly between the nearest matched words on either side."""
    n = len(written)
    times = [None] * n
    hk = [_key(h["w"]) for h in heard]
    if heard:
        import difflib
        sm = difflib.SequenceMatcher(None, [_key(w) for w in written], hk, autojunk=False)
        for i, j, size in sm.get_matching_blocks():
            for k in range(size):
                if _key(written[i + k]):
                    times[i + k] = (heard[j + k]["start"], heard[j + k]["end"])
    i = 0
    while i < n:                                             # fill each run of unmatched words
        if times[i] is not None:
            i += 1
            continue
        j = i
        while j < n and times[j] is None:
            j += 1
        left = times[i - 1][1] if i else start
        right = times[j][0] if j < n else end
        right = max(right, left)
        weights = [max(1, len(w)) for w in written[i:j]]
        at = left
        for k, wgt in enumerate(weights):
            span = (right - left) * wgt / sum(weights)
            times[i + k] = (at, at + span)
            at += span
        i = j
    last = start
    for k, (a, b) in enumerate(times):                        # never backwards, never outside the sentence
        a = min(max(a, last), end)
        b = min(max(b, a), end)
        times[k] = (a, b)
        last = a
    return times


def _break_score(words, i):
    """How good a place the gap after words[i] is to end a caption or a line."""
    w = words[i]
    if w[-1:] in ".?!":
        return 4
    if w[-1:] in ",;:" or w.endswith(")"):
        return 3
    nxt = _key(words[i + 1]) if i + 1 < len(words) else ""
    if _key(w) in WEAK_END or (w[-1:].isdigit() and nxt.isalpha()):
        return -2                                            # "...more than 300 enterprise" / "of the" never end a caption
    return 2 if nxt in GOOD_START else 0


def phrase_cues(words, limit):
    """Split a sentence's words into captions of at most `limit` characters, ending each at a phrase boundary."""
    out, start = [], 0
    while start < len(words):
        end = start
        while end + 1 < len(words) and len(" ".join(words[start:end + 2])) <= limit:
            end += 1
        if end == len(words) - 1:
            out.append((start, end))
            break
        first = start + 1 if end > start else start
        floor = next((i for i in range(start, end + 1) if len(" ".join(words[start:i + 1])) >= limit * 0.4), end)
        rest = len(" ".join(words[start:]))

        def worth(i):
            # A phrase boundary first; between equal boundaries, the split that leaves the two captions most even
            # (when the rest of the sentence fits in one more caption), otherwise the latest.
            a = len(" ".join(words[start:i + 1]))
            even = -abs(a - (rest - a)) / limit if rest - a <= limit else a / limit
            return _break_score(words, i) * 0.5 + even
        best = max(range(max(first - 1, min(floor, end)), end + 1), key=worth)
        # do not leave one orphan word for the next caption
        if len(words) - 1 - best == 1 and best > start and len(" ".join(words[start:])) > limit:
            best -= 1
        out.append((start, best))
        start = best + 1
    return out


def _two_lines(text, width):
    """One or two lines of at most `width` characters: as even as possible, broken at a phrase boundary."""
    if len(text) <= width:
        return [text]
    words = text.split()
    options = []
    for i in range(len(words) - 1):
        a, b = " ".join(words[:i + 1]), " ".join(words[i + 1:])
        if len(a) <= width and len(b) <= width:
            options.append((abs(len(a) - len(b)) - 6 * _break_score(words, i), [a, b]))
    if options:
        return min(options, key=lambda o: o[0])[1]
    return textwrap.wrap(text, width=width)[:2]


def _stamp(t):
    ms = max(0, round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def captions(job, ctx, log):
    """Captions from the script's own words (exact spelling), broken at phrase boundaries and timed from
    the word timings the Voice stage measured (Rev 6.1 AS-02)."""
    st = settings(job.info["channel"])
    a, voice = ctx["asm"], load(ctx, "voice.json")
    width = st["caption_line_chars"]
    limit = width * 2 - 4
    cues = []
    for s in voice["sentences"]:
        text = " ".join(re.sub(r"\[[^\]]*\]", " ", s["written"]).split())
        text = re.sub(r"\s+([.,;:!?])", r"\1", text)
        words = text.split()
        if not words:
            continue
        times = word_times(words, s.get("words") or [], s["start"], s["end"])
        spans = phrase_cues(words, limit)
        for k, (i, j) in enumerate(spans):
            start = s["start"] if k == 0 else times[i][0]
            end = s["end"] if k == len(spans) - 1 else times[spans[k + 1][0]][0]      # held until the next caption of the sentence
            cues.append([start, max(end, start), " ".join(words[i:j + 1])])
    for i, c in enumerate(cues):                              # nothing on screen for under a second, where there is room
        if c[1] - c[0] < st["caption_min_s"]:
            room = cues[i + 1][0] if i + 1 < len(cues) else c[0] + st["caption_min_s"]
            c[1] = max(c[1], min(c[0] + st["caption_min_s"], room))
    lines = []
    for i, (start, end, text) in enumerate(cues, 1):
        lines += [str(i), f"{_stamp(_on_timeline(start, a))} --> {_stamp(_on_timeline(end, a) - 0.04)}", *_two_lines(text, width), ""]
    (episode(ctx) / "captions.srt").write_text("\n".join(lines))
    long = sum(1 for _, _, t in cues if any(len(x) > width for x in _two_lines(t, width)))
    short = sum(1 for c in cues if c[1] - c[0] < st["caption_min_s"] - 0.05)
    ctx["asm_captions"] = {"count": len(cues), "too_long": long, "too_short": short,
                           "first_at": round(_on_timeline(cues[0][0], a), 2) if cues else None}
    log.info("Captions: %d", len(cues))


def roughcut(job, ctx, log):
    """Join the review clips and lay the narration under them: silence over the intro, the sponsor card and the closing cards."""
    ch = job.info["channel"]
    st = settings(ch)
    a = ctx["asm"]
    fps = a["fps"]
    out_dir = media(ch, ctx) / "assembly"
    out_dir.mkdir(parents=True, exist_ok=True)
    listing = out_dir / "clips.txt"
    vdir = media(ch, ctx) / "visuals"
    listing.write_text("".join(f"file '{vdir / e['file']}'\n" for e in a["edit"]))
    cut = a["split"] / fps if a["split"] is not None else None
    parts, graph = [], []

    def silence(frames, name):
        if frames > 0:
            graph.append(f"anullsrc=r=48000:cl=mono,atrim=0:{frames / fps:.6f},asetpts=PTS-STARTPTS[{name}]")
            parts.append(name)

    silence(a["lead"], "s0")
    if cut is None:
        graph.append("[1:a]aresample=48000,asetpts=PTS-STARTPTS[n1]")
        parts.append("n1")
    else:
        graph.append("[1:a]aresample=48000,asplit=2[na][nb]")
        graph.append(f"[na]atrim=0:{cut:.6f},asetpts=PTS-STARTPTS[n1]")
        parts.append("n1")
        silence(a["sponsor"], "s1")
        graph.append(f"[nb]atrim=start={cut:.6f},asetpts=PTS-STARTPTS[n2]")
        parts.append("n2")
    silence(a["tail"], "s2")
    total = a["frames"] / fps
    graph.append("".join(f"[{p}]" for p in parts) + f"concat=n={len(parts)}:v=0:a=1,apad,atrim=0:{total:.6f},asplit=2[mix][wav]")
    cut_file, wav = out_dir / "rough_cut.mp4", out_dir / "narration_timeline.wav"
    ffmpeg(["-f", "concat", "-safe", "0", "-i", str(listing), "-i", a["narration"], "-filter_complex", ";".join(graph),
            "-map", "0:v", "-map", "[mix]", "-c:v", "copy", "-c:a", "aac", "-b:a", st["audio_bitrate"], "-movflags", "+faststart", str(cut_file),
            "-map", "[wav]", "-c:a", "pcm_s24le", "-ar", "48000", str(wav)], "build the rough cut")
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(cut_file)], capture_output=True, text=True)
    got = float(r.stdout.strip() or 0)
    if abs(got - total) > 0.2:
        a["flags"].append(f"The rough cut is {got:.2f} s long; the edit list adds up to {total:.2f} s.")
    ctx["asm_cut"] = {"file": str(cut_file), "wav": str(wav), "seconds": round(got, 2), "mb": round(cut_file.stat().st_size / 1e6, 1)}
    ctx["asm"] = a
    log.info("Rough cut: %.1f s, %.0f MB -> %s", got, cut_file.stat().st_size / 1e6, cut_file)


def package_dir(channel, ctx) -> Path:
    d = media(channel, ctx) / "package"
    (d / "clips").mkdir(parents=True, exist_ok=True)
    return d


def prores(job, ctx, log, beat):
    """The Resolve copy of one clip: ProRes 422 from the lossless master. Reused if the master has not changed."""
    ch = job.info["channel"]
    a = ctx["asm"]
    e = next(x for x in a["edit"] if x["beat"] == beat)
    vdir, pkg = media(ch, ctx) / "visuals", package_dir(ch, ctx)
    master, out, mark = vdir / e["master"], pkg / "clips" / f"{beat}.mov", pkg / "clips" / f".{beat}.stamp"
    stamp = json.loads((vdir / f"{beat}.json").read_text()).get("stamp", "")
    if out.is_file() and mark.is_file() and mark.read_text() == stamp:
        return
    job_path = pkg / f"job-{beat}.json"
    job_path.write_text(json.dumps({"prores": str(out), "master": str(master), "bg": e["bg"], "video": a["video"], "frames": e["frames"]}))
    r = subprocess.run([str(VISUALS_PYTHON), str(WORKER), str(job_path)], capture_output=True, text=True, timeout=3600)
    job_path.unlink(missing_ok=True)
    Path(str(job_path) + ".result.json").unlink(missing_ok=True)
    if r.returncode != 0 or not out.is_file():
        raise StopRun(f"The ProRes copy of {beat} could not be made: {((r.stderr or r.stdout).strip().splitlines() or ['no message'])[-1][:250]}")
    mark.write_text(stamp)


README = """{episode}: Resolve package (made {when})

Tested with DaVinci Resolve 21.1 (free edition). Keep this folder at:
  {mac}
The timeline file points at that place; anywhere else and Resolve will ask you to relink.

1. Make a new project. Before importing anything: File > Project Settings > Master Settings.
   Set Timeline resolution 1920 x 1080 HD, Timeline frame rate {fps}, Playback frame rate {fps}. Save.
   (Resolve locks the frame rate once any media is in the project, so this comes first.)

2. File > Import > Timeline, and choose timeline.otio.
   (In the file window, Cmd+Shift+G lets you paste the folder path.)

3. The "Load OTIO" window shows 1920 x 1080, {fps} frames per second, start timecode 00:00:00:00.
   Leave every option as it is and click Ok.
   V1 now holds {clips} clips, one per beat, in order. A1 holds the narration, already laid out with its
   silences. The timeline starts at 00:00:00:00 (not Resolve's usual 01:00:00:00) and ends at about {length}.

4. Captions: File > Import > Subtitle, and choose captions.srt. It appears in the Media Pool.
   Right-click it there and choose "Insert Selected Subtitles to Timeline Using Timecode".
   Do not drag it onto the timeline: a dragged subtitle starts wherever it is dropped, and the captions
   then sit ahead of the voice by the length of the intro.
   Check: the first caption should begin at about {first_caption}, when the narrator starts. Nothing shows over the intro.

5. reference/rough_cut.mp4 is the same edit as one flat file, to compare against.

Clips are ProRes 422. The narration is a stand-in voice unless voice.json says otherwise.
The sponsor card is a short stand-in; its clip name marks the place for the real slot.
"""


def _clock(seconds):
    return f"{int(seconds) // 3600:02d}:{int(seconds) // 60 % 60:02d}:{int(seconds) % 60:02d}"


def timeline(job, ctx, log):
    """The package's timeline file: every beat as its own clip, in OpenTimelineIO (the one format that
    Resolve 21.1 free imports cleanly; Final Cut XML was tried and dropped, Rev 6.1 §1)."""
    ch = job.info["channel"]
    st = settings(ch)
    a, cut = ctx["asm"], ctx["asm_cut"]
    pkg = package_dir(ch, ctx)
    (pkg / "audio").mkdir(exist_ok=True)
    (pkg / "reference").mkdir(exist_ok=True)
    shutil.copyfile(cut["wav"], pkg / "audio" / "narration.wav")
    shutil.copyfile(cut["file"], pkg / "reference" / "rough_cut.mp4")
    shutil.copyfile(episode(ctx) / "captions.srt", pkg / "captions.srt")
    (pkg / "timeline.fcpxml").unlink(missing_ok=True)          # left over from a package made before the fix round
    mac = (st["mac_package_dir"].rstrip("/") + "/" + ctx["episode_id"]) if st["mac_package_dir"] else ""
    if not mac:
        a["flags"].append("No mac_package_dir in channel.yaml (assembly): the timeline points at the HP's own paths, so Resolve will ask to relink.")
    base = "file://" + (mac or str(pkg))
    try:
        import opentimelineio as otio
    except ImportError:
        raise StopRun("OpenTimelineIO is not installed in the factory environment. Install it "
                      "(~/.venvs/factory/bin/pip install opentimelineio) and resume.")
    fps = a["fps"]
    rt = lambda frames: otio.opentime.RationalTime(frames, fps)
    span = lambda frames: otio.opentime.TimeRange(rt(0), rt(frames))
    tl = otio.schema.Timeline(name=ctx["episode_id"])
    tl.global_start_time = rt(0)
    video = otio.schema.Track(name="V1", kind=otio.schema.TrackKind.Video)
    audio = otio.schema.Track(name="A1", kind=otio.schema.TrackKind.Audio)
    tl.tracks.append(video)
    tl.tracks.append(audio)
    for e in a["edit"]:
        name = f"{e['beat']} {e['template']}" + (f": {e['title']}" if e["template"] == "chapter_card" and e["title"] else "")
        ref = otio.schema.ExternalReference(target_url=f"{base}/clips/{e['beat']}.mov", available_range=span(e["frames"]))
        video.append(otio.schema.Clip(name=name, media_reference=ref, source_range=span(e["frames"])))
    ref = otio.schema.ExternalReference(target_url=f"{base}/audio/narration.wav", available_range=span(a["frames"]))
    audio.append(otio.schema.Clip(name="narration", media_reference=ref, source_range=span(a["frames"])))
    otio.adapters.write_to_file(tl, str(pkg / "timeline.otio"))
    made = ["timeline.otio"]
    first = ctx.get("asm_captions", {}).get("first_at")
    (pkg / "README.txt").write_text(README.format(
        episode=ctx["episode_id"], when=datetime.now().strftime("%Y-%m-%d %H:%M"), mac=mac or "(not set)", fps=fps,
        clips=len(a["edit"]), length=_clock(a["frames"] / fps),
        first_caption=_clock(first) if first is not None else "the end of the intro"))
    size = sum(p.stat().st_size for p in pkg.rglob("*") if p.is_file())
    ctx["asm_pkg"] = {"folder": str(pkg), "mac": mac, "gb": round(size / 1e9, 2), "timelines": made}
    ctx["asm"] = a
    log.info("Package: %.1f GB in %s (%s)", size / 1e9, pkg, ", ".join(made))


def report(job, ctx, log):
    ch = job.info["channel"]
    ep = episode(ctx)
    a, cut, pkg, cap = ctx["asm"], ctx["asm_cut"], ctx["asm_pkg"], ctx["asm_captions"]
    fps = a["fps"]
    flags = list(a["flags"])
    if cap["too_long"]:
        flags.append(f"{cap['too_long']} captions do not fit two lines of the set width.")
    if cap.get("too_short"):
        flags.append(f"{cap['too_short']} captions are on screen for under a second (very short sentences).")
    voice = load(ctx, "voice.json")
    if voice.get("voice", {}).get("engine") == "kokoro":
        flags.append("Stand-in narration: this cut is for review, not for publishing.")
    held = sum(1 for e in a["edit"] if e["template"] == "placeholder_card")
    if held:
        flags.append(f"{held} beats are placeholder cards.")
    rel = lambda p: Path(p).relative_to(config.FACTORY_HOME.parent).as_posix()
    clock = lambda s: f"{int(s) // 60}:{int(s) % 60:02d}"
    created = datetime.now().isoformat(timespec="seconds")
    data = {"episode_id": ctx["episode_id"], "run_id": job.run_id, "created": created, "fps": fps, "frames": a["frames"],
            "seconds": round(a["frames"] / fps, 3), "intro_frames": a["lead"], "sponsor_frames": a["sponsor"], "closing_frames": a["tail"],
            "narration_split_frame": a["split"], "edit": a["edit"], "rough_cut": rel(cut["file"]), "package": rel(pkg["folder"]),
            "package_gb": pkg["gb"], "timelines": pkg["timelines"], "captions": cap["count"], "flags": flags}
    (ep / "assembly.json").write_text(json.dumps(data, indent=2, ensure_ascii=False))
    mac = pkg["mac"] or "~/Movies/Factory/" + ctx["episode_id"]
    md = [f"# Assembly: {ctx['episode_id']}", "",
          f"- **Rough cut:** {clock(a['frames'] / fps)} ({cut['mb']} MB): `{rel(cut['file'])}` on the HP",
          f"- **Made of:** intro {a['lead'] / fps:.1f} s, narration {clock(a['narr'] / fps)}, sponsor card {a['sponsor'] / fps:.1f} s, closing cards {a['tail'] / fps:.1f} s; {len(a['edit'])} clips",
          f"- **Captions:** {cap['count']} (`captions.srt`, in this folder and in the package)",
          f"- **Resolve package:** {pkg['gb']} GB in `{rel(pkg['folder'])}/` on the HP: ProRes 422 clips, narration, captions, {' and '.join(pkg['timelines'])}",
          "", f"## Flags ({len(flags)})", ""]
    md += [f"- {x}" for x in flags] or ["- None"]
    md += ["", "## Watch the rough cut on the Mac", "", "```",
           f"scp hp:{rel(cut['file'])} ~/visual-tests/ && open ~/visual-tests/rough_cut.mp4", "```", "",
           "## Bring the Resolve package to the Mac", "", "```",
           f"mkdir -p \"{mac}\" && rsync -a --progress hp:{rel(pkg['folder'])}/ \"{mac}/\"", "```", "",
           "Then follow `README.txt` in that folder (project settings first, then File > Import > Timeline).", "",
           "When the copy is on the Mac, prove it is identical (this prints nothing when the two match), and only then clean up the HP:", "", "```",
           f"rsync -anci hp:{rel(pkg['folder'])}/ \"{mac}/\"",
           f"ssh hp 'rm -rf ~/{rel(pkg['folder'])} ~/{rel(Path(cut['file']).parent)}'", "```", "",
           "## Edit list", "", "| At | Beat | Template | Length |", "|---|---|---|---|"]
    md += [f"| {clock(e['at_frame'] / fps)} | {e['beat']} | {e['template']} | {e['frames'] / fps:.1f} s |" for e in a["edit"]]
    (ep / "assembly_report.md").write_text("\n".join(md) + "\n")
    meta = read_yaml(ep / "metadata.yaml")
    meta["stage"] = "assembly-done"
    meta["updated"] = created
    write_yaml(ep / "metadata.yaml", meta)
    ctx["asm_summary"] = {"clock": clock(a["frames"] / fps), "gb": pkg["gb"], "flags": len(flags), "captions": cap["count"]}


def save(job, ctx, log):
    repo = channel_repo(job.info["channel"])
    ep = episode(ctx)
    head = git_save(repo, ep.relative_to(repo).as_posix(), f"{ctx['episode_id']}: Assembly (run {job.run_id})", log)
    c = ctx["asm_summary"]
    ctx["summary"] = (f"{ctx['episode_id']} Assembly done: rough cut of {c['clock']}, {c['captions']} captions, Resolve package of {c['gb']} GB, "
                      f"{c['flags']} flags. Review: {ep.name}/assembly_report.md (saved to GitHub, {head}); media in factory/media")
