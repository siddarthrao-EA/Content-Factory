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
