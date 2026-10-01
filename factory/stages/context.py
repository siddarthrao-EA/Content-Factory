"""Per-run working notes shared between pieces (saved after every piece, so resume works)."""
import json
import os

from ..runner import state


class Context:
    def __init__(self, run_id):
        self.path = state.run_dir(run_id) / "context.json"
        try:
            self.data = json.loads(self.path.read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            self.data = {}

    def __getitem__(self, k):
        return self.data[k]

    def __setitem__(self, k, v):
        self.data[k] = v

    def get(self, k, default=None):
        return self.data.get(k, default)

    def set_warnings(self, piece, warnings):
        """Warnings are stored per piece, so a re-run piece replaces its own warnings."""
        self.data.setdefault("warnings", {})[piece] = list(warnings)

    def all_warnings(self):
        out = []
        for piece, items in self.data.get("warnings", {}).items():
            out += [{"piece": piece, "text": w} for w in items]
        return out

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=2, ensure_ascii=False))
        os.replace(tmp, self.path)
