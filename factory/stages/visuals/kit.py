"""Drawing kit for the Manim templates: theme, pixel coordinates, text that wraps, timing.

Runs ONLY in the visuals environment (~/visuals-env). No factory imports.
Everything is laid out in 1920x1080 pixels with the origin at the top left, like a web page.
"""
import textwrap

import numpy as np
from manim import (DOWN, LEFT, MEDIUM, NORMAL, RIGHT, SEMIBOLD, UP, Arrow, Circle, Create, FadeIn, Line, Paragraph, Rectangle,
                   RoundedRectangle, Scene, Text, VGroup)

U = 120.0                       # pixels per scene unit (frame is 16 x 9 units)
W, H, M = 1920, 1080, 150       # frame size and side margin in pixels
WEIGHTS = {"normal": NORMAL, "medium": MEDIUM, "semibold": SEMIBOLD}
_cal = {}


def P(x, y):
    return np.array([(x - W / 2) / U, (H / 2 - y) / U, 0.0])


def _calibrate(font, weight):
    """Per font: scene height of "Hxg" at size 48 (about 0.94 em) and average character width per em."""
    key = (font, weight)
    if key not in _cal:
        ref = Text("Hxg", font=font, font_size=48, weight=WEIGHTS[weight])
        em_units = ref.height / 0.94
        sample = "The quick brown fox jumps over 13 lazy dogs, and 95% of readers notice."
        wide = Text(sample, font=font, font_size=48, weight=WEIGHTS[weight])
        _cal[key] = (em_units, wide.width / len(sample) / em_units)
    return _cal[key]


def font_size(px, font, weight="normal"):
    return 48 * (px / U) / _calibrate(font, weight)[0]


def wrap(text, px, max_px, font, weight="normal"):
    per_char = _calibrate(font, weight)[1] * px
    return textwrap.wrap(" ".join(str(text).split()), width=max(8, int(max_px / per_char))) or [""]


class Theme:
    def __init__(self, d):
        c, f = d["colours"], d["fonts"]
        self.base, self.ink, self.accent, self.slate = c["base"], c["ink"], c["accent"], c["secondary"]
        self.serif, self.sans = f["serif"], f["sans"]
        self.brand = d.get("brand", {})
        self.tag_mode = d.get("provenance_tag", "drawn")
        self.tag_px = float(d.get("provenance_tag_px", 30))


