"""Stage 2 — Script (Rev 5 §7.3; profile v1.1). Runs straight after Ingest, from the Ingest file only.

plan -> section-NN (one per planned section) -> editor -> apply -> report -> save
"""
from ... import ollama
from . import report, steps

MODEL_PIECES = ("plan", "section-", "editor")


def pieces(ctx) -> list[str]:
    plan = ctx.get("script_plan")
    secs = [f"section-{i:02d}" for i in range(1, len(plan["sections"]) + 1)] if plan else []
    return ["plan"] + secs + ["editor", "apply", "report", "save"]


def kind_for(step) -> str:
    if step.startswith(MODEL_PIECES):
        return "model-loaded" if ollama.is_loaded() else "model"
    return "light"


def run_piece(step, job, ctx, log):
    if step == "plan":
        steps.plan(job, ctx, log)
    elif step.startswith("section-"):
        steps.section(job, ctx, log, int(step.split("-", 1)[1]))
    elif step == "editor":
        steps.editor(job, ctx, log)
    elif step == "apply":
        steps.apply(job, ctx, log)
    elif step == "report":
        report.report(job, ctx, log)
    elif step == "save":
        report.save(job, ctx, log)
    else:
        raise ValueError(f"Unknown Script step {step}")
