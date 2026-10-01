"""Shared helpers for Intake."""
import re
from pathlib import Path

import yaml

from ... import config
from ...runner.core import StopRun


def channel_repo(channel) -> Path:
    try:
        return config.CHANNEL_REPOS[channel]
    except KeyError:
        raise StopRun(f"No repo is configured for channel '{channel}'.")


def channel_settings(channel) -> dict:
    path = channel_repo(channel) / "channel.yaml"
    try:
        return yaml.safe_load(path.read_text()) or {}
    except FileNotFoundError:
        raise StopRun(f"Channel settings missing: {path}. Pull the {path.parent.name} repo on the HP.")


def episodes_dir(channel) -> Path:
    return channel_repo(channel) / "episodes"


def read_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text()) or {}


def write_yaml(path: Path, data: dict):
    path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=100))


def existing_episodes(channel) -> list[dict]:
    """Every episode folder with its metadata (folders without metadata are listed too)."""
    out = []
    root = episodes_dir(channel)
    if not root.is_dir():
        return out
    for d in sorted(root.iterdir()):
        m = re.match(r"^ep(\d+)-", d.name)
        if not (d.is_dir() and m):
            continue
        meta = {}
        if (d / "metadata.yaml").is_file():
            meta = read_yaml(d / "metadata.yaml")
        out.append({"dir": str(d), "folder": d.name, "number": int(m.group(1)),
                    "id": meta.get("id", d.name), "source_name": meta.get("source_name"),
                    "source_sha256": meta.get("source_sha256")})
    return out


def body_and_rest(md_lines):
    """Index of the first source-list heading ("Sources", "Footnotes", "References", ...)."""
    names = {"sources", "references", "footnotes", "notes", "endnotes", "bibliography"}
    for i, line in enumerate(md_lines):
        t = line.strip().lstrip("#").strip().strip("*_").strip().rstrip(":").lower()
        if t in names:
            return i
    return len(md_lines)


def clean_md(text: str) -> str:
    """Markdown -> readable text (for captions, contexts and source titles)."""
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)(\{[^}]*\})?", "", text)       # images
    t = re.sub(r"\]\((https?://[^)\s]+)\)", "]", t)                    # link targets
    t = re.sub(r"\{\.[\w-]+\}", "", t)                                 # {.underline}
    t = re.sub(r"\^[\d,\s–-]+\^", "", t)                               # citation markers
    t = t.replace("\\", "")
    t = re.sub(r"[\[\]*_>#]", "", t)
    return re.sub(r"\s+", " ", t).strip()


def blocks(md_text: str) -> list[str]:
    """Paragraph-level blocks, split on blank lines."""
    return [b for b in re.split(r"\n\s*\n", md_text) if b.strip()]
