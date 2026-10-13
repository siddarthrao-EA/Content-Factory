# Content Factory: Decision Record, Rev 8 (scenes, visual first), running draft

**Started:** 2026-10-12. **Status:** built 2026-10-12 (section 5); not yet run on the HP. Items marked **decided** are Siddarth's, taken from the design conversation of 2026-10-11 and 2026-10-12. Everything under "Proposed" or "Open" is not decided. The build starts only when the design is final (CLAUDE.md rule 4).

**Why this record exists.** The ep01 video was not engaging enough. Reading the chain showed why: article, then facts and analysis (sentences), then a script written as an essay, then visual hints, then a second model mapping hints to templates. The visual is lost at the first step and invented at the last. Clips works because the author already designed every visual and the model only fills tested templates. The ep01 contact sheet judged in this conversation is from before Rev 7 (ten families, no placeholders, merged to `main`, never installed or run), so how much of the thin look Rev 7 already fixes is unproven.

## 1. Decided

| # | Decision |
|---|---|
| D26 | **Spin-offs leave the factory.** The blog, LinkedIn and X posts become their own solution. They are taken out of this engine. |
| D27 | **Script and storyboard are rebuilt as one solution, visual first, narration second.** The order becomes: inventory of what the article can show, then a scene plan, then narration written to each scene, then how each scene builds. The current order (script, voice, storyboard timed from audio) is replaced. |
| D28 | **The unit is the scene, not the sentence.** One scene per Heading 2 or 3 of the article, 20 to 60 seconds, built in stages while the narrator speaks. About 15 to 25 scenes for a long video. |
| D29 | **Figures stay native to the docx.** Siddarth keeps the images as the docx holds them and does not supply external sources (SVG, CSV). The factory therefore reads chart images from pixels. |
| D30 | **Synthetic voice stays, as a guide track only.** Siddarth records his own narration in Resolve and meets the clip timings there. The factory voice is never published. This avoids a synthetic voice in the brand. |
| D31 | **One repo, separate pipelines with separate commands, sharing one core and one lock.** (Option B of the split options.) The one-lock, one-run hardware rule stays. |
| D32 | **Dark base replaces the light base.** The dark variant ("Nero") of the Rev 7 theme is used, because the light red, steel and grey look was dull and the dark is closer to the website branding. This supersedes D8 and D9 (light base everywhere) and the light chrome cards of D23. **Update 2026-10-12:** the red palette is kept for now, because a red palette is closer to PolyMatter. The final colours are decided after the first generated video is seen. |
| D33 | **Episode choices for the Architecture of Trust, tried first:** hook with the Cruise event (1A); theory first, then the two cases (2A); scenes 3 to 6 kept as four separate scenes (3A), "let's see how this goes". The bookends (seven seconds, the 20-point gap) are agreed in principle and finalised when seen in practice. |
| D34 | **Hero diagram idea and the open-loop idea are accepted.** One diagram grows through the video (for the Architecture of Trust, Figure 11, the three layers). The scene list marks it. How the factory proposes it: the figure whose caption best matches the essay's title and thesis, confirmed by Siddarth in one line. |
| D35 | **Prose-heavy scenes use a toolkit, not free drawing.** The argument shape of a paragraph (about eight: definition, contrast, cause chain, sequence, escalation, exception, analogy, objection and answer) is named by the model and drawn by a designed template. The model never free-draws. Accepted for scenes 3 to 6 of the Architecture of Trust. |
| D36 | **Business benchmarks (retention, sponsor rates, comparable channels) are for later strategy**, not for the build. Research notes were given in the conversation; none is a build input. |
| D37 | **Scene 1 closes on the promise in words (option C, 2026-10-12).** No numbers on screen in the scene's last step. The title with its numbers lives in the intro card and the thumbnail. When a title is about a price, its numbers are absolute amounts of money (rule R-003). Which dollar figures the title uses (for example "$10 billion. $20 billion." or "$2.7 billion. $20 billion.") is still open. |
| D38 | **A rules ledger** (`docs/rules-ledger.md`), kept for every rule that comes out of a review, with Python checks wherever possible. First entries: R-001 the unit follows the claim, R-002 a number is shown only once it has been said, R-003 a price is an absolute amount. |

## 2. Proposed, not yet decided

