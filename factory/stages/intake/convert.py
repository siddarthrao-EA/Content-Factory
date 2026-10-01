"""Piece 3: pandoc -> article.md (structured, for the pipeline) + article.txt (for the model); images out.

Strikethrough is kept as ~~text~~ in both (deliberate in DataDomine writing).
"""
import shutil
import subprocess
from pathlib import Path


def _pandoc(cwd, *args):
    r = subprocess.run(["pandoc", *args], cwd=cwd, capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        raise RuntimeError(f"pandoc failed: {r.stderr.strip()[:300]}")
    return [line for line in r.stderr.splitlines() if line.strip()]


def run(job, ctx, log):
    d = Path(ctx["episode_dir"])
    name = ctx["source_name"]
    src = d / "source"
    tmp = src / "_extract"
    images = src / "images"
    for p in (tmp, images):
        if p.exists():
            shutil.rmtree(p)

    notes = _pandoc(d, f"source/{name}", "-f", "docx", "-t", "markdown-smart", "--wrap=none",
                    "--extract-media=source/_extract", "-o", "source/article.md")
    notes += _pandoc(d, f"source/{name}", "-f", "docx", "-t", "plain", "--wrap=none", "-o", "source/article.txt")

    # Move images to source/images/ (a folder called "media" is ignored by the channel's .gitignore).
    md = (src / "article.md").read_text()
    images.mkdir()
    moved = []
    for f in sorted(p for p in tmp.rglob("*") if p.is_file()):
        target = images / f.name
        shutil.move(str(f), target)
        md = md.replace(f.relative_to(d).as_posix(), f"images/{f.name}")
        moved.append(f.name)
    shutil.rmtree(tmp, ignore_errors=True)
    (src / "article.md").write_text(md)

    ctx["image_files"] = moved
    ctx.set_warnings("convert", [f"pandoc: {n}" for n in notes])
    log.info("Converted: article.md, article.txt, %d images", len(moved))
