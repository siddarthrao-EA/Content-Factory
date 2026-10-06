"""Shared test set-up: a throwaway copy of the DataDomine channel with the pilot episode, a scripted
stand-in for the language model, and a job object. Nothing here touches the real repos or ~/factory.

The pilot data is read from the DataDomine repo beside this one (or FACTORY_TEST_CHANNEL=<path>).
Run a test from the repo root:  PYTHONPATH=. python3 tests/<file>.py
"""
import json
import logging
import os
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = Path(os.environ.get("FACTORY_TEST_CHANNEL", HERE.parent.parent / "DataDomine"))
EPISODE = "ep01-autonomous-enterprise"

_tmp = Path(tempfile.mkdtemp(prefix="factory-test-"))
os.environ["FACTORY_HOME"] = str(_tmp / "factory")
os.environ["FACTORY_REPOS"] = str(_tmp / "repos")


def world():
    """Copy the channel files and the pilot episode into the throwaway place. Returns the episode folder."""
    if not (SOURCE / "channel.yaml").is_file():
        sys.exit(f"Tests need the DataDomine repo at {SOURCE} (or set FACTORY_TEST_CHANNEL).")
    repo = _tmp / "repos" / "DataDomine"
    if repo.exists():
        shutil.rmtree(repo)
    repo.mkdir(parents=True)
    for name in ("channel.yaml", "profile", "templates", "theme"):
        src = SOURCE / name
        (shutil.copytree if src.is_dir() else shutil.copy)(src, repo / name)
    shutil.copytree(SOURCE / "episodes" / EPISODE, repo / "episodes" / EPISODE)
    theme = repo / "theme" / "cab-article.html"
    if not theme.is_file():
        theme.write_text('<html><head><title>x</title>\n  <meta name="description" content="x">\n</head><body>'
                         '<header class="article-hero" role="banner">old</header><section class="article-cta">cta</section></body></html>')
    return repo / "episodes" / EPISODE


class Job:
    def __init__(self, run_id="test-run", **info):
        self.run_id = run_id
        self.info = {"channel": "datadomine", "source": "ep01", **info}


def context(ep, run_id="test-run"):
    from factory.runner import state
    from factory.stages.context import Context
    shutil.rmtree(state.run_dir(run_id), ignore_errors=True)
    ctx = Context(run_id)
    ctx["episode_dir"] = str(ep)
    ctx["episode_id"] = "dd-ep01"
    return ctx


log = logging.getLogger("factory-test")
log.addHandler(logging.NullHandler())


class Model:
    """Stands in for ollama.chat. Give it the answers in the order the engine will ask; each answer is a dict,
    or a function of the request text that returns one. Every answer is checked against the schema, as the
    real client does, and every request is kept in `asked`."""

    def __init__(self, answers):
        from factory import ollama
        self.answers, self.asked, self.ollama = list(answers), [], ollama
        self._real = (ollama.chat, ollama.unload, ollama.is_loaded)
        ollama.chat, ollama.unload, ollama.is_loaded = self.chat, lambda *a, **k: None, lambda *a, **k: True

    def chat(self, messages, schema, keep_alive=None, num_predict=4096):
        text = messages[-1]["content"]
        self.asked.append(text)
        if not self.answers:
            raise AssertionError("The engine asked the model more often than the test expected:\n" + text[-600:])
        a = self.answers.pop(0)
        a = a(text) if callable(a) else a
        a = json.loads(json.dumps(a))
        stats = {"seconds": 1.0, "prompt_tokens": 100, "answer_tokens": 50, "done_reason": "stop"}
        problems = self.ollama.validate(a, schema)
        if problems:
            raise self.ollama.ModelError("the answer didn't match the structure: " + "; ".join(problems[:5]), stats)
        return a, stats

    def done(self):
        self.ollama.chat, self.ollama.unload, self.ollama.is_loaded = self._real
        assert not self.answers, f"{len(self.answers)} scripted answers were never asked for"


def eq(a, b):
    assert a == b, f"\n got: {a!r}\nwant: {b!r}"


def has(text, *parts):
    for p in parts:
        assert p in text, f"missing {p!r} in:\n{text[:1500]}"


def hasnt(text, *parts):
    for p in parts:
        assert p not in text, f"unexpected {p!r} in:\n{text[:1500]}"
