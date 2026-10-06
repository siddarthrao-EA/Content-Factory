"""Spin-offs outputs: spinoffs.json (pipeline: every post and paragraph with its fact ids) and
spinoffs.md (Siddarth: posts ready to copy, blog, YouTube metadata, flags). Then saved to Git."""
import json
from datetime import datetime

from ... import ollama
from ...gitsave import save as git_save
from ..intake.common import channel_repo, read_yaml, write_yaml
from .common import VIDEO_URL, canonical_url, episode, material, settings, words
from .social import parts_of


def _final(key, post, st, url):
    """The post as it goes out, with the link Python adds, plus the first reply or comment if any."""
    text, reply = post["text"], None
    if not text:
        return "[NOT WRITTEN: see flags]", None
    target = VIDEO_URL if post["kind"] == "video" else url
    line = (st["video_link_line"] if post["kind"] == "video" else st["link_line"]).format(url=target)
    if post["platform"] == "linkedin":
        if st["linkedin_link"] == "end":
            text = f"{text}\n\n{line}"
        else:
            reply = line
    else:
        reply = line          # X: the post leaves room for the link; the first reply carries it
    return text, reply


def report(job, ctx, log):
    ollama.unload()
    ch = job.info["channel"]
    st = settings(ch)
    ep = episode(ctx)
    url = canonical_url(ctx)
    posts, p, parts = ctx["spin_posts"], ctx["spin_blog_plan"], ctx["spin_blog_parts"]
    blog, meta = ctx["spin_blog"], ctx["spin_meta"]
    ideas = {i["id"]: i for i in ctx["spin_ideas"]}

    flags = [f"Ideas: {x}" for x in ctx.get("spin_ideas_flags", []) if x] + [f"Pick: {x}" for x in ctx.get("spin_pick_flags", [])]
    out_posts = []
    for key in sorted(posts, key=lambda k: (k.split("-")[0], k.endswith("video"), k)):
        post = posts[key]
        text, reply = _final(key, post, st, url)
        for x in post["problems"]:
            flags.append(f"{key}: still failing a check after 3 attempts: {x}")
        flags += [f"{key}: {x}" for x in post["flags"]]
        out_posts.append({"id": key, **{k: post[k] for k in ("platform", "kind", "idea", "facts", "analysis")},
                          "text": text, "first_reply": reply, "words": words(post["text"]), "chars": len(post["text"])})
    flags += [f"Blog plan: {x}" for x in ctx.get("spin_blog_plan_flags", []) if x]
    for k in sorted(parts, key=int):
        flags += [f"Blog part {k}: still failing a check after 3 attempts: {x}" for x in parts[k]["problems"]]
        flags += [f"Blog part {k}: {x}" for x in parts[k]["flags"]]
    flags += [f"Blog: {x}" for x in blog["flags"]]
    flags += [f"YouTube metadata: still failing a check after 3 attempts: {x}" for x in meta["problems"]]
    flags += [f"YouTube metadata: {x}" for x in meta["flags"]]
    # P-11: the main parts of the article that no post and no blog section touches (for review; nothing is forced).
    facts, analysis, ing = material(ctx)
    touched = set()
    for post in posts.values():
        touched |= parts_of(post, facts, analysis)
    for k in parts:
        for para in parts[k]["paragraphs"]:
            touched |= parts_of(para, facts, analysis)
    size = {}
    for item in ing["facts"] + ing["analysis"]:
        size[item["section"]] = size.get(item["section"], 0) + 1
    untouched = [s["title"] for n, s in enumerate(ing.get("sections", []), 1) if size.get(n, 0) >= 5 and n not in touched]
    if untouched:
        flags.append("Parts of the article that no post and no blog section draws on: " + "; ".join(untouched) + ".")
    if VIDEO_URL:
        flags.append(f"{VIDEO_URL} is a placeholder in the video posts and the blog until the video is live.")

    calls = {k: v for k, v in ctx.data.get("model_calls", {}).items() if k.startswith("spinoffs-")}
    model_s = sum(a.get("seconds", 0) for c in calls.values() for a in c["attempts"])
    data = {"episode_id": ctx["episode_id"], "run_id": job.run_id, "created": datetime.now().isoformat(timespec="seconds"),
            "canonical_url": url, "ideas": ctx["spin_ideas"], "picks": ctx["spin_picks"], "posts": out_posts,
            "untouched_parts": untouched,
            "blog": {"plan": p, "parts": [{"n": int(k), "paragraphs": parts[k]["paragraphs"]} for k in sorted(parts, key=int)],
                     "words": blog["words"], "sources": blog["sources"], "facts": blog["facts"], "page": "spinoffs/blog.html"},
            "youtube": {"titles": meta["answer"]["titles"], "hook_lines": meta["answer"]["hook_lines"], "tags": meta["answer"]["tags"],
                        "chapters": meta["chapters"], "sources": meta["sources"], "description": "spinoffs/youtube_description.txt"},
            "flags": flags, "model_calls": calls, "model_seconds": round(model_s)}
    (ep / "spinoffs.json").write_text(json.dumps(data, indent=2, ensure_ascii=False))

    md = [f"# Spin-offs: {ctx['episode_id']}", "",
          f"- **Essay link used:** {url}",
          f"- **Blog:** {blog['words']:,} words, about {blog['minutes']} min read, {len(blog['sources'])} sources. Page: `spinoffs/blog.html` (also in `factory/outbox/{ctx['episode_id']}/`)",
          f"- **Posts:** {sum(1 for x in out_posts if x['platform'] == 'linkedin')} LinkedIn, {sum(1 for x in out_posts if x['platform'] == 'x')} X",
          f"- **Model time:** {model_s / 60:.0f} min over {sum(len(c['attempts']) for c in calls.values())} requests",
          "", f"## Flags ({len(flags)})", ""]
    md += [f"- {x}" for x in flags] or ["- None"]
    md += ["", "## Candidate ideas", "", "| ID | LinkedIn | X | Takeaway | Rests on |", "|---|---|---|---|---|"]
    for i in ctx["spin_ideas"]:
        used = ("L" if i["id"] in ctx["spin_picks"]["linkedin"] else "") + ("X" if i["id"] in ctx["spin_picks"]["x"] else "")
        md.append(f"| {i['id']}{' (' + used + ')' if used else ''} | {i['linkedin_fit']} | {i['x_fit']} | "
                  f"{' '.join(i['takeaway'].split()).replace('|', '/')} | {', '.join(i['facts'] + i['analysis'])} |")
    for platform, title in (("linkedin", "LinkedIn"), ("x", "X")):
        md += ["", f"## {title}", ""]
        for x in [x for x in out_posts if x["platform"] == platform]:
            what = "video post (goes out with the square clip)" if x["kind"] == "video" else f"idea {x['idea']}: {ideas[x['idea']]['takeaway']}"
            size = f"{x['words']} words" if platform == "linkedin" else f"{x['chars']} characters before the link"
            md += [f"### {x['id']}", "", f"*{what}*  \n<small>{size} · {', '.join(x['facts'] + x['analysis']) or 'no facts'}</small>", "",
                   "```", x["text"], "```", ""]
            if x["first_reply"]:
                md += ["First reply:" if platform == "x" else "First comment:", "", "```", x["first_reply"], "```", ""]
    md += ["## Blog", "", f"# {p['title']}", "", f"*{p['deck']}*", ""]
    for n, sec in enumerate(p["sections"], 1):
        md += [f"### {n}. {sec['heading']}" + (" (heading not shown)" if n == 1 else ""), ""]
        for para in parts.get(str(n), {}).get("paragraphs", []):
            md += [para["text"] + f"  \n<small>{', '.join(para['facts'] + para['analysis']) or 'no facts'}</small>", ""]
        if n == p["stats_after"]:
            md += ["> **Stat row:** " + " · ".join(f"{x['number']} ({x['label']}; {x['fact']})" for x in p["stats"]), ""]
        if n == p["finding_after"] and not p["finding"].get("omit"):
            md += [f"> **Finding · {p['finding']['source_label']}:** {p['finding']['text']} ({p['finding']['fact']})", ""]
        if n == p["figure_after"]:
            md += [f"> **Figure placeholder:** {p['figure']['label']}: {p['figure']['describes']}", ""]
    md += [f"### Closing box: {p['action']['header']}", ""]
    for para in parts.get(str(len(p["sections"]) + 1), {}).get("paragraphs", []):
        md += [para["text"] + f"  \n<small>{', '.join(para['facts'] + para['analysis']) or 'no facts'}</small>", ""]
    md += ["## YouTube metadata", "", "**Titles**", ""]
    md += [f"- {x['text']} ({len(x['text'])} characters; {', '.join(x['facts']) or 'no facts'})" for x in meta["answer"]["titles"]] or ["- None"]
    md += ["", "**Tags:** " + ", ".join(meta["answer"]["tags"]), "", "**Description** (`spinoffs/youtube_description.txt`)", "",
           "```", meta["description"], "```"]
    (ep / "spinoffs.md").write_text("\n".join(md) + "\n")

    info = read_yaml(ep / "metadata.yaml")
    info["stage"] = "spinoffs-done"
    info["updated"] = data["created"]
    write_yaml(ep / "metadata.yaml", info)
    ctx["spinoffs_counts"] = {"posts": len(out_posts), "blog_words": blog["words"], "flags": len(flags), "minutes": round(model_s / 60)}


def save(job, ctx, log):
    repo = channel_repo(job.info["channel"])
    ep = episode(ctx)
    head = git_save(repo, ep.relative_to(repo).as_posix(), f"{ctx['episode_id']}: Spin-offs (run {job.run_id})", log)
    c = ctx["spinoffs_counts"]
    ctx["summary"] = (f"{ctx['episode_id']} Spin-offs done: {c['posts']} posts, blog of {c['blog_words']:,} words, YouTube metadata, "
                      f"{c['flags']} flags, {c['minutes']} min of model time. Review: {ep.name}/spinoffs.md (saved to GitHub, {head})")
