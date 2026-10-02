"""Stage 4: Voice (Rev 5 §8; stand-in voice: Kokoro). Runs from script.json only.

spoken -> voice-NN (one per section with something to say) -> listen -> join -> report -> save

The engine never imports the voice libraries. Speaking, listening and joining are done by
worker.py, run with the separate voice environment (~/voice-env), so their memory is released
when each piece ends. Audio lives in factory/media (never in Git); Git gets voice.json and the report.
"""
import re

from . import report, steps


def pieces(ctx) -> list[str]:
    secs = ctx.get("voice_sections") or []
    return ["spoken"] + [f"voice-{n:02d}" for n in secs] + ["listen", "join", "report", "save"]


def kind_for(step) -> str:
    return "voice" if re.match(r"^(voice-\d+|listen|join)$", step) else "light"


def run_piece(step, job, ctx, log):
    if step == "spoken":
        steps.spoken(job, ctx, log)
    elif step.startswith("voice-"):
        steps.speak(job, ctx, log, int(step.split("-")[1]))
    elif step == "listen":
        steps.listen(job, ctx, log)
    elif step == "join":
        steps.join(job, ctx, log)
    elif step == "report":
        report.report(job, ctx, log)
    elif step == "save":
        report.save(job, ctx, log)
    else:
        raise ValueError(f"Unknown Voice step {step}")
