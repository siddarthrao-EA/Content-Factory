"""Stage 6: Visuals (Rev 5 §9, as revised 2026-10-05: every template is drawn in Manim).

theme -> render-BNNN (one per beat of the storyboard) -> sheet -> report -> save

The engine never imports Manim. Each beat is rendered by worker.py in the visuals environment
(~/visuals-env), one short process per beat, so memory is released each time and a failed beat cannot
take the run down. Clips live in factory/media (never in Git); Git gets visuals.json, the report and
a contact sheet. A beat whose content has not changed is not rendered again.
"""
from . import steps


def pieces(ctx) -> list[str]:
    return ["theme"] + [f"render-{b}" for b in (ctx.get("vis_order") or [])] + ["sheet", "report", "save"]


def kind_for(step) -> str:
    return "render" if step.startswith("render-") or step == "sheet" else "light"


def run_piece(step, job, ctx, log):
    if step.startswith("render-"):
        steps.render(job, ctx, log, step.split("-", 1)[1])
    else:
        getattr(steps, step)(job, ctx, log)
