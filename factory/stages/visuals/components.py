"""Shared components (Rev 7 section 11): the parts every family is built from.

Runs ONLY in the visuals environment. Every function takes the beat (`b`) first and returns a Manim group
placed in pixel coordinates on the 1920 x 1080 frame. Sizes follow the type scale and the 12-column grid.
"""
import json
from pathlib import Path

from kit import H, SIZES, U, W, P, VGroup
from manim import (DashedLine, DashedVMobject, FadeIn, Line, Polygon, Rectangle, RoundedRectangle, SVGMobject, Circle)

GX, GY = 120, 72                                  # side margin, top and bottom margin
COLS, GUT = 12, 24
COLW = (W - 2 * GX - (COLS - 1) * GUT) / COLS     # 118 px
TITLE_Y, MEASURE_Y = GY + 32, GY + 104            # title block, measure line
CONTENT_TOP, CONTENT_BOTTOM = 232, 912            # the content zone
FOOTER_Y = 990                                    # source line and provenance tag
HERE = Path(__file__).parent
_concepts = None


def col(n, span=1):
    """Left edge and width in pixels of grid column n (0 to 11) spanning `span` columns."""
    return GX + n * (COLW + GUT), span * COLW + (span - 1) * GUT


def fit(b, s, px, max_px, mono=False, serif=False, weight="normal", caps=False):
    """`s` cut with an ellipsis so it fits one line of `max_px`; the cut is reported as a warning."""
    s = " ".join(str(s).split())
    probe = (lambda t: b.caps(t, px, mono=mono)) if caps else (lambda t: b.text(t, px, serif=serif, weight=weight, mono=mono))
    if probe(s).width <= max_px / U:
        return s
    cut = s
    while len(cut) > 1 and probe(cut.rstrip() + "…").width > max_px / U:
        cut = cut[:-1]
    b.warn(f"text cut to fit one line: {s[:40]}")
    return cut.rstrip() + "…"


# ---- frame chrome ------------------------------------------------------------------------------
def tag_bar(b, x=GX, y=GY):
    return b.place(Rectangle(width=72 / U, height=12 / U, stroke_width=0).set_fill(b.th.accent, opacity=1), x + 36, y + 6)


def frame_head(b, title=None, measure=None):
    """The red tag, the title (48 caps, tracked) and the measure line (28 mono). Returns (group, bottom_y)."""
    parts = [tag_bar(b)]
    bottom = GY + 12
    if title:
        t = b.caps(fit(b, title, "title", W - 2 * GX, caps=True), "title", b.fg)
        parts.append(b.place(t, GX, TITLE_Y + 24, "left"))
        bottom = TITLE_Y + 48
    if measure:
        m = b.text(fit(b, measure.upper(), "caption", W - 2 * GX, mono=True), "caption", b.th.slate, mono=True)
        parts.append(b.place(m, GX, MEASURE_Y + 14, "left"))
        bottom = MEASURE_Y + 28
    return VGroup(*parts), bottom


def footer(b, source=None, provenance=None):
    """The source line (28) bottom left, or the provenance mark: "Analysis" or "Unsourced" followed by a red square."""
    label = source if source is None else f"Source: {source}"
    if provenance:
        label = provenance
    if not label:
        return None
    t = b.place(b.text(fit(b, label, "caption", W - 2 * GX - 40), "caption", b.th.slate), GX, FOOTER_Y + 14, "left")
    parts = [t]
    if provenance:
        sq = Rectangle(width=12 / U, height=12 / U, stroke_width=0).set_fill(b.th.accent, opacity=1)
        parts.append(b.place(sq, GX + t.width * U + 20, FOOTER_Y + 14))
    return VGroup(*parts)


# ---- small parts -------------------------------------------------------------------------------
def chip(b, x, y, text, size="caption", fill=None):
    """A red chip with white capitals: a word, a gate, a period. (x, y) is the top left. Returns the group."""
    t = b.caps(text, size, "#FFFFFF")
    w, h = t.width * U + 28, b.px(size) + 22
    box = RoundedRectangle(corner_radius=6 / U, width=w / U, height=h / U, stroke_width=0).set_fill(fill or b.th.accent, opacity=1)
    b.place(box, x + w / 2, y + h / 2)
    b.place(t, x + w / 2, y + h / 2)
    g = VGroup(box, t)
    g.w, g.h = w, h
    return g


def badge(b, cx, cy, n, r=22, fill=None):
    c = Circle(radius=r / U, stroke_width=0).set_fill(fill or b.th.accent, opacity=1)
    b.place(c, cx, cy)
    t = b.text(str(n), "caption", "#FFFFFF", weight="semibold")
    b.place(t, cx, cy)
    return VGroup(c, t)


def icon(b, key, weight="regular", colour=None, px=80):
    """A Phosphor icon by concept key ("law", "regulator", "person") at `px` high, or None when the key is unknown."""
    global _concepts
    if _concepts is None:
        _concepts = json.loads((HERE / "icons" / "concepts.json").read_text())
    name = _concepts.get(str(key).strip().lower())
    path = HERE / "icons" / "phosphor" / weight / f"{name}.svg" if name else None
    if not path or not path.is_file():
        return None
    m = SVGMobject(str(path), fill_color=colour or b.fg, fill_opacity=1, stroke_width=0)
    m.set_stroke(width=0)
    m.scale_to_fit_height(px / U)
    return m


