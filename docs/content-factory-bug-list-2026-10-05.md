# Content Factory: Consolidated Bug and Findings List

**Date:** 2026-10-05 (started 2026-10-02)
**Covers:** the pilot (dd-ep01, *An Autonomous Enterprise*) through every stage built so far: Intake, Ingest, Script, Spin-offs, Voice, Storyboard, Visuals, Assembly.
**Purpose:** one list for the dedicated fix run. Nothing here has been changed yet (Siddarth's decision: see every stage's results first, fix everything in one run, then test on a second article).
**Read with:** Rev 5, Rev 5.1, `session-handoff-2026-10-01.md`.

**Runs reviewed**

| Stage | Run | Time | Result |
|---|---|---|---|
| Ingest | `20261001-131405-datadomine` | 345 min | 99 facts, 84 analysis, 99 flags (`d2a2d8f`) |
| Script | `20261002-033539-datadomine` | 258 min | 1,525 words counted, 15 flags (`dd4d78b`) |
| Spin-offs | `20261002-095642-datadomine` | 260 min | 10 posts, blog of 1,399 words, 55 flags (`3dc9032`) |
| Voice | `20261002-170615-datadomine` | 22 min | 11:56 of narration, 6 flags (`e6f309e`) |
| Storyboard | `20261002-191751-datadomine` | 145 min | 84 beats, 16 placeholders, 48 flags (`399c13c`) |
| Visuals and Assembly | `20261005-060633-datadomine` | 65 min | 84 clips, rough cut 12:33, package 2.17 GB (`acabfee`) |

