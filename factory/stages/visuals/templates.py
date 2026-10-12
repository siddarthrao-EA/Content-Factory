"""The 23 DataDomine templates (Rev 6 §6.6, Rev 6.1 §4.6 to 4.8), all drawn in Manim. One class per template.

Each takes the beat's content (title, text, items), spreads its steps over the beat's duration and
holds its last frame. Style comes from the theme; nothing here knows about a particular episode.
"""
import re

from manim import DashedVMobject, GrowFromEdge, ImageMobject, LaggedStart, Rectangle
from kit import DOWN, LEFT, RIGHT, UP, Beat, Create, FadeIn, H, M, P, U, VGroup, W

NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
CONTENT_W = W - 2 * M


def split_pair(item):
    """ "label: value" -> (label, value); an item without a colon is all label."""
    a, sep, b = item.partition(":")
    return (a.strip(), b.strip()) if sep else (item.strip(), "")


def number_in(s):
    m = NUMBER.search(s)
    return float(m.group(0).replace(",", "")) if m else None


class ArchitectureEvolve(Beat):
    """Stages of a system, left to right; each stage arrives in turn and the newest carries the accent."""

    def build(self):
        head, _ = self.heading()
        self.open_with(head)
        items = self.items[:6] or [self.body or "…"]
        n, gap = len(items), 46
        bw, bh, y = (CONTENT_W - (len(items) - 1) * gap) / len(items), 360, 360
        times, rt = self.schedule(n, lead=0.7)
        prev = None
        for i, (item, t) in enumerate(zip(items, times)):
            x = M + i * (bw + gap)
            b = self.box(x, y, bw, bh, self.th.accent)
            num = self.place(self.text(f"{i + 1:02d}", 24, self.th.accent, weight="semibold"), x + 28, y + 44, "left")
            if n <= 3:      # few stages: large type, centred in the box, so the text fills it (Rev 6.1 VZ-02)
                txt = self.para(item, 50 if n <= 2 else 42, bw - 100, max_lines=5)
                self.place(txt, x + 50, y + bh / 2 + 14, "left")
            else:
                txt = self.place(self.para(item, 34 if n <= 4 else 28, bw - 56, max_lines=7), x + 28, y + 86, "topleft")
            self.until(t)
            anims = [Create(b), FadeIn(num), FadeIn(txt, shift=UP * 0.08)]
            if prev is not None:
                anims += [prev.animate.set_stroke(color=self.fg), Create(self.arrow(x - gap + 6, y + bh / 2, x - 6, y + bh / 2, self.th.slate))]
            self.go(rt, *anims)
            prev = b


class ConceptDiagram(Beat):
    """An idea and its parts: the parts hang from one line, so they read as belonging together."""

    def build(self):
        head, _ = self.heading()
        self.open_with(head)
        items = self.items[:5] or [self.body or "…"]
        n, gap = len(items), 50
        bw = min(520, (CONTENT_W - (n - 1) * gap) / n)
        total = n * bw + (n - 1) * gap
        x0, yline, y, bh = (W - total) / 2, 330, 400, 300
        centres = [x0 + i * (bw + gap) + bw / 2 for i in range(n)]
        self.go(0.5, Create(self.rule(centres[0], yline, centres[-1] + 0.01, yline, self.th.accent, 4)))
        times, rt = self.schedule(n, lead=1.0)
        for item, cx, t in zip(items, centres, times):
            b = self.box(cx - bw / 2, y, bw, bh, self.fg)
            drop = self.rule(cx, yline, cx, y, self.th.accent, 4)
            txt = self.place(self.para(item, 42 if n <= 3 else 33, bw - 60, centre=True, max_lines=6), cx, y + bh / 2)
            self.until(t)
            self.go(rt, Create(drop), Create(b), FadeIn(txt, shift=UP * 0.08))


class ProcessFlow(Beat):
    """Numbered steps, top to bottom, joined by a line that grows as each step arrives."""

    def build(self):
        head, bottom = self.heading()
        self.open_with(head)
        items = self.items[:6] or [self.body or "…"]
        n = len(items)
        step = min(150, (H - 170 - bottom) / max(n, 1))
        top = self.centred(bottom, (n - 1) * step)
        times, rt = self.schedule(n, lead=0.7)
        for i, (item, t) in enumerate(zip(items, times)):
            cy = top + i * step
            ring = self.dot(M + 34, cy, 30, self.th.accent, width=4)
            num = self.place(self.text(str(i + 1), 28, self.th.accent, weight="semibold"), M + 34, cy)
            txt = self.place(self.para(item, 40 if n <= 4 else 33, CONTENT_W - 130, max_lines=2), M + 104, cy, "left")
            self.until(t)
            anims = [Create(ring), FadeIn(num), FadeIn(txt, shift=RIGHT * 0.1)]
            if i:
                anims.append(Create(self.rule(M + 34, cy - step + 32, M + 34, cy - 32, self.th.slate, 3)))
            self.go(rt, *anims)


