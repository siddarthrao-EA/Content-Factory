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


def section_blocks(ep: Path) -> list[dict]:
    """The article's body sections with their raw blocks: each heading up to the next one, if it holds any text.
    `first` and `last` are block numbers in the article (the numbering Intake uses for images)."""
    md_lines = (ep / "source" / "article.md").read_text().splitlines()
    body = "\n".join(md_lines[:body_and_rest(md_lines)])
    out, cur = [], None
    for i, b in enumerate(blocks(body)):
        if b.lstrip().startswith("#"):
            cur = {"title": clean_md(b), "blocks": [], "first": i, "last": i}
            out.append(cur)
        elif cur is not None:
            cur["blocks"].append(b)
            cur["last"] = i
    result = []
    for s in out:
        text = [clean_md(b) for b in s["blocks"]]
        text = [t for t in text if t and not re.match(r"^(Figure|Fig\.?)\s*\d+", t)]
        if s["title"] and text:
            result.append({"n": len(result) + 1, "title": s["title"], "text": "\n\n".join(text),
                           "blocks": s["blocks"], "first": s["first"], "last": s["last"]})
    return result


def sections(ep: Path) -> list[dict]:
    """The article's body sections: number, title and readable text."""
    return [{"n": s["n"], "title": s["title"], "text": s["text"]} for s in section_blocks(ep)]


def section_of_block(ep: Path, block: int) -> int | None:
    """The numbered section a block (for example an image) sits in; the nearest earlier one if it sits
    under a heading that holds no text of its own."""
    hit = None
    for s in section_blocks(ep):
        if s["first"] <= block:
            hit = s["n"]
    return hit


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


_FOLD = {"’": "'", "‘": "'", "“": '"', "”": '"', "—": "-", "–": "-", "\u00a0": " "}


def _fold(text):
    """Text folded for matching (plain quotes and dashes, single spaces, lower case), with a map from each
    folded character back to its place in the original."""
    out, where, space = [], [], True
    for i, ch in enumerate(text):
        ch = _FOLD.get(ch, ch)
        if ch.isspace():
            if not space:
                out.append(" ")
                where.append(i)
            space = True
            continue
        out.append(ch.lower())
        where.append(i)
        space = False
    return "".join(out), where


def cut_quote(text: str, start: str, end: str) -> str | None:
    """The shortest passage of `text` that begins with `start` and ends with `end`, in the text's own
    characters (Rev 6.1 I-04: the model names the first and last words; Python cuts the passage)."""
    folded, where = _fold(text)
    a, b = _fold(start)[0].strip(), _fold(end)[0].strip().rstrip(".,;:") or _fold(end)[0].strip()
    a = a.rstrip(".,;:") if len(a) > 3 else a
    if not a or not b:
        return None
    best, i = None, folded.find(a)
    while i >= 0:
        j = folded.find(b, i)
        while j >= 0 and j + len(b) < i + len(a):          # the end must not finish before the start does
            j = folded.find(b, j + 1)
        if j >= 0 and (best is None or j + len(b) - i < best[1] - best[0]):
            best = (i, j + len(b))
        i = folded.find(a, i + 1)
    if best is None:
        return None
    first, last = where[best[0]], where[best[1] - 1] + 1
    while last < len(text) and text[last] in ".!?”\"’'":     # keep the passage's closing mark
        last += 1
        if text[last - 1] in ".!?":
            break
    return text[first:last]


def article_prefix(ep: Path) -> str:
    """Byte-identical in every article request, so Ollama reads the article only once per batch."""
    article = (ep / "source" / "article.txt").read_text()
    notes_path = ep / "source" / "notes.md"
    notes = notes_path.read_text().strip() if notes_path.is_file() else "(none)"
    return ("ARTICLE (the only source of facts; quote it exactly):\n<<<\n" + article.strip() +
            "\n>>>\n\nAUTHOR'S NOTES (treat as sourced instructions and facts):\n<<<\n" + notes + "\n>>>\n\nTASK:\n")


CUT = "cut off"          # what `ask` returns, instead of an answer, when asked to stop on a cut-off answer


def ask(ctx, piece, task, schema, log, prefix="", images=None, keep_alive=None, num_predict=4096, check=None, stop_on_cutoff=False):
    """One model job with up to MODEL_RETRIES retries. Returns the answer, or None if flagged.

    `check(answer)` may return a list of problems (e.g. wrong section titles); they count as a failure.
    With `stop_on_cutoff`, an answer that ran to the token limit is not asked for again (the same request would most likely run on the same
    way, and each try costs the time of the whole answer): the call returns CUT and the caller asks differently.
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
            if stop_on_cutoff and reason.startswith("the answer was cut off"):
                log.warning("%s: %s; the caller will ask for a smaller piece", piece, reason)
                _record(ctx, piece, stats_all, None)
                return CUT
        log.warning("%s: attempt %d unusable: %s", piece, attempt, reason)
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
