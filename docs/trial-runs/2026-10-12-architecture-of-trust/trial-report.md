# Trial run 1: The Architecture of Trust (2026-10-12)

**What this was.** A mini trial of the new design on one essay, before anything runs on the HP. No model ran. Claude played the Ingest, Plan and Script models by hand, following the decisions in `content-factory-decision-record-rev8-scenes.md` and the voice profile. The factory's own Python (`factory/stages/script/common.py`, `_checks_for`, `textfix`, the voice `spoken` rules, the channel settings and the profile's banned list) then checked the result. Nothing in the engine was changed.

## 1. The stages, as simulated

| Stage | Who did it here | Result |
|---|---|---|
| Read | Python (`trial-code/read_step.py`) | 11 headings, 12 figures, 43 footnote ids, 19 distinct years, 3 bold framework lead-ins ("Ability, architecturally, is a measurement layer" and two more), 5,413 body words. |
| Ingest | Claude by hand, standing in for the model | 64 facts and 29 analysis items, each with a passage copied from the essay. Python confirmed every passage is in the essay (one was mistyped and fixed). |
| Plan | Claude by hand | Title, promise, thesis, 3 hooks, 12 scenes, sponsor after scene 6. All plan checks pass. |
| Script | Claude by hand | 86 sentences, 1,620 spoken words, about 11.6 minutes at 140 wpm. |
| Checks | The factory's real Python | First draft: 8 hard problems. Second draft: 0 problems, 0 flags. |
| Storyboard (simulated) | Claude by hand | Per sentence: a visual family and what appears (`build_sheet.md`). |

## 2. What the checks caught on the first draft

1. One quoted passage was not in the essay (mistyped).
2. **The promise sat in scene 2.** The engine requires the promise inside the first (hook) section and within 105 spoken words. So the hook and the promise must share one scene.
3. 1,742 words, over the 1,680 cap.
4. Scene 8 (Boeing) was 240 words against a 185 budget.
5. Five visual hints showed numbers that were in neither the sentence nor its tagged facts (for example "layer 1"). One sentence used a year (1995) it had not tagged.
6. 44-word and 31-word sentences, three first names not in the tagged facts, and two certainty words ("proves", "never") were flagged.

The second draft fixed these. Python made no repairs of its own on it.

## 3. Results

- **Length:** 1,620 words, 30% of the essay. 11.6 minutes of narration; the guide track runs to about 13:30 with the 60 s sponsor slot and the gaps.
- **Sponsor slot:** after scene 6, at 42% of the words (the window is 40% to 55%).
- **Facts:** every sentence is tagged to the facts it rests on. One fact (F019, Baier's third point: people are not self-sufficient) is no longer used, because it was cut for length.
- **Figures:** all 12 of the essay's figures land in a scene (1 in scene 2; 2 and 3 in scene 3; 4 in 4; 5 in 5; 6 in scenes 1, 6 and 12; 7 in 7; 8 in 8; 9 and 10 in 9; 11 in 10; 12 in 11).
- **Visual families asked for, by sentence:** statement 23, comparison 12, number 10, event 9, ranking 9, chart 8, slot 5, structure 4, process 3, evidence 3 (86 in all).

## 4. What the trial found about the design (not decided)

1. **Scene length.** The plan was 20 to 60 seconds. On the guide track 6 of 12 scenes run longer than that or at the limit: scene 4 (65 s), scene 6 (60 s), scene 7 (82 s), scene 8 (89 s), scene 10 (75 s) and scene 12 (73 s). Scene 2 is only 22 s. Either the long scenes split into two clips each, or the limit is raised. The menu's `figure_max_s` is also 60.
2. **Text cards are still 27% of the sentences.** 23 of 86 sentences ask for a statement, and 12 of those are "tone" cards (13 if the planned next-episode card is counted), where the screen would only restate the line (scenes 1, 5, 6 and 11 most). The wish to avoid these was the point of the redesign. Each needs a better visual: attach it to the hero stack, the AAA line or the chain instead of a card. The scene build-up is where that has to be solved.
3. **The three roles appear only in the closing questions.** The voice profile wants each case to show which role decided what. The essay does not assign roles, and the script may not invent facts. So the cases name organisations, not roles. This needs a rule: either the series bible assigns roles to the framework's layers (ability to the Engineer, integrity to the Architect, benevolence to the Principal, as the closing questions already do), or the profile loosens.
4. **The profile's quality rules are only partly met, and the checks cannot see them.** Done: hook is a dated event, promise within 45 s, a fair statement before each criticism (the Cruise vehicle braked; MCAS was built to compensate for new engines), one human detail per case (more than 100 employees knew; most pilots did not know MCAS existed), bookend ending with three role questions and the next-episode marker, no "I", "you" or "we", no banned words. Not done: the editor pass; "one unexpected but accurate sentence per section"; "each section ends by opening the next question" (scenes 6 and 9 do; most others do not).
5. **Baier's three points became two.** To stay inside the word cap, the "people are not self-sufficient" argument was cut.
6. **Hooks 2 and 3 are lightly drafted.** Only the chosen hook (H001) was worked through; H002 and H003 pass the plan checks but their claims were not tied fact by fact.
7. **Guide-track times are estimates** at 140 words per minute. Siddarth's own pace will differ, so Resolve holds or trims.

## 5. What was not tested

- No Gemma ran. The real models would write differently, take retries, and may fail checks I passed by hand. The retry and failure behaviour is unknown.
- No clip was drawn. The build sheet is a plan, not a render. How the build-ups look, and how long each takes to draw, is unproven.
- The editor pass, the voice stage, the real Storyboard and Visuals code, and Assembly were not run.
- The dark theme and the colour code were not drawn.
- The facts and analysis were written by hand from reading the essay, so they flatter the pipeline: a real Ingest may miss some.

## 6. Files here

- `script.md`: the script, scene by scene, with each sentence's visual and tags.
- `script.json`, `facts.json`: what the stages would write.
- `build_sheet.md`: per scene, what appears and when.
- `inventory.json`: the Read step.
- `trial-code/`: the scripts used (`run.py` runs the real checks; it needs the essay as `article.md` beside it and the DataDomine repo linked under `repos/DataDomine`).
