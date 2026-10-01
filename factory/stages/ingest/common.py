"""Shared helpers for Ingest: article sections, the cached prefix, model calls with retries."""
import re
import string
from pathlib import Path

from ... import config, ollama
from ..intake.common import blocks, body_and_rest, clean_md

PROMPTS = Path(__file__).parent / "prompts"
SUPERSCRIPTS = "⁰¹²³⁴⁵⁶⁷⁸⁹"


def prompt(name, **values) -> str:
    """Prompts are plain text files; $placeholders are filled with string.Template."""
    return string.Template((PROMPTS / f"{name}.txt").read_text()).substitute(**values)


def episode(ctx) -> Path:
    return Path(ctx["episode_dir"])


def sections(ep: Path) -> list[dict]:
    """The article's body sections: each heading up to the next one, if it holds any text."""
    md_lines = (ep / "source" / "article.md").read_text().splitlines()
    body = "\n".join(md_lines[:body_and_rest(md_lines)])
    out, cur = [], None
    for b in blocks(body):
        if b.lstrip().startswith("#"):
            cur = {"title": clean_md(b), "blocks": []}
            out.append(cur)
        elif cur is not None:
            cur["blocks"].append(b)
    result = []
    for s in out:
        text = [clean_md(b) for b in s["blocks"]]
        text = [t for t in text if t and not re.match(r"^(Figure|Fig\.?)\s*\d+", t)]
        if s["title"] and text:
            result.append({"n": len(result) + 1, "title": s["title"], "text": "\n\n".join(text)})
    return result


def norm(text: str) -> str:
    """For comparing quotes with the article: same quotes/dashes/spaces, no markers, lower case."""
    t = text.translate(str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "—": "-", "–": "-",
                                      "\u00a0": " "}))
    t = re.sub(f"[{SUPERSCRIPTS}]+", "", t)
    t = re.sub(r"\^[\d,\s–-]+\^", "", t)
    t = t.replace("~~", "").replace("\\", "").replace("*", "")
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r" ([.,;:!?])", r"\1", t)        # "value ." -> "value." after markers are removed
    return t.strip().lower()


def article_prefix(ep: Path) -> str:
    """Byte-identical in every article request, so Ollama reads the article only once per batch."""
    article = (ep / "source" / "article.txt").read_text()
    notes_path = ep / "source" / "notes.md"
    notes = notes_path.read_text().strip() if notes_path.is_file() else "(none)"
    return ("ARTICLE (the only source of facts; quote it exactly):\n<<<\n" + article.strip() +
            "\n>>>\n\nAUTHOR'S NOTES (treat as sourced instructions and facts):\n<<<\n" + notes + "\n>>>\n\nTASK:\n")


def ask(ctx, piece, task, schema, log, prefix="", images=None, keep_alive=None, num_predict=4096, check=None):
    """One model job with up to MODEL_RETRIES retries. Returns the answer, or None if flagged.

    `check(answer)` may return a list of problems (e.g. wrong section titles); they count as a failure.
    """
    system = prompt("system")
    note = ""
    stats_all = []
    for attempt in range(1, config.MODEL_RETRIES + 2):
        user = {"role": "user", "content": prefix + task + note}
        if images:
            user["images"] = images
        try:
            answer, stats = ollama.chat([{"role": "system", "content": system}, user], schema,
                                        keep_alive=keep_alive, num_predict=num_predict)
            stats_all.append(stats)
            problems = check(answer) if check else []
            if not problems:
                log.info("%s: ok on attempt %d (%s)", piece, attempt, stats)
                _record(ctx, piece, stats_all, None)
                return answer
            reason = "; ".join(problems[:5])
        except ollama.ModelError as e:
            stats_all.append(e.stats)
            reason = str(e)
        log.warning("%s: attempt %d unusable — %s", piece, attempt, reason)
        note = f"\n\nYour previous answer could not be used because {reason}. Answer again, following the structure exactly."
    _record(ctx, piece, stats_all, reason)
    return None


def _record(ctx, piece, stats, failure):
    calls = ctx.data.setdefault("model_calls", {})
    calls[piece] = {"attempts": stats, "failed": failure}
    if failure:
        ctx.data.setdefault("ingest_flags", {})[piece] = (
            f"{piece}: no usable answer after {config.MODEL_RETRIES + 1} attempts ({failure}).")
    else:
        ctx.data.get("ingest_flags", {}).pop(piece, None)
