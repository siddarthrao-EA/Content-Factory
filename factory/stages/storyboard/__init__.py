"""Stage 5: Storyboard (Rev 5 §9.3, §9.4). Runs from script.json, voice.json and the channel's template menu.

menu -> figures -> diagram-N (one per diagram figure) -> beats-NN (one per narrated scene) -> checks -> lists -> clips -> report -> save

The model groups sentences into beats, picks a template from the fixed menu and describes its content.
Python times every beat to the narration, places the cards and tags, checks the whole timeline, writes the lists of what the visuals need
and groups each scene's beats into clips of at most `clip_max_s` seconds (Rev 8). The stage never knows which tool renders a template.
"""
import re

from ... import ollama
from . import steps


def pieces(ctx) -> list[str]:
    secs = ctx.get("sb_sections") or []
    return (["menu", "figures"] + [f"diagram-{k}" for k in (ctx.get("sb_diagrams") or [])] +
            [f"beats-{n:02d}" for n in secs] + ["checks", "lists", "clips", "report", "save"])


def kind_for(step) -> str:
    if re.match(r"^(beats|diagram)-\d+$", step):
        return "model-loaded" if ollama.is_loaded() else "model"
    return "light"


def run_piece(step, job, ctx, log):
    if step.startswith("beats-"):
        steps.beats(job, ctx, log, int(step.split("-")[1]))
    elif step.startswith("diagram-"):
        steps.diagram(job, ctx, log, int(step.split("-")[1]))
    else:
        getattr(steps, step)(job, ctx, log)
