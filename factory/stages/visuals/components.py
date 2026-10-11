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
def node(b, x, y, label, tagline=None, ic=None, state="inactive", w=320, h=240, wrap=False):
    """A card with an 80 px icon, a 36 label and a 28 mono tag line. (x, y) is the top left.
    state: inactive (grey border, ink icon), active (red 5 px border, filled red icon), dim (38% opacity).
    h="auto" sizes the card to its content (the label may wrap to two lines); an explicit h keeps the board layout.
    The group carries .card, .reg and .fill (the two icon weights, one of them hidden) so a staged build can switch
    a node to active and back with `set_active`."""
    active = state == "active"
    auto = h == "auto"
    flow = auto or wrap                     # content laid out from the top, the label may wrap to two lines
    lab = label_mob = b.para(label, "label", w - 40, weight="medium", centre=True, max_lines=2) if flow else \
        b.text(fit(b, label, "label", w - 40, weight="medium"), "label", b.fg, weight="medium")
    mark_reg = icon(b, ic, "regular", b.th.ink, 80) if ic else None
    mark_fill = icon(b, ic, "fill", b.th.accent, 80) if ic and mark_reg is not None else None
    tag_mob = None
    if tagline:
        tag_mob = tag_lines(b, str(tagline).upper(), w - 40)
    if flow:
        lab_h = label_mob.height * U
        content = (92 if mark_reg is not None else 0) + lab_h + (tag_mob.height * U + 24 if tag_mob is not None else 0)
        if auto:
            h = max(28 + content + 28, 120)
    card = RoundedRectangle(corner_radius=16 / U, width=w / U, height=h / U, stroke_color=b.th.accent if active else b.th.line,
                            stroke_width=5 if active else 2).set_fill(b.th.surface, opacity=1)
    b.place(card, x + w / 2, y + h / 2)
    cx = x + w / 2
    parts = [card]
    if flow:
        top = y + (28 if auto else max(20, (h - content) / 2))
        if mark_reg is not None:
            for m in (mark_reg, mark_fill):
                b.place(m, cx, top + 40)
            top += 92
        b.place(lab, cx, top + lab_h / 2)
        ty = top + lab_h + 12 + (tag_mob.height * U / 2 if tag_mob is not None else 0)
    else:
        if mark_reg is not None:
            for m in (mark_reg, mark_fill):
                b.place(m, cx, y + 28 + 40)
            ly, ty = y + 150, y + 200
        else:
            ly, ty = y + (100 if tagline else 120), y + 150
        b.place(lab, cx, ly)
    parts.append(lab)
    if mark_reg is not None:
        (mark_fill if not active else mark_reg).set_opacity(0)
        parts += [mark_reg, mark_fill]
    if tag_mob is not None:
        parts.append(b.place(tag_mob, cx, ty))
    g = VGroup(*parts)
    if state == "dim":
        for m in parts:
            if m.get_fill_opacity() > 0 or m.get_stroke_opacity() > 0:
                m.set_opacity(0.38)
    g.card, g.reg, g.fill = card, mark_reg, mark_fill
    g.box = (x, y, w, h)
    return g


def tag_lines(b, s, max_px):
    """A mono 28 tag line, wrapped to at most two lines (a long one is cut at the end and reported)."""
    from kit import wrap
    lines = wrap(s, 28, max_px, b.th.mono)
    if len(lines) > 2:
        b.warn(f"tag line cut to two lines: {s[:40]}")
        lines = [lines[0], lines[1].rstrip(" ,;:") + "…"]
    m = b.text("\n".join(lines), "caption", b.th.slate, mono=True, line_spacing=0.9)
    if m.width > max_px / U:
        b.warn(f"tag line squeezed to fit: {s[:40]}")
        m.scale_to_fit_width(max_px / U)
    return m


def set_active(b, g, on):
    """Animations that switch a node to (or from) the active look: red 5 px border and the filled red icon."""
    anims = [g.card.animate.set_stroke(color=b.th.accent if on else b.th.line, width=5 if on else 2)]
    if g.reg is not None:
        anims += [g.reg.animate.set_opacity(0 if on else 1), g.fill.animate.set_opacity(1 if on else 0)]
    return anims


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
        t = b.text(label, "caption", b.fg, weight="medium")
        if abs(x2 - x1) < abs(y2 - y1):                       # a vertical line: the label sits beside it
            parts.append(b.place(t, (x1 + x2) / 2 + 20, (y1 + y2) / 2, "left"))
        else:
            parts.append(b.place(t, (x1 + x2) / 2, (y1 + y2) / 2 - 34))
    if number is not None:
        parts.append(badge(b, x1 + 22, y1, number))
    return VGroup(*parts)


def elbow(b, points, kind="solid", label=None, label_at=None):
    """A path through `points` (pixels) with the arrow at the last segment. Used where a straight line would cross a node:
    a bypass runs down, across and up. The label, if any, is a red chip centred at `label_at`."""
    parts = []
    for p, q in zip(points[:-2], points[1:-1]):
        if kind in ("dashed", "blocked"):
            parts.append(DashedLine(P(*p), P(*q), color=b.th.accent, stroke_width=4, dash_length=14 / U, dashed_ratio=0.58))
        else:
            parts.append(Line(P(*p), P(*q), color=b.th.slate if kind != "active" else b.th.accent, stroke_width=4))
    parts.append(connector(b, points[-2], points[-1], "active" if kind in ("dashed", "blocked") else kind))
    g = VGroup(*parts)
    if label:
        cx, cy = label_at or ((points[0][0] + points[-1][0]) / 2, max(p[1] for p in points) + 40)
        c = chip(b, 0, 0, label) if kind in ("dashed", "blocked") else b.text(label, "caption", b.fg, weight="medium")
        b.place(c, cx, cy)
        g.add(c)
    return g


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
           "connector", "elbow", "set_active", "zone", "gate", "FadeIn", "SIZES", "H"]
