# Content Factory: Decision Record, Rev 6.1 (addendum to Rev 6)

**Started:** 2026-10-06
**Status:** running addendum for the fix round. Rev 6.1 adds to Rev 6 and wins where they disagree. Entries are added as decisions are made.

---

## 1. Resolve import (closes Rev 6 §11 item 1 and bug list AS-01)

Tested on 2026-10-06 with the dd-ep01 package, DaVinci Resolve 21.1 build 15, free edition, in a new project.

| Item | Result |
|---|---|
| `timeline.otio` | **Works.** No errors or warnings. 84 clips on V1 in order (last is B084), one narration clip on A1, nothing offline, picture and sound match, timeline ends at about 00:12:33 (the rough cut is 12:33). |
| `captions.srt` | **Works.** Captions matched the voice at the start, just after the sponsor card, and at the end. |
| `timeline.fcpxml` | **Fails.** Resolve reports: `Unable to find inherited value for key "library". Line 4.` The file written by the OpenTimelineIO Final Cut adapter has no library wrapper. |

**Decisions (Siddarth, 2026-10-06):**

- **`timeline.otio` is the one timeline format.**
- **`timeline.fcpxml` is dropped.** It is not to be fixed. If a later Resolve version stops accepting `.otio`, a second format is decided then.

**Import procedure that worked:**

1. New project. File > Project Settings > Master Settings: 1920 x 1080 HD, timeline frame rate 30, playback frame rate 30. Save. This comes before any import, because Resolve locks the frame rate once media is in the project.
2. File > Import > Timeline, choose `timeline.otio`. In the file window, ⌘⇧G accepts the folder path.
3. The "Load OTIO" window shows 1920 x 1080, 30 frames per second and start timecode 00:00:00:00. Leave every option as it is ("Automatically set project settings" and "Automatically import source clips into media pool" are ticked) and click Ok.
4. File > Import > Subtitle, choose `captions.srt`, and place it on the timeline by its own timecode.

The timeline starts at 00:00:00:00, not Resolve's usual 01:00:00:00.

**Code changes this creates (for the fix round, not yet made):**

| ID | Type | Severity | Change |
|---|---|---|---|
| AS-06 | Bug | Low | Assembly stops writing `timeline.fcpxml`. Remove the fallback wording from the package `README.txt` and from `assembly_report.md`. Remove `otio-fcpx-xml-adapter` from `~/.venvs/factory` and from Rev 6 §3.1. |
| AS-07 | Bug | Low | Rewrite the package `README.txt` to the procedure above, including the project settings step and how captions are placed. Confirm the exact menu wording for placing captions with Siddarth when this is written. |

## 2. Output lives in one place (new rule)

**Rule (Siddarth, 2026-10-06):** output files exist in one place only. Once the Resolve package is on the Mac, it is removed from the HP.

**The delete is manual, by decision,** so that it can never happen by accident. The engine does not delete the package.

Procedure, run on the Mac:

1. Copy: `mkdir -p "/Users/raakshus./Movies/Factory/<episode>" && rsync -a --progress hp:factory/media/datadomine/<episode-folder>/package/ "/Users/raakshus./Movies/Factory/<episode>/"`
2. Prove the copies are identical (prints nothing when they match): `rsync -anci hp:factory/media/datadomine/<episode-folder>/package/ "/Users/raakshus./Movies/Factory/<episode>/"`
3. Only then delete: `ssh hp 'rm -rf ~/factory/media/datadomine/<episode-folder>/package'`

What follows from this:

- Nothing is lost. The lossless masters stay on the HP in `visuals/masters/`, and the package is rebuilt from them.
- The next Assembly run on that episode remakes every ProRes clip (48 minutes on the pilot), because the stamps that let it skip unchanged clips are deleted with the package.
- Two files still exist in both places: the HP's `assembly/rough_cut.mp4` and `assembly/narration_timeline.wav` are the originals of the package's `reference/rough_cut.mp4` and `audio/narration.wav`. Left as they are for now; to be decided in the fix-list review.

**State after 2026-10-06:** the dd-ep01 package (174 files, 2.1 GB: 84 clips, 84 stamp files, 6 others) is on the Mac at `/Users/raakshus./Movies/Factory/dd-ep01/` and no longer on the HP. The HP episode media folder holds `assembly`, `visuals` and `voice` (736 MB).

## 3. Corrections to Rev 6 and the handoff

- **Rev 6 §9:** the `Content-Factory` Assembly commit is `d02e17d` ("Phase 2: Assembly; lossless masters in Visuals").
- **Handoff:** the `factory-code.txt` in the project on 2026-10-05 was an old copy that stopped at the Script stage. It was refreshed on 2026-10-06 from `d02e17d` (74 files, 291 KB).
- **Rev 6 §6.7:** the package holds 174 files, not 90; each clip has a small `.stamp` file beside it.