class BarChart(Beat):
    """Horizontal bars. Each item is "label: value"; bar lengths follow the first number in each value."""

    def build(self):
        head, bottom = self.heading()
        self.open_with(head)
        rows = [split_pair(x) for x in (self.items[:6] or ["…"])]
        values = [number_in(v) for _, v in rows]
        if sum(v is not None for v in values) < 2:        # a chart of nothing is never drawn (Rev 6.1 VZ-04)
            raise SystemExit("bar_chart needs at least two items with a real number")
        biggest = max([v for v in values if v] or [1.0])
        n = len(rows)
        x_bar, max_bar = M + 470, CONTENT_W - 470 - 300
        step = min(150, (H - 170 - bottom - 100) / n)
        top = self.centred(bottom, (n - 1) * step)
        times, rt = self.schedule(n, lead=0.7)
        axis = self.rule(x_bar, top - 50, x_bar, top + (n - 1) * step + 50, self.th.slate, 2.5)
        self.go(0.4, Create(axis))
        for i, ((label, value), v, t) in enumerate(zip(rows, values, times)):
            cy = top + i * step
            lab = self.place(self.para(label, 34, 430, max_lines=2), M, cy, "left")
            self.until(t)
            if v:
                w = max(8, max_bar * v / biggest)
                bar = Rectangle(width=w / U, height=56 / U, stroke_width=0).set_fill(self.th.accent if v == biggest else self.fg, opacity=1)
                self.place(bar, x_bar + 1.5 + w / 2, cy)
                val = self.place(self.text(value, 34, weight="semibold", serif=True), x_bar + w + 24, cy, "left")
                self.go(rt, FadeIn(lab), GrowFromEdge(bar, LEFT), FadeIn(val))
            else:
                val = self.place(self.para(value or "no value", 30, max_bar + 250, self.th.slate, max_lines=2), x_bar + 24, cy, "left")
                self.go(rt, FadeIn(lab), FadeIn(val))


class Timeline(Beat):
    """Dated events along a line. Each item is "date: event"."""

    def build(self):
        head, _ = self.heading()
        self.open_with(head)
        rows = [split_pair(x) for x in (self.items[:6] or ["…"])]
        n, y = len(rows), 500
        seg = CONTENT_W / n
        xs = [M + seg * (i + 0.5) for i in range(n)]
        times, rt = self.schedule(n, lead=0.7)
        last_x = M
        for (date, event), x, t in zip(rows, xs, times):
            if not event:
                date, event = "", date
            line = self.rule(last_x, y, x + seg / 2, y, self.fg, 3.5)
            dot = self.dot(x, y, 13, self.th.accent, fill=self.th.accent)
            d = self.place(self.para(date, 44 if n <= 4 else 36, seg - 40, self.th.accent, serif=True, weight="medium", centre=True, max_lines=1), x, y - 74)
            e = self.place(self.para(event, 33 if n <= 4 else 27, seg - 44, centre=True, max_lines=6), x, y + 56, "top")
            self.until(t)
            self.go(rt, Create(line), FadeIn(dot, scale=0.5), FadeIn(d, shift=UP * 0.08), FadeIn(e, shift=UP * 0.08))
            last_x = x + seg / 2


class CostAccumulator(Beat):
    """A ledger: each line is "label: amount"; lines arrive in turn and the last amount carries the accent."""

    def build(self):
        head, bottom = self.heading()
        self.open_with(head)
        rows = [split_pair(x) for x in (self.items[:5] or ["…"])]
        if sum(number_in(a) is not None for _, a in rows) < 2:        # Rev 6.1 VZ-04
            raise SystemExit("cost_accumulator needs at least two amounts with a real number")
        n = len(rows)
        step = min(180, (H - 170 - bottom - 60) / n)
        top = self.centred(bottom, (n - 1) * step)
        times, rt = self.schedule(n, lead=0.7)
        for i, ((label, amount), t) in enumerate(zip(rows, times)):
            cy = top + i * step
            final = i == n - 1
            lab = self.place(self.para(label, 40, CONTENT_W * 0.5, max_lines=2), M, cy, "left")
            amt = self.para(amount or "", 68 if n <= 3 else 56, CONTENT_W * 0.45, self.th.accent if final else self.fg, serif=True, weight="medium", max_lines=1)
            self.place(amt, W - M - amt.width * U / 2, cy)
            line = self.rule(M, cy + step / 2 - 6, W - M, cy + step / 2 - 6, self.th.slate, 2 if not final else 0)
            self.until(t)
            self.go(rt, FadeIn(lab, shift=RIGHT * 0.1), FadeIn(amt, shift=LEFT * 0.1), *([Create(line)] if not final else []))


class BigNumber(Beat):
    """One number, alone. Text is the number as shown; the title says what it measures."""

    def build(self):
        num = self.text(self.body or "…", 300, serif=True, weight="medium")
        if num.width > 1500 / U:
            num.scale_to_fit_width(1500 / U)
        self.place(num, W / 2, 440)
        rule = self.rule(W / 2 - 60, 640, W / 2 + 60, 640, self.th.accent, 6)
        cap = self.place(self.para(self.title, 40, 1300, self.th.slate, centre=True, max_lines=2), W / 2, 690, "top")
        self.open_with(rt=0.3)
        self.go(0.6, FadeIn(num, scale=0.92))
        self.go(0.35, Create(rule))
        self.go(0.5, FadeIn(cap, shift=UP * 0.08))


