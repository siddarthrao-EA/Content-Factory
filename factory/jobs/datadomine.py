"""DataDomine channel job (Rev 5). Phase 1: Intake, Ingest, Script, Spin-offs, Voice, Storyboard, Visuals, Assembly."""
from ..runner.core import Job
from ..stages import assembly, ingest, intake, script, spinoffs, storyboard, visuals, voice
from ..stages.context import Context

STAGES = {"ingest": ingest, "script": script, "spinoffs": spinoffs, "voice": voice, "storyboard": storyboard, "visuals": visuals, "assembly": assembly}


class DataDomineJob(Job):
    kind = "light"
    name = "DataDomine"

    def pieces(self):
        ctx = Context(self.run_id)
        order = ["intake", "ingest", "script", "spinoffs", "voice", "storyboard", "visuals", "assembly"]
        first = order.index(self.info.get("from") or "intake")   # --from=<stage> skips earlier stages
        lists = {"intake": [f"intake-{p}" for p in intake.PIECES],
                 "ingest": [f"ingest-{p}" for p in ingest.pieces(ctx)],
                 "script": [f"script-{p}" for p in script.pieces(ctx)],
                 "spinoffs": [f"spinoffs-{p}" for p in spinoffs.pieces(ctx, self.info["channel"])],
                 "voice": [f"voice-{p}" for p in voice.pieces(ctx)],
                 "storyboard": [f"storyboard-{p}" for p in storyboard.pieces(ctx)],
                 "visuals": [f"visuals-{p}" for p in visuals.pieces(ctx)],
                 "assembly": [f"assembly-{p}" for p in assembly.pieces(ctx)]}
        return [p for stage in order[first:] for p in lists[stage]]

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
