"""Save part of a repo to GitHub (Rev 5 §11): recipe + images up to 10 MB, never audio/video.

Every stage ends with this. It only ever commits the folder it is given.
"""
import subprocess
from pathlib import Path

from . import config
from .runner.core import StopRun

MEDIA_SUFFIXES = {".mp4", ".mov", ".mkv", ".webm", ".wav", ".mp3", ".m4a", ".aac", ".flac", ".tif", ".tiff"}


def _git(repo, *args, check=True):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=300)
    if check and r.returncode != 0:
        lines = [l.strip() for l in (r.stderr or r.stdout).splitlines() if l.strip()]
        raise RuntimeError((lines[0] if lines else f"git {args[0]} failed")[:200])
    return r


def check_files(folder: Path) -> list[str]:
    """Plain-English problems that must block a commit."""
    limit = config.GIT_MAX_FILE_MB * 1024 * 1024
    problems = []
    for p in sorted(folder.rglob("*")):
        if not p.is_file():
            continue
        if p.stat().st_size > limit:
            problems.append(f"{p.relative_to(folder)} is {p.stat().st_size / 1048576:.1f} MB (Git limit here is {config.GIT_MAX_FILE_MB} MB)")
        elif p.suffix.lower() in MEDIA_SUFFIXES:
            problems.append(f"{p.relative_to(folder)} is audio/video/scan — those never go in Git")
    return problems


def ignored_files(repo: Path, rel: str) -> list[str]:
    """Files in the folder that .gitignore would silently leave out."""
    r = _git(repo, "status", "--porcelain", "--ignored", "--untracked-files=all", "--", rel, check=False)
    return [line[3:] for line in r.stdout.splitlines() if line.startswith("!! ")]


def save(repo: Path, rel: str, message: str, log) -> str:
    folder = repo / rel
    problems = check_files(folder)
    if problems:
        raise StopRun("Not saved to Git: " + "; ".join(problems) + ". Nothing was committed.")
    try:
        _git(repo, "add", "-A", "--", rel)
        staged = _git(repo, "diff", "--cached", "--quiet", "--", rel, check=False).returncode != 0
        if staged:
            _git(repo, "commit", "-m", message, "--", rel)
            log.info("Committed %s: %s", rel, message)
        else:
            log.info("Nothing new to commit in %s", rel)
    except RuntimeError as e:
        raise StopRun(f"Couldn't commit {rel} in {repo.name}: {e}")
    try:
        _git(repo, "pull", "--rebase", "--autostash")
        _git(repo, "push")
    except RuntimeError as e:
        raise StopRun(f"Saved on the HP but couldn't push {repo.name} to GitHub ({e}). "
                      "Nothing is lost; resume the run to retry the push.")
    head = _git(repo, "rev-parse", "--short", "HEAD").stdout.strip()
    log.info("Pushed %s at %s", repo.name, head)
    return head
