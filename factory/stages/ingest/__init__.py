"""Stage 1: Ingest (Rev 5 §7.2). One batch on gemma4:26b, then Python checks.

skeleton -> claims-NN (one per section) -> consistency -> links -> image-<file> (vision, last) -> checks -> report -> inventory -> save

`inventory` (Rev 8) is Python alone: the headings, figures, numbers, quotations and framework signals the scene planner reads first.

`links` (Rev 6.1 I-05) carries no article, so it sits after the last request that does: the model reads
the article once and never has to read it again.
"""
import json
from pathlib import Path

from ... import ollama
from . import checks, inventory, model_steps, report
from .checks import image_by_rule
from .common import sections

MODEL_PIECES = ("skeleton", "claims-", "consistency", "links", "image-")


def pieces(ctx) -> list[str]:
    """The piece list grows once Intake has produced the article (sections) and intake.json (images)."""
    ep = Path(ctx["episode_dir"]) if ctx.get("episode_dir") else None
    secs = sections(ep) if ep and (ep / "source" / "article.md").is_file() else []
    imgs = []
    if ep and (ep / "intake.json").is_file():
        imgs = [i["file"] for i in json.loads((ep / "intake.json").read_text())["images"] if not image_by_rule(i)]
    return (["skeleton"] + [f"claims-{s['n']:02d}" for s in secs] + ["consistency", "links"]
            + [f"image-{f}" for f in imgs] + ["checks", "report", "inventory", "save"])


def kind_for(step) -> str:
    if step.startswith(MODEL_PIECES):
        return "model-loaded" if ollama.is_loaded() else "model"
    return "light"


def run_piece(step, job, ctx, log):
    if step == "skeleton":
        model_steps.skeleton(job, ctx, log)
    elif step.startswith("claims-"):
        model_steps.claims(job, ctx, log, int(step.split("-", 1)[1]))
    elif step == "consistency":
        model_steps.consistency(job, ctx, log)
    elif step == "links":
        model_steps.links(job, ctx, log)
    elif step.startswith("image-"):
        model_steps.image(job, ctx, log, step.split("-", 1)[1])
    elif step == "checks":
        checks.run(job, ctx, log)
    elif step == "report":
        report.report(job, ctx, log)
    elif step == "inventory":
        inventory.run(job, ctx, log)
    elif step == "save":
        report.save(job, ctx, log)
    else:
        raise ValueError(f"Unknown Ingest step {step}")