# ---- nodes, connectors, zones ------------------------------------------------------------------
def node(b, x, y, label, tagline=None, ic=None, state="inactive", w=320, h=240):
    """A card of w x h with an 80 px icon, a 36 label and a 28 mono tag line. (x, y) is the top left.
    state: inactive (grey border, ink icon), active (red 5 px border, filled red icon), dim (38% opacity)."""
    active = state == "active"
    card = RoundedRectangle(corner_radius=16 / U, width=w / U, height=h / U, stroke_color=b.th.accent if active else b.th.line,
                            stroke_width=5 if active else 2).set_fill(b.th.surface, opacity=1)
    b.place(card, x + w / 2, y + h / 2)
    parts = [card]
    mark = icon(b, ic, "fill" if active else "regular", b.th.accent if active else b.th.ink, 80) if ic else None
    cx = x + w / 2
    if mark is not None:
        b.place(mark, cx, y + 28 + 40)
        ly, ty = y + 150, y + 200
        parts.append(mark)
    else:
        ly, ty = y + (100 if tagline else 120), y + 150
    lab = b.text(fit(b, label, "label", w - 40, weight="medium"), "label", b.fg, weight="medium")
    parts.append(b.place(lab, cx, ly))
    if tagline:
        tg = b.text(fit(b, str(tagline).upper(), "caption", w - 40, mono=True), "caption", b.th.slate, mono=True)
        parts.append(b.place(tg, cx, ty))
    g = VGroup(*parts)
    if state == "dim":
        g.set_opacity(0.38)
    g.box = (x, y, w, h)
    return g


def connector(b, p1, p2, kind="solid", label=None, number=None, colour=None, width=None):
    """An arrow from p1 to p2 (pixels). kind: solid, dashed (not allowed), blocked (ends in a bar), active (red, thicker)."""
    active = kind == "active"
    col_ = colour or (b.th.accent if active else b.th.slate)
    wd = width or (6 if active else 4)
    (x1, y1), (x2, y2) = p1, p2
    length = max(1.0, ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5)
    ux, uy = (x2 - x1) / length, (y2 - y1) / length
    end = (x2 - ux * 14, y2 - uy * 14)
    parts = []
    if kind == "dashed":
        parts.append(DashedLine(P(*p1), P(*end), color=col_, stroke_width=wd, dash_length=14 / U, dashed_ratio=0.58))
    else:
        parts.append(Line(P(*p1), P(*end), color=col_, stroke_width=wd))
    if kind == "blocked":
        px_, py_ = -uy, ux
        mx, my = x2 - ux * 10, y2 - uy * 10
        parts.append(Line(P(mx + px_ * 22, my + py_ * 22), P(mx - px_ * 22, my - py_ * 22), color=col_, stroke_width=wd + 2))
    else:
        px_, py_ = -uy, ux
        s = 18
        tip = Polygon(P(x2, y2), P(x2 - ux * s + px_ * s * 0.5, y2 - uy * s + py_ * s * 0.5),
                      P(x2 - ux * s - px_ * s * 0.5, y2 - uy * s - py_ * s * 0.5), color=col_, stroke_width=0).set_fill(col_, opacity=1)
        parts.append(tip)
    if label:
        parts.append(b.place(b.text(label, "caption", b.fg, weight="medium"), (x1 + x2) / 2, (y1 + y2) / 2 - 34))
    if number is not None:
        parts.append(badge(b, x1 + 22, y1, number))
    return VGroup(*parts)


def zone(b, x, y, w, h, name, colour=None):
    """A dashed rounded boundary with a mono 28 tab. (x, y) is the top left."""
    colour = colour or b.th.slate
    frame = RoundedRectangle(corner_radius=18 / U, width=w / U, height=h / U, stroke_color=colour, stroke_width=3)
    frame.set_fill(getattr(b.th, "tint", "#EFEDE6"), opacity=1)
    b.place(frame, x + w / 2, y + h / 2)
    tab = b.text(fit(b, name.upper(), "caption", w - 80, mono=True), "caption", colour, mono=True)
    tw = tab.width * U + 24
    cover = Rectangle(width=tw / U, height=40 / U, stroke_width=0).set_fill(b.th.base, opacity=1)
    b.place(cover, x + 24 + tw / 2, y)
    b.place(tab, x + 36, y, "left")
    return VGroup(frame, cover, tab)


def gate(b, x, y_top, y_bottom, text="HUMAN GATE"):
    """A dashed red boundary line at x with a red chip centred on it."""
    line = DashedLine(P(x, y_top), P(x, y_bottom), color=b.th.accent, stroke_width=4, dash_length=14 / U, dashed_ratio=0.6)
    c = chip(b, 0, 0, text)
    b.place(c, x, (y_top + y_bottom) / 2)
    return VGroup(line, c)


__all__ = ["GX", "GY", "COLS", "GUT", "COLW", "col", "fit", "tag_bar", "frame_head", "footer", "chip", "badge", "icon", "node",
           "connector", "zone", "gate", "FadeIn", "SIZES", "H"]
