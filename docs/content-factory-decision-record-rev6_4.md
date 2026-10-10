# Content Factory: Decision Record, Rev 6.4 (addendum to Rev 6, 6.1, 6.2 and 6.3)

**Date:** 2026-10-10.
**Status:** records the second confirming run (ep02, an article with no images) and the fixes made after reading its reports. Rev 6.4 wins where it differs.

## 1. The ep02 run

Run `20261010-013452-datadomine`, `factory start datadomine "The Architecture of Harm Reduction.docx"`: 249 of 249 pieces, 12 h 35 min (ep01: 13 h 40 min). Model time: Ingest 4.5 h, Script 3.2 h, Spin-offs 2.0 h, Storyboard 1.55 h; Visuals drawing 12.5 min. Rough cut 11:49, 165 captions, 81 clips, package 2.23 GB. Two assembly flags (stand-in narration, 9 placeholder beats).

Article: 5,585 words, 37 sources (all 37 citation markers matched), **0 images**. The three "figures" are Word tables, so Intake found no images and warned three times ("the text mentions Figure N, but no image has that caption"). Nothing went to image reading or the diagram path. The planner drew everything from the text: concept_diagram 16, thesis_card 11, event_card 9, kinetic_text 9, placeholder_card 9, architecture_evolve 5, big_number 4, process_flow 3, role_triptych 2, document_highlight 1.

## 2. Findings and fixes

| # | Finding | Fix (built, tested against stand-ins) |
|---|---|---|
| 1 | **The video's first sentence and first card said "1 January 2021"; the article says only "in 2021".** The hook rule asked for a date, the model invented the day and month, the number check caught it three times, the model could not fix it, and it shipped with a flag. | `textfix.given_dates`: a day or month the facts do not give is removed, the year is kept ("On 1 January 2021" becomes "In 2021"). Applied to the plan's hooks, to every section sentence and to editor edits. The plan and system prompts now say a date is only as exact as its fact. |
| 2 | **57 "quote not found" flags, and "Unsourced" tags on screen.** The model files some claims under the wrong section (the intro section has the same name as a later one), so Python cannot cut the passage from that section and the fact loses its source. | When the passage is not in the section's text, Python looks in the whole article. On ep02's own data this recovers 33 of the 57. The other 24 stay flagged: the model's first and last words are not in the article. The checks still flag a passage that sits in another section. |
| 3 | YouTube metadata failed three times: the model wrote the hook lines as one block, the rule wants 2 or 3 lines. | Python splits a single block by sentence and keeps at most three. |
| 4 | A dash in a planner label sent a Storyboard section back for a retry that failed. | Python replaces dashes in titles, text and items (not in quote cards). |
| 5 | Five visual hints "1. Eliminate" to "5. Redress" were cleared as "a number not in the facts". | List numbering at the start of a hint is no longer a figure. |
| 6 | 9 placeholder cards (8 where the planner asked for something the menu cannot draw: a portrait, a factory floor, a split screen, a flow chart; 1 quote card whose text was not in the article). | Already built (Rev 6.3 section 7): the beat shows its own narration as a text card. Not in this run, which ran before the change. |

## 3. Open

- **Blog length.** The blog came out at 670 words (target 800 to 1,200); parts 2, 3 and 5 were 62 to 66 percent of their plan. The model writes about two thirds of what it is asked, with or without retries. Option: Python asks for about 1.4 times the planned words. **Siddarth decides.**
- **Figures that are tables.** An article whose figures are Word tables has no image to read, so the NIOSH hierarchy (five rungs) became a placeholder. The text is in the article, so a text-diagram path is possible. **Design decision, not made.**
- **Article items for the author:** a Mill paragraph needs a citation marker (sources 4 to 6); sources 33 and 35 have no link; 6 source links refuse automatic checks (open by hand once); the essay's address was not given (`--url=` next time).
- Stand-in voice and sponsor card: unchanged by decision.

## 4. Not tested

No model ran in any test. Whether the hook now keeps its year-only date, how many of the 33 recoverable quotes are really recovered, and whether the blog or hook lines pass are shown only by the next run.
