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
| D9 | **Chart and diagram frames: light base everywhere, with the red as the highlight** (option a, 2026-10-10). The red is proposed as Rosso Corsa #D40000 and is taken as accepted unless Siddarth changes it. PolyMatter is the preferred reference for chart grammar, diagrams and transitions (techniques only, on our light base). Dark frames are out unless he asks for them back. |
| D10 | **Type scale accepted:** caption 28, label 36, title 48, statement 64, stat 96, hero 144 (px at 1080p); never below 28; at most three sizes in a frame (2026-10-10). |
| D11 | **Typefaces kept:** IBM Plex Serif, Inter, IBM Plex Mono (all free). |
| D12 | **The monospaced measure line under every title is wanted.** |
| D13 | **Icon family: Phosphor only** (2026-10-10). |
| D14 | **A concept with no icon gets a plain labelled box**, never an icon from another set. |
| D15 | **Active look: red fill icon** (inactive: regular weight in ink). |
| D16 | **Shared components accepted as drawn** (2026-10-10): chips red with white text, the mono tag line under a node label, the image slot as a labelled neutral frame. |
| D17 | **The ten visual families accepted** as drawn (2026-10-10). |
| D18 | **A failed beat drops to Statement, or to Slot for a person or place; never a placeholder card.** |
| D19 | **Statement size:** serif 96 for 8 words or fewer, 64 for longer text. |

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

## 5. Reference analysis: PolyMatter (17 screen recordings from two videos, 2026-10-10)

Read from contact sheets (20 evenly spaced frames per recording). Stills show style and structure, not speed, easing or sound. Principles only; nothing is copied.

**Look.** Every data frame sits on one deep red field with a soft vignette and a faint grid. White text, one highlight colour (amber), a second series in teal, white for context. Footage and document scans are the only frames that are not red. Titles are bold all-caps with wide tracking; a tiny monospaced all-caps subtitle carries the measure and period.

**Chart grammar worth adopting:** lines draw on from left to right; series labelled directly with a short leader; a vertical dashed event marker with a label; a bracket-and-arrows annotation over a period; a highlight that sweeps along part of a line, with a pointer arrow; zooming into one region and re-labelling the axes; the latest period in the highlight colour; two scales when needed.

**Cards and diagrams:** a big number over a caps label; a stacked sum with plus signs; a text stack where each line is replaced by the next; a pictogram row that fills up year by year with a dashed limit line; two icon rows matched by connector lines; a horizontal life-stage timeline of colour blocks with rulers, panned along; a conceptual chart with axis labels on the arrows and an explicit "not actual data" caption; a source web page or document scan with the key phrase highlighted and a slow zoom to it; a book cover as a small source inset.

**Transitions:** footage tinted red that dissolves into the chart (a colour wash); a glitch tear into a document scan; crossfades between a chart and a stat. About half the runtime is real footage between graphics.

**What does not transfer:** the cutaways (we have no footage, image intake or licence gate; the plan is a labelled image slot that Siddarth fills in Resolve), and the exact red-field look (see section 6).

## 6. Open question raised by the references

D8 says light for the video. The reference puts nearly all data frames on a red field, which is neither light nor dark. See `docs/design/chart-style-comparison-v0.png`. Options: (a) light base everywhere, with the red as the highlight; (b) light for explainer and text frames, a red field for data and diagram frames; (c) red field throughout.

## 7. Reference analysis: C4 system-context animation (one 40 s clip, Siddarth's own, 2026-10-10)

A dark 1920x1080 clip building a C4 level 1 system context diagram: title with one highlighted word, coloured actor circles, a system boundary box, external systems as boxes, arrows drawn on with labels, and a fade out and in at the end. **Useful:** the build order, one idea per step (actors, then the system, then the external systems, then the connections), which matches how a narrator explains a system. **Not to follow:** labels far too small to read at video size, thin low-contrast lines, a dark base, and no emphasis on the element being discussed. Siddarth prefers the PolyMatter approach.

