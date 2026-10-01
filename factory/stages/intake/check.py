"""Piece 1: is this a readable .docx, and is it new? (Stops on serious problems only.)"""
import hashlib
import subprocess
import zipfile

from ... import config
from ...runner.core import StopRun
from .common import channel_settings, existing_episodes
from .sources import has_sources


def run(job, ctx, log):
    channel, source = job.info["channel"], job.info["source"]
    path = config.INBOX_DIR / channel / source
    if not path.is_file():
        raise StopRun(f"Can't find '{source}' in factory/inbox/{channel}/.")
    if path.suffix.lower() != ".docx":
        raise StopRun(f"'{source}' isn't a .docx. Export it as Word (.docx) from Pages or Google Docs.")
    if not zipfile.is_zipfile(path) or "word/document.xml" not in zipfile.ZipFile(path).namelist():
        raise StopRun(f"'{source}' isn't a real Word file (it may be renamed or damaged). Export it again as .docx.")
    r = subprocess.run(["pandoc", str(path), "-f", "docx", "-t", "markdown-smart", "--wrap=none"],
                       capture_output=True, text=True, timeout=300)
    if r.returncode != 0:
        raise StopRun(f"pandoc couldn't read '{source}': {r.stderr.strip()[:300]}")
    # Every stop happens here, before an episode folder exists, so a stopped run never uses up a number.
    if channel_settings(channel).get("intake", {}).get("require_sources") and not has_sources(r.stdout):
        raise StopRun(f"No sources found in '{source}' (no numbered source list or footnotes). "
                      "DataDomine requires sources. Add them and drop the file again.")

    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    eps = existing_episodes(channel)
    same_content = [e for e in eps if e["source_sha256"] == sha]
    same_name = [e for e in eps if e["source_name"] == source]

    if job.info.get("replace"):
        if not same_name:
            raise StopRun(f"--replace was given, but no episode exists for '{source}' yet. Start it without --replace.")
        target = same_name[0]
        others = [e for e in same_content if e["dir"] != target["dir"]]
        if others:
            raise StopRun(f"This exact article is already {others[0]['id']} ({others[0]['folder']}). Nothing was changed.")
        ctx["replace_dir"] = target["dir"]
        log.info("Replacing Intake for %s", target["folder"])
    else:
        if same_content:
            e = same_content[0]
            raise StopRun(f"Duplicate: this exact article is already {e['id']} ({e['folder']}). Nothing was changed.")
        if same_name:
            e = same_name[0]
            raise StopRun(f"{e['id']} already exists for '{source}' with different content. To redo Intake into "
                          f"{e['folder']} and keep its number: factory start {channel} {source} --replace")

    ctx["source_path"] = str(path)
    ctx["source_name"] = source
    ctx["sha256"] = sha
    log.info("Checked %s (sha256 %s)", source, sha[:12])
