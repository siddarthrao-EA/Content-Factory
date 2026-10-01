"""DataDomine channel job (Rev 5). Phase 1 adds stages piece by piece; Intake first."""
from ..runner.core import Job
from ..stages import intake
from ..stages.context import Context


class DataDomineJob(Job):
    kind = "light"
    name = "DataDomine"

    def pieces(self):
        return [f"intake-{p}" for p in intake.PIECES]

    def kind_for(self, piece):
        return "light"   # Intake uses no model

    def run_piece(self, piece, log):
        ctx = Context(self.run_id)
        stage, step = piece.split("-", 1)
        if stage == "intake":
            intake.run_piece(step, self, ctx, log)
        ctx.save()

    def summary(self):
        return Context(self.run_id).get("summary")