class KineticText(Beat):
    """A phrase from the narration, arriving word by word."""

    def build(self):
        self.open_with(rt=0.3)
        from kit import wrap
        px, lines = 88, wrap(self.body or "…", 88, 1500, self.th.serif, "medium")
        while len(lines) > 4 and px > 52:
            px *= 0.92
            lines = wrap(self.body, px, 1500, self.th.serif, "medium")
        step = px * 1.32
        y = H / 2 - step * (len(lines) - 1) / 2 - 20
        words = []
        for i, line in enumerate(lines):
            row = self.place(self.text(line, px, serif=True, weight="medium", disable_ligatures=True), W / 2, y + i * step)
            at, glyphs = 0, list(row)
            for w in line.split():
                n = len(w)
                words.append(VGroup(*glyphs[at:at + n]) if len(glyphs) == len(line.replace(" ", "")) else None)
                at += n
            if words and words[-1] is None:          # glyph count did not match: reveal the line as a whole
                words = [w for w in words if w is not None] + [row]
        total = min(self.T * 0.6, 0.32 * len(words) + 0.4)
        self.go(max(0.4, total), LaggedStart(*[FadeIn(w, shift=UP * 0.12) for w in words], lag_ratio=0.35))


class ThesisCard(Beat):
    """The argument, or a key finding, as one sentence on a dark band."""
    DARK = True

    def build(self):
        txt = self.para(self.body or "…", 66, 1480, serif=True, weight="medium", max_lines=5)
        top = H / 2 - txt.height * U / 2
        self.place(txt, M + 40, H / 2, "left")
        bar = self.rule(M, top + 6, M, top + txt.height * U - 6, self.th.accent, 7)
        parts = [Create(bar)]
        if self.title:
            parts.append(FadeIn(self.place(self.text(self.title.upper(), 24, self.th.accent, weight="semibold"), M + 40, top - 56, "left")))
        self.open_with(rt=0.3)
        self.go(0.5, *parts)
        self.go(0.8, FadeIn(txt, shift=UP * 0.1))


class QuoteCard(Beat):
    """The words of a named person or document."""

    def build(self):
        mark = self.place(self.text("“", 260, self.th.accent, serif=True), M + 60, 300)
        quote = self.place(self.para(self.body or "…", 56, 1440, serif=True, max_lines=6), M + 40, 360, "topleft")
        y = 360 + quote.height * U + 80
        rule = self.rule(M + 40, y, M + 110, y, self.th.accent, 5)
        who = self.place(self.para(self.title, 34, 1200, weight="medium", max_lines=1), M + 134, y, "left")
        self.open_with(rt=0.3)
        self.go(0.5, FadeIn(mark, shift=DOWN * 0.1))
        self.go(0.9, FadeIn(quote, shift=UP * 0.1))
        self.go(0.5, Create(rule), FadeIn(who))


class DocumentHighlight(Beat):
    """A source document with one passage highlighted. (Pilot: a drawn page, not a capture of the real one.)"""

    def build(self):
        from kit import wrap
        px, pw, ph, top = 190, 1360, 740, 150
        page = self.box((W - pw) / 2, top, pw, ph, self.th.slate, r=6, width=2, fill="#FFFFFF")
        left = (W - pw) / 2 + 90
        doc = self.place(self.para(self.title.upper(), 23, pw - 180, self.th.slate, weight="semibold", max_lines=1), left, top + 70, "left")
        hr = self.rule(left, top + 110, left + pw - 180, top + 110, self.th.slate, 1.5)
        size, lines = 42, wrap(self.body or "…", 42, pw - 200, self.th.serif)
        while len(lines) > 6 and size > 28:
            size *= 0.93
            lines = wrap(self.body, size, pw - 200, self.th.serif)
        lines, step = lines[:7], size * 1.5
        y0 = top + ph / 2 - step * (len(lines) - 1) / 2 + 30

        def ghost(y, w):
            return self.place(Rectangle(width=w / U, height=12 / U, stroke_width=0).set_fill(self.th.slate, opacity=0.22), left + w / 2, y)

        ghosts = VGroup(*[ghost(y, w) for y, w in ((top + 160, pw - 180), (top + 196, pw - 320), (top + ph - 96, pw - 180), (top + ph - 60, pw - 460))
                          if y < y0 - step * 0.8 or y > y0 + step * (len(lines) - 0.2)])
        texts, marks = [], []
        for i, line in enumerate(lines):
            t = self.place(self.text(line, size, self.th.ink, serif=True), left, y0 + i * step, "left")
            m = Rectangle(width=t.width + 24 / U, height=size * 1.24 / U, stroke_width=0).set_fill(self.th.accent, opacity=0.28)
            m.move_to(t.get_center())
            texts.append(t)
            marks.append(m)
        self.open_with(rt=0.3)
        self.go(0.6, FadeIn(page, shift=UP * 0.1), FadeIn(doc), Create(hr), FadeIn(ghosts))
        self.go(0.6, *[FadeIn(t) for t in texts])
        sweep = min(max(self.T * 0.35, 0.6), 0.7 * len(marks) + 0.3)
        for m in marks:
            self.bring_to_back(m)
        self.bring_to_back(page)
        self.go(sweep, LaggedStart(*[GrowFromEdge(m, LEFT) for m in marks], lag_ratio=0.8))


