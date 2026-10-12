"""The data families (Rev 7 section 12, build plan WP 3): Chart (line and bars), Comparison and Ranking.

Runs ONLY in the visuals environment. Same rules as families.py: the shared components, the type scale, the grid.
A chart of nothing is never drawn: fewer than two real numbers stops the beat, and the planner falls back to Statement.
"""
import math
import re

import components as C
from families import CW, Family
from kit import DOWN, UP, Create, FadeIn, H, P, U, VGroup, W
from manim import DashedLine, LaggedStart, Line, RoundedRectangle, Rectangle, Circle, VMobject, linear, GrowFromEdge, LEFT

NUMBER = re.compile(r"-?\d[\d,]*(?:\.\d+)?")
YEAR = re.compile(r"^(1[5-9]|20)\d\d$")


def split_pair(item):
    a, sep, b = item.rpartition(":")
    return (a.strip(), b.strip()) if sep else (item.strip(), "")


def number_in(s):
    m = NUMBER.search(s)
    return float(m.group(0).replace(",", "")) if m else None


def nice_ticks(top):
    """A rounded top and a step that gives at most five intervals: 0 to 20 by 5, not 0 to 17.3."""
    top = max(top, 1e-9)
    exp = 10 ** math.floor(math.log10(top))
    for step in (0.2 * exp, 0.5 * exp, exp, 2 * exp, 5 * exp):
        if top / step <= 5 + 1e-9:
            return step, math.ceil(top / step - 1e-9) * step
    return 10 * exp, 10 * exp


def fmt_tick(v):
    return f"{v:g}"


