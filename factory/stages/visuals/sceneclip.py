"""scene_clip (Rev 8 D28): one clip for a whole scene (or a part of a long one). The scene's beats are drawn one after another,
each by its own Rev 7 family, in one Manim process, with a short fade between steps. Runs ONLY in the visuals environment.

job["data"]["steps"] = [{"template", "seconds", "data"}, ...]: every step is a beat as the single-beat renderer would have drawn it
(same template, same data), so nothing about a family changes. A step that cannot be drawn is shown as Statement in its own words
and reported as a warning; it never stops the clip.

How: for each step a ghost of the family class is made without starting a second Manim scene, and its drawing calls (play, add,
wait, remove) are handed to this scene. The family's own build() then runs unchanged, against its own clock, for the step's seconds."""
from kit import Beat
from manim import FadeOut

FADE = 0.35            # seconds of fade between two steps, taken from the end of the step before


_GHOSTS = {}


def _ghost_class(cls):
    """A subclass of a family class whose drawing calls go to the scene that hosts it. Done on the class, because in Manim `camera` and
    others are properties of the scene and cannot be set on an instance."""
    if cls not in _GHOSTS:
        _GHOSTS[cls] = type(f"Ghost{cls.__name__}", (cls,), {
            "camera": property(lambda s: s._host.camera), "mobjects": property(lambda s: s._host.mobjects),
            "play": lambda s, *a, **k: s._host.play(*a, **k), "add": lambda s, *a, **k: s._host.add(*a, **k),
            "wait": lambda s, *a, **k: s._host.wait(*a, **k), "remove": lambda s, *a, **k: s._host.remove(*a, **k)})
    return _GHOSTS[cls]


class SceneClip(Beat):
    def _ghost(self, cls, data, seconds):
        g = _ghost_class(cls).__new__(_ghost_class(cls))
        g._host = self
        for k in ("th", "fps", "bg", "fg", "job", "warnings"):
            setattr(g, k, getattr(self, k))
        g.d, g.T, g.clock = data, float(seconds), 0.0
        return g

    def _clear(self, seconds):
        if self.mobjects:
            self.play(*[FadeOut(m) for m in list(self.mobjects)], run_time=seconds)

    def _draw(self, cls, data, seconds):
        g = self._ghost(cls, data, seconds)
        g.build()
        g.until(seconds)

    def build(self):
        from templates import TEMPLATES
        steps = self.d.get("steps") or []
        elapsed = 0.0
        for k, st in enumerate(steps):
            seconds = float(st["seconds"])
            last = k == len(steps) - 1
            fade = 0.0 if last or seconds < 1.4 else self._q(FADE)
            body = seconds - fade
            cls = TEMPLATES.get(st["template"]) or TEMPLATES["statement"]
            try:
                self._draw(cls, st["data"], body)
            except (SystemExit, Exception) as e:                       # a step that cannot be drawn is Statement, in its own words
                self.remove(*list(self.mobjects))
                words = st["data"].get("text") or st["data"].get("title") or " ".join(st["data"].get("items") or [])
                self.warnings.append(f"step {k + 1} ({st['template']}) could not be drawn ({str(e)[:80]}); shown as Statement")
                self._draw(TEMPLATES["statement"], {"text": words, "title": "", "tag": st["data"].get("tag", "")}, body)
            if fade:
                self._clear(fade)
            elapsed += seconds
            self.clock = elapsed
        self.clock = float(self.T)
