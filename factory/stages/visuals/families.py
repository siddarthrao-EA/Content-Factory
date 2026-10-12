"""The simple families and the chrome cards (Rev 7 section 12, build plan WP 2), drawn from the shared components.

Statement, Number, Event and timeline, Evidence, Slot, then the cards that sit outside the narration (intro, chapter,
sources, sponsor, end screen, next episode). Runs ONLY in the visuals environment. Every class takes the beat's own fields
(title, text, items, tag) and draws on the light base with the red highlight; sizes come from the type scale.
"""
import re

import components as C
from kit import DOWN, RIGHT, UP, Beat, Create, FadeIn, H, P, U, VGroup, W, wrap
from manim import DashedLine, Line, LaggedStart, Rectangle, RoundedRectangle

NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
CW = W - 2 * C.GX                                   # content width, 1680


def pair_of(item):
    """ "233: 2024" -> ("233", "2024"); None unless the left side holds a digit."""
    a, sep, b = item.partition(":")
    return (a.strip(), b.strip()) if sep and any(c.isdigit() for c in a) else None


def slot_box(b, x, y, w, h):
    """The empty frame for a picture or a logo: tinted, with a dashed line along the top edge."""
    frame = RoundedRectangle(corner_radius=14 / U, width=w / U, height=h / U, stroke_color=b.th.slate, stroke_width=3)
    frame.set_fill(b.th.tint, opacity=1)
    b.place(frame, x + w / 2, y + h / 2)
    dash = DashedLine(P(x + 14, y + 12), P(x + w - 14, y + 12), color=b.th.slate, stroke_width=2, dash_length=12 / U, dashed_ratio=0.55)
    return VGroup(frame, dash)


class Family(Beat):
    """Shared set-up: the red tag, the title and measure line, the footer, then `draw`."""

    def head(self, title=None, measure=None):
        group, bottom = C.frame_head(self, title, measure)
        return group, bottom


# ---- 1 Statement --------------------------------------------------------------------------------
class Statement(Family):
    """A claim in words: serif, left aligned, a red rule beneath. 96 px up to eight words, otherwise 64."""

    def build(self):
        head, _ = self.head(self.title or None)
        text = self.body or "…"
        px = "stat" if len(text.split()) <= 8 else "statement"
        txt = self.para(text, px, 1380, serif=True, weight="medium", max_lines=4)
        h = txt.height * U
        top = max(C.CONTENT_TOP, (H - h) / 2 - 40)
        self.place(txt, C.GX, top + h / 2, "left")
        rule = self.rule(C.GX, top + h + 44, C.GX + 180, top + h + 44, self.th.accent, 6)
        self.open_with(head, rt=0.4)
        self.go(0.8, FadeIn(txt, shift=UP * 0.1))
        self.go(0.35, Create(rule))