# ---- 5 Chart ------------------------------------------------------------------------------------
class Chart(Family):
    """Quantities over time (a line, when the labels are years) or across categories (bars).
    items: "label: value"; title: the finding; measure: the unit; marker: {"at": label, "label": text}; highlight: an item index."""

    def build(self):
        rows = [split_pair(x) for x in self.items[:8]]
        values = [number_in(v) for _, v in rows]
        if sum(v is not None for v in values) < 2:
            raise SystemExit("chart needs at least two items with a real number")
        head, _ = self.head(self.title or None, self.d.get("measure") or None)
        line = len(rows) >= 3 and all(YEAR.match(a) for a, _ in rows) or (len(rows) == 2 and all(YEAR.match(a) for a, _ in rows))
        self.open_with(head, rt=0.4)
        (self.draw_line if line else self.draw_bars)(rows, values)

    # -- line
    def draw_line(self, rows, values):
        vals = [v or 0.0 for v in values]
        step, top = nice_ticks(max(vals))
        left, right, y_top, y_bot = C.GX + 90, C.GX + CW - 40, 330, 800
        ys = lambda v: y_bot - (y_bot - y_top) * v / top
        n = len(rows)
        xs = [left + 50 + i * (right - left - 100) / max(1, n - 1) for i in range(n)]
        grid = []
        k = 0
        while k * step <= top + 1e-9:
            y = ys(k * step)
            grid.append(self.rule(left, y, right, y, self.th.line, 2))
            tick = self.text(fmt_tick(k * step), "caption", self.th.grey)
            grid.append(self.place(tick, left - 24 - tick.width * U / 2, y))
            k += 1
        labels = [self.place(self.text(a, "label", self.th.slate), x, y_bot + 44) for (a, _), x in zip(rows, xs)]
        marker = self.d.get("marker") or {}
        mi = next((i for i, (a, _) in enumerate(rows) if a == str(marker.get("at", ""))), None)
        hot = mi if mi is not None else n - 1                       # the red part runs up to the marker
        pts = [P(x, ys(v)) for x, v in zip(xs, vals)]
        red_line = VMobject(color=self.th.accent, stroke_width=7)
        red_line.set_points_as_corners(pts[:hot + 1] if hot >= 1 else pts[:2])
        grey_line = None
        if hot < n - 1:
            grey_line = VMobject(color=self.th.grey, stroke_width=7)
            grey_line.set_points_as_corners(pts[hot:])
        dots, nums = [], []
        for i, ((a, raw), x, v) in enumerate(zip(rows, xs, vals)):
            on = i <= hot
            dots.append(self.dot(x, ys(v), 10, self.th.accent if on else self.th.grey, fill=self.th.accent if on else self.th.grey, width=0))
            shown = raw or fmt_tick(v)
            num = self.text(re.sub(r"[^\d.,\-]", "", shown) or shown, "title", self.th.accent_text if on and (i == 0 or i == hot) else self.fg, serif=True, weight="medium")
            num.set_stroke(self.th.base, 10, background=True)          # a halo, so a gridline or the marker never cuts a figure
            nums.append(self.place(num, x, ys(v) - 46))
        parts = [FadeIn(VGroup(*grid)), FadeIn(VGroup(*labels))]
        if mi is not None:
            mk = DashedLine(P(xs[mi], y_top - 40), P(xs[mi], y_bot), color=self.th.ink, stroke_width=2.5, dash_length=12 / U, dashed_ratio=0.55)
            mt = self.place(self.text(C.fit(self, str(marker.get("label", "")).upper(), "caption", 520, weight="medium"), "caption", self.fg, weight="medium"), xs[mi] + 16, y_top - 28, "left")
            parts += [Create(mk), FadeIn(mt)]
        self.go(0.6, *parts)
        self.go(min(2.6, max(1.2, self.T * 0.35)), Create(red_line, rate_func=linear), *([Create(grey_line, rate_func=linear)] if grey_line else []))
        self.go(0.5, LaggedStart(*[FadeIn(m) for m in dots], lag_ratio=0.2), LaggedStart(*[FadeIn(m, shift=UP * 0.06) for m in nums], lag_ratio=0.2))

    # -- bars
    def draw_bars(self, rows, values):
        n = len(rows)
        biggest = max([v for v in values if v] or [1.0])
        hot = self.d.get("highlight")
        hot = int(hot) if isinstance(hot, int) or (isinstance(hot, str) and hot.isdigit()) else values.index(max(v for v in values if v is not None))
        x_bar, max_bar = C.GX + 560, 820
        pitch = min(110, (C.CONTENT_BOTTOM - 300) / n)
        top = 300 + max(0, (C.CONTENT_BOTTOM - 300 - pitch * n) / 2)
        axis = self.rule(x_bar, top - 20, x_bar, top + pitch * n - 10, self.th.slate, 2.5)
        self.go(0.4, Create(axis))
        times, rt = self.schedule(n, lead=0.2)
        for i, ((label, raw), v, t) in enumerate(zip(rows, values, times)):
            cy = top + pitch * i + pitch / 2 - 10
            lab = self.place(self.para(label, "label", 520, max_lines=2), C.GX, cy, "left")
            self.until(t)
            if v:
                w = max(8, max_bar * v / biggest)
                col = self.th.accent if i == hot else self.th.grey
                bar = Rectangle(width=w / U, height=58 / U, stroke_width=0).set_fill(col, opacity=1)
                self.place(bar, x_bar + 1.5 + w / 2, cy)
                val = self.place(self.text(raw or fmt_tick(v), "title", self.th.accent_text if i == hot else self.fg, serif=True, weight="medium"), x_bar + w + 24, cy, "left")
                self.go(rt, FadeIn(lab), GrowFromEdge(bar, LEFT), FadeIn(val))
            else:
                val = self.place(self.text(raw or "no value", "caption", self.th.slate), x_bar + 24, cy, "left")
                self.go(rt, FadeIn(lab), FadeIn(val))