## 8. Motion language v0, measured from five dense strips (10 frames a second, 2026-10-10)

Measured from screen recordings of YouTube playback, so timings are about 0.1 s accurate. Principles only.

| Move | What was measured |
|---|---|
| Colour wash over footage | The footage is tinted red over about 1.5 s with the picture still visible, then fades to the flat field in about 0.4 s while the chart's first point appears. |
| Page or image into chart | Tint about 0.7 s, then a crossfade about 0.7 s; the axes fade in during the crossfade. |
| Chart entrance | Axes and labels fade in about 0.7 s. The title slides down from the top edge and settles in about 0.3 s. |
| Line draw-on | 2 to 3 s at an almost constant speed. |
| Highlight sweep with camera drift | Constant and slow: the visible window moves about 7% of the chart width a second; the highlighted segment travels with it. |
| Document layered over a chart | Held about 1.4 s, then builds over about 1.6 s with a slow start and a faster end, ending in a light flash. |
| Pictogram reflow | Other icons dim about 0.4 s; the counter text fades in about 0.6 s; icons move about 1 s with blur and settle; the counter changes by a 0.3 s crossfade. |

Pace: entrances about 0.3 s, fades about 0.6 s, draws and washes 1.5 to 3 s, nothing faster than 0.2 s. Easing: constant speed for data (draw-on, drift), ease-out for entrances, ease-in for builds toward a cut. The first chart appears in a slight perspective tilt and flattens later (2.5D, optional for us).

## 9. Type scale and grid, first proposal (not decided)

See `docs/design/type-grid-board-v0.png`. Tokens at 1080p: caption 28, label 36, title 48 (caps, +8% tracking), statement 64, stat 96, hero 144. Serif (IBM Plex Serif SemiBold) for numbers and statements, Inter for titles and labels, IBM Plex Mono for the measure line. Never below 28 px; at most three sizes in a frame. Grid: 12 columns of 118 px, 24 px gutter, margins 120 px left and right, 72 px top and bottom, spacing in multiples of 8. Zones: title 72 to 200, content 232 to 912, footer 960 to 1008 (source and provenance tag).

## 10. Icon set candidates (free and open source), drawn and compared 2026-10-10

See `docs/design/icon-libraries-v0.png` and `docs/design/icon-weights-and-nodes-v0.png`. Packages fetched from the npm registry and checked: licence, count, weights.

| Library | Licence | Size | Weights and states | Notes |
|---|---|---|---|---|
| Phosphor | MIT | 1,512 icons | six weights of the same shape: thin, light, regular, bold, fill, duotone | Refined, lighter lines. Fill gives an "active" look. Drawn as filled paths, which Manim renders reliably. |
| Tabler | MIT | 5,184 outline, 1,054 filled | outline, filled on about a fifth | Largest coverage. Heavier 2 px strokes. Most icons have no filled twin. |
| Lucide | ISC | 2,141 | stroke width is a setting; no fills | Almost the same look as Tabler. |
| IBM Carbon | Apache 2.0 | 2,631 at 32 px | outline, few filled twins | More angular and technical; missed three of 22 test concepts under the names tried. |

All 22 test concepts (database, server, cloud, chip, user, team, document, scales, shield, lock, warning, regulator, chart, settings, flow, audit, time, money, car, plane, hospital, factory) exist in Phosphor, Tabler and Lucide.

Recommendation: **Phosphor as the single set**: regular in ink for the inactive look, fill in red for the active look, duotone for secondary. One set only, so the look stays consistent. A concept with no icon gets a plain box with its label, never a mixed-in icon from another set. Proposed icon sizes on the 8 px grid: 48 beside a label, 80 in a diagram node, 144 for a pictogram. The MIT licence text is kept in the repo.

## 11. Shared components, first proposal (not decided)

Drawn at true size on four boards: `docs/design/components-A-v0.png` to `components-D-v0.png`. All sizes in pixels at 1080p, all text 28 or larger.

