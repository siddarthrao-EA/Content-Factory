"""The diagram renderer for Process and Structure (Rev 7 section 12, build plan WP 4).

One renderer, two ways in:
  * a figure of the article, redrawn from the Storyboard's description: data["diagram"] (zones, boxes, arrows, boundary)
    and data["stages"] (what appears while which sentence is spoken);
  * a plain list of steps: data["items"] ("Label | TAG LINE"), drawn as a chain left to right, optionally with
    "icons", "gate" ({"after": 1, "text": "HUMAN GATE"}), "bypass" ({"from": 0, "to": 2, "label": "BYPASS: NO REVIEW"})
    and "numbered".
Built from the shared components: nodes with icons, connectors (solid, dashed, blocked, active), numbered badges, gate chips
and zones. The newest part carries the red highlight. Runs ONLY in the visuals environment.
"""
import components as C
from families import CW, Family
from kit import UP, Create, FadeIn, H, P, U, VGroup, W

TOP, BOTTOM = C.CONTENT_TOP + 20, C.CONTENT_BOTTOM


def from_items(d, items):
    """A chain of steps as a diagram description: nodes b1..bn joined in order, one stage per step."""
    nodes, links = [], []
    icons = d.get("icons") or []
    for i, it in enumerate(items[:6]):
        label, _, tag = it.partition("|")
        nodes.append({"id": f"b{i + 1}", "zone": "", "label": label.strip(), "tagline": tag.strip(),
                      "icon": icons[i] if i < len(icons) else None})
    if d.get("links", True):
        for i in range(len(nodes) - 1):
            links.append({"from": f"b{i + 1}", "to": f"b{i + 2}", "kind": "solid", "label": "", "number": i + 1 if d.get("numbered") else None})
    gate = d.get("gate") or {}
    if gate and 0 <= int(gate.get("after", 0)) < len(links):
        links[int(gate["after"])]["gate"] = gate.get("text", "HUMAN GATE")
    by = d.get("bypass") or {}
    if by and 0 <= int(by.get("from", -1)) < len(nodes) and 0 <= int(by.get("to", -1)) < len(nodes):
        links.append({"from": f"b{int(by['from']) + 1}", "to": f"b{int(by['to']) + 1}", "kind": "bypass", "label": by.get("label", ""), "number": None})
    return {"zones": [], "nodes": nodes, "links": links, "boundary": {}}


def from_figure(dd):
    """The Storyboard's diagram description in the renderer's own terms."""
    nodes = [{"id": b["id"], "zone": b.get("zone") or "", "label": b.get("label", ""), "tagline": b.get("tagline", ""),
              "icon": b.get("icon")} for b in dd.get("boxes", [])]
    links = [{"from": a["from"], "to": a["to"], "kind": a.get("kind", "solid"), "label": a.get("label", ""), "number": a.get("number")}
             for a in dd.get("arrows", []) if a.get("from") != a.get("to")]
    return {"zones": list(dd.get("zones", []))[:3], "nodes": nodes, "links": links, "boundary": dd.get("boundary") or {}}


