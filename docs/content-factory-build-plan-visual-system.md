# Content Factory: build plan for the visual system (Rev 7)

**Written:** 2026-10-10. **Status:** for Siddarth's OK. Nothing here is built yet. It implements decisions D1 to D19 in `content-factory-decision-record-rev7-visual-system.md`; the drawings are in `docs/design/`.

## 1. What done looks like

1. Every beat belongs to one of the ten families. No `template_needed`, no placeholder cards. Re-running ep01 and ep02 from Storyboard gives zero placeholder clips.
2. Every clip is on the light base with the red as the highlight, in the six type sizes, nothing below 28 px, on the 12-column grid.
3. Text that does not fit is never drawn overflowing: it is shortened by the planner (one retry) or the beat drops to Statement or Slot.
4. A gallery of every variant, rendered by the real engine, matches the approved boards.
5. All test files pass. The report for each episode shows each family's share and any beat that fell back, and why.

## 2. In scope, and not

**In:** the theme and tokens, the shared components, ten families and their templates, the chrome cards, the storyboard planner and checks, the script stage's visual hints, the reports, the tests, the gallery.

**Not in this plan (deferred, each needs its own decision):**
- Transitions between beats (the red wash, the glitch tear). Each beat is its own clip, so these need extra frames at the clip ends and a Resolve-side step. Motion inside a beat (draw-on, highlight sweep, reveals) is in.
- The blog page's theme. It comes from the website file `theme/cab-article.html`, which is amber. Changing it is a website decision.
- Real images, image intake and the licence gate. The Slot family leaves a labelled gap for the image you add in Resolve.
- Serial comma removal as an automatic repair. A comma before "and" is correct in many other places, so I propose a prompt rule and a flag only (D2). Written-style work from the Economist guide (numbers rules) is a separate small package, listed in section 9.

## 3. How it works

**Family first.** The storyboard planner picks one of ten family names for each beat and fills that family's fields. Python picks the variant (for example Number as a single stat or as a pair) from the shape of the data, runs that family's checks, and falls back if a check fails. The family name is stored on each beat next to the template name, so reports can show shares.