class Beat(Scene):
    """Base for every template. Subclasses set DARK and implement build().

    self.job: {"template", "seconds", "data": {"title", "text", "items", "tag", ...}, "theme": {...}}
    Timing: every run time is rounded to whole frames, and the scene always ends at exactly `seconds`.
    """
    DARK = False
    job = None

    # ---- set-up ---------------------------------------------------------------------------
    def construct(self):
        self.th = Theme(self.job["theme"])
        self.T = float(self.job["seconds"])
        self.d = self.job.get("data", {})
        self.fps = self.camera.frame_rate
        self.clock = 0.0
        self.bg = self.th.ink if self.DARK else self.th.base
        self.fg = self.th.base if self.DARK else self.th.ink
        self.camera.background_color = self.bg
        self.build()
        self.until(self.T)

    @property
    def title(self):
        return " ".join(str(self.d.get("title") or "").split())

    @property
    def body(self):
        return " ".join(str(self.d.get("text") or "").split())

    @property
    def items(self):
        return [" ".join(str(x).split()) for x in (self.d.get("items") or []) if str(x).strip()]

    # ---- timing ---------------------------------------------------------------------------
    def _q(self, seconds):
        return max(1, round(seconds * self.fps)) / self.fps

    def go(self, run_time, *animations):
        """Play, but never past the end of the beat: late steps are shortened or simply shown."""
        left = self.T - self.clock
        if left < 2 / self.fps:
            for a in animations:
                self.add(a.mobject)
            return
        rt = self._q(min(run_time, left))
        self.play(*animations, run_time=rt)
        self.clock += rt

    def until(self, t):
        t = min(t, self.T)
        if t - self.clock >= 1 / self.fps - 1e-9:
            d = self._q(t - self.clock)
            self.wait(d)
            self.clock += d

    def schedule(self, n, lead=0.5, share=0.72, longest=6.0):
        """Start times for n steps: spread over the first `share` of the beat, never more than `longest` apart."""
        if n <= 0:
            return [], 0.5
        step = min(longest, max(0.0, self.T * share - lead) / n)
        return [lead + i * step for i in range(n)], max(0.2, min(0.6, step * 0.6))

    # ---- text -----------------------------------------------------------------------------
    def text(self, s, px, colour=None, serif=False, weight="normal", **kw):
        font = self.th.serif if serif else self.th.sans
        return Text(str(s), font=font, font_size=font_size(px, font, weight), color=colour or self.fg, weight=WEIGHTS[weight], **kw)

    def para(self, s, px, max_px, colour=None, serif=False, weight="normal", centre=False, max_lines=None, gap=1.32):
        """Wrapped text. Shrinks the size, down to 60%, rather than overflow `max_lines`."""
        font = self.th.serif if serif else self.th.sans
        size, lines = px, wrap(s, px, max_px, font, weight)
        while max_lines and len(lines) > max_lines and size > px * 0.6:
            size *= 0.93
            lines = wrap(s, size, max_px, font, weight)
        if max_lines and len(lines) > max_lines:
            lines = lines[:max_lines]
            lines[-1] = lines[-1].rstrip(" ,;:") + "…"
        kw = dict(font=font, font_size=font_size(size, font, weight), color=colour or self.fg, weight=WEIGHTS[weight],
                  line_spacing=gap - 0.32)
        if len(lines) == 1:
            kw.pop("line_spacing")
            m = Text(lines[0], **kw)
        elif centre:
            m = Paragraph(*lines, alignment="center", **kw)
        else:
            m = Text("\n".join(lines), **kw)
        if m.width > max_px / U:
            m.scale_to_fit_width(max_px / U)
        m.px = size
        return m

    @staticmethod
    def place(m, x, y, anchor="centre"):
        """Put a mobject with its centre, left-centre ("left") or top-left ("topleft") at pixel (x, y)."""
        m.move_to(P(x, y))
        if anchor in ("left", "topleft"):
            m.shift(RIGHT * m.width / 2)
        if anchor in ("topleft", "top"):
            m.shift(DOWN * m.height / 2)
        return m

    # ---- shapes ---------------------------------------------------------------------------
    def box(self, x, y, w, h, colour=None, r=12, width=3.5, fill=None, fill_opacity=1.0):
        b = RoundedRectangle(corner_radius=r / U, width=w / U, height=h / U, stroke_color=colour or self.fg, stroke_width=width)
        if fill:
            b.set_fill(fill, opacity=fill_opacity)
        if width == 0:
            b.set_stroke(width=0)
        return b.move_to(P(x + w / 2, y + h / 2))

    def rule(self, x1, y1, x2, y2, colour=None, width=3.5):
        return Line(P(x1, y1), P(x2, y2), color=colour or self.fg, stroke_width=width)

    def arrow(self, x1, y1, x2, y2, colour=None, width=3.5):
        length = max(1.0, ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5)
        return Arrow(P(x1, y1), P(x2, y2), buff=0, color=colour or self.fg, stroke_width=width,
                     max_tip_length_to_length_ratio=min(0.35, 22 / length))

    def dot(self, x, y, r, colour=None, fill=None, width=3.5):
        c = Circle(radius=r / U, color=colour or self.fg, stroke_width=width).move_to(P(x, y))
        if fill:
            c.set_fill(fill, opacity=1)
        return c

    # ---- shared parts ---------------------------------------------------------------------
    def heading(self, y=150, max_px=W - 2 * M):
        """The beat's title, top left, with a short accent rule above it. Returns (group, bottom_y)."""
        if not self.title:
            return None, 110
        t = self.place(self.para(self.title, 46, max_px, serif=True, weight="medium", max_lines=2), M, y, "left")
        bar = self.rule(M, y - t.height * U / 2 - 26, M + 72, y - t.height * U / 2 - 26, self.th.accent, 5)
        return VGroup(bar, t), y + t.height * U / 2

    def centred(self, bottom, block_h):
        """Top y for a block of height block_h centred between the heading and the tag."""
        top, end = bottom + 50, H - 120
        return top + max(0.0, (end - top - block_h) / 2)

    def tag(self):
        """The provenance tag, bottom left (drawn into the clip when the theme says so)."""
        label = " ".join(str(self.d.get("tag") or "").split())
        if not label or self.th.tag_mode != "drawn":
            return None
        px = self.th.tag_px
        side = round(px * 0.48)
        mark = Rectangle(width=side / U, height=side / U, stroke_width=0).set_fill(self.th.accent, opacity=1)
        t = self.text(label, px, self.th.slate)
        room = W - 2 * M - side - 20
        if t.width > room / U:
            t.scale_to_fit_width(room / U)
        self.place(mark, M + side / 2, H - 64)
        self.place(t, M + side + 16, H - 64, "left")
        return VGroup(mark, t)

    def open_with(self, *first, rt=0.5):
        """Fade in the heading and the tag together with anything else that opens the beat."""
        anims = [FadeIn(m, shift=UP * 0.08) for m in first if m is not None]
        tag = self.tag()
        if tag is not None:
            anims.append(FadeIn(tag))
        if anims:
            self.go(rt, *anims)

    def build(self):
        raise NotImplementedError


__all__ = ["Beat", "P", "U", "W", "H", "M", "wrap", "UP", "DOWN", "LEFT", "RIGHT", "VGroup", "FadeIn", "Create"]