class PhotoFrame(Beat):
    """A person or place, framed. Shows the picture when a licensed one is recorded; otherwise an empty frame."""

    def build(self):
        fw, fh, x, y = 520, 650, M + 40, 200
        frame = self.box(x, y, fw, fh, self.fg, r=4, width=3)
        image = self.d.get("image")
        if image:
            pic = ImageMobject(image)
            pic.scale(min(fw / U / pic.width, fh / U / pic.height) * 0.985).move_to(frame.get_center())
            inside = [FadeIn(pic)]
        else:
            fill = self.box(x, y, fw, fh, self.fg, r=4, width=0, fill=self.th.slate, fill_opacity=0.14)
            note = self.place(self.text("image to supply", 24, self.th.slate), x + fw / 2, y + fh / 2)
            inside = [FadeIn(fill), FadeIn(note)]
        tx = x + fw + 90
        bar = self.rule(tx, 400, tx + 72, 400, self.th.accent, 5)
        name = self.place(self.para(self.title or "…", 72, W - M - tx, serif=True, weight="medium", max_lines=2), tx, 440, "topleft")
        parts = [Create(bar), FadeIn(name, shift=UP * 0.1)]
        if self.body:
            parts.append(FadeIn(self.place(self.para(self.body, 36, W - M - tx, self.th.slate, max_lines=3), tx, 440 + name.height * U + 40, "topleft")))
        self.open_with(rt=0.3)
        self.go(0.7, Create(frame), *inside)
        self.go(0.7, *parts)


class RoleTriptych(Beat):
    """The three roles side by side, each with one line. Items are "Role: line"."""

    def build(self):
        head, bottom = self.heading()
        self.open_with(head)
        rows = [split_pair(x) for x in (self.items[:3] or ["Architect", "Engineer", "Principal"])]
        col = CONTENT_W / 3
        top = self.centred(bottom, 400)
        times, rt = self.schedule(len(rows), lead=0.7)
        for i, ((role, line), t) in enumerate(zip(rows, times)):
            x = M + i * col
            if not line:
                role, line = "", role
            r = self.place(self.para(role, 56, col - 80, serif=True, weight="medium", max_lines=1), x + 40, top + 30, "left")
            bar = self.rule(x + 40, top + 84, x + 112, top + 84, self.th.accent, 5)
            txt = self.place(self.para(line, 36, col - 90, max_lines=7), x + 40, top + 124, "topleft")
            anims = [FadeIn(r, shift=UP * 0.08), Create(bar), FadeIn(txt, shift=UP * 0.08)]
            if i:
                anims.append(Create(self.rule(x, top - 10, x, top + 400, self.th.slate, 2)))
            self.until(t)
            self.go(rt, *anims)


class ProvenanceTag(Beat):
    """The tag on its own (for review; in clips it is drawn by the template it belongs to)."""

    def build(self):
        self.open_with()


class ChapterCard(Beat):
    """Full-screen section title on a dark band, sized for the gap between sections."""
    DARK = True

    def build(self):
        title = self.para(self.title or "…", 92, 1500, serif=True, weight="medium", max_lines=2)
        self.place(title, M, H / 2 + 10, "left")
        y = H / 2 + 10 - title.height * U / 2 - 44
        self.go(0.3, Create(self.rule(M, y, M + 110, y, self.th.accent, 7)))
        self.go(0.45, FadeIn(title, shift=UP * 0.12))


class SourceCard(Beat):
    """Sources as a numbered list: one column, at most seven to a card, large enough to read (Rev 6.1 VZ-01).
    `first` is the number of the card's first source, so numbering runs on across cards."""

    def build(self):
        if not self.title:
            self.d["title"] = "Sources"
        head, bottom = self.heading(y=130)
        self.open_with(head)
        items = self.items[:8] or ["No sources recorded."]
        first = int(self.d.get("first") or 1)
        step = min(112, (H - 120 - bottom - 40) / len(items))
        px = 31 if len(items) <= 7 else 27
        rows = []
        for i, item in enumerate(items):
            y = bottom + 78 + i * step
            num = self.place(self.text(f"{first + i}", px, self.th.accent, weight="semibold"), M, y, "left")
            txt = self.place(self.para(item, px, CONTENT_W - 90, max_lines=2), M + 80, y, "left")
            rows.append(VGroup(num, txt))
        self.go(min(1.6, self.T * 0.4), LaggedStart(*[FadeIn(r, shift=UP * 0.06) for r in rows], lag_ratio=0.25))


class EventCard(Beat):
    """One dated event: the date large, and one line saying who did what (Rev 6.1 SB-01)."""

    def build(self):
        date = self.text(self.body or "…", 190, serif=True, weight="medium")
        if date.width > (CONTENT_W - 40) / U:
            date.scale_to_fit_width((CONTENT_W - 40) / U)
        self.place(date, M, 430, "left")
        top = 430 - date.height * U / 2
        bar = self.rule(M, top - 46, M + 110, top - 46, self.th.accent, 7)
        what = self.place(self.para(self.title, 52, CONTENT_W - 80, serif=True, max_lines=3), M, 430 + date.height * U / 2 + 70, "topleft")
        self.open_with(rt=0.3)
        self.go(0.35, Create(bar))
        self.go(0.6, FadeIn(date, shift=UP * 0.12))
        self.go(0.6, FadeIn(what, shift=UP * 0.08))