**Fields per family** (extending the beat's existing title, text and items):
- Statement: text. Number: text (the number), title (what it measures), items (baseline and period, optionally a second number). Event and timeline: title (who did what), text (the date) or items ("date: event"). Comparison: items, one per side, "Heading | row | row | row". Chart: items "label: value" (a line when the labels are years, bars otherwise). Ranking: items "Level | one line". Evidence: text (verbatim), title (speaker), items (source). Slot: title (the label), text (caption).
- **Process and Structure share one renderer** driven by the diagram description the Storyboard already asks the model for (zones, nodes, links, stages tied to sentences, with Python repairs). That reuse is the biggest saving: `figure_diagram` is generalised, not rewritten.

**Icons.** Phosphor, MIT. About 40 concept keys the planner may name (data, server, cloud, ai, person, team, document, law, security, lock, warning, regulator, chart, settings, flow, audit, time, money, vehicle, aircraft, hospital, factory, building, network and so on), mapped by Python to a regular and a fill icon. An unknown key means a plain labelled box (D14). Only the used icons are copied into the repo, with the licence file.

**Checks and fallback.** Per family, as in section 12 of the design record. A text-length check goes back to the planner once; the other checks (a number not in the facts, a passage not verbatim, fewer than two chart values) never retry, because the model cannot fix them: Python drops the beat to Statement (or Slot) and flags it.

**Compatibility.** Old template names stay as aliases of the new templates, so reruns from Visuals on stored storyboards (ep01, ep02) still draw.

## 4. Work packages, in order

Sizes are relative: S small, M medium, L large. Gates are where I stop and show you rendered frames.

| WP | What | Where | Size |
|---|---|---|---|
| 0 | **Spike (done).** Manim draws the Phosphor icons in both weights and colours and animates them. | scratch | done |
| 1 | **Foundations.** Theme tokens (colour roles, six sizes, grid, mono face), shared components in `kit.py` (tag, title and measure line, footer, node, connector, badge, chip, zone, icon loader), a hard minimum of 28 px and fit helpers. Add IBM Plex Mono to the font check. | `theme.yaml`, `kit.py`, new `icons/` | M |
| 1b | **Design the chrome cards** (chapter, source list, intro and outro, sponsor, end screen, next episode). Not yet drawn. A fifth board for your OK first. | `docs/design/` | S |
| **Gate A** | I render the component boards with the real engine and compare them with the approved boards. | | |
| 2 | **Simple families:** Statement, Number (with pictogram), Event and timeline, Evidence, Slot, and the chrome cards. | `visuals/` | M |
| 3 | **Data families:** Chart (line and bars, with event marker, bracket, highlight), Comparison, Ranking. | `visuals/` | M |
| 4 | **Diagram renderer** for Process and Structure: nodes with icons, connectors (normal, numbered, dashed, blocked), gate chips, zones, staged build tied to sentences. | `visuals/`, `storyboard/figures.py` | L |
| **Gate B** | The full gallery, one frame per variant. | | |
| 5 | **Planner:** `menu.yaml` becomes the ten families, a shorter prompt, the family schema, the variant picker, the per-family checks, the fallback, `template_needed` and the placeholder logic removed. Per-family share in the report. | `storyboard/`, DataDomine `templates/menu.yaml` | L |
| 6 | **Script hints:** `SHOWS` becomes the family list, the prompt describes each, and the hint number check ignores list numbering (already done). | `script/` | S |
| 7 | **Tests and docs:** stand-in model tests for every family, fallback and check; a gallery sample for every variant; a change list by ID. | `tests/` | M |
| **Gate C** | Install and the confirming run (section 6). | | |

Order of risk: WP 4 and WP 5 are the largest; WP 1 and WP 4 carry the main technical risk (fitting text and diagrams automatically).

## 5. Tests, and what they cannot prove

I can test here: every template drawn by the real Manim, with the real fonts, and the frames looked at; the parsers, the checks and every fallback with a scripted stand-in for the model; the full Visuals and Assembly test.

I cannot test here: whether the local model chooses families and fills the fields well (prompts are unproven until a run, as before); the fonts on the HP; real timings.

## 6. Delivery and the confirming run

1. I push the engine to a branch and the two `DataDomine` files (`theme/theme.yaml`, `templates/menu.yaml`) to a branch. You merge, then `git pull` on the HP, only when `factory status` shows no run.
2. On the HP, check IBM Plex Mono exists (`fc-list | grep -i "plex mono"`); I will give the exact install command if it does not.
3. Confirming runs start at Storyboard, because Ingest, Script and Voice are unchanged and their results are kept: `factory start datadomine ep02 --from=storyboard`, then ep01. I estimate about 3 hours each (Storyboard about 1.6 h of model time, drawing about 15 minutes, ProRes about 45 minutes). That is an estimate, not a measurement. Every clip is redrawn automatically because the drawing code changes.
4. Nothing under `factory/media` is deleted.
5. What I read afterwards: placeholder count (must be zero), the family shares, the fallbacks and their reasons, any text that was shortened, and your look at the rough cut.

## 7. Risks

- **Fitting text and diagrams automatically** is the hard part. Mitigation: limits in the planner prompt, Python fit checks, one retry for length, fallback to Statement. The limits come from the drawings (node 240 px tall, label 24 characters, quote 20 characters a line).
- **The model's variety.** The planner may lean on one family. Mitigation: the existing "at most 3 in a row" rule and the share report; a hard limit only if a run shows the lean.
- **Icon choice by a local model.** Mitigation: a closed list of concept keys.
- **A big change in one go.** Mitigation: three gates where I show rendered frames; old names stay as aliases.

## 8. Questions for Siddarth before WP 1

1. **The channel accent moves from amber to red.** The wordmark in the intro card and the end screen currently follow the website's amber. Should those cards follow the new red, or keep the website's amber for the brand mark only?
2. **The chrome cards** (chapter, source list, intro, end screen, sponsor, next episode): I draw them for your OK before building (WP 1b). Agree?
3. **Confirming runs:** ep02 only first, or both episodes? I suggest ep02 first, then ep01 if it looks right.

## 9. Related, not part of this build

- Written style from the Economist guide: the numbers rules (comparison marker and period, percent against percentage point, real against nominal, no spurious precision) as Script and Spin-offs prompt lines and flags. No serial comma (flag only). Small; can follow after Gate C.
- Ep03 (the condensed Sludge essay) after the confirming runs.