# ---- 2 Number -----------------------------------------------------------------------------------
class Number(Family):
    """A figure and what it is compared with. text: the number as shown; title: what it measures;
    items: the baseline ("on 2024"), or two "value: label" items for a pair; pictogram: {"count", "of", "icon"}."""

    def build(self):
        head, _ = self.head(self.title or None, self.d.get("measure") or None)
        pairs = [p for p in map(pair_of, self.items) if p][:2]
        baseline = next((i for i in self.items if not pair_of(i)), "")
        picto = self.d.get("pictogram")
        parts, y = [], 400
        if picto:
            self.pictogram(picto, parts)
            y = 700
        else:
            left_w = 700 if len(pairs) == 2 else CW
            if self.body:
                num = self.text(self.body, "hero", self.th.accent_text, serif=True, weight="medium")
                if num.width > left_w / U:
                    num.scale_to_fit_width(left_w / U)
                self.place(num, C.GX, 400, "left")
                parts.append(num)
                if baseline:
                    parts.append(self.place(self.caps(baseline, "label", self.fg, weight="medium"), C.GX, 400 + num.height * U / 2 + 54, "left"))
            if len(pairs) == 2:
                x0 = 1000 if self.body else C.GX + 300
                for i, (v, label) in enumerate(pairs):
                    cx = x0 + i * 480
                    last = i == 1
                    n = self.text(v, "stat", self.th.accent_text if last else self.th.grey, serif=True, weight="medium")
                    if n.width > 340 / U:
                        n.scale_to_fit_width(340 / U)
                    parts.append(self.place(n, cx, 400))
                    parts.append(self.place(self.text(label, "label", self.fg if last else self.th.slate), cx, 400 + 76))
                mid = x0 + 240
                parts.append(C.connector(self, (mid - 90, 400), (mid + 90, 400), "solid"))
            elif not self.body and pairs:
                v, label = pairs[0]
                parts.append(self.place(self.text(v, "hero", self.th.accent_text, serif=True, weight="medium"), C.GX, 400, "left"))
                parts.append(self.place(self.text(label, "label"), C.GX, 520, "left"))
        self.open_with(head, rt=0.4)
        if parts:
            self.go(0.7, LaggedStart(*[FadeIn(p, shift=UP * 0.08) for p in parts], lag_ratio=0.35))

    def pictogram(self, spec, parts):
        """`count` of `of` icons filled in red, the rest grey outlines, in rows of up to ten."""
        count, total = int(spec.get("count", 1)), max(1, min(int(spec.get("of", 10)), 50))
        key = spec.get("icon", "person")
        per_row = min(total, 10)
        gap = 150
        for i in range(total):
            on = i < count
            ic = C.icon(self, key, "fill" if on else "regular", self.th.accent if on else self.th.grey, 96)
            if ic is None:
                self.warn(f"no icon for {key}: drawn as dots")
                ic = self.dot(0, 0, 40, self.th.accent if on else self.th.grey, fill=self.th.accent if on else None)
            r, c = divmod(i, per_row)
            parts.append(self.place(ic, C.GX + 60 + c * gap, 340 + r * 150))
        if self.body:
            parts.append(self.place(self.text(self.body, "stat", self.th.accent_text, serif=True, weight="medium"), C.GX, 340 + (-(-total // per_row)) * 150 + 40, "left"))


# ---- 3 Event and timeline -----------------------------------------------------------------------
class Event(Family):
    """One dated action (text: the date, title: who did what), a ruler of two to six dated items (items: "date: event"),
    or both: the event large above, the ruler beneath. Without a date the title becomes the heading."""

    def build(self):
        rows = []
        for it in self.items[:6]:
            a, sep, b = it.partition(":")
            rows.append((a.strip(), b.strip()) if sep else ("", it.strip()))
        head, _ = self.head(None if self.body else (self.title or None))
        parts, stops = [], []
        if self.body:
            y = 330 if rows else 440
            date = self.text(self.body.upper(), "stat", self.th.accent_text, serif=True, weight="medium")
            if date.width > CW / U:
                date.scale_to_fit_width(CW / U)
            parts.append(self.place(date, C.GX, y, "left"))
            if self.title:
                lines = wrap(self.title.upper(), 36, 1000, self.th.sans, "medium")[:3]
                for i, ln in enumerate(lines):
                    parts.append(self.place(self.text(ln, "label", self.fg, weight="medium"), C.GX, y + 86 + i * 46, "left"))
        axis = None
        if rows:
            n = len(rows)
            ry = 700 if self.body else 520
            seg = CW / n
            axis = self.rule(C.GX, ry, C.GX + CW, ry, self.th.slate, 3)
            for i, (date, ev) in enumerate(rows):
                x = C.GX + 20 + i * seg
                current = i == 0 if self.body else i == n - 1
                col = self.th.accent if current else self.th.ink
                g = [self.dot(x, ry, 11, col, fill=col)]
                if date:
                    g.append(self.place(self.text(C.fit(self, date.upper(), "caption", seg - 40, mono=True), "caption", self.th.slate, mono=True), x, ry - 54, "left"))
                if ev:
                    g.append(self.place(self.para(ev.upper(), "caption", seg - 60, weight="medium", max_lines=3), x, ry + 30, "topleft"))
                stops.append(VGroup(*g))
        self.open_with(head, rt=0.4)
        if parts:
            self.go(0.7, LaggedStart(*[FadeIn(p, shift=UP * 0.08) for p in parts], lag_ratio=0.3))
        if axis is not None:
            self.go(0.5, Create(axis))
            times, rt = self.schedule(len(stops), lead=0.3)
            for g, t in zip(stops, times):
                self.until(t)
                self.go(rt, FadeIn(g, shift=UP * 0.06))


# ---- 9 Evidence ---------------------------------------------------------------------------------
class Evidence(Family):
    """Words a source actually says. text: the passage word for word; title: the speaker; items[0]: the source."""

    def build(self):
        head, _ = self.head(None)
        x, w = C.GX, CW
        quote = self.para(self.body or "…", "statement", w - 360, serif=True, weight="medium", max_lines=6)
        credit = 56 + (52 if self.title else 0) + (52 if self.items else 0)
        h = min(C.CONTENT_BOTTOM - 180, quote.height * U + credit + 150)
        y = max(170, (H - h) / 2 - 40)
        card = RoundedRectangle(corner_radius=16 / U, width=w / U, height=h / U, stroke_color=self.th.line, stroke_width=2).set_fill(self.th.surface, opacity=1)
        self.place(card, x + w / 2, y + h / 2)
        mark = self.place(self.text("“", "hero", self.th.accent_text, serif=True, weight="semibold"), x + 80, y + 120)
        self.place(quote, x + 190, y + 80, "topleft")
        qy = y + 80 + quote.height * U + 64
        parts = []
        if self.title:
            parts.append(self.place(self.text(C.fit(self, self.title, "label", w - 380, weight="medium"), "label", self.fg, weight="medium"), x + 190, qy, "left"))
        if self.items:
            parts.append(self.place(self.text(C.fit(self, self.items[0], "caption", w - 380), "caption", self.th.slate), x + 190, qy + (52 if self.title else 0), "left"))
        self.open_with(head, rt=0.4)
        self.go(0.5, FadeIn(card), FadeIn(mark, shift=DOWN * 0.1))
        self.go(0.9, FadeIn(quote, shift=UP * 0.1))
        if parts:
            self.go(0.5, *[FadeIn(p) for p in parts])


# ---- 10 Slot ------------------------------------------------------------------------------------
class Slot(Family):
    """A person, place or object. title: the label (name and dates); text: the caption. Shows the picture when a licensed
    one is recorded; otherwise an empty slot the editor fills in Resolve."""

    def build(self):
        head, _ = self.head(None)
        x, y, w, h = 238, 160, 1444, 700
        image = self.d.get("image")
        parts = []
        if image:
            from manim import ImageMobject
            pic = ImageMobject(image)
            pic.scale(min(w / U / pic.width, h / U / pic.height))
            self.place(pic, x + w / 2, y + h / 2)
            frame = self.box(x + w / 2 - pic.width * U / 2, y + h / 2 - pic.height * U / 2, pic.width * U, pic.height * U, self.th.line, r=4, width=2)
            parts += [pic, frame]
        else:
            parts.append(slot_box(self, x, y, w, h))
            mark = C.icon(self, "image", "regular", self.th.slate, 96)
            if mark is not None:
                parts.append(self.place(mark, x + w / 2, y + 250))
            if self.body:
                parts.append(self.place(self.text(C.fit(self, self.body.upper(), "caption", w - 120, mono=True), "caption", self.fg, mono=True), x + w / 2, y + 400))
            parts.append(self.place(self.text("IMAGE SLOT: ADD IN RESOLVE", "caption", self.th.slate, mono=True), x + w / 2, y + 450))
        if self.title:
            chip = C.chip(self, x, y + h + 40, C.fit(self, self.title.upper(), "caption", w - 60, caps=True))
            parts.append(chip)
        self.open_with(head, rt=0.4)
        self.go(0.7, *[FadeIn(p) for p in parts])


# ---- the cards outside the narration ------------------------------------------------------------
class IntroCard(Family):
    """The channel's opening card: wordmark, red rule, promise, and the episode's title."""

    def build(self):
        b = self.th.brand
        name = self.place(self.text(b.get("name", ""), "hero", self.fg, serif=True, weight="semibold"), W / 2, 380)
        rule = self.rule(W / 2 - 90, 490, W / 2 + 90, 490, self.th.accent, 5)
        promise = self.place(self.text(b.get("promise", "").upper(), "caption", self.th.slate, mono=True), W / 2, 556)
        self.go(0.7, FadeIn(name, shift=UP * 0.12))
        self.go(0.4, Create(rule))
        self.go(0.5, FadeIn(promise))
        if self.title:
            t = self.para(self.title, "statement", 1500, serif=True, weight="medium", centre=True, max_lines=2)
            self.go(0.6, FadeIn(self.place(t, W / 2, 700, "top"), shift=UP * 0.08))


class ChapterCard(Family):
    """A section title in the gap between sections. Optional chapter and of: "CHAPTER 3 OF 7" and a progress rule."""

    def build(self):
        n, of = self.d.get("chapter"), self.d.get("of")
        kicker = f"CHAPTER {n} OF {of}" if n and of else ""
        title = self.para(self.title or "…", "stat", 1500, serif=True, weight="semibold", max_lines=2)
        h = title.height * U
        top = (H - h) / 2 - 40
        self.place(title, C.GX, top + h / 2, "left")
        parts = [C.tag_bar(self, C.GX, top - 90)]
        if kicker:
            parts.append(self.place(self.text(kicker, "caption", self.th.slate, mono=True), C.GX, top - 40, "left"))
        ry = top + h + 56
        base = self.rule(C.GX, ry, C.GX + CW, ry, self.th.line, 3)
        share = (int(n) / int(of)) if n and of else 0.2
        red = self.rule(C.GX, ry, C.GX + CW * min(1, max(0.05, share)), ry, self.th.accent, 4)
        self.go(0.4, *[FadeIn(p) for p in parts], Create(base))
        self.go(0.5, FadeIn(title, shift=UP * 0.12))
        self.go(0.5, Create(red))


class SourceCard(Family):
    """Sources as a numbered list: at most seven to a card. `first` is the number of the card's first source."""

    def build(self):
        items = self.items[:7] or ["No sources recorded."]
        total = self.d.get("of")
        title = (self.title or "Sources").upper()
        head, bottom = self.head(title if not total else f"{title} ({self.d.get('part', 1)} OF {total})")
        first = int(self.d.get("first") or 1)
        step = min(102, (C.CONTENT_BOTTOM - 260) / len(items))
        rows = []
        for i, item in enumerate(items):
            cy = 290 + i * step
            num = self.place(self.text(f"{first + i:02d}", "caption", self.th.accent_text, mono=True), C.GX, cy, "left")
            txt = self.place(self.text(C.fit(self, item, "label", CW - 110), "label", self.fg), C.GX + 100, cy, "left")
            rule = self.rule(C.GX + 100, cy + step / 2 - 4, C.GX + CW, cy + step / 2 - 4, self.th.line, 2)
            rows.append(VGroup(num, txt, rule))
        self.open_with(head, rt=0.4)
        self.go(min(1.8, self.T * 0.4), LaggedStart(*[FadeIn(r, shift=UP * 0.06) for r in rows], lag_ratio=0.25))


class SponsorCard(Family):
    """"Presented by" and the sponsor. With a name it is shown large; without, a logo slot the editor fills in Resolve."""

    def build(self):
        kicker = self.place(self.text("SPONSOR", "caption", self.th.slate, mono=True), C.GX, 160, "left")
        bar = C.tag_bar(self)
        parts = [self.place(self.text("Presented by", "statement", self.fg, serif=True, weight="semibold"), W / 2, 330)]
        name = self.body if self.body and "[" not in self.body else ""
        if name:
            parts.append(self.place(self.para(name, "stat", 1400, serif=True, weight="medium", centre=True, max_lines=2), W / 2, 560))
        else:
            parts.append(slot_box(self, W / 2 - 330, 410, 660, 260))
            mark = C.icon(self, "image", "regular", self.th.slate, 80)
            if mark is not None:
                parts.append(self.place(mark, W / 2, 500))
            parts.append(self.place(self.text("SPONSOR LOGO SLOT", "caption", self.th.slate, mono=True), W / 2, 610))
            parts.append(self.place(self.text("Added in Resolve when there is a sponsor.", "caption", self.th.slate), W / 2, 740))
        self.go(0.5, FadeIn(bar), FadeIn(kicker), *[FadeIn(p, shift=UP * 0.08) for p in parts])


class EndScreen(Family):
    """Two video slots for YouTube's end-screen elements, a subscribe circle and the next episode as a red chip."""

    def build(self):
        b = self.th.brand
        bar = C.tag_bar(self)
        name = self.place(self.text(b.get("name", ""), "statement", self.fg, serif=True, weight="semibold"), C.GX, 176, "left")
        slots, w, h = [], 794, 446
        for i in range(2):
            x = C.GX + i * (w + 52)
            s = slot_box(self, x, 258, w, h)
            slots += [s, self.place(self.text("VIDEO SLOT", "caption", self.th.slate, mono=True), x + w / 2, 258 + h / 2)]
        circle = self.dot(944, 874, 108, self.th.slate, fill=self.th.tint, width=3)
        sub = self.place(self.text("SUBSCRIBE", "caption", self.th.slate, mono=True), 944, 874)
        parts = [circle, sub]
        nxt = self.body or ""
        if nxt and "[" not in nxt:
            parts.append(C.chip(self, C.GX, 836, C.fit(self, "NEXT: " + nxt.upper(), "caption", 640, caps=True)))
        self.go(0.5, FadeIn(bar), FadeIn(name, shift=UP * 0.08))
        self.go(0.6, *[FadeIn(s) for s in slots])
        self.go(0.5, *[FadeIn(p) for p in parts])


class NextEpisode(Family):
    """The next episode's title on its own, for the closing seconds."""

    def build(self):
        bar = C.tag_bar(self, C.GX, 470)
        kicker = self.place(self.text("NEXT EPISODE", "caption", self.th.slate, mono=True), C.GX, 524, "left")
        title = self.para(self.body or self.title or "…", "stat", 1500, serif=True, weight="semibold", max_lines=2)
        self.place(title, C.GX, 600 + title.height * U / 2, "left")
        self.go(0.4, FadeIn(bar), FadeIn(kicker))
        self.go(0.6, FadeIn(title, shift=UP * 0.12))


FAMILY_TEMPLATES = {
    "statement": Statement, "number": Number, "event": Event, "evidence": Evidence, "slot": Slot,
    "intro_card": IntroCard, "chapter_card": ChapterCard, "source_card": SourceCard, "sponsor_card": SponsorCard,
    "end_screen": EndScreen, "next_episode_card": NextEpisode,
}