class FigureFrame(Beat):
    """One of the article's own figures, fitted on the channel's base colour with its caption. The fallback
    when a figure's diagram description fails its checks: never a placeholder (Rev 6.1 §4.7)."""

    def build(self):
        image = self.d.get("image")
        if not image:
            raise SystemExit("figure_frame needs the figure's image file")
        caption = self.body or self.title
        top, bottom = 70, H - (230 if caption else 130)
        pic = ImageMobject(image)
        pic.scale(min(CONTENT_W / U / pic.width, (bottom - top) / U / pic.height))
        pic.move_to(P(W / 2, (top + bottom) / 2))
        w, h = pic.width * U, pic.height * U
        frame = self.box(W / 2 - w / 2 - 3, (top + bottom) / 2 - h / 2 - 3, w + 6, h + 6, self.th.slate, r=4, width=2.5)
        parts = [FadeIn(pic), Create(frame)]
        if caption:
            cap = self.para(caption, 28, CONTENT_W - 60, self.th.slate, max_lines=2)
            parts.append(FadeIn(self.place(cap, M, bottom + 62, "left")))
        self.open_with(rt=0.3)
        self.go(0.7, *parts)


class FigureDiagram(Beat):
    """One of the article's figures, redrawn from a description and built up in stages (Rev 6.1 §4.7).

    data["diagram"]: zones side by side, boxes inside zones or outside them, arrows, and a boundary line
    between two zones that can carry a gate. data["stages"]: [{"at": seconds, "show": [ids]}]: each stage
    appears when its sentence is spoken, and the newest part carries the accent colour. The layout is
    fixed so that any description within the limits fits the screen."""

    ZONE_TOP, ZONE_H, OUT_Y, OUT_H = 235, 480, 800, 92

    def build(self):
        d = self.d.get("diagram") or {}
        zones, boxes = list(d.get("zones", []))[:3], list(d.get("boxes", []))
        if not zones and len(boxes) < 2:
            raise SystemExit("figure_diagram needs at least one zone or two boxes")
        self.d["title"] = d.get("title") or self.title
        head, _ = self.heading(y=118)
        self.open_with(head)
        between = (d.get("boundary") or {}).get("between") or []
        gate = (d.get("boundary") or {}).get("gate") or ""
        zid = [z["id"] for z in zones]
        cut = zid.index(between[0]) if len(between) == 2 and between[0] in zid else None     # the boundary follows this zone
        rect, parts = {}, {}                                   # id -> (x, y, w, h);  id -> (lines, texts)

        # ---- zones
        gaps = [150 if cut == i else 60 for i in range(len(zones) - 1)]
        zw = (CONTENT_W - sum(gaps)) / max(1, len(zones))
        x = M
        for i, z in enumerate(zones):
            rect[z["id"]] = (x, self.ZONE_TOP, zw, self.ZONE_H)
            frame = self.box(x, self.ZONE_TOP, zw, self.ZONE_H, self.fg, r=14, width=3.5)
            label = self.place(self.para(z["label"].upper(), 25, zw - 60, weight="semibold", centre=True, max_lines=2), x + zw / 2, self.ZONE_TOP + 52)
            texts = [label]
            if z.get("note"):
                texts.append(self.place(self.para(z["note"], 27, zw - 70, self.th.slate, centre=True, max_lines=2), x + zw / 2, self.ZONE_TOP + 122))
            parts[z["id"]] = ([frame], texts)
            inside = [b for b in boxes if b.get("zone") == z["id"]][:3]
            bh, bw, gap = 76, zw - 90, 30
            y0 = self.ZONE_TOP + 172 + max(0, (self.ZONE_H - 190 - len(inside) * bh - (len(inside) - 1) * gap) / 2)
            for k, b in enumerate(inside):
                by = y0 + k * (bh + gap)
                rect[b["id"]] = (x + 45, by, bw, bh)
                parts[b["id"]] = ([self.box(x + 45, by, bw, bh, self.fg, r=10, width=3)],
                                  [self.place(self.para(b["label"], 30, bw - 40, centre=True, max_lines=2), x + zw / 2, by + bh / 2)])
            if i < len(gaps):
                x += zw + gaps[i]

        # ---- the boundary, with its gate
        if cut is not None:
            bx = rect[zid[cut]][0] + zw + 75
            line = self.rule(bx, self.ZONE_TOP - 34, bx, self.ZONE_TOP + self.ZONE_H + 34, self.fg, 5)
            lines, texts = [line], []
            if gate:
                gw, gh, gy = 132, 150, self.ZONE_TOP + self.ZONE_H / 2 - 75
                lines.append(self.box(bx - gw / 2, gy, gw, gh, self.fg, r=12, width=4, fill=self.bg))
                texts.append(self.place(self.para(gate.upper(), 23, gw - 22, weight="semibold", centre=True, max_lines=3), bx, gy + gh / 2))
            rect["boundary"] = (bx - 66, self.ZONE_TOP + self.ZONE_H / 2 - 75, 132, 150)
            parts["boundary"] = (lines, texts)

        # ---- parts that stand outside the zones: a row underneath, each under what it connects to
        arrows = [a for a in d.get("arrows", []) if a.get("from") != a.get("to")]
        outside = [b for b in boxes if not b.get("zone") or b["zone"] not in zid][:4]
        if not zones:
            outside = boxes[:4]
        ow = min(360, (CONTENT_W - (len(outside) - 1) * 40) / max(1, len(outside)))
        oy = self.OUT_Y if zones else 430

        def partner_x(b):
            for a in arrows:
                other = a["to"] if a["from"] == b["id"] else a["from"] if a["to"] == b["id"] else None
                if other in rect:
                    r = rect[other]
                    return r[0] + r[2] / 2
            return None
        want = [partner_x(b) for b in outside]
        spread = [M + ow / 2 + i * (CONTENT_W - ow) / max(1, len(outside) - 1) if len(outside) > 1 else W / 2 for i in range(len(outside))]
        centres = sorted(zip([w if w is not None else s for w, s in zip(want, spread)], range(len(outside))))
        placed, last = {}, M - 40
        for cx, i in centres:                                   # left to right, never overlapping, never off the screen
            left = max(cx - ow / 2, last + 40)
            placed[i] = left
            last = left + ow
        over = last - (W - M)
        if over > 0:
            for i in placed:
                placed[i] = max(M, placed[i] - over)
            keys = [i for _, i in centres]
            for a, b_ in zip(keys, keys[1:]):
                placed[b_] = max(placed[b_], placed[a] + ow + 40)
        for i, b in enumerate(outside):
            rect[b["id"]] = (placed[i], oy, ow, self.OUT_H)
            parts[b["id"]] = ([self.box(placed[i], oy, ow, self.OUT_H, self.fg, r=46, width=3)],
                              [self.place(self.para(b["label"], 30, ow - 50, centre=True, max_lines=2), placed[i] + ow / 2, oy + self.OUT_H / 2)])

        # ---- arrows, edge to edge
        for a in arrows:
            if a["from"] not in rect or a["to"] not in rect:
                continue
            (x1, y1, w1, h1), (x2, y2, w2, h2) = rect[a["from"]], rect[a["to"]]
            lo, hi = max(x1, x2), min(x1 + w1, x2 + w2)
            if hi - lo > 40:                                    # one above the other: a vertical arrow
                ax = (lo + hi) / 2
                p, q = ((ax, y1), (ax, y2 + h2)) if y1 > y2 else ((ax, y1 + h1), (ax, y2))
                label_at, anchor = (ax + 16, (p[1] + q[1]) / 2), "left"
            else:                                               # side by side: a horizontal arrow, low enough to clear a gate
                top, bot = max(y1, y2), min(y1 + h1, y2 + h2)
                ay = (top + bot) / 2 if bot - top > 30 else (y1 + h1 / 2 + y2 + h2 / 2) / 2
                if a["from"] in zid and a["to"] in zid:
                    ay = self.ZONE_TOP + self.ZONE_H - 44
                p, q = ((x1 + w1, ay), (x2, ay)) if x1 < x2 else ((x1, ay), (x2 + w2, ay))
                if bot - top <= 30:
                    p, q = (p[0], y1 + h1 / 2), (q[0], y2 + h2 / 2)
                label_at, anchor = ((p[0] + q[0]) / 2, min(p[1], q[1]) - 22), "centre"
            texts = []
            if a.get("label"):
                texts.append(self.place(self.para(a["label"], 23, 300, self.th.slate, centre=(anchor == "centre"), max_lines=2), *label_at, anchor))
            parts[f"{a['from']}>{a['to']}"] = ([self.arrow(*p, *q, self.fg, 3.5)], texts)

        # ---- stages: each appears with its sentence; the newest carries the accent
        stages = [s for s in (self.d.get("stages") or []) if any(k in parts for k in s.get("show", []))]
        shown = {k for s in stages for k in s["show"]}
        rest = [k for k in parts if k not in shown]
        if not stages:
            stages = [{"at": 0.0, "show": rest}]
        elif rest:
            stages[-1] = {**stages[-1], "show": list(stages[-1]["show"]) + rest}
        newest = []
        for i, st in enumerate(stages):
            self.until(max(0.7 if i == 0 else 0.0, float(st.get("at") or 0.0)))
            anims = [(m.animate.set_color(self.fg) if arrow else m.animate.set_stroke(color=self.fg)) for m, arrow in newest]
            newest = []
            for k in st["show"]:
                if k not in parts:
                    continue
                lines, texts = parts.pop(k)
                for m in lines:
                    m.set_stroke(color=self.th.accent)
                    if k.count(">"):
                        m.set_color(self.th.accent)
                    anims.append(Create(m))
                    newest.append((m, bool(k.count(">"))))
                anims += [FadeIn(t, shift=UP * 0.06) for t in texts]
            if anims:
                self.go(0.7, *anims)


