"""Quick checks for the visual kit that need no Manim: the icon concept map and the type scale."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
ICONS = Path(__file__).resolve().parent.parent / "factory" / "stages" / "visuals" / "icons"

concepts = json.load(open(ICONS / "concepts.json"))
assert len(concepts) >= 40, len(concepts)
for concept, name in concepts.items():
    for weight in ("regular", "fill"):
        assert (ICONS / "phosphor" / weight / f"{name}.svg").exists(), f"{concept}: {name} missing in {weight}"
assert (ICONS / "LICENSE-phosphor-MIT").exists()

src = (ICONS.parent / "kit.py").read_text()
for token in ('"caption": 28', '"label": 36', '"title": 48', '"statement": 64', '"stat": 96', '"hero": 144'):
    assert token in src, token

theme = (Path(__file__).resolve().parent.parent / "docs" / "design" / "datadomine-theme-v1.yaml").read_text()
assert "min_px: 28" in theme
print("visual kit: all tests pass")

# WP 2: every family and card class is registered, and the old template names still resolve (reruns on stored storyboards)
fam = (ICONS.parent / "families.py").read_text()
for name in ("statement", "number", "event", "evidence", "slot", "intro_card", "chapter_card", "source_card", "sponsor_card", "end_screen", "next_episode_card"):
    assert f'"{name}":' in fam, name
tpl = (ICONS.parent / "templates.py").read_text()
for old in ("big_number", "event_card", "timeline", "thesis_card", "kinetic_text", "text_card", "quote_card", "photo_frame", "brand_intro_outro"):
    assert f'"{old}":' in tpl, old
print("visual families: registered")
