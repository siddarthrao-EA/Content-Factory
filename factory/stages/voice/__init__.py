"""Stage 4: Voice (Rev 5 §8; stand-in voice: Kokoro). Runs from script.json only.

spoken -> speak (one voice process for the whole narration) -> [listen] -> join -> report -> save

The narration is a guide track (Rev 8 D30): Siddarth records his own voice in Resolve against the clip timings, and this voice is
never published. So the hear-check (`listen`) is off by default (`voice: listen: true` in channel.yaml turns it on); without it the
captions are timed evenly inside each sentence.

The voice model is loaded once (Rev 6.1 V-06). Every sentence is still saved as its own file as soon as it is
spoken, so a stopped run loses nothing: on a resume, sentences that already have their file are skipped.

The engine never imports the voice libraries. Speaking, listening and joining are done by
worker.py, run with the separate voice environment (~/voice-env), so their memory is released
when each piece ends. Audio lives in factory/media (never in Git); Git gets voice.json and the report.
"""
import re

from . import report, steps


def pieces(ctx, channel="datadomine") -> list[str]:
    listen = ["listen"] if steps.settings(channel).get("listen") else []
    return ["spoken", "speak", *listen, "join", "report", "save"]


def kind_for(step) -> str:
    return "voice" if re.match(r"^(speak|listen|join)$", step) else "light"


def run_piece(step, job, ctx, log):
    if step == "spoken":
        steps.spoken(job, ctx, log)
    elif step == "speak":
        steps.speak(job, ctx, log)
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