class Diagram(Family):
    """Process and Structure. See the module note. Layout is automatic and always fits: parts that do not fit are made
    narrower, never off the screen, and anything cut is reported as a warning."""

    def source(self):
        dd = self.d.get("diagram")
        if dd:
            if not (dd.get("zones") or len(dd.get("boxes", [])) >= 2):
                raise SystemExit("diagram needs at least one zone or two boxes")
            return from_figure(dd), dd.get("title") or self.title
        items = self.items
        if len(items) < 2:
            raise SystemExit("diagram needs at least two steps")
        return from_items(self.d, items), self.title

    def build(self):
        spec, title = self.source()
        self.d["title"] = title
        head, _ = self.head(title or None, self.d.get("measure") or None)
        self.open_with(head, rt=0.4)
        parts = {}                                         # key -> {"mobs": [...], "node": group or None, "link": bool}
        rects = {}
        zones, nodes, links = spec["zones"], spec["nodes"], spec["links"]
        zid = [z["id"] for z in zones]
        between = (spec["boundary"].get("between") or [])
        gate_text = spec["boundary"].get("gate") or ""
        cut = zid.index(between[0]) if len(between) == 2 and between[0] in zid else None

        # ---- zones with their nodes, and the boundary
        zone_bottom = TOP
        if zones:
            gaps = [(300 if gate_text else 120) if cut == i else 60 for i in range(len(zones) - 1)]
            zw = (CW - sum(gaps)) / len(zones)
            x = C.GX
            blocks, stack_linked = [], False
            for i, z in enumerate(zones):
                inside = [n for n in nodes if n["zone"] == z["id"]][:4]
                ids = {n["id"] for n in inside}
                linked = any(l["from"] in ids and l["to"] in ids for l in links)       # joined nodes stack, so the arrow has room
                stack_linked = stack_linked or linked
                per_row = 2 if zw >= 620 and len(inside) > 1 and not linked else 1
                nw = min(300 if per_row == 2 else 340, (zw - 60 - 30 * (per_row - 1)) / per_row)
                built = [(n, nw) for n in inside]
                rows = -(-len(inside) // per_row) if inside else 0
                blocks.append((x, z, built, per_row, nw, rows))
                if i < len(gaps):
                    x += zw + gaps[i]
            heights = []
            for (x, z, built, per_row, nw, rows) in blocks:
                hs = [self.node_height(n, nw) for n, _ in built]
                row_hs = [max(hs[r * per_row:(r + 1) * per_row] or [0]) for r in range(rows)]
                heights.append(row_hs)
            row_gap = 60 if stack_linked else 24
            zh = 90 + max([sum(r) + row_gap * max(0, len(r) - 1) for r in heights] + [200]) + 40
            outside_n = [n for n in nodes if n["zone"] not in zid][:4]
            room = BOTTOM - TOP - (190 if outside_n else 0)
            if zh > room:
                self.warn("diagram zones are tall; spacing reduced")
                row_gap, zh = 10, min(zh, room)
            zy = TOP + 30
            for (x, z, built, per_row, nw, rows), row_hs in zip(blocks, heights):
                frame = C.zone(self, x, zy, zw, zh, z.get("label", ""))
                zparts = [frame]
                if z.get("note"):
                    zparts.append(self.place(self.text(C.fit(self, z["note"], "caption", zw - 60), "caption", self.th.slate), x + zw / 2, zy + 62))
                rects[z["id"]] = (x, zy, zw, zh)
                parts[z["id"]] = {"mobs": zparts, "node": None, "link": False}
                yy = zy + 90
                for r in range(rows):
                    for c in range(per_row):
                        k = r * per_row + c
                        if k >= len(built):
                            break
                        n, _ = built[k]
                        n_in_row = min(per_row, len(built) - r * per_row)
                        row_w = n_in_row * nw + 30 * (n_in_row - 1)
                        nx = x + (zw - row_w) / 2 + c * (nw + 30)
                        self.make_node(n, nx, yy, nw, row_hs[r], parts, rects)
                    yy += row_hs[r] + row_gap
            zone_bottom = zy + zh
            if cut is not None:
                bx = rects[zid[cut]][0] + zw + gaps[cut] / 2
                items = []
                if gate_text:
                    g = C.gate(self, bx, zy - 30, zy + zh + 30, gate_text)
                else:
                    g = VGroup(self.rule(bx, zy - 30, bx, zy + zh + 30, self.fg, 4))
                parts["boundary"] = {"mobs": [g], "node": None, "link": False}
                rects["boundary"] = (bx - 60, zy + zh / 2 - 30, 120, 60)
            outside = outside_n
            oy = zone_bottom + 80
        else:
            outside = nodes[:6]
            oy = None

        # ---- nodes that stand outside the zones, in one row
        if outside:
            n_out = len(outside)
            gap = 50 if zones else 60 if n_out >= 5 else 160
            ow = min(320, (CW - gap * (n_out - 1)) / n_out)
            gap = min(gap, 200) if zones else max(gap, min(200, (CW - n_out * ow) / max(1, n_out - 1)))
            hs = [self.node_height(n, ow) for n in outside]
            oh = max(hs)
            row_w = n_out * ow + gap * (n_out - 1)
            if oy is None:
                extra = 150 if any(l["kind"] == "bypass" for l in links) else 0
                oy = TOP + (BOTTOM - TOP - oh - extra) / 2 + 20
            x0 = C.GX + (CW - row_w) / 2
            if n_out == 1:                                           # a lone part stands under what it connects to
                partner = next((l["to"] if l["from"] == outside[0]["id"] else l["from"] for l in links
                                if outside[0]["id"] in (l["from"], l["to"])), None)
                if partner in rects:
                    px = rects[partner][0] + rects[partner][2] / 2
                    x0 = min(max(C.GX, px - ow / 2), C.GX + CW - ow)
            for i, n in enumerate(outside):
                self.make_node(n, x0 + i * (ow + gap), oy, ow, oh, parts, rects)

        # ---- links
        row_bottom = max([r[1] + r[3] for k, r in rects.items() if k not in zid and k != "boundary"] or [BOTTOM])
        numbered = any(l.get("number") for l in links)
        for k, l in enumerate(links):
            a, b = l["from"], l["to"]
            if a not in rects or b not in rects:
                continue
            key = f"{a}>{b}"
            parts[key] = {"mobs": [self.link(l, rects, row_bottom, a, b, zid, numbered)], "node": None, "link": True, "gate": l.get("gate")}
            if l.get("gate"):
                mid = self.mid(rects[a], rects[b])
                parts[key]["mobs"].append(C.chip(self, 0, 0, l["gate"]).move_to(P(mid[0], mid[1] - 56)))
                self.place(parts[key]["mobs"][-1], mid[0], rects[a][1] - 4)
        self.stage(parts, spec)

    # -- helpers
    def node_height(self, n, w):
        probe = C.node(self, 0, 0, n["label"], n.get("tagline") or None, n.get("icon"), "inactive", w, "auto")
        return probe.box[3]

    def make_node(self, n, x, y, w, h, parts, rects):
        g = C.node(self, x, y, n["label"], n.get("tagline") or None, n.get("icon"), "inactive", w, h if h else "auto", wrap=True)
        rects[n["id"]] = (x, y, w, g.box[3])
        parts[n["id"]] = {"mobs": [g], "node": g, "link": False}

    @staticmethod
    def mid(r1, r2):
        return ((r1[0] + r1[2] / 2 + r2[0] + r2[2] / 2) / 2, (r1[1] + r1[3] / 2 + r2[1] + r2[3] / 2) / 2)

    def link(self, l, rects, row_bottom, a, b, zid, numbered):
        (x1, y1, w1, h1), (x2, y2, w2, h2) = rects[a], rects[b]
        kind = {"bypass": "dashed"}.get(l["kind"], l["kind"])
        label = l.get("label") or None
        lo, hi = max(x1, x2), min(x1 + w1, x2 + w2)
        number = l.get("number")
        between = [r for k, r in rects.items() if k not in (a, b) and k not in zid and k != "boundary"
                   and min(x1, x2) < r[0] and r[0] + r[2] < max(x1 + w1, x2 + w2) and r[1] < y1 + h1 and r[1] + r[3] > y1]
        if l["kind"] == "bypass" or (between and abs(y1 - y2) < 40 and hi - lo < 40):
            yb = row_bottom + 70
            pts = [(x1 + w1 / 2, y1 + h1), (x1 + w1 / 2, yb), (x2 + w2 / 2, yb), (x2 + w2 / 2, y2 + h2)]
            return C.elbow(self, pts, "dashed", label, ((x1 + x2 + w2) / 2 if label else None, yb + 44))
        if hi - lo > 40:                                           # one above the other: a vertical arrow
            ax = (lo + hi) / 2
            p, q = ((ax, y1 + h1), (ax, y2)) if y1 < y2 else ((ax, y1), (ax, y2 + h2))
            g = C.connector(self, p, q, kind, label, number)
            return g
        top, bot = max(y1, y2), min(y1 + h1, y2 + h2)
        if bot - top <= 30 and a not in zid and b not in zid:       # side by side but on different levels: out, across, in
            sx, tx = (x1 + w1, x2) if x1 < x2 else (x1, x2 + w2)
            xm = sx + (40 if x1 < x2 else -40)
            pts = [(sx, y1 + h1 / 2), (xm, y1 + h1 / 2), (xm, y2 + h2 / 2), (tx, y2 + h2 / 2)]
            return C.elbow(self, pts, kind, label, (xm + (20 if x1 < x2 else -20), (y1 + y2 + (h1 + h2) / 2) / 2) if label else None)
        ay = (top + bot) / 2 if bot - top > 30 else (y1 + h1 / 2 + y2 + h2 / 2) / 2
        if a in zid and b in zid:
            ay = y1 + h1 - 50
        p, q = ((x1 + w1, ay), (x2, ay)) if x1 < x2 else ((x1, ay), (x2 + w2, ay))
        return C.connector(self, p, q, kind, label, number)

    def stage(self, parts, spec):
        """Each stage appears with its sentence; the newest node carries the accent. Without stages from the Storyboard,
        zones come first and then one node at a time, each with the links that now have both ends on screen."""
        stages = [s for s in (self.d.get("stages") or []) if any(k in parts for k in s.get("show", []))]
        shown = {k for s in stages for k in s["show"]}
        rest = [k for k in parts if k not in shown]
        if not stages:
            order = [n["id"] for n in spec["nodes"] if n["id"] in parts]
            frame = [k for k in parts if not parts[k]["link"] and parts[k]["node"] is None]
            times, _ = self.schedule(max(1, len(order)), lead=0.3)
            on, stages = set(), []
            for i, (k, t) in enumerate(zip(order, times)):
                on.add(k)
                links = [lk for lk in parts if parts[lk]["link"] and lk.split(">")[0] in on and lk.split(">")[1] in on
                         and lk not in {x for s in stages for x in s["show"]}]
                stages.append({"at": t, "show": (frame if i == 0 else []) + [k] + links})
            if not stages:
                stages = [{"at": 0.0, "show": list(parts)}]
        elif rest:
            stages[-1] = {**stages[-1], "show": list(stages[-1]["show"]) + rest}
        newest = []
        for i, st in enumerate(stages):
            self.until(max(0.7 if i == 0 else 0.0, float(st.get("at") or 0.0)))
            anims = []
            for g in newest:
                anims += C.set_active(self, g, False)
            newest = []
            for k in st["show"]:
                p = parts.get(k)
                if p is None or p.get("done"):
                    continue
                p["done"] = True
                if p["node"] is not None:
                    g = p["node"]
                    g.card.set_stroke(color=self.th.accent, width=5)       # arrives active; the next stage hands the accent on
                    if g.reg is not None:
                        g.reg.set_opacity(0)
                        g.fill.set_opacity(1)
                    anims.append(FadeIn(g, shift=UP * 0.06))
                    newest.append(g)
                elif p["link"]:
                    anims += [Create(p["mobs"][0])] + [FadeIn(x) for x in p["mobs"][1:]]
                else:
                    anims += [FadeIn(m) for m in p["mobs"]]
            if anims:
                self.go(0.7, *anims)