- **YouTube metadata** (titles, hook lines, tags, chapters, show-notes sources, today made by the Spin-offs stage in `spinoffs/meta.py`) belongs to the video pipeline, since a YouTube video needs it. Chapters would come from the scene list, with final times from the markers of Siddarth's own Resolve timeline.
- **The scene list as a file Siddarth approves** before narration or drawing starts, one line per scene (scene, visual, density, who makes it).
- **Beat roles:** anchor (screen and voice say the same on purpose: titles, quotes, big numbers), evidence, atmosphere. The ban applies only to accidental repetition.
- **Series bible**, once per series, for the three roles, recurring motifs and hero conventions; the scene list is made per essay.
- **Captions** timed from Siddarth's recorded voice (drop the audio on the HP, reuse the hear-check worker), because factory word timings will not match his voice.
- **Voice stage simplified** for a guide track: drop the hear-check, the loudness work and the pronunciation list.

## 3. Open

- **The colour code** for ability, integrity and benevolence (the essay's Figures 10 to 12 use blue, amber and red). The theme has one red accent. The dark palette and its roles are also to be settled (the Rev 7 Nero values: background #0E0E10, surface #1A1A1D, ink #F3F1EC, text 2 #A4A7AD, line #2E2E33, accent red #D40000, red for text #FF3B30, data grey #6C6C76, data steel #8FA3B5; the website uses a bluer deep ink, #0D1117).
- **Whether the palette itself is the dullness,** or the light base was. Dark alone may not change the red, steel and grey roles.
- **Names** of the pipelines and commands.
- **The title's own numbers** for the intro card and thumbnail (D37).
- **Where the old dark brand file** (`DataDomine/brand/datadomine_brand.py`, slate with #E3120B and cyan) and the intro template v3 stand against the theme.
- **Native figures framed on a dark base:** the essay's figures are light-background PNGs.
- **The blank "point 5"** of 2026-10-12 was a typo (answered under D32).
- **Trial run 1 (2026-10-12)** of the Architecture of Trust, played by hand with the factory's real Python checks: `docs/trial-runs/2026-10-12-architecture-of-trust/trial-report.md`. Its findings (scene length, text cards, the three roles) are open design questions listed there.

## 4. Not tested

No factory code was run for any of this. Counts, durations and sizes in the conversation are estimates from reading the code and the essay.

## 5. Build record (2026-10-12)

Built at Siddarth's instruction: remove the spin-offs, apply the rules ledger, apply the dark profile, and everything else locked in.

- **Spin-offs removed** (`factory/stages/spinoffs`, its test). Recoverable from Git (tag `pre-rev8-spinoffs`). YouTube metadata moved to a new `metadata` stage.
- **Stage order:** intake, ingest (adds `inventory.json`), scenes (was script; `--from=script` still works), metadata, voice, storyboard, visuals, assembly.
- **Rules R-001 to R-004** are code in `factory/rules.py`.
- **Dark base:** `theme/theme.yaml` in DataDomine is the Nero dark theme (`mode: dark`); the old light file is `theme-light.yaml`.
- **Voice is a guide track:** the hear-check is off (`voice: listen: false`).
- **Scene clips:** a scene longer than `clip_max_s` (60, in `templates/menu.yaml`) is split into clips; each clip is drawn as steps in one Manim scene.

**Assumptions to confirm (Siddarth never chose these):**
1. Scene length: scenes over 60 s are split into clips (my option A). Change `clip_max_s` to alter it.
2. The scene-list approval stop is off (`scenes: approve: false`).
3. The hero figure is chosen and recorded but not yet drawn as one growing diagram.
4. Argument shapes are hints in the prompts only, not drawn templates.
5. Without the hear-check, captions are timed evenly across each sentence.

**Not tested:** no real Gemma run, no HP run, Kokoro voice on the HP, or Resolve import. Scene clips were rendered only in tests. The Mac and HP are not updated yet.

## 6. First real run, 2026-10-12: the plan did not fit the window (decided: option B)

Run 20261012-132230 on the Architecture of Trust finished Ingest (about 8 hours, 114 facts, 120 analysis points) and stopped at the Scenes plan: the single request was about 15,000 tokens against a limit of about 12,900 (window 16,384, 3,500 kept for the answer). Siddarth chose **option B, two requests**.

- **Part 1 (`plan`):** hooks, title, promise, hero figure and the scenes. It reads the facts (a hook and the title stand on them) but not the analysis, and does not list facts per scene. Measured on the real Ingest file: about 10,400 tokens. If a bigger article still does not fit, the fact lines are cut to 110, then 80 characters, and only then does the run stop for a decision.
- **Part 2 (`assign-NN`):** the facts and analysis points are given to the scenes in chunks of 100 items, one model request a chunk (about 3 for this article). Python drops scenes that do not exist, files ids in the right list and sorts them. After the last chunk it flags items no scene uses, scenes left with no facts, and an order of ideas that differs from the article's (S-13).
- The scene-list file and the rest of the stage are unchanged. Resume with `factory start datadomine ep03 --from=scenes`; Ingest is kept.
- **Not tested:** the two prompts on the real model. The request size of part 1 was measured on the real Ingest data; the size of part 2 was estimated (about 6,500 tokens a chunk).

## 7. Speed: where the first run's 8.5 hours of Ingest went (2026-10-13; decided: do 1 now, test the smaller model after the run)

Measured from ep03's `ingest.json`: 30,624 s of model time. Claims about 6 h, figures about 70 min, skeleton 35 min, links 35 min, consistency 10 min. The model writes about 1.4 tokens a second on the HP's processor; almost all of every piece is the answer being written, not the article being read.

**Waste found:** claims-05 hit the 4,096-token limit twice (47 min each) and worked on the third try (26 min, 2,571 tokens for 614 words). The same request was repeated, which is the retry CLAUDE.md warns against. The cause of the runaway is not known (the cut answers were not kept).

**Built (option 1):** a section over 550 words is asked for in two parts (halves at a paragraph break), each with its own token cap (6.5 tokens a word plus 400). An answer cut off at the limit is never asked for again as it was: the passage is split and each half asked for on its own (down to 120 words, then ordinary retries). A runaway now costs at most the time of a short answer. Ids of split parts are prefixed so analysis links stay inside a part; cross-part links are left to the `links` piece, as for cross-section links.
**Trade-off:** a claim in the second half cannot rest on a fact of the first half inside the same section; the `links` piece covers it.
**To do after the run (decided):** test a smaller Gemma on the HP for the mechanical steps (claims, links, figures) on a sample of two sections, and compare with the 26b output before anything changes. Not done: it needs the HP free.
**Not tested:** against the real model.

## 8. Design-doc videos for job applications (2026-10-13, under review)

**Source:** the SLUDGE page (`raosiddharthp.github.io/SLUDGE/`, a design doc for the fictional Old Street Mutual) and its customer brief. Measured from the uploaded HTML: 14 sections, about 3,900 words, 11 inline SVG diagrams, 9 tables, no images, one script holding the simulation data. The factory today cannot take it: Intake accepts only `.docx`, the plan requires an event hook, and the channel voice bans first person.

**Siddarth's choices (answering the four questions):** build as a separate design-doc pipeline in the same repo (A); first-person voice (his own narration); both a full walk-through and a 3 to 4 minute pitch from the same scenes; the page only as source.

**Added context:** the aim is job applications for Google FDE and CE roles, about 20 projects. The script should read as a pre-sales pitch from the FDE angle. In Resolve he adds screen captures from Google Cloud and the ML platform, then packages the video with the design doc, the Git link and the documentation.

**Open question he raised the same day:** whether to skip a parallel solution altogether and use Clips for the animations and tell the story in Resolve. Options and a recommendation were put to him; the build of a design-doc pipeline is on hold until he answers. Nothing is built for this.

## 9. After the 13 October run: kill and approve commands, Python files the facts, a smaller-model test (decided 2026-10-13)

The run (20261013-032026) took 99 minutes for the plan and about 35 minutes for each assign piece, 2 h 49 min for three pieces. Siddarth stopped it and decided: do 1 (Python files the facts under the scenes) and 2 (test a smaller model now, while the HP is free), and add kill, redo and approve commands modelled on Clips.

- **Python files the facts (built).** Each plan scene now names the article headings it covers (`headings`). Python gives every fact and analysis point to the scene that covers its own section, and an analysis point also takes the facts it rests on. Only items whose section no scene covers go to the model, so the `assign-` pieces take no model time. A plan without `headings` (the one in the stopped run) is read as one scene a heading when the counts agree, else by the closest name.
- **`factory kill [-y]` (built).** Asks first, ends the run's process group (renders and encoders too) and frees the lock; finished pieces are kept, the piece in flight is lost. HP side: `factory-hp kill`.
- **`factory approve` (built).** Goes on after the scene-list stop (`scenes: approve: true`). Also `factory resume <RUN_ID>` on the Mac.
- **`factory redo` (not built).** In Clips it redraws clips named in a list file. What it means for the factory (redo a scene, or a clip and what depends on it, with a note from Siddarth) is waiting for his design choice.
- **Smaller-model test (tool built, not run).** `factory-hp modeltest <model> <epNN> <section>...` asks the smaller model for the claims of ingested sections and compares with the main model's saved answer (time, claim counts, quotes found, numbered facts kept). It writes `~/factory/modeltest-<model>-<ep>.md`. The first test is claims only; Scenes writing needs a plan and is tested after.
- **Not tested:** the Mac `bin/factory` commands (no zsh here; only read through), the new plan prompt on the real model, the modeltest tool against Ollama.