## 4. Fix list agreed with Siddarth (Task B)

Method: eight groups in pipeline order. Nothing is built until all eight are agreed.

**Parked:** whether captions dragged onto the Resolve timeline sit 4 seconds early (the intro's length). The §1 captions result is unconfirmed until this is checked.

### 4.1 Cross-stage (agreed 2026-10-06)

| ID | Decision | What will be built |
|---|---|---|
| X-01 | Yes | One shared tidy-up step before every ID check in Script, Spin-offs and Storyboard: each ID moved to the right list by its letter, repeats removed, anything that is not an ID dropped. Never a retry. |
| X-02 | Yes | Python rewrites American date order ("August 1, 2012") to British ("1 August 2012") itself. |
| X-03 | Yes | Python corrects the fixed British spelling list itself after the model answers. |
| X-04 | Yes | Em dashes removed from the engine's own messages, receipts and reports. |
| X-05 | Decided | In generated outputs only, Python replaces " — " in source entries with a comma. The article is never changed. |
| X-06 | No change | Timings measured again on the confirming run. |
| X-07 | No change | The model is still unloaded at the end of each stage. |
| X-08 | Decided | **Turbo off becomes permanent** (a small system service on the HP), without a speed test first. The engine checks the setting at the start of every run and says so if turbo is on. The effect on model speed will show in the confirming run's timings. |

### 4.2 Ingest (agreed 2026-10-06)

| ID | Decision | What will be built |
|---|---|---|
| I-01 | Yes | Claims prompt: a fact is a checkable claim about the world that a source could back; restating or explaining an idea is analysis. |
| I-02 | Yes | Analysis may cite analysis. Python translates those IDs and the number check follows the chain to the facts. |
| I-03 | Decided | New status "sourced (section)", **only when the section cites exactly one source**. With several sources the fact stays unsourced, and the report lists which paragraphs need a citation marker in the article. Python never guesses between sources. |
| I-04 | Yes | The model writes only the first and last few words of each quote; Python cuts the exact passage from the article. |
| I-05 | Decided | The known-facts list is dropped from claims requests. Analysis links to facts in its own section during claims, and **one final linking step** (a new Ingest piece) links analysis to facts across sections. |
| I-06 | Yes | No cause-and-effect check on attributions of someone else's reasoning. |
| I-07 | Yes | A model doubt that Python's arithmetic has already settled is marked "Python checked: matches", not flagged. |
| I-08 | Yes | The number check ignores numbers after "Article", "Chapter", "Section" or "Annex". |
| I-09 | Yes | New Python check: numbers in a figure's labels are compared with the facts; mismatches are flagged, never blocking. |
| I-10 | No change | Image reading is about 6 minutes each. |

Not testable in the chat (no model there): I-01, I-04 and I-05 are proven by the confirming run on ep01.

### 4.3 Script (agreed 2026-10-06)

| ID | Decision | What will be built |
|---|---|---|
| S-01 | Yes | Python removes square-bracket notes from sentence text (except `[NEXT EPISODE]`) before checking; the editor prompt states its answer format exactly. |
| S-02 | Yes | Plan prompt: the sponsor slot is a position, not a section. If a sponsor section still appears, Python removes it and keeps the position. |
| S-03 | Yes | The ending's allowance includes the chosen hook's facts. |
| S-04 | Yes | A visual hint with a number not in the sentence's facts is cleared by Python and flagged. |
| S-05 | Yes | The name check compares word stems. |
| S-06 | Yes | Each role-question sentence must end in a question mark. |
| S-07 | Solved by S-01 and S-02 | |
| S-08 | Yes | Ruled-out explanations are worded as the facts word them. |
| S-09 | Yes | The hook is an action by a named actor on a date; it reaches the section writer as a sentence. |
| S-10 | Yes | The plan carries a screen title and, separately, a plain spoken promise. |
| S-11 | Decided | **The visual hint stays, chosen from a fixed list:** number, chart, diagram, timeline, document, quotation, person or place, text; plus one short line on what it shows. The evidence or tone mark stays. |
| S-12 | Yes | The ending reframes the opening; the last sentence reads complete on its own with `[NEXT EPISODE]` standing alone. |
| S-13 | Yes | The plan keeps the article's order of ideas unless it states a reason. |
| S-14 | Yes | Section budgets are given as a sentence count as well as a word count. |
| S-15 | Yes | Each section has a viewer-facing name for chapters. |
| S-16 | Deferred | No hook-switch command in this round. Decided with the review page. |

### 4.4 Spin-offs (agreed 2026-10-06)

| ID | Decision | What will be built |
|---|---|---|
| P-01 | Yes | Python removes ID marks from post and blog text and adds them to the tags; prompts say IDs go only in the ID lists. |
| P-02 | Yes | The finding callout must rest on a sourced fact; otherwise Python leaves it out and flags it. |
| P-03 | Yes | Blog plan: one line of argument, a cap on facts per section, target about 1,000 words, budgets as paragraph counts. Flag if the total is outside 800 to 1,200. |
| P-04 | Yes | Paragraphs of 2 to 4 sentences, checked by Python. |
| P-05 | Yes | Prompt wording for "you" throughout; a section that never addresses the reader is flagged, not retried. |
| P-06 | Re-check | Expected to be solved by P-01. |
| P-07 | Yes | Titles differ in numbers or promise; Python rejects a title equal to a profile example. |
| P-08 | Solved by S-01, S-02, S-15 | Python also skips zero-length sections in chapters. |
| P-09 | Yes | Blocked link checks reported in one grouped line, "open by hand once". |
| P-10 | Yes | Video posts are given the script's thesis and closing as material. |
| P-11 | Decided | **Tie-break in Python:** among equally rated ideas, prefer one from a part of the article the other posts have not covered. The blog is not forced to cover every part. The report lists main parts nothing touches. |
| P-12 | Yes | Python corrects "a" and "an" itself, with a short exceptions list. |
| P-13 | Yes | Blog, posts and titles use "95%"; the script uses "95 percent". Python converts the style itself. |
| P-14 | Decided | **Optional `--url=` on `factory start`.** Without it the link is a marked placeholder, as today, and can be added by hand later. |
| P-15 | Yes | An idea is picked for LinkedIn only if it rests on at least one fact and one analysis item (applied by Python when picking). |

### 4.5 Voice (agreed 2026-10-06)

| ID | Decision | What will be built |
|---|---|---|
| V-01 | Yes | Figures are counted as their spoken words, by one shared function, in the Voice pace check and in the Script's length budget. The Script's word target then means spoken words. Siddarth sets the speed once, by ear, afterwards. |
| V-02 | Yes | "m", "bn" and "k" after an amount are read as million, billion and thousand in the check. |
| V-03 | Yes | Full number-word conversion on both sides of the comparison (the same shared function). |
| V-04 | Yes | A small spelling-variants list in the engine; same-sounding pairs go in the channel's `accept` list. |
| V-05 | Decided: no change | **Listening stays one sentence at a time.** The word timings feed the Storyboard and the captions; 7 minutes saved is not worth any risk to them. |
| V-06 | Decided | **One voice process for the whole narration.** Every sentence is still saved as its own file, and finished sentences are skipped on a resume. |
| V-07 | For Siddarth | By ear on the confirming run: "Knightian", "error", "cash". Respellings go in `profile/pronunciation.yaml`. |
| V-08 | Already in Rev 6 | |

### 4.6 Storyboard (agreed 2026-10-06; SB-09 is decided with Visuals in 4.7)

| ID | Decision | What will be built |
|---|---|---|
| SB-01 | Decided | **New template `event_card`:** the date large, and one line saying who did what. Added to the menu and drawn in Manim. `timeline` keeps its 2 to 6 items. |
| SB-02 | Yes | The number check ignores list numbering at the start of an item and ordinals such as "Component 1". |
| SB-03 | Yes | A number is accepted on screen if it is in the beat's own sentences or in its facts. |
| SB-04 | Yes | Up to 25% over the hold time passes; beyond that is flagged, never retried. The 2-second minimum still triggers a retry. |
| SB-05 | Decided | **Word-for-word rule:** `document_highlight` and `quote_card` may show only text found word for word in a quotation the article gives. Otherwise the planner must use another template. Real page captures can replace this later without changing the rule. |
| SB-06 | Yes | Solved mainly by S-11; the prompt also says to plan from the sentence when a hint cannot be made. |
| SB-07 | Yes | Menu and prompt: a diagram shows relationships, not a list. The report shows each template's share. A hard limit only if the confirming run still leans on one template. |
| SB-08 | Yes | Every bar, amount or dated item carries a number or date from the facts; all bars in a chart share one unit. Fail: retry, then placeholder. |
| SB-10, SB-11, SB-12 | No change | They follow from Ingest fixes and the article items. |

### 4.7 The article's figures and the diagram template (SB-09 with VZ-03; agreed 2026-10-06)

Siddarth accepted this design as described, without a prototype.

1. **Python assigns each figure to its place, with no model call.** Ingest knows the article section a figure sits in; script sentences are tagged with facts from known article sections. Python tells the planner which sentences belong to which figure.
2. **One short model request per diagram figure** (a new Storyboard piece per figure) writes a diagram description: parts, the zones they sit in, connections, and the order of appearance, each stage tied to a sentence. Its input is the figure's Ingest reading (labels, marks, drawn connections) and the sentences it belongs to. Python checks every label against the figure reading and the facts.
3. **One new Manim template draws any such description.** Zones side by side, boxes inside zones, arrows between them, a boundary line that can carry a gate. Each stage appears when its sentence is spoken; the newest part is in the accent colour. The layout is constrained so it always fits the screen.
4. **Fallback, never a placeholder:** if the description fails its checks, the beat shows the article's original figure, framed in the channel's look.
5. **Chart figures** go to `bar_chart` with numbers from the facts only.

Expected cost: 6 to 10 minutes of model time per diagram figure. Not testable in the chat: the model request. Testable in the chat: the template and the fallback frame.

`architecture_evolve` stays in the menu for staged systems described in the narration with no figure behind them.

### 4.8 Visuals (agreed 2026-10-06)

| ID | Decision | What will be built |
|---|---|---|
| VZ-01 | Yes | At most 7 sources per source card; more sources make more cards, each held for the full card time. |
| VZ-02 | Yes | `architecture_evolve` with 2 or 3 stages: text sized to the box and centred vertically. |
| VZ-03 | See 4.7 | |
| VZ-04 | Yes | A chart or ledger with fewer than two real numbers refuses to draw and becomes a placeholder. |
| VZ-05 | Yes | `role_triptych` only when its three items are the Architect, the Engineer and the Principal (checked in the Storyboard). |
| VZ-06, VZ-07 | Decided | **The provenance tag stays drawn into each clip, raised from 21 to 30 pixels.** Separate overlay clips are revisited after Siddarth's first real edit in Resolve. Closes Rev 6 §11 item 5 for now. |
| VZ-08 | Decided | **`photo_frame` is removed from the planner's menu until image intake and the licence gate exist.** Document pages stay drawn and show only real quotations (SB-05). |
| New | Yes | `menu.yaml`: the `tool:` lines that still name D3 and HyperFrames are corrected to Manim. |

### 4.9 Assembly (agreed 2026-10-06)

| ID | Decision | What will be built |
|---|---|---|
| AS-01 | Closed | See §1. |
| AS-02 | Yes | Captions break at phrase boundaries and are timed from the word timings in `voice.json`. |
| AS-03 | Decided: no change | **The Resolve package is made on every run, as now.** With the package removed from the HP after each copy, each run remakes all ProRes clips (48 minutes on the pilot). |
| AS-04 | No change now | The sponsor card stays a 5-second stand-in; its clip name marks the spot on the timeline. Decided again when there is a first sponsor. Rev 6 §11 item 6 stays open until then. |
| AS-05 | Not in this round | Review page, finalize run, music, publish-prep, thumbnails: planned after the second article. |
| AS-06 | Yes | Assembly stops writing `timeline.fcpxml` (§1). |
| AS-07 | Yes | The package README is rewritten to the import steps that worked (§1). |

**Clean-up on the HP (replaces the wording in §2):** after the package is copied to the Mac and the copies are proven identical, the manual clean-up removes **both** the `package` and the `assembly` folders of that episode:

`ssh hp 'rm -rf ~/factory/media/datadomine/<episode-folder>/package ~/factory/media/datadomine/<episode-folder>/assembly'`

The episode's non-media files (`assembly.json`, `assembly_report.md`, `captions.srt` and every earlier stage's files) are in Git. The lossless masters (`visuals/`) and the voice files (`voice/`) stay on the HP: they are working files that exist nowhere else and are never in Git.

### 4.10 Totals and what is outside this round

Agreed for the fix round: every Bug and Prompt item in the bug list, plus the design decisions recorded above. Two proposals were declined by decision: V-05 (listening stays per sentence) and AS-03 (the package stays in every run).

Outside this round: S-16 (hook switch), overlay clips for the tag, image intake and the licence gate, real document captures, AS-05, the HP leftovers (Rev 6 §11 item 10), the clone test, the second article.

Build order (Task C): cross-stage, Ingest, Script, Spin-offs, Voice, Storyboard, Visuals, Assembly. For each stage: a plan for Siddarth's OK, the change, a test with a stand-in, delivery, install.

### 4.11 How the build and the confirming run happen (agreed 2026-10-06)

- **All stages are built together and delivered as one zip.** There is one install and then one full run. The rough cut and the run logs are what show which fixes worked.
- **The confirming run uses the article as it is:** `factory start datadomine ep01 --from=ingest`. The article items in bug list §9 stay open and will show up again as flags (Kant's missing source, the MIT link, Figure 6's numbers, S01-04 against the sources).
