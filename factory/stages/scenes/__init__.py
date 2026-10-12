"""Stage 2: Scenes (Rev 8 D27: visual first; the Script stage of Rev 5 §7.3 rebuilt). Runs straight after Ingest, from the Ingest file
and its inventory only.

plan -> assign-NN (facts to scenes, in chunks) -> scene-NN (one per planned scene) -> editor -> apply -> report -> save [-> approve]

The plan reads the inventory first (headings, figures, numbers, quotations, framework signals): one scene per heading with text, every
figure of the article assigned to a scene, a hero figure, the shape of each scene's argument. Each scene's narration is written to its
visuals. `approve` is a stop for the scene list (`scenes: approve: true` in channel.yaml): the run ends there with the list saved to Git,
and `factory resume <RUN_ID>` goes on. Off by default.
"""
from ... import ollama
from . import report, steps
from .common import settings

MODEL_PIECES = ("plan", "assign-", "scene-", "editor")


def pieces(ctx, channel="datadomine") -> list[str]:
    plan = ctx.get("script_plan")
    chunks = [f"assign-{i:02d}" for i in range(1, len(ctx.get("script_chunks") or []) + 1)] if plan else []
    secs = [f"scene-{i:02d}" for i in range(1, len(plan["sections"]) + 1)] if plan else []
    gate = ["approve"] if settings(channel).get("approve") else []
    return ["plan"] + chunks + secs + ["editor", "apply", "report", "save", *gate]


def kind_for(step) -> str:
    if step.startswith(MODEL_PIECES):
        return "model-loaded" if ollama.is_loaded() else "model"
    return "light"


def run_piece(step, job, ctx, log):
    if step == "plan":
        steps.plan(job, ctx, log)
    elif step.startswith("assign-"):
        steps.assign(job, ctx, log, int(step.split("-", 1)[1]))
    elif step.startswith("scene-"):
        steps.scene(job, ctx, log, int(step.split("-", 1)[1]))
    elif step == "editor":
        steps.editor(job, ctx, log)
    elif step == "apply":
        steps.apply(job, ctx, log)
    elif step == "report":
        report.report(job, ctx, log)
    elif step == "save":
        report.save(job, ctx, log)
    elif step == "approve":
        steps.approve(job, ctx, log)
    else:
        raise ValueError(f"Unknown Scenes step {step}")
