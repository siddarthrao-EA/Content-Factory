"""Scene 1 of the Architecture of Trust, drawn with the factory's own drawing kit (kit.py, components.py).

Trial only. The real engine draws one clip per beat; this is the new design's scene build-up: one clip for the whole
scene, with its steps timed to the guide-track sentence times. Dark theme (Rev 8 D32), red accent.
Runs only in the visuals environment (Manim)."""
import sys

sys.path.insert(0, "/home/user/Content-Factory/factory/stages/visuals")

import components as C                                    # noqa: E402
from kit import RIGHT, UP, Beat, FadeIn, P, U, VGroup, W             # noqa: E402
from manim import (Circle, Create, DashedLine, FadeOut, Line, VMobject, linear, smooth)  # noqa: E402

RED_TEXT = "#FF3B30"           # the Nero "red for text": the red that passes contrast on the dark base

# the guide-track times of the five sentences, seconds from the start of the scene (from the build sheet)
T01, T02, T03, T04, T05 = 0.0, 11.06, 20.84, 24.62, 30.11


class Scene01(Beat):
    DARK = True

    def at(self, t):
        self.until(t)

    def build(self):
        th = self.th
        # ---------- act 1: the event (sentence 1) -------------------------------------------------
        head, _ = C.frame_head(self, "The event", "Cruise robotaxi, San Francisco")
        date = self.place(self.text("October 2, 2023", "hero", RED_TEXT, serif=True, weight="medium"), C.GX, 380, "left")
        src1 = C.footer(self, source="TechCrunch, December 13, 2023")
        rows = []
        spec = [("vehicle", "A Cruise robotaxi in San Francisco", 2.6),
                ("person", "A pedestrian pinned beneath it, not registered by its perception system", 4.7),
                ("warning", "Dragged roughly 20 feet", 7.5)]
        for i, (key, label, t) in enumerate(spec):
            y = 590 + i * 110
            ic = C.icon(self, key, "fill", RED_TEXT if i == 2 else self.fg, px=60)
            ic = self.place(ic, C.GX + 30, y) if ic is not None else VGroup()
            tx = self.place(self.text(label, "label", self.fg), C.GX + 100, y, "left")
            rows.append((t, VGroup(ic, tx)))
        self.go(0.5, FadeIn(head, shift=UP * 0.08), FadeIn(src1))
        self.at(0.5)
        self.go(0.9, FadeIn(date, shift=UP * 0.1))
        for t, g in rows:
            self.at(t)
            self.go(0.7, FadeIn(g, shift=RIGHT * 0.12))

        # ---------- act 2: the chart (sentences 2 to 4) -------------------------------------------
        self.at(T02 - 0.6)
        park = P(1620, 128)
        row_group = VGroup(*[g for _, g in rows])
        self.go(0.6, FadeOut(row_group), FadeOut(head), FadeOut(src1),
                date.animate.scale(0.3).move_to(park).set_opacity(0.7))

        left, right, y_top, y_bot = C.GX + 90, 1700, 340, 760
        vmax = 20
        ys = lambda v: y_bot - (y_bot - y_top) * v / vmax
        xs = [330, 1580]
        head2, _ = C.frame_head(self, "Trust in a fully self-driving car", "Share of American drivers who would trust one, percent")
        src2 = C.footer(self, source="AAA annual autonomous vehicle surveys")
        grid = []
        for k in range(0, 5):
            v = k * 5
            grid.append(self.rule(left, ys(v), right, ys(v), th.line if v else th.grey, 2.5))
            tick = self.text(str(v), "caption", th.grey)
            grid.append(self.place(tick, left - 34 - tick.width * U / 2, ys(v)))
        years = [self.place(self.text(y, "label", th.slate), x, y_bot + 46) for y, x in (("2022", xs[0]), ("2023", xs[1]))]
        self.go(0.6, FadeIn(head2), FadeIn(src2), FadeIn(VGroup(*grid)), FadeIn(VGroup(*years)))

        # the narrator says "fell from 15 percent in 2022 to 9 percent in 2023" across about 9 s
        pts = [P(xs[0], ys(15)), P(xs[1], ys(9))]
        d1 = self.dot(xs[0], ys(15), 11, th.accent, fill=th.accent, width=0)
        d2 = self.dot(xs[1], ys(9), 11, th.accent, fill=th.accent, width=0)
        n15 = self.place(self.text("15", "title", self.fg, serif=True, weight="medium"), xs[0], ys(15) - 52)
        n9 = self.place(self.text("9", "title", RED_TEXT, serif=True, weight="medium"), xs[1] - 56, ys(9) - 40)
        line = VMobject(color=th.accent, stroke_width=8)
        line.set_points_as_corners(pts)
        self.at(T02 + 4.2)
        self.go(0.5, FadeIn(d1), FadeIn(n15, shift=UP * 0.06))
        self.at(T02 + 5.4)
        self.go(2.6, Create(line, rate_func=smooth))
        self.go(0.4, FadeIn(d2), FadeIn(n9, shift=UP * 0.06))

        # sentence 3: "The underlying technology had not changed in between." A bracket over the period, with a chip.
        self.at(T03 + 0.3)
        by = y_bot + 128
        br = VGroup(self.rule(xs[0], by, xs[1], by, th.slate, 3), self.rule(xs[0], by - 16, xs[0], by + 16, th.slate, 3),
                    self.rule(xs[1], by - 16, xs[1], by + 16, th.slate, 3))
        chip = C.chip(self, 0, 0, "Underlying technology: unchanged", "caption", fill="#3A4A5A")
        self.place(chip, (xs[0] + xs[1]) / 2, by)
        self.go(0.8, Create(br), FadeIn(chip))

        # sentence 4: "The timing, and the industry's own statements, point to a single event."
        self.at(T04 + 0.5)
        mk = DashedLine(P(xs[1], y_top - 50), P(xs[1], y_bot), color=self.fg, stroke_width=3, dash_length=12 / U, dashed_ratio=0.55)
        target = P(xs[1] - 24 - 180, y_top - 36)           # the parked date flies to the end of the marker, right aligned
        self.go(0.9, Create(mk), date.animate.set_opacity(1).move_to(target))
        self.at(T04 + 3.4)
        ring = Circle(radius=30 / U, color=RED_TEXT, stroke_width=5).move_to(P(xs[1], ys(9)))
        self.go(0.5, Create(ring))

        # ---------- act 3: the promise (sentence 5), in words. No numbers: option C (2026-10-12), rule R-002 ----------
        self.at(T05 + 0.2)
        chart_all = VGroup(head2, src2, VGroup(*grid), VGroup(*years), d1, d2, n15, n9, line, br, chip, mk, ring, date)
        self.go(0.9, chart_all.animate.set_opacity(0.0))
        q = self.place(self.text("Why trust in an autonomous system\ncarries a price", "statement", self.fg, serif=True, weight="medium", line_spacing=1.15), C.GX, 470, "left")
        sub = self.place(self.text("Whether or not anyone budgets for it", "title", th.slate, serif=True, weight="medium"), C.GX, 665, "left")
        rule = self.rule(C.GX, 745, C.GX + 180, 745, th.accent, 6)
        self.at(T05 + 0.8)
        self.go(0.9, FadeIn(q, shift=UP * 0.1))
        self.at(T05 + 4.4)
        self.go(0.9, FadeIn(sub, shift=UP * 0.1))
        self.go(0.4, Create(rule))
