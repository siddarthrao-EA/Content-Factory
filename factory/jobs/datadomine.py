"""DataDomine channel job (Rev 5). Phase 1: Intake, then Ingest."""
from ..runner.core import Job
from ..stages import ingest, intake
from ..stages.context import Context


class DataDomineJob(Job):
    kind = "light"
    name = "DataDomine"

    def pieces(self):
        ctx = Context(self.run_id)
        return [f"intake-{p}" for p in intake.PIECES] + [f"ingest-{p}" for p in ingest.pieces(ctx)]

    def kind_for(self, piece):
        stage, step = piece.split("-", 1)
        return ingest.kind_for(step) if stage == "ingest" else "light"

    def run_piece(self, piece, log):
        ctx = Context(self.run_id)
        stage, step = piece.split("-", 1)
        if stage == "intake":
            intake.run_piece(step, self, ctx, log)
        elif stage == "ingest":
            ingest.run_piece(step, self, ctx, log)
        ctx.save()

    def summary(self):
        return Context(self.run_id).get("summary")