# ---- 4 Comparison -------------------------------------------------------------------------------
class Comparison(Family):
    """Two or three things side by side. items: "Heading | row | row | row" (up to four rows), one panel active.
    The older "Role: line" form still works (one row). icons: a list of concept keys, one per panel; active: an index."""

    def build(self):
        panels = []
        for it in self.items[:3]:
            if "|" in it:
                head, *rows = [x.strip() for x in it.split("|")]
            else:
                head, _, row = it.partition(":")
                head, rows = head.strip(), [row.strip()] if row.strip() else []
            panels.append((head, [r for r in rows if r][:4]))
        if len(panels) < 2:
            raise SystemExit("comparison needs at least two sides")
        n = len(panels)
        active = int(self.d.get("active", n - 1)) if n else 0
        icons = self.d.get("icons") or []
        head, _ = self.head(self.title or None, self.d.get("measure") or None)
        gap = 80 if n == 2 else 40
        w = (CW - gap * (n - 1)) / n
        most = max([len(r) for _, r in panels] + [1])
        h = min(620, 150 + most * 112 + 40)
        y = 300 + (620 - h) / 2
        times, rt = self.schedule(n, lead=0.4)
        self.open_with(head, rt=0.4)
        for i, ((name, rows), t) in enumerate(zip(panels, times)):
            x = C.GX + i * (w + gap)
            on = i == active
            card = RoundedRectangle(corner_radius=16 / U, width=w / U, height=h / U, stroke_color=self.th.accent if on else self.th.line,
                                    stroke_width=5 if on else 2).set_fill(self.th.surface, opacity=1)
            self.place(card, x + w / 2, y + h / 2)
            g = [card]
            ic = C.icon(self, icons[i], "fill" if on else "regular", self.th.accent if on else self.th.ink, 64) if i < len(icons) else None
            tx = x + 40
            if ic is not None:
                g.append(self.place(ic, x + 40 + 32, y + 62))
                tx = x + 40 + 64 + 24
            g.append(self.place(self.caps(C.fit(self, name, "label", w - (tx - x) - 30, caps=True), "label", self.th.accent_text if on else self.fg, weight="medium"), tx, y + 62, "left"))
            pitch = min(112, (h - 150) / max(1, len(rows)))
            for k, r in enumerate(rows):
                ry = y + 150 + k * pitch
                g.append(self.rule(x + 40, ry - 16, x + w - 40, ry - 16, self.th.line, 2))
                g.append(self.place(self.para(r.upper(), "caption", w - 80, weight="medium", max_lines=2), x + 40, ry + pitch / 2 - 24, "left"))
            if i < n - 1 and n == 2:
                g.append(C.chip(self, x + w + gap / 2 - 36, y + 330, "VS"))
            self.until(t)
            self.go(rt, *[FadeIn(m) for m in g])


# ---- 8 Ranking ----------------------------------------------------------------------------------
class Ranking(Family):
    """Ranked levels, 3 to 6. items: "Level | one line", in the article's order; active: an index (the last by default);
    top_label and bottom_label: the ends of the scale ("most effective", "least effective")."""

    def build(self):
        rungs = []
        for it in self.items[:6]:
            name, _, line = it.partition("|") if "|" in it else it.partition(":")
            rungs.append((name.strip(), line.strip()))
        if len(rungs) < 3:
            raise SystemExit("ranking needs at least three levels")
        n = len(rungs)
        active = int(self.d.get("active", n - 1))
        head, _ = self.head(self.title or None, self.d.get("measure") or None)
        top_label, bottom_label = self.d.get("top_label"), self.d.get("bottom_label")
        pitch = min(128, (C.CONTENT_BOTTOM - 340) / n)
        y0 = 316
        shrink = min(0.11, 0.45 / (n - 1))
        times, rt = self.schedule(n, lead=0.4)
        self.open_with(head, rt=0.4)
        ends = []
        if top_label:
            ends.append(self.place(self.text(top_label.upper(), "caption", self.th.slate, mono=True), C.GX, y0 - 30, "left"))
        if bottom_label:
            ends.append(self.place(self.text(bottom_label.upper(), "caption", self.th.slate, mono=True), C.GX, y0 + n * pitch + 16, "left"))
        if ends:
            self.go(0.3, *[FadeIn(m) for m in ends])
        for i, ((name, line), t) in enumerate(zip(rungs, times)):
            on = i == active
            w = CW * (1 - i * shrink)
            y = y0 + i * pitch
            card = RoundedRectangle(corner_radius=10 / U, width=w / U, height=(pitch - 20) / U, stroke_color=self.th.accent if on else self.th.line,
                                    stroke_width=5 if on else 2).set_fill(self.th.surface, opacity=1)
            self.place(card, C.GX + w / 2, y + (pitch - 20) / 2)
            g = [card, C.badge(self, C.GX + 44, y + (pitch - 20) / 2, i + 1, 22, self.th.accent if on else self.th.ink)]
            g.append(self.place(self.caps(C.fit(self, name, "caption", w - 120, caps=True), "caption", self.th.accent_text if on else self.fg, weight="semibold"), C.GX + 92, y + 26, "left"))
            if line:
                g.append(self.place(self.text(C.fit(self, line, "caption", w - 120), "caption", self.th.slate), C.GX + 92, y + (pitch - 20) - 24, "left"))
            self.until(t)
            self.go(rt, *[FadeIn(m, shift=UP * 0.05) for m in g])


DATA_TEMPLATES = {"chart": Chart, "comparison": Comparison, "ranking": Ranking}
