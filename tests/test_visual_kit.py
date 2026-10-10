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
