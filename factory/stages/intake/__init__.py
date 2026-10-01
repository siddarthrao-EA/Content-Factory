"""Stage 0 — Intake (Rev 5 §7.1). No model; every piece is a save point.

check -> episode -> convert -> sources -> images -> receipt -> save
"""
from . import check, convert, episode, images, receipt, save, sources

PIECES = ["check", "episode", "convert", "sources", "images", "receipt", "save"]
_STEPS = {"check": check, "episode": episode, "convert": convert, "sources": sources,
          "images": images, "receipt": receipt, "save": save}


def run_piece(step, job, ctx, log):
    _STEPS[step].run(job, ctx, log)
