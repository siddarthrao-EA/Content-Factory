# Content Factory: Decision Record, Rev 7 (visual system and style), running draft

**Started:** 2026-10-10.
**Status:** ideation. Nothing here changes the engine. Items marked **decided** are Siddarth's; everything else is a proposal until marked. The build starts only when the design is final (CLAUDE.md rule 4).

## 1. Decided (Siddarth, 2026-10-10)

| # | Decision |
|---|---|
| D1 | **The em dash rule stays**, in everything written for him and everything the factory generates. |
| D2 | **No serial comma** (no Oxford comma) in generated writing. Engine change is queued, not built. |
| D3 | **Code snippets** appear in the written long form (the blog) only. Never in the video, and never in short or social posts. So there is no code-snippet template. |
| D4 | **An icon set is wanted:** free and open source, fitting a professional business profile and the brand. Not yet chosen. |
| D5 | **Both a light and a dark mode**, built around a Ferrari-style red. Exact values and the roles of each mode are open (section 3). |
| D6 | **References are for principles, not copying.** Economist Style Guide: writing, numbers, journalistic rigour, basic colours and chart principles. ByteByteGo System Design: visual language. Two object-oriented design books: technical content and vocabulary. PolyMatter: transitions, cards, graphs and relationship diagrams (frames to be supplied). |
| D7 | **Order of design work:** colour roles, type scale, spacing grid, icon set, shared components, about 10 visual families that every stage can name. Templates are then derived from these. No engine change before the design is final. |
| D8 | **Light mode is the base for write-ups and for the video** (2026-10-10, later the same day). Whether dark survives at all, for example as emphasis cards, is open. |

## 2. Findings from the ep01 and ep02 visuals that shaped this

- Placeholders took 9% (ep01) and 14% (ep02) of narrated screen time; the requests fall into six families: real-world imagery, flows with a block or gate, hierarchies, A-versus-B comparisons, documents with annotation, and quote cards rejected for not being word for word.
- The script stage's visual hint list names kinds (for example `person_or_place`) that no template can draw, so stages promise what Visuals cannot deliver.
- `concept_diagram` is about a quarter of all beats and is visually thin.
- Light and dark were split by template, not by design: statement cards are dark, everything else is on the light base from the website.
- The current theme comes from the DataDomine website. The voice profile cites Johnny Harris, not the Economist.

## 3. Colour roles, first proposal (not decided)

See `docs/design/colour-board-v0.png`. Contrast ratios measured (WCAG formula):

| Pair | Ratio | Use |
|---|---|---|
| Ink #111113 on paper #F6F4EF | 17.2 | all text on light |
| Red #D40000 on paper #F6F4EF | 5.0 | red text and graphics on light: passes |
| White on red #D40000 | 5.5 | labels on red fills: passes |
| Red #D40000 on nero #0E0E10 | 3.5 | graphics and large type only; too weak for small text |
| Bright red #FF3B30 on nero #0E0E10 | 5.4 | red text on dark: passes |
| Text 2 #5A5D63 on paper | 6.0 and #A4A7AD on nero 8.0 | secondary text |
| Grey #8A8D93 on paper | 3.0 | decoration and data context only, never text |

Proposed roles: background, surface, ink, text 2, line, accent red, red for text (a brighter red on dark), data grey (context), data steel (a cool contrast for a second series). One accent only.

Open: the red itself (Rosso Corsa #D40000 as drawn, or brighter), whether the dark base is warm near-black or the cooler blue-black of the website, and what each mode is for.

## 4. Still to do, in order

Type scale, spacing grid, icon set (candidates all free: Tabler Icons MIT, Lucide ISC, Phosphor MIT, IBM Carbon Apache 2.0), shared components, the visual families, then templates. PolyMatter frames are needed before components and families are final.