**Colour roles.** Red marks the thing being discussed now. Ink is the default. Grey is context and inactive. Steel is a second series in a chart. Line is for rules and borders.

**Frame chrome.** A red tag (72 x 12) opens every frame; title 48 caps; mono measure line 28; source line and provenance tag in the footer at 28.

| Component | Spec |
|---|---|
| Node | 320 x 240 (280 x 240 inside a zone). Icon 80, label 36 Inter Medium, tag line 28 mono caps. States: inactive (white card, grey border, ink icon), active (red 5 px border, red fill icon), dim (38% opacity). No icon: a plain labelled box. |
| Connector | 4 px grey, 6 px red when active, 18 px head. Variants: labelled (28), numbered (44 px badge), not allowed (dashed), blocked (ends in a bar). |
| Badge, chip, tag | Badge: 44 px red circle, white number. Chip: red, white caps 28 bold, for a word or a gate. Tag: the 72 x 12 bar. |
| Zone and gate | Dashed rounded boundary with a mono 28 tab; 300 px between zones; a gate is a chip centred on the boundary line. |
| Pictogram row | Phosphor fill 56 px; counted items in red; dashed limit line with a chip; items after the limit dimmed. |
| Timeline bar | Blocks in red, ink, grey and steel on a ruler; labels 28 bold caps; ticks 28 mono. |
| Chart parts | Light gridlines, ticks 28, years 36, values in serif 64, context in grey and the discussed part or latest value in red, direct labels and no legend, a dashed event marker with a 28 label, a period bracket with a chip, a leader line. |
| Stat block | Serif 144 or 96 in red, caps label 36 (24 characters a line at most), mono measure line 28 with a baseline and period. |
| Quote card | Serif 64 in lines of about 20 characters, red quote mark, name 36, source 28. |
| Document excerpt | White card; surrounding text 28 grey; the phrase on screen at 36 with a red highlight and underline; zoom to it. |
| Image slot | Neutral tinted frame with a dashed top edge, a Phosphor image icon and a mono caption (name and dates): a labelled gap for an image added in Resolve. |
| Text stack | Serif 64; each line replaces the last; small caps joiner at 28. |

Rules found while drawing: a node needs 240 px of height once the tag line is at least 28; a gate chip needs 300 px between zones; a stat label cannot exceed 24 capitals at 36 px.

## 12. Visual families, first proposal (not decided)

Drawn on `docs/design/families-1-v0.png` to `families-3-v0.png`, built only from the section 11 components. **A closed list of ten families that every stage names.** A beat belongs to exactly one family.

| # | Family | The narration is about | The planner supplies, from facts only | Variants | Python checks |
|---|---|---|---|---|---|
| 1 | Statement | a claim in words | the sentence, at most 3 lines | statement card, text stack, text card | text comes from the narration; serif 96 up to 8 words, otherwise 64 |
| 2 | Number | a figure and what it is compared with | number, unit, baseline, period | stat block, pair with arrow, stacked sum, pictogram count | number is in the facts; a change needs a baseline and a period (the Economist rule); percent is not percentage point |
| 3 | Event and timeline | an actor's dated action, or a sequence | date, actor, action; or 2 to 6 dated items | event card, timeline on a ruler, life-stage blocks | a date is only as exact as the facts give |
| 4 | Comparison | two or three things side by side | 2 or 3 items, each a heading and 2 to 4 short rows, one active | two or three panels, before and after, paired bars | rows from the facts or sentence; numbers in the facts |
| 5 | Chart | quantities over time or categories | series with at least 2 real numbers, unit, the finding as the title | line, bars | numbers only from the facts; one unit; at least 2 values |
| 6 | Process | steps, a path, a gate, a block, a bypass | 2 to 6 nodes, connector kinds, gate chip | nodes and connectors, numbered | labels from the facts or sentence; at most 6 nodes |
| 7 | Structure | what sits where and what talks to what | up to 3 zones, up to 4 nodes in each, links, boundary, gate | zone diagram, actors and system, staged architecture | counts within limits; labels from the facts |
| 8 | Ranking | ranked levels, layers, a stack | 3 to 6 ordered levels with a line each | ladder, stack | order follows the article |
| 9 | Evidence | words a source actually says | a verbatim passage, speaker, source | quote card, document excerpt, web page | passage is word for word in the article, otherwise the beat drops to Statement |
| 10 | Slot | a person, place or object | a label (name, dates) | image slot, framed article image | none; always valid |

