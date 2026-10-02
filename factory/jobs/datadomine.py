"""DataDomine channel job (Rev 5). Phase 1: Intake, Ingest, Script, Spin-offs."""
from ..runner.core import Job
from ..stages import ingest, intake, script, spinoffs
from ..stages.context import Context

STAGES = {"ingest": ingest, "script": script, "spinoffs": spinoffs}


class DataDomineJob(Job):
    kind = "light"
    name = "DataDomine"

    def pieces(self):
        ctx = Context(self.run_id)
        order = ["intake", "ingest", "script", "spinoffs"]
        first = order.index(self.info.get("from") or "intake")   # --from=<stage> skips earlier stages
        lists = {"intake": [f"intake-{p}" for p in intake.PIECES],
                 "ingest": [f"ingest-{p}" for p in ingest.pieces(ctx)],
                 "script": [f"script-{p}" for p in script.pieces(ctx)],
                 "spinoffs": [f"spinoffs-{p}" for p in spinoffs.pieces(ctx, self.info["channel"])]}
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
