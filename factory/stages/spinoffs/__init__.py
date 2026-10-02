"""Stage 3: Spin-offs (Rev 5 §7.4 to 7.7; profile v1.1). Runs after Script, from the episode's files only.

ideas -> pick -> linkedin-01..NN -> x-01..NN -> linkedin-video -> x-video
      -> blog-plan -> blog-NN (one per planned part) -> blog-page
      -> metadata -> metadata-build -> report -> save

The model writes prose only. Python picks the ideas, adds the links, builds the page, the source
lists and the chapters, and checks every text against the facts it is tagged with.
"""
import re

from ... import ollama
from . import blog, common, meta, report, social

MODEL_STEP = re.compile(r"^(ideas|linkedin-\d+|x-\d+|linkedin-video|x-video|blog-plan|blog-\d+|metadata)$")


def pieces(ctx, channel) -> list[str]:
    n = common.settings(channel)["posts_per_platform"]
    plan = ctx.get("spin_blog_plan")
    parts = [f"blog-{i:02d}" for i in range(1, len(plan["sections"]) + 2)] if plan else []   # +1: the action box
    return (["ideas", "pick"] + [f"linkedin-{i:02d}" for i in range(1, n + 1)] + [f"x-{i:02d}" for i in range(1, n + 1)] +
            ["linkedin-video", "x-video", "blog-plan"] + parts +
            ["blog-page", "metadata", "metadata-build", "report", "save"])


def kind_for(step) -> str:
    if MODEL_STEP.match(step):
        return "model-loaded" if ollama.is_loaded() else "model"
    return "light"


def run_piece(step, job, ctx, log):
    if step == "ideas":
        social.ideas(job, ctx, log)
    elif step == "pick":
        social.pick(job, ctx, log)
    elif step in ("linkedin-video", "x-video"):
        social.video_post(job, ctx, log, step.split("-")[0])
    elif re.match(r"^(linkedin|x)-\d+$", step):
        platform, n = step.split("-")
        social.post(job, ctx, log, platform, int(n))
    elif step == "blog-plan":
        blog.plan(job, ctx, log)
    elif step == "blog-page":
        blog.page(job, ctx, log)
    elif re.match(r"^blog-\d+$", step):
        blog.part(job, ctx, log, int(step.split("-")[1]))
    elif step == "metadata":
        meta.write(job, ctx, log)
    elif step == "metadata-build":
        meta.build(job, ctx, log)
    elif step == "report":
        report.report(job, ctx, log)
    elif step == "save":
        report.save(job, ctx, log)
    else:
        raise ValueError(f"Unknown Spin-offs step {step}")
