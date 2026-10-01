"""Piece 5: image sizes, "Figure N" captions, duplicate and missing figure numbers.

Caption rule (Rev 3 §8): the paragraph right after an image starting with "Figure N"/"Fig. N";
fallback: the paragraph right before. Captions are labels, not narration.
"""
import re
from collections import Counter
from pathlib import Path

from PIL import Image

from ... import config
from .common import blocks, channel_settings, clean_md

IMG = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)\)")
FIG = re.compile(r"^(?:Figure|Fig\.?)\s*(\d+)\b", re.I)
FIGREF = re.compile(r"\b(?:Figure|Fig\.)\s*(\d+)\b", re.I)


def _fig(block):
    m = FIG.match(clean_md(block))
    return int(m.group(1)) if m else None


def run(job, ctx, log):
    settings = channel_settings(job.info["channel"]).get("intake", {})
    min_w = settings.get("min_image_width", 1920)
    src = Path(ctx["episode_dir"]) / "source"
    bl = blocks((src / "article.md").read_text())
    warnings, images, caption_blocks = [], [], set()

    for i, block in enumerate(bl):
        for m in IMG.finditer(block):
            path = src / m.group(2)
            info = {"file": path.name, "alt": m.group(1), "block": i, "figure": None, "caption": None}
            for j in (i + 1, i - 1):
                if 0 <= j < len(bl) and j not in caption_blocks and not IMG.search(bl[j]) and _fig(bl[j]) is not None:
                    info["figure"], info["caption"] = _fig(bl[j]), clean_md(bl[j])
                    caption_blocks.add(j)
                    break
            try:
                with Image.open(path) as im:
                    info["width"], info["height"] = im.size
                info["bytes"] = path.stat().st_size
            except (OSError, ValueError) as e:
                warnings.append(f"{path.name}: can't be read as an image ({e}).")
                images.append(info)
                continue
            label = f"Figure {info['figure']} ({path.name})" if info["figure"] else path.name
            if info["width"] < min_w:
                warnings.append(f"{label} is {info['width']} px wide; full-screen use needs ≥ {min_w} px.")
            if info["figure"] is None:
                warnings.append(f"{path.name} ({info['width']}×{info['height']}) has no \"Figure N\" caption — decorative?")
            if info["bytes"] > config.GIT_MAX_FILE_MB * 1024 * 1024:
                warnings.append(f"{label} is over {config.GIT_MAX_FILE_MB} MB — too big for Git.")
            images.append(info)

    nums = [im["figure"] for im in images if im["figure"]]
    for n, c in sorted(Counter(nums).items()):
        if c > 1:
            warnings.append(f"\"Figure {n}\" is used for {c} images.")
    if nums:
        gaps = sorted(set(range(1, max(nums) + 1)) - set(nums))
        if gaps:
            warnings.append("Figure numbers skip: " + ", ".join(map(str, gaps)) + ".")

    refs = []
    for i, block in enumerate(bl):
        if i in caption_blocks or IMG.search(block):
            continue
        for m in FIGREF.finditer(clean_md(block)):
            n = int(m.group(1))
            refs.append({"figure": n, "block": i})
            if n not in nums:
                warnings.append(f"The text mentions Figure {n}, but no image has that caption.")

    on_disk = set(ctx.get("image_files", []))
    unused = sorted(on_disk - {im["file"] for im in images})
    if unused:
        warnings.append("Extracted but not placed in the text: " + ", ".join(unused) + ".")

    ctx["images"] = images
    ctx["figure_refs"] = refs
    ctx.set_warnings("images", warnings)
    log.info("Images: %d, %d with captions, %d warnings", len(images), len(nums), len(warnings))