**How to read the tables:** "Type" is **Open** (not yet tried), **Bug** (the engine does the wrong thing; a code fix, no design change), **Prompt** (the model is asked the wrong way; wording change), or **Design** (needs Siddarth's decision before anything is built). "Severity" is High (wrong output reaches the audience, or large time loss), Medium, or Low.

---

## 1. Cross-stage (affect more than one stage)

| ID | Type | Severity | What happens | Evidence | Proposed fix |
|---|---|---|---|---|---|
| X-01 | Bug | High | The model files analysis IDs (A...) under "facts", or in both lists, or puts a sentence where an ID belongs. The checks then report "these ids do not exist" or "not given" for IDs that are fine, and retries can never pass. | Script plan attempt 1; Script section 9 (3 attempts); Spin-offs ideas (3 attempts), linkedin-01, linkedin-04, both video posts, blog plan (3 attempts), blog parts 3, 4, 5. Doubled tags such as "A047, A047". | Before any check, Python sorts every ID into the right list by its letter, removes duplicates, and drops anything that is not an ID. |
| X-02 | Bug | Medium | American date order is not checked. | "August 1, 2012" in Script S08-01, hook 2, and the blog. | Python check (and message) for "Month D, YYYY"; British order is "1 August 2012". |
| X-03 | Bug | Medium | Deterministic spelling slips use up retries and can still survive. | "judgment" in blog part 5 after 3 attempts; "judgment" cost Script section 9 a retry. | Python corrects the fixed British spelling list itself after the model answers; retries are kept for things only the model can fix. |
| X-04 | Bug | Low | Engine status text still has em dashes. | "Watching ... — you'll get a notification"; heat and receipt messages (Rev 5.1 §11). | Replace in engine text. |
| X-05 | Design | Low | Em dashes in the article's own source list flow into generated outputs. | Blog references and YouTube description ("(2025) — based on 52 executive interviews"). | Decide: leave the author's source text as written, or have Python replace " — " in source entries. |
| X-06 | Note | Medium | Run-time estimates were wrong. | Script: 258 min against 120 to 150 estimated. Spin-offs: 260 min against 60 to 90 estimated. | Re-measure after the fix run. Rough expectation with X-01, S-01 to S-03 and P-01 fixed: Script about 165 to 180 min, Spin-offs about 130 min. |
| X-07 | Note | Low | Each stage unloads the model at its end, so the next stage reloads it and re-reads the profile. | Rev 5.1 §4; seen at the start of Spin-offs. | Works as designed. Possible saving later: keep the model loaded between stages of the same run. |
| X-08 | Design | High | The HP's processor turbo mode causes the heat spikes. With turbo off, renders peak at 57 to 65 °C and no run waits to cool; with it on, the same renders reach 90 to 98 °C in seconds. | Bake-off of 2026-10-05. Turbo is off now but returns when the HP restarts. Its effect on the language-model stages' speed is not yet measured. | Decide: make it permanent (a small system service), and time one model stage with it off. The engine should check the setting at the start of a run and say so if turbo is on. |

---

## 2. Ingest (from the Rev 5.1 §3.1 review; all still open)

| ID | Type | Severity | What happens | Evidence | Proposed fix |
|---|---|---|---|---|---|
| I-01 | Prompt | High | The author's argument and explanation are classed as facts. They then appear downstream as "evidence" with no source. | About 30 of 56 "unsourced fact" flags. Downstream: Script S02-02, S04-04 to S04-06; blog section 2 ("Every enterprise AI vendor pitch deck uses the term"). | Stricter fact definition in the claims prompt: a checkable claim about the world that a source could back; restating or explaining an idea is analysis. (Tuning 1.) |
| I-02 | Bug | Medium | Analysis items that cite other analysis items by local id are not translated. | 21 "links to facts that don't exist" flags. | Translate local analysis ids; analysis may link analysis. |
| I-03 | Bug | Medium | No "sourced (section)" status for facts whose source sits elsewhere in the same section. | About 15 flags (MIT NANDA's 52/153/300; Knight and Mill definitions; Zillow background). | Add the status, for Siddarth to confirm at review. |
| I-04 | Prompt | Medium | Quotes drift from the article's wording. | A023 (added comma), A068 (dropped "or even a majority of it", a change of meaning). | The model writes only the first and last words; Python cuts the exact passage. About a third less writing. (Tuning 2.) |
| I-05 | Design | Medium | The known-facts list grows with every claims call, so reading time grows. | Reading rose from 202 s to 682 s per call. | Siddarth's choice (parked): drop the list and link analysis to facts in one final step. Adds one piece to Ingest. (Tuning 3.) |
| I-06 | Bug | Low | The cause-and-effect check fires on attributions of someone else's reasoning. | 6 flags (F038 to F040, F044). | Skip the check on attributions. |
| I-07 | Bug | Low | A model doubt is shown even when Python has already confirmed the arithmetic. | 1 flag (73 and 103). | Mark it "Python checked: matches". |
| I-08 | Bug | Low | The number trace picks up article and section numbers. | "14" from "Article 14". | Ignore numbers that follow "Article", "Chapter", "Section", "Annex". |
| I-09 | Design | Medium | Numbers inside a figure are not compared with the facts. | Figure 6 shows RAND "~80.3%" and Gartner "~72%"; the text says roughly 80% and 28% succeed. | New check: figure label numbers against facts, flagged before the figure is redrawn. (Tuning 5.) |
| I-10 | Note | Low | Image reading is slower than estimated. | About 6 min per image against 1.5 to 2 estimated. | Correct the estimate; no change. |

---

## 3. Script

| ID | Type | Severity | What happens | Evidence | Proposed fix |
|---|---|---|---|---|---|
| S-01 | Bug | High | The editor pass writes stage directions into the narration text. The voice stage would read them aloud, and they inflate the word count. | All 11 edited sentences contain "[visual: ...]" (S01-04, S02-08, S03-11, S04-17, S06-10, S07-10, S08-03, S08-04, S08-05, S09-01, S10-02); 89 extra words. | Reject any square bracket in sentence text except `[NEXT EPISODE]`; make the editor prompt's answer format explicit. |
| S-02 | Bug | High | The planner makes the sponsor slot a section with a 0-word budget. The check can never pass; the slot appears twice; it becomes a one-second YouTube chapter. | Section 5 "Sponsor Slot", 3 failed attempts; chapter "6:31 Sponsor Slot". | Plan check: no section named for the sponsor, every section at least a minimum budget; the prompt says the slot is a position, not a section. |
| S-03 | Bug | High | The ending is told to return to the opening event but is not given the opening's facts. | Section 10 failed 3 attempts on "2025" and "300" (about 22 min). | Add the chosen hook's facts to the ending's allowance. |
| S-04 | Bug | Medium | Numbers in visual intents are not checked. | S04-08 asks for a screen showing "98% confidence"; no fact has that number. | Apply the number check to the visual intent as well. |
| S-05 | Bug | Low | The name check flags possessives and adjective forms. | "MIT's", "Kantian". | Compare on the word stem (strip 's; accept listed forms). |
| S-06 | Bug | Medium | The role-question check only looks for the role names. | Section 10 has statements ("The Architect must decide..."), not questions. | Require a question mark in each role-question sentence. |
| S-07 | Bug | Low | The reported length includes the sponsor placeholder and the stray notes. | 1,525 reported; about 1,434 real words (about 10.2 min). | Solved by S-01 and S-02. |
| S-08 | Prompt | High | A "ruled out" line is hardened into a claim that contradicts the tagged facts. | S01-04: the failure "is not caused by" poor data quality, weak change management, unclear ownership or infrastructure gaps, tagged F075 and F076, which name those as root causes. The LinkedIn video post says the opposite ("common causes of failure include..."). | Prompt: ruled-out explanations must be stated as the facts state them ("not only", "not merely"). Siddarth to check S01-04 against the article. |
| S-09 | Prompt | Medium | The planner chose a study over a dated event as the hook, and the hook's "date: event" layout was copied into the narration. | Hook 3 used ("2025: Researchers at MIT's Project NANDA examined..."); hooks 1 and 2 are real events. | Prompt: the hook must be an action by a named actor on a date; statistics support it but are not the event. Write the hook to the section writer as a sentence, not "date: event". |
| S-10 | Prompt | Medium | The promise is the title string, read aloud. | S01-03: "95 percent. 80 percent. 28 percent. Why 'autonomous' AI keeps failing." | Separate the two: the title for the screen, a plain spoken sentence for the promise. |
| S-11 | Prompt | High | Visual intents ask for things the factory cannot make or license, or that break the theme. | Company logos (NANDA, BCG, RAND, Gartner), a Zillow screenshot, a Bloomberg headline, street footage, "white on black" cards. | Prompt: describe the data, diagram or document to show, from a short list of allowed kinds; no logos, no footage, no styling. (Feeds the Storyboard design.) |
| S-12 | Prompt | Medium | The closing has no real reframing of the opening, and the next-episode line is clumsy. | "The next episode will cover real regulatory requirements and real design patterns in [NEXT EPISODE]." | Prompt wording for the ending; the placeholder stands alone as the link. |
| S-13 | Prompt | Medium | Structure slips. | S06-11 says "three thinkers" where the section covers Mill, Knight and the EU AI Act; Mill (1848) comes after Knight (1921). | Plan prompt: keep the article's order of ideas unless there is a stated reason; Siddarth to judge. |
| S-14 | Prompt | Low | Sections miss their length on the first attempt. | Sections 1, 4, 6, 9 (80 of 150 words; 178 of 250; 288 of 200; 327 of 150). | State the budget as a sentence count as well as a word count. |
| S-15 | Prompt | Low | Internal section names leak to the viewer. | "The Closing Movement" appears as a YouTube chapter. | The plan gives each section a viewer-facing name. |
| S-16 | Design | Medium | No command to switch hooks after review. | Rev 5.1 §6 C says switching hooks regenerates the opening and the ending; not built. | Build with the fix run, or decide it waits for the review page. |

---

## 4. Spin-offs

| ID | Type | Severity | What happens | Evidence | Proposed fix |
|---|---|---|---|---|---|
| P-01 | Bug | High | Fact IDs are printed inside LinkedIn posts. The check catches them as stray numbers, with a message the model cannot act on, so all 3 attempts fail. | linkedin-01, -02, -03 and the video post ("(F005)", "F096. A076."). | Python strips ID marks from the text and adds them to the tags; the prompt says IDs go only in the id lists. |
| P-02 | Bug | High | The finding callout accepts the author's analysis and labels it as a finding. | "Finding · Analysis", resting on A009. | The callout must rest on a sourced fact; if none passes, Python leaves the callout out. |
| P-03 | Prompt | High | The blog is too long and reads as a compressed retelling of the whole essay. | 1,399 words against 800 to 1,200; one paragraph carries 16 facts. | Plan prompt: one line of argument, a cap on facts per section. Python: enforce the total after writing. |
| P-04 | Prompt | Medium | Blog paragraphs are very long. | Each case study is one block of about 150 words. | Paragraph rule (2 to 4 sentences) in the prompt, checked by Python. |
| P-05 | Prompt | Medium | The "you" voice is almost absent from the blog. | Only the closing box addresses the reader ("one can look to Immanuel Kant"). | Prompt wording; optional check that each section addresses the reader at least once. |
| P-06 | Bug | Medium | LinkedIn posts end under the minimum length. | 97, 100 and 113 words against 120. | Largely a consequence of P-01 (retries spent on IDs). Re-check after the fix. |
| P-07 | Prompt | Medium | YouTube titles offer no real choice, and one copies the profile's example word for word. | All three open "95%. 80%. 28%."; the first is the example in `voice.md`. | Require different number stacks or different promises; Python rejects a title equal to a profile example. |
| P-08 | Bug | Medium | Chapters inherit the Script's faults. | "Sponsor Slot" chapter of one second; times inflated by the stray notes. | Solved by S-01, S-02, S-15; Python also skips any zero-length section. |
| P-09 | Bug | Low | A blocked link check reads as a problem. | 8 sources "couldn't check (the site answered 403)" (Gartner, RAND, Liberty Fund, Bloomberg, Zillow). | Report these as "open by hand once" in one grouped line, not 8 flags. |
| P-10 | Prompt | Medium | The video posts list statistics but do not say what the video establishes. | linkedin-video, x-video. | Give the video posts the script's thesis and closing as usable material, not only the hook's facts. |
| P-11 | Design | Medium | Equal-rated ideas are picked by order, so strong ideas go unused. | I7 (boundary too loose or too tight) and I8 (EU AI Act), both rated 5 for LinkedIn, unused. The EU AI Act appears in no post and not in the blog. | Decide: a coverage rule (the posts and blog together must touch each main part of the article), or leave it to review. |
| P-12 | Bug | Low | No grammar check. | "a approximately 25%" in the blog. | Small Python check for a/an before a vowel sound; anything more is a tool decision. |
| P-13 | Prompt | Low | Number style is mixed. | "25%" and "95 percent" in the same blog. | One rule per destination, stated in the prompt and checked. |
| P-14 | Design | Low | The essay's address is added by hand. | `canonical_url` typed into `metadata.yaml` for ep01. | Decide where it comes from: asked at `factory start`, or a line in the episode notes. |
| P-15 | Prompt | Low | linkedin-01 is vague. | Rests on one analysis item and repeats "the gap". | Ideas must rest on at least one fact and one analysis item to be picked for LinkedIn. |

---

## 5. Voice (stand-in: Kokoro `bm_fable` on the HP)

Run `20261002-170615-datadomine`: 22 min, 11:56 of narration, 96 sentences (`e6f309e`). Measured on the HP: 0.46 s of compute per second of audio, 1.7 GB; recognition 0.7 GB.

| ID | Type | Severity | What happens | Evidence | Proposed fix |
|---|---|---|---|---|---|
| V-01 | Bug | High | Pace and length are counted in written words, where a figure is one word. Spoken, "2021" or "304 million" is several words. So number-heavy sections look slow, and the Script's length estimate runs short. | Section 9 (no figures) is 147 words per minute and section 1 (many figures) is 120, at the same speed. Script estimated about 10.2 minutes; the narration is 11:56. | Count figures as their spoken words, in both the Voice pace check and the Script's length budget. Then set the speed once, by ear. |
| V-02 | Bug | Medium | The check mangles amounts the recogniser writes in short form. | S06-10: the recogniser wrote "€500m"; the comparison turned it into "500 eurosm" and flagged the sentence. | Read "m", "bn" and "k" after an amount as million, billion and thousand. |
| V-03 | Bug | Medium | Number words above twenty are not converted before comparing. | S07-08: "304" against "three hundred and four". | Full number-word conversion on both sides. |
| V-04 | Bug | Low | Spelling variants and same-sounding words are reported as differences. | judgement / judgment; Knight / night; a firm / affirm; write / right; laisser / laissez. | A small variants list in the engine; same-sounding pairs go in the channel's `accept` list. |
| V-05 | Design | Medium | Listening is done one sentence at a time, and each short clip costs the recogniser as much as a 30-second one. | 9 min 22 s for 96 sentences (about 6 s each), against 3 s for a 21-second clip in the test. | Listen once per section and match words to sentences by their times. Expected: about 2 minutes. |
| V-06 | Design | Low | The voice model is loaded again for every section. | Speaking took 12 minutes for 11 minutes of audio; the measured rate predicts about 5. | One worker for the whole narration, still saving every sentence as its own file so a stop loses nothing. |
| V-07 | Note | Medium | To check by ear: possible mispronunciations. | "Knightian" at 5:06 (heard as "nyssian"); "error" at 9:42 and 10:04 (heard as "era"); "cash" at 8:03 (heard as "cache"). | If the voice is wrong, add a respelling under `say:` in `profile/pronunciation.yaml`. |
| V-08 | Note | Low | Install notes for the HP voice environment. | `torch==2.6.0` (CPU build) first; `kokoro==0.9.4`; `transformers>=4.45,<5`; `faster-whisper` 1.2.1 fails to open files with PyAV 19 ("metadata_errors"), so audio is converted by FFmpeg and passed in memory. | Record in the next decision record. |

---

## 6. Storyboard

Run `20261002-191751-datadomine` (Voice again with 2.5 s section gaps, then Storyboard): Storyboard took 145 min for 9 planning calls; 84 beats, 16 placeholders, 48 flags (`399c13c`). Eight of nine sections used all three attempts.

| ID | Type | Severity | What happens | Evidence | Proposed fix |
|---|---|---|---|---|---|
| SB-01 | Design | High | The menu has no template for one dated event, so the planner reaches for `timeline` with a single item and fails three times. | S01-01, S07-03, S08-01: "timeline needs 2 to 6 items, not 1". Three placeholders, including the video's opening beat. | Add a single-event template (a date and what happened) to the menu, or let `timeline` take one item. |
| SB-02 | Bug | High | The number check treats list numbering as figures. | S09-02: the three questions, numbered "1.", "2.", "3.", rejected for showing "2" and "3". Good content became a placeholder. | Ignore numbering at the start of an item, and ordinals such as "Component 1". |
| SB-03 | Bug | High | A number the narrator says aloud is rejected on screen when the sentence's tags lack its fact. | "300" (S10-01), "1848, 1921, 2024" (S06-11), "2012" (S08-09), "80" (S01-08), "3 to 6" (S07-04). | Accept any number that is in the beat's own sentences, as well as in its facts. The Script stage has already judged those sentences. |
| SB-04 | Bug | Medium | A beat one second over its hold time triggers a full retry, which the model cannot fix by counting seconds. | "19 s but concept_diagram can hold about 18 s"; "13 s but 12 s", repeated on all three attempts in five sections. | Allow 25% over without a retry; beyond that, flag only. Timing never costs an attempt. |
| SB-05 | Design | High | `document_highlight` shows narration wording as if it were a passage from the source. | B022 presents a sentence of the script as text from Kant's *Groundwork*; B077 invents a "Procurement Contract"; B080 paraphrases the MIT study. | The planner names the document and what the passage is about; the passage itself is taken from the captured source in Visuals, or the beat falls back to another template. |
| SB-06 | Prompt | High | The planner follows the script's unmakeable hints and answers "template needed". | 9 placeholders: logo montage, budget spreadsheet, signature icon, "an Architect looking at a system diagram", suburban street, news clipping, legal texts montage, a section transition. | Fixed at the source by S-11. Also: when a hint cannot be made, plan from the sentence's content, and keep "template needed" for real gaps. |
| SB-07 | Prompt | Medium | `concept_diagram` is the catch-all: 18 of 72 beats, mostly two or three phrases in a list. Only one `architecture_evolve` in the whole video. | Templates used: concept_diagram ×18, kinetic_text ×12, document_highlight ×7. | A share limit per template; guidance that a diagram shows relationships, not a list. |
| SB-08 | Bug | Medium | Charts and money templates pass without numbers, or with invented comparisons. | B016 `cost_accumulator` with "Label; Reality; The Gap"; B067 bar "Prior quarter revenue: < 440 million"; B008 mixes a failure rate and a success rate on one chart. | Every bar or amount must carry a number from the facts; bars must measure the same thing. |
| SB-09 | Design | High | The article's own figures are not connected to the plan. | Six figures listed, with 27 "candidate" beats and no pairing. The risk and uncertainty boundary (Figure 3) and the convergence (Figure 5) are the hero visuals and are not planned as such. | Before planning sections, a step that assigns each figure to the section it belongs to, so the planner is told "this section has this diagram". |
| SB-10 | Note | High | "Unsourced" would appear on screen for about 20 beats. | Kant's two conditions, Knight's definitions, Zillow background. | Downstream of Ingest I-01 and I-03 and article item A-01. No Storyboard change. |
| SB-11 | Note | Medium | Assets inherit open article items. | A01 (Kant's *Groundwork*, no source in the article), A08 (the MIT link is the Gartner page), A02 (Frank Knight photograph, licence gate). | Article items A-01 and A-07; an illustration or a text card for Knight. |
| SB-12 | Note | Low | Time. | First attempts about 10 min per section; retries about 4.5 min each; roughly 55% of the 145 min was retries. | With SB-01 to SB-04 fixed, expect about 80 to 90 min. |

---

## 7. Visuals (all templates drawn in Manim)

Run `20261005-060633-datadomine`: 84 clips, 12.6 min of video, drawn in 12.9 min (15.7 min with the contact sheet); no heat waits with turbo off.

| ID | Type | Severity | What happens | Evidence | Proposed fix |
|---|---|---|---|---|---|
| VZ-01 | Bug | Medium | The source card puts every source on one screen, in type too small to read, and is the slowest clip to draw. | B083: 14 sources in two columns; 33 s to draw an 8 s clip. | At most 6 to 8 sources per card; more sources make more cards (or a slow scroll), each long enough to read. |
| VZ-02 | Bug | Medium | `architecture_evolve` with few stages draws large boxes with small text in one corner. | B037: two stages, text fills a fraction of each box. | Size the text to the box (larger type, vertically centred) when there are 2 or 3 stages. |
| VZ-03 | Design | High | `architecture_evolve` is a row of boxes; it cannot draw a real architecture such as the article's boundary figure. | The bake-off scene (risk zone, boundary, gate, overseer, regulator) was hand-built; the template cannot produce it from a list. | With SB-09: a small diagram description (nodes, zones, connections, stages) that the planner fills and one template draws. The bake-off scene is the reference. |
| VZ-04 | Design | Medium | Charts and ledgers draw whatever they are given, including rows with no number. | B016 ("Label", "Reality", "The Gap" with empty amounts); B067 (two equal bars, one an invented comparison). | Fixed upstream by SB-08; the template should also refuse a chart with fewer than two real numbers and fall back to a placeholder. |
| VZ-05 | Design | Low | `role_triptych` accepts any three items. | B060 shows "Headcount", "CEO", "Issue", not the three roles. | Storyboard check: the items must be the Architect, the Engineer and the Principal; other three-part content uses `concept_diagram`. |
| VZ-06 | Note | Medium | The provenance tag is small. | 21 px in a corner; to be judged on a phone screen. | A theme setting; decide with the tag question below. |
| VZ-07 | Design | Low | The tag is drawn into each clip (Siddarth's provisional choice). | Decision of 2026-10-05, to be revisited after the pilot. | Masters are already transparent, so separate overlay clips are a small addition if wanted. |
| VZ-08 | Note | Low | Photo frames are empty and document highlights are drawn pages. | B030 (Frank Knight); 7 document beats. | Licence gate and SB-05; asset intake is not built. |

---

## 8. Assembly (rough cut, captions, Resolve package)

Same run: rough cut 12:33 in 49 s; 84 ProRes 422 clips in 48 min; package 2.17 GB. Picture and sound match to the frame.

| ID | Type | Severity | What happens | Evidence | Proposed fix |
|---|---|---|---|---|---|
| AS-01 | Open | High | The Resolve import has not been tried. | Resolve 21.1 build 15, free edition. The package holds `timeline.otio` and `timeline.fcpxml`. | First task of the fix round: copy the package, import, and record which format works and what Resolve shows. |
| AS-02 | Bug | Medium | Captions break in the middle of phrases and are timed by length, not by the spoken words. | Caption 1 ends "...more than 300 enterprise", caption 2 is "generative AI initiatives." | Break at phrase boundaries; time each caption from the word timings in `voice.json`. |
| AS-03 | Design | Medium | The ProRes step is three quarters of the stage's time. | 48 of 65 minutes. | Make it optional per run (a setting or a separate command), so review runs stop at the rough cut. |
| AS-04 | Design | Low | The sponsor card is a 5-second stand-in for a 60-second slot. | B040. | Decide how the slot is represented in the rough cut and in the Resolve timeline (a gap of the real length, or a marker). |
| AS-05 | Note | Low | Not built, by agreement, for the pilot. | Rev 5 §10.1 review page, §10.2 finalize, §10.4 music, §10.5 publish-prep, §10.6 thumbnails. | Plan after the fix round. |

---

## 9. For Siddarth: the article and its sources (not engine faults)

| ID | Item | Source |
|---|---|---|
| A-01 | Kant has no entry in the source list (*Groundwork*, 1785 is cited by name only). | Rev 5.1 §3.1 |
| A-02 | Unsourced: "Several countries are in the process of legislating AI governance frameworks" and "The EU AI Act has been around the longest" (F050, F051). | Rev 5.1 §3.1 |
| A-03 | Vendor and board-deck generalisations (F014 to F016): source them or mark as own analysis. | Rev 5.1 §3.1 |
| A-04 | Zillow extending the Zestimate in 2018 and the market's volatility (F079, F081): confirm source 14 covers them. | Rev 5.1 §3.1 |
| A-05 | Figure 6 numbers (RAND "~80.3%", Gartner "~72%" failure) against the text (roughly 80%; 28% succeed). | Rev 5.1 §3.1 |
| A-06 | The opening image says "Five studies" but shows four. | Rev 5.1 §1 |
| A-07 | Source 1 (MIT NANDA) links to a Gartner Peer Community post, not MIT. It is the first link in the YouTube description. | Rev 5.1 §1; description |
| A-08 | Check the Official Journal once for Regulation (EU) 2026/1744. | Rev 5.1 §1 |
| A-09 | Do Gartner and BCG name data quality, change management, ownership and infrastructure as root causes? This settles S-08. | Script S01-04 |

---

## 10. What worked (keep as it is)

- **Intake:** clean on the pilot; 17 sources, 17 citations, no citation warnings.
- **Ingest:** all 99 fact quotes exact; all 17 arithmetic relations match; Figure 2's marks read correctly; cases tagged correctly.
- **Script:** length and sponsor position on target; both cases used; Zillow's fairness line present; numbers trace to facts; British spelling check works; 15 pieces, resumable.
- **Spin-offs:** all 5 X posts passed first time, within 256 characters; the 8 ideas are distinct and grounded; blog page assembled correctly from the site's own parts; references and show-notes sources correct and in order of use; stat row correct; 24 pieces, resumable.
- **Voice:** first real run finished without a stop; stage marks and the sponsor placeholder were not spoken; 21 sentences correctly reworded for speaking; two-pass levelling; sentence and word timings saved; the check caught real candidates (Knightian, error, cash).
- **Storyboard:** every sentence covered exactly once and in order on every attempt; no beat under 2 seconds; the stray "98% confidence" from the script was caught and removed; chapter cards, sponsor insert and bookends placed; document captures carry their real source links; the closing uses the three-role template.
- **Visuals:** all 20 templates drawn first time on the HP; 84 clips at 1920×1080 in about real time; unchanged clips are reused; a beat that cannot be drawn becomes a labelled placeholder; no heat waits.
- **Assembly:** picture and sound match to the frame (every clip is forced to its planned length); colours tagged Rec. 709; package 2.17 GB against the 12 to 14 GB expected.
- **Engine:** every run finished unattended and pushed to GitHub; heat and memory gates held; no crash or hang.

---

## 11. Counts

| Area | Bug | Prompt | Design | Note |
|---|---|---|---|---|
| Cross-stage | 4 | 0 | 2 | 2 |
| Ingest | 5 | 2 | 2 | 1 |
| Script | 7 | 8 | 1 | 0 |
| Spin-offs | 6 | 7 | 2 | 0 |
| Voice | 4 | 0 | 2 | 2 |
| Storyboard | 4 | 2 | 3 | 3 |
| Visuals | 2 | 0 | 4 | 2 |
| Assembly | 1 | 0 | 2 | 2 |
| **Total** | **33** | **19** | **18** | **12** |

**Highest value for the fix run, in order:** X-01, S-01, S-02, S-03, P-01, P-02, I-01, S-08, S-11, SB-05, SB-01, SB-02, SB-03, SB-09 with VZ-03, V-01, P-03, X-08. AS-01 (the Resolve import) comes before any of them. The first six are code fixes that would have removed about 3 hours of wasted retries across the Script and Spin-offs runs.