class PlaceholderCard(Beat):
    """Shown when no template fits, or a beat failed its checks. States plainly what is needed."""

    def build(self):
        frame = DashedVMobject(self.box(M, 150, CONTENT_W, H - 330, self.th.slate, r=10, width=3), num_dashes=90)
        kicker = self.place(self.text("TEMPLATE NEEDED", 26, self.th.accent, weight="semibold"), M + 70, 240, "left")
        wanted = self.d.get("wanted") or ""
        sub = self.place(self.text(f"planned as: {wanted}" if wanted and wanted != "template_needed" else "no template in the menu fits this beat",
                                   24, self.th.slate), M + 70, 284, "left")
        what = self.body or self.title or "No description was given."
        txt = self.place(self.para(what, 46, CONTENT_W - 140, serif=True, max_lines=4), M + 70, 350, "topleft")
        parts = [FadeIn(frame), FadeIn(kicker), FadeIn(sub), FadeIn(txt)]
        y = 350 + txt.height * U + 50
        if self.body and self.title:
            parts.append(FadeIn(self.place(self.para(self.title, 30, CONTENT_W - 140, self.th.slate, max_lines=1), M + 70, y, "topleft")))
            y += 60
        for item in self.items[:5]:
            if y > H - 250:
                break
            row = self.place(self.para("· " + item, 28, CONTENT_W - 140, max_lines=1), M + 70, y, "topleft")
            parts.append(FadeIn(row))
            y += 46
        self.open_with(rt=0.2)
        self.go(0.5, *parts)


