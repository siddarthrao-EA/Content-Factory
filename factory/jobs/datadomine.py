"""DataDomine channel job (Rev 8): Intake, Ingest, Scenes, Metadata, Voice (guide track), Storyboard, Visuals, Assembly.

Spin-offs (blog and posts) are no longer part of this pipeline (Rev 8 D26). Pipelines are registered in factory/jobs/__init__.py
and share one runner and one lock, so a second pipeline never runs at the same time as this one (D31)."""
from ..runner.core import Job
from ..stages import assembly, ingest, intake, metadata, scenes, storyboard, visuals, voice
from ..stages.context import Context

STAGES = {"ingest": ingest, "scenes": scenes, "metadata": metadata, "voice": voice, "storyboard": storyboard, "visuals": visuals,
          "assembly": assembly}
ORDER = ["intake", "ingest", "scenes", "metadata", "voice", "storyboard", "visuals", "assembly"]
ALIASES = {"script": "scenes"}                  # the old name of the stage still works with --from=


def stage_name(name):
    return ALIASES.get(name, name)


class DataDomineJob(Job):
    kind = "light"
    name = "DataDomine"

    def pieces(self):
        ctx = Context(self.run_id)
        first = ORDER.index(stage_name(self.info.get("from") or "intake"))        # --from=<stage> skips earlier stages
        ch = self.info["channel"]
        lists = {"intake": [f"intake-{p}" for p in intake.PIECES],
                 "ingest": [f"ingest-{p}" for p in ingest.pieces(ctx)],
                 "scenes": [f"scenes-{p}" for p in scenes.pieces(ctx)],
                 "metadata": [f"metadata-{p}" for p in metadata.pieces(ctx, ch)],
                 "voice": [f"voice-{p}" for p in voice.pieces(ctx, ch)],
                 "storyboard": [f"storyboard-{p}" for p in storyboard.pieces(ctx)],
                 "visuals": [f"visuals-{p}" for p in visuals.pieces(ctx)],
                 "assembly": [f"assembly-{p}" for p in assembly.pieces(ctx)]}
        return [p for stage in ORDER[first:] for p in lists[stage]]

    def kind_for(self, piece):
        stage, step = piece.split("-", 1)
        return STAGES[stage].kind_for(step) if stage in STAGES else "light"

    def run_piece(self, piece, log):
        ctx = Context(self.run_id)
        stage, step = piece.split("-", 1)
        if stage == "intake":
            intake.run_piece(step, self, ctx, log)
        else:
            STAGES[stage].run_piece(step, self, ctx, log)
        ctx.save()

    def summary(self):
        return Context(self.run_id).get("summary")
