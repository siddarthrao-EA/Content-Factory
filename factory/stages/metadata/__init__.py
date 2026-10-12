"""Stage: Metadata (Rev 8 D26: ported from Spin-offs, which left the factory). The YouTube title options, the
description's hook lines, the tags, the chapters and the show-notes sources.

titles -> build -> report -> save

The model writes titles, hook lines and tags. Python builds the chapters from the scenes, checks the links of the
sources and assembles the description. Chapter times are provisional: they follow the script's pace, and the final
times come from Siddarth's own timeline in Resolve.
"""
from ... import ollama
from . import report, steps


def pieces(ctx, channel=None) -> list[str]:
    return ["titles", "build", "report", "save"]


def kind_for(step) -> str:
    return ("model-loaded" if ollama.is_loaded() else "model") if step == "titles" else "light"


def run_piece(step, job, ctx, log):
    if step == "titles":
        steps.titles(job, ctx, log)
    elif step == "build":
        steps.build(job, ctx, log)
    elif step == "report":
        report.report(job, ctx, log)
    elif step == "save":
        report.save(job, ctx, log)
    else:
        raise ValueError(f"Unknown Metadata step {step}")
