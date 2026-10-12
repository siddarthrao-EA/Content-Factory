"""Voice outputs: voice.json (sentence and word timings for the storyboard) and voice_report.md
(Siddarth: pace, what was changed for speaking, what the recogniser heard). Audio is never in Git."""
import json
from datetime import datetime

from ... import config
from ...textfix import spoken_word_count
from ...gitsave import save as git_save
from ..intake.common import channel_repo, read_yaml, write_yaml
from .steps import episode, pronunciation, settings


def _clock(s):
    return f"{int(s) // 60}:{int(s) % 60:02d}"


def report(job, ctx, log):
    ch = job.info["channel"]
    st = settings(ch)
    ep = episode(ctx)
    items, audio, checks, j = ctx["voice_items"], ctx["voice_audio"], ctx.get("voice_checks", {}), ctx["voice_join"]
    names = ctx.get("voice_section_names", {})
    flags, sentences = [], []
    for i in items:
        a, c = audio.get(i["id"], {}), checks.get(i["id"])
        if not a.get("seconds"):
            flags.append(f"{i['id']}: no audio was made ({a.get('error', 'unknown reason')})")
            continue
        start, end = j["starts"][i["id"]]
        row = {"id": i["id"], "section": i["section"], "written": i["written"], "spoken": i["spoken"],
               "file": f"{i['id']}.wav", "start": start, "end": end, "seconds": a["seconds"]}
        if c:
            row.update({"heard": c["heard"], "match": c["match"],
                        "words": [{"w": w, "start": round(start + s, 3), "end": round(start + e, 3)} for w, s, e in c["words"]]})
            if c["match"] < st["check_min_match"]:
                flags.append(f"{i['id']}: heard differently ({c['match']:.0%} match): " + "; ".join(c["diffs"][:4]))
        sentences.append(row)

    sections, lo, hi = [], st["wpm"] * (1 - st["pace_tolerance"]), st["wpm"] * (1 + st["pace_tolerance"])
    for n in ctx["voice_sections"]:
        rows = [r for r in sentences if r["section"] == n]
        if not rows:
            continue
        secs = sum(r["seconds"] for r in rows)
        words = sum(spoken_word_count(r["spoken"]) for r in rows)        # a figure counts as the words it takes to say (V-01)
        wpm = words / secs * 60 if secs else 0
        sections.append({"n": n, "name": names.get(str(n), ""), "sentences": len(rows), "words": words,
                         "start": rows[0]["start"], "end": rows[-1]["end"], "wpm": round(wpm)})
        if not lo <= wpm <= hi:
            flags.append(f"Section {n} ({names.get(str(n), '')}): pace is {wpm:.0f} words per minute; the target is {st['wpm']} (within {st['pace_tolerance']:.0%})")
    spoken_secs = sum(r["seconds"] for r in sentences)
    all_words = sum(spoken_word_count(r["spoken"]) for r in sentences)
    overall = all_words / spoken_secs * 60 if spoken_secs else 0
    if not j.get("two_pass"):
        flags.append("Loudness was levelled in one pass, not two (the measuring pass gave no reading).")
    if st["engine"] == "kokoro":
        flags.append(f"Guide track ({st['voice']}): this narration sets the clip timings and is never published; the real narration is recorded in Resolve.")

    created = datetime.now().isoformat(timespec="seconds")
    rel_media = (config.MEDIA_DIR / ch / ep.name / "voice").relative_to(config.FACTORY_HOME.parent).as_posix()
    data = {"episode_id": ctx["episode_id"], "run_id": job.run_id, "created": created,
            "voice": {k: st[k] for k in ("engine", "voice", "lang", "speed", "listen_model")},
            "narration": {"file": "narration.wav", "folder": rel_media, "seconds": j["seconds"], "sample_rate": st["sample_rate"],
                          "loudness_lufs": st["loudness_lufs"], "sponsor_at": j["sponsor_at"]},
            "sections": sections, "sentences": sentences, "flags": flags}
    (ep / "voice.json").write_text(json.dumps(data, indent=2, ensure_ascii=False))

    changed = [r for r in sentences if " ".join(r["written"].split()) != r["spoken"]]
    md = [f"# Voice: {ctx['episode_id']}", "",
          f"- **Narration:** {_clock(j['seconds'])} ({j['seconds']:.0f} s), {len(sentences)} sentences, {all_words:,} spoken words",
          f"- **Voice:** {st['voice']} ({st['engine']}), speed {st['speed']}",
          f"- **Pace:** {overall:.0f} words per minute while speaking (target {st['wpm']})",
          f"- **Sponsor slot at:** {_clock(j['sponsor_at']) if j['sponsor_at'] is not None else 'none'}",
          f"- **File:** `{rel_media}/narration.wav` on the HP ({st['sample_rate'] // 1000} kHz, {st['loudness_lufs']} LUFS); sentence files beside it",
          "", f"## Flags ({len(flags)})", ""]
    md += [f"- {x}" for x in flags] or ["- None"]
    md += ["", "## Sections", "", "| # | Section | Starts | Ends | Sentences | Words | Pace |", "|---|---|---|---|---|---|---|"]
    md += [f"| {s['n']} | {s['name']} | {_clock(s['start'])} | {_clock(s['end'])} | {s['sentences']} | {s['words']} | {s['wpm']} |" for s in sections]
    md += ["", f"## Written and spoken ({len(changed)} sentences changed for speaking)", ""]
    for r in changed:
        md += [f"**{r['id']}**  ", f"written: {r['written']}  ", f"spoken: {r['spoken']}", ""]
    low = [r for r in sentences if r.get("match") is not None and r["match"] < 1]
    md += [f"## What the recogniser heard ({len(low)} sentences not word for word)", "",
           "A difference here is either the voice saying a word wrongly (add it under `say:` in "
           "`profile/pronunciation.yaml`) or the recogniser mishearing a word that was said correctly "
           "(add it under `accept:`). Listen to the sentence file to tell which.", ""]
    for r in sorted(low, key=lambda r: r["match"]):
        c = checks[r["id"]]
        md += [f"**{r['id']}** ({r['match']:.0%}) at {_clock(r['start'])}: " + "; ".join(c["diffs"][:6]), ""]
    (ep / "voice_report.md").write_text("\n".join(md) + "\n")

    meta = read_yaml(ep / "metadata.yaml")
    meta["stage"] = "voice-done"
    meta["updated"] = created
    write_yaml(ep / "metadata.yaml", meta)
    ctx["voice_counts"] = {"clock": _clock(j["seconds"]), "sentences": len(sentences), "wpm": round(overall), "flags": len(flags)}
    _ = pronunciation   # (kept importable for later stages)


def save(job, ctx, log):
    repo = channel_repo(job.info["channel"])
    ep = episode(ctx)
    head = git_save(repo, ep.relative_to(repo).as_posix(), f"{ctx['episode_id']}: Voice (run {job.run_id})", log)
    c = ctx["voice_counts"]
    ctx["summary"] = (f"{ctx['episode_id']} Voice done: {c['clock']} of narration, {c['sentences']} sentences, "
                      f"{c['wpm']} words per minute, {c['flags']} flags. Review: {ep.name}/voice_report.md "
                      f"(saved to GitHub, {head}); audio in factory/media")