class TextCard(Beat):
    """What a beat shows when no template fits it: its own narration as plain text, so the screen still says
    what the voice says. Placed by the engine, never picked by the model (Rev 6.3)."""

    def build(self):
        w = CONTENT_W - 140
        main = self.para(self.body or "…", 54, w, serif=True, weight="medium", max_lines=5)
        rest = [self.para(x, 32, w, self.th.slate, max_lines=3) for x in self.items[:2]]
        self.place(main, M + 70, 200, "topleft")
        y = 200 + main.height * U + 38
        for r in rest:
            self.place(r, M + 70, y, "topleft")
            y += r.height * U + 38
        block = VGroup(main, *rest)
        block.shift(DOWN * block.get_center()[1])                  # centred on the frame, whatever the real heights were
        top, bottom = H / 2 - block.get_top()[1] * U, H / 2 - block.get_bottom()[1] * U
        bar = self.rule(M + 20, top + 6, M + 20, bottom - 6, self.th.accent, 7)
        self.open_with(rt=0.3)
        self.go(0.5, Create(bar))
        self.go(0.8, FadeIn(main, shift=UP * 0.1))
        for r in rest:
            self.go(0.5, FadeIn(r, shift=UP * 0.06))


class SponsorCard(Beat):
    DARK = True

    def build(self):
        k = self.place(self.text("SPONSOR", 26, self.th.accent, weight="semibold"), M, H / 2 - 90, "left")
        t = self.place(self.para(self.body or "[SPONSOR SLOT]", 84, 1500, serif=True, weight="medium", max_lines=2), M, H / 2 + 10, "left")
        self.go(0.5, FadeIn(k), FadeIn(t, shift=UP * 0.1))


class EndScreen(Beat):
    DARK = True

    def build(self):
        b = self.th.brand
        name = self.place(self.text(b.get("name", ""), 110, serif=True, weight="medium"), M, 330, "left")
        bar = self.rule(M, 440, M + 110, 440, self.th.accent, 7)
        promise = self.place(self.text(b.get("promise", ""), 38, self.th.slate), M, 500, "left")
        url = self.place(self.text(b.get("url", ""), 34, self.th.accent, weight="semibold"), M, 880, "left")
        nxt = self.box(W - M - 640, 300, 640, 360, self.th.slate, r=8, width=2.5)
        label = self.place(self.text("NEXT", 24, self.th.accent, weight="semibold"), W - M - 600, 350, "left")
        what = self.place(self.para(self.body or "[NEXT EPISODE]", 40, 560, serif=True, max_lines=4), W - M - 600, 400, "topleft")
        self.go(0.7, FadeIn(name, shift=UP * 0.1), Create(bar))
        self.go(0.5, FadeIn(promise), FadeIn(url))
        self.go(0.6, Create(nxt), FadeIn(label), FadeIn(what))


class BrandIntroOutro(Beat):
    """The channel's opening card: wordmark, promise, and the episode's title."""

    def build(self):
        b = self.th.brand
        name = self.place(self.text(b.get("name", ""), 130, serif=True, weight="medium"), W / 2, 430)
        bar = self.rule(W / 2 - 70, 545, W / 2 + 70, 545, self.th.accent, 7)
        promise = self.place(self.text(b.get("promise", "").upper(), 26, self.th.slate, weight="semibold"), W / 2, 600)
        self.go(0.7, FadeIn(name, shift=UP * 0.12))
        self.go(0.4, Create(bar))
        self.go(0.5, FadeIn(promise))
        if self.title:
            self.go(0.6, FadeIn(self.place(self.para(self.title, 40, 1400, serif=True, centre=True, max_lines=2), W / 2, 720, "top"), shift=UP * 0.08))