Outside the families, as chrome: chapter card, source cards, intro and outro, sponsor card, end screen, next-episode card.

**Rules proposed**
1. Every beat names one family from the closed list. "Template needed" no longer exists.
2. A family always has a valid minimal form from the beat's own sentence. When a check fails, Python drops the beat to Statement (or to Slot for a person or place); never a placeholder card.
3. The script stage's visual hint list becomes the family list: number to Number, chart to Chart, diagram to Process, Structure or Ranking, timeline to Event and timeline, document and quotation to Evidence, person_or_place to Slot, text to Statement, and Comparison is added.
4. At most 3 beats in a row from the same family; the report shows each family's share.

**Coverage test.** All 16 placeholder requests from ep01 and ep02 land in a family, none left over:
- Real-world imagery (collage of decks, split screen of a building and a protest sign, factory floor, Mill portrait) goes to Slot.
- Flows with a block or a gate (blocked path, bypass of a policy gate, a clause processed by a model into a risk score) go to Process.
- The NIOSH hierarchy goes to Ranking.
- Automation versus human-in-the-loop, and manual versus automated decisions, go to Comparison.
- A well-designed architecture goes to Structure.
- SEC findings go to Evidence if the article quotes them, otherwise Statement.
- The two rejected quote cards go to Evidence if verbatim, otherwise Statement.
- "Architectural risks masked by promises" goes to Statement.
- The next-episode title card is chrome.

**Existing templates:** big_number and cost_accumulator to Number; event_card and timeline to Event and timeline; bar_chart to Chart; process_flow to Process; concept_diagram, architecture_evolve and figure_diagram to Structure; role_triptych to Comparison; thesis_card, kinetic_text and text_card to Statement; quote_card and document_highlight to Evidence; photo_frame and figure_frame to Slot; placeholder_card is retired.

**New to build:** Ranking, Comparison, Slot (as designed), a line chart, Process gate, block and bypass, a pictogram variant of Number. Every existing template is re-themed to the light base, red highlight, the six type sizes and the grid.

## 13. Build plan

Written 2026-10-10 as `docs/content-factory-build-plan-visual-system.md`, for Siddarth's OK. Nothing is built until he approves it.

## 14. Decisions made on 2026-10-10 after the build plan

- **D20.** The accent is red everywhere in the video, including the brand cards. The website style (amber) is rethought later, separately.
- **D21.** The chrome cards (chapter, source, intro, sponsor, end screen, next episode) are drawn first as `docs/design/chrome-cards-v0.png` and built only after Siddarth approves them.
- **D22.** Episode 3 is coming from Siddarth. How it is used in the confirming run (full run, or only a rerun from Storyboard) is still to be decided with him.
- **D23.** The chrome cards in `docs/design/chrome-cards-v0.png` are approved as drawn (2026-10-10).
- **D24.** Episode 3 is "The Architecture of Trust", chosen because it is visually richer and so tests the new families better. Its docx is in `factory/inbox/datadomine` on Siddarth's Mac, which this sandbox cannot see. It is started from the Mac with `factory start datadomine <file.docx>` when the build is installed.
- **D25.** WP2 frames approved (2026-10-10), with one change: dates are written month first, "October 2, 2025", everywhere (narration, blog, posts, screen). This reverses the day-first rule of Rev 6.1 (X-02, X-03). Python now puts a day-first date into month-first order (`textfix.british`), the three system prompts say month first, and `given_dates` reads the new order. Spelling stays British. Not yet checked: how the voice stage speaks "October 2" (it reads digits as numbers, so "two", not "second"); to be listened to in the confirming run.
