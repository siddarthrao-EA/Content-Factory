"""Stage 7: Assembly (Rev 5 §10, pilot scope): rough cut, captions, and the Resolve package.

plan -> captions -> roughcut -> prores-BNNN (one per clip) -> timeline -> report -> save

FFmpeg joins the clips to the narration (rough cut). Captions come from the script text and the
narration's timings. The Resolve package is one ProRes 422 clip per beat, the narration laid out on
the same timeline, the captions, a reference copy of the rough cut, and a timeline file (timeline.otio) that opens
in Resolve with every beat as its own clip. Not in the pilot: music, the review page, finalize.
"""
from . import steps


def pieces(ctx) -> list[str]:
    return ["plan", "captions", "roughcut"] + [f"prores-{b}" for b in (ctx.get("asm_order") or [])] + ["timeline", "report", "save"]


def kind_for(step) -> str:
    return "render" if step == "roughcut" or step.startswith("prores-") else "light"


def run_piece(step, job, ctx, log):
    if step.startswith("prores-"):
        steps.prores(job, ctx, log, step.split("-", 1)[1])
    else:
        getattr(steps, step)(job, ctx, log)