class ComponentBoard(Beat):
    """A review board of the shared components, drawn by the real engine (Gate A). Not in the menu; the gallery draws it."""

    def build(self):
        import components as C
        b = self.d.get("board", "A")
        self.add(C.tag_bar(self))
        self.add(self.place(self.text("Shared components, board " + b + " (engine)", "label", self.fg, weight="semibold"), C.GX, 118, "left"))
        if b == "A":
            self.add(self.place(self.text("NODE: 320 x 240. Inactive, active, dim, no icon.", "caption", self.th.slate), C.GX, 170, "left"))
            for i, (st, lab, tg, ic) in enumerate([("inactive", "Model", "CONFIDENCE 0.91", "ai"), ("active", "Decision", "HUMAN REVIEW", "law"),
                                                   ("dim", "Regulator", "AUDIT TRAIL", "regulator"), ("inactive", "Vendor", "NO ICON", None)]):
                self.add(C.node(self, C.GX + i * 410, 210, lab, tg, ic, st))
            self.add(self.place(self.text("CONNECTOR: labelled, numbered, not allowed, blocked, active.", "caption", self.th.slate), C.GX, 530, "left"))
            kinds = [("solid", "READS", None), ("solid", None, 1), ("dashed", None, None), ("blocked", None, None), ("active", None, None)]
            for i, (k, lab, n) in enumerate(kinds):
                x = C.GX + i * 330
                self.add(C.connector(self, (x + (30 if n else 0), 640), (x + 270, 640), k, lab, n))
            self.add(self.place(self.text("BADGE, CHIP, TAG, and a source line.", "caption", self.th.slate), C.GX, 740, "left"))
            for i in range(3):
                self.add(C.badge(self, C.GX + 22 + i * 64, 810, i + 1))
            self.add(C.chip(self, C.GX + 220, 785, "ACTORS")); self.add(C.chip(self, C.GX + 440, 785, "HUMAN GATE"))
            self.add(C.footer(self, source="AAA annual survey"))
        else:
            self.add(self.place(self.text("ZONE with a tab, and a GATE chip centred on the boundary.", "caption", self.th.slate), C.GX, 170, "left"))
            zw, zy, zh = 650, 250, 330
            self.add(C.zone(self, C.GX, zy, zw, zh, "Risk zone"))
            self.add(C.zone(self, C.GX + zw + 300, zy, zw, zh, "Uncertainty zone", self.th.accent))
            for k, (lab, tg, ic, st) in enumerate([("Pricing", "AUTOMATED", "ai", "inactive"), ("Model", "MEASURED", "chart", "inactive")]):
                self.add(C.node(self, C.GX + 30 + k * 310, zy + 60, lab, tg, ic, st, w=280))
            for k, (lab, tg, ic, st) in enumerate([("Judgement", "HUMAN-OWNED", "person", "active"), ("Regulator", "ENFORCES", "regulator", "inactive")]):
                self.add(C.node(self, C.GX + zw + 330 + k * 310, zy + 60, lab, tg, ic, st, w=280))
            self.add(C.gate(self, C.GX + zw + 150, zy - 30, zy + zh + 30))
            self.add(C.footer(self, provenance="Analysis"))


TEMPLATES = {
    "architecture_evolve": ArchitectureEvolve, "concept_diagram": ConceptDiagram, "process_flow": ProcessFlow,
    "bar_chart": BarChart, "timeline": Timeline, "cost_accumulator": CostAccumulator,
    "big_number": BigNumber, "kinetic_text": KineticText, "thesis_card": ThesisCard, "quote_card": QuoteCard,
    "document_highlight": DocumentHighlight, "photo_frame": PhotoFrame, "role_triptych": RoleTriptych,
    "provenance_tag": ProvenanceTag, "chapter_card": ChapterCard, "source_card": SourceCard,
    "event_card": EventCard, "figure_diagram": FigureDiagram, "figure_frame": FigureFrame,
    "placeholder_card": PlaceholderCard, "text_card": TextCard, "sponsor_card": SponsorCard, "end_screen": EndScreen,
    "brand_intro_outro": BrandIntroOutro, "components_board": ComponentBoard,
}


def _parts_row(base):
    """concept_diagram drew an idea and its parts with no arrows between them: the same renderer, without links."""
    class PartsRow(base):
        def source(self):
            self.d["links"] = False
            return super().source()
    return PartsRow


def _families():
    """The Rev 7 families replace the older templates of the same job. The old names stay as aliases, so storyboards
    already on disk (ep01, ep02) draw in the new look when Visuals is run again."""
    from families import FAMILY_TEMPLATES as F
    from data_families import DATA_TEMPLATES as D
    from diagrams import Diagram
    TEMPLATES.update(F)
    TEMPLATES.update(D)
    TEMPLATES.update({"big_number": F["number"], "event_card": F["event"], "timeline": F["event"],
                      "thesis_card": F["statement"], "kinetic_text": F["statement"], "text_card": F["statement"],
                      "quote_card": F["evidence"], "photo_frame": F["slot"], "brand_intro_outro": F["intro_card"],
                      "bar_chart": D["chart"], "cost_accumulator": D["chart"], "role_triptych": D["comparison"],
                      "diagram": Diagram, "figure_diagram": Diagram, "process_flow": Diagram, "architecture_evolve": Diagram,
                      "concept_diagram": _parts_row(Diagram)})
    from sceneclip import SceneClip                      # Rev 8: one clip for a scene; draws the other templates step by step
    TEMPLATES["scene_clip"] = SceneClip


_families()
