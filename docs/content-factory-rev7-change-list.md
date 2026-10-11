# Content Factory: Rev 7 change list (visual system)

Branch `claude/sleepy-newton-dpoknu` in both repos (Content-Factory and DataDomine). Nothing is on `main` yet. Decisions: `content-factory-decision-record-rev7-visual-system.md` (D1 to D25). Plan: `content-factory-build-plan-visual-system.md`.

| ID | What changed | Where |
|---|---|---|
| R7-01 | Colour roles (light base, red accent), the six type sizes, a hard 28 px minimum, the three fonts including IBM Plex Mono. | DataDomine `theme/theme.yaml`; `visuals/kit.py` |
| R7-02 | Shared components: tag bar, title and measure line, footer, chip, badge, node (with icon, wrapping label, active state), connector (solid, dashed, blocked, active, elbow), zone, gate. | `visuals/components.py` |
| R7-03 | 44 Phosphor icons in two weights, a concept map of 51 keys, the MIT licence. An unknown key draws a plain labelled box. | `visuals/icons/` |
| R7-04 | Families Statement, Number (stat, pair, pictogram), Event and timeline, Evidence, Slot. | `visuals/families.py` |
| R7-05 | Chrome cards redrawn: intro, chapter (with progress rule), sources, sponsor, end screen, next episode. | `visuals/families.py` |
| R7-06 | Families Chart (line with marker, bars), Comparison, Ranking. | `visuals/data_families.py` |
| R7-07 | One diagram renderer for Process and Structure: gate chip, bypass, numbered links, zones, staged build. Old diagram names point to it. | `visuals/diagrams.py` |
| R7-08 | The planner picks one of ten families; Python picks the variant and the details (`compose`). `menu.yaml` is the ten families. | `storyboard/steps.py`, DataDomine `templates/menu.yaml` |
| R7-09 | Per-family checks. A `drop:` problem (number not in the facts, passage not word for word, chart without two values, change without a baseline) is never retried: the beat drops to Statement and is flagged. A shape problem (a length, a count) is retried once as before. | `storyboard/steps.py` |
| R7-10 | "Template needed" and the placeholder card are gone. A failed beat is Statement in its own narration; a person or place stays Slot. A beat Visuals cannot draw also shows Statement. | `storyboard/steps.py`, `visuals/steps.py` |
| R7-11 | The script's visual hint list is the ten families. | `script/steps.py` and prompts |
| R7-12 | Dates are written month first ("October 2, 2025"); Python reorders day-first dates. Spelling stays British. | `textfix.py`, three system prompts |
| R7-13 | Reports show each family's share and how many beats fell back. | `storyboard/steps.py` |
| R7-14 | Old template names stay as aliases, so ep01 and ep02 reruns from Visuals draw in the new look. | `visuals/templates.py` |

## Not built (decided, not done)

Comparison "before and after" and "paired bars"; Ranking "stack"; Chart without a baseline at zero; pictogram of anything but a count out of 20; cross-beat transitions; the website theme; a document-page variant of Evidence for the new look (the old drawn page still serves `document_highlight`).

## Install order (nothing is installed yet)

1. Both branches are merged to `main` together (the engine needs the new menu; the new menu needs the engine).
2. On the HP: `factory status` shows no run, then `git pull` in both repos.
3. On the HP: IBM Plex Mono is installed (the Visuals stage stops with a clear message if it is not).
4. Run `factory start datadomine ep02 --from=storyboard`, then the new episode in full.

## Round 2 (after the first confirming run, ep02, 2026-10-11)

| ID | What the run showed | Fix |
|---|---|---|
| R7-15 | The model wrote "Step | request enters path" and "Level | Eliminate": every process node was labelled "Step" and every ranking rung "Level". The menu wording asked for exactly that. | Menu wording fixed with examples. Python also repairs it: a generic word as the name is replaced by the detail (`compose`). |
| R7-16 | 12 of 66 beats fell back to Statement; several because list numbers ("Level 1", "1 |") were read as figures not in the facts. | Level, tier, layer, rank, zone, gate and more count as ordinals; "1 |" is list numbering. |
| R7-17 | One dated item failed the event check three times. | Python turns one "date: event" item into the date and the event. A date in text together with items is allowed (the event above its ruler). |
| R7-18 | A dash in an evidence speaker failed three times. | Dashes in the speaker and source are Python's; the quotation keeps the article's punctuation. |
| R7-19 | A structure with one zone, and a statement of 186 characters, failed. | Structure takes one to three zones; Statement allows 200 characters. |
| R7-20 | Node tag lines and source lines were cut to one line ("HARMFUL PATH BLOCKED" cut). | Tag lines wrap to two lines; source lines wrap to two lines at 32 px. |
