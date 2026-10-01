# Content Factory: Decision Record, Rev 5.1 (addendum to Rev 5)

**Locked:** 2026-10-01
**Scope:** everything decided, built and measured on 2026-10-01 (Phase 1: Intake, Ingest, Script; voice profile; Surface tests).
**How to use:** read with `content-factory-decision-record-rev5.md`. Rev 5.1 **adds to** Rev 5 and wins where they disagree. Rev 3 stays authoritative only for what neither mentions.

---

## 1. Pilot article: fixed version

The pilot `.docx` was revised (the original had the citation 18/13 problem; the earlier "fixed" file had not taken). File: `factory/inbox/datadomine/autonomous-enterprise.docx`, 377,627 bytes, md5 `416eb5a31da4f05fc946a8e932345dd1`.

Changes made:

- **Citations renumbered in order of first appearance** (body now cites 1 to 17 in order; every source used). Knight's *Risk, Uncertainty, and Profit* moved to source 6. Old body 12 became 11 (Article 14(2)); old 14 became **12,13** (Gartner and BCG, both naming the root causes in that paragraph); old 15 to 18 became 14 to 17. Stray superscript "2"s removed from sources 1 to 3; extra full stop after citation 11 removed.
- **Figures:** the opening five-card image got a caption as **Figure 1**; the rest renumbered 2 to 6 (the duplicate "Figure 3" is gone).
- **Arithmetic:** "63 and 76 years apart" became **63 and 73**; "63 and then another 76 years" (Mill, Knight, EU AI Act) became **73 and then another 103**.
- **Mill:** "Mill's harm principle" became "Mill's account of the limits of intervention" (the harm principle is *On Liberty*, 1859; the 1848 date and the argument are unchanged).
- **Annex III source (now 10):** now states the Digital Omnibus on AI, **Regulation (EU) 2026/1744**, published in the Official Journal 24 July 2026, in force 27 July 2026, moving Annex III to 2 December 2027 (confirmed from secondary sources; Siddarth to check the Official Journal once).
- Typos fixed (in fact, Let's, I'm, devise, maybe, it's, and others).
- **Kept on purpose:** first-person voice (the Script stage converts it), American spelling (the pipeline handles British), and the struck-through "~~you should~~ I would" (deliberate, Siddarth's style).

Still open on the article: the opening image says "Five studies" but shows four (it is redrawn anyway); source 1 (MIT NANDA) links to a Gartner Peer Community post rather than MIT.

## 2. Stage 0, Intake (built, live on the HP)

**Pieces (each a save point):** `check`, `episode`, `convert`, `sources`, `images`, `receipt`, `save`.

Decisions (locked):

- **A.** Strikethrough is kept as `~~text~~` in both `article.md` and `article.txt`.
- **B.** Token count at Intake is an **estimate** (words × 1.45; warn above 12,000; window 16,384). The **exact** count comes from Ingest's first model request. (The tokenizer download is free but needs a Hugging Face account and accepting Google's terms; not used.)
- **C.** Save to Git at the end of **every** run (`factory/gitsave.py`: 10 MB per-file limit, audio/video/scans never committed, only the given folder is committed).
- **D.** Siddarth's inbox drops are **never moved or deleted** by the system.
- **E.** Same file name with different content **stops**, with the command to redo Intake into the existing episode with `--replace`, which **keeps the episode number**.

Build details:

- **Every stop happens in the first piece**, before an episode folder exists, so a stopped run never uses up a number (unreadable file, duplicate, DataDomine with no sources at all).
- Images go to `source/images/`, not pandoc's `media/`, because the channel `.gitignore` ignores any folder named `media`. The receipt warns if `.gitignore` would leave anything out.
- Caption rule as Rev 3 §8 (paragraph after the image, fallback before). Sources: superscripts + numbered list, or real Word footnotes; comma lists and ranges understood; bare URLs captured.
- Settings live in `DataDomine/channel.yaml` (`intake:` block: `require_sources: true`, `usual_words: [5000, 6000]`, `min_image_width: 1920`).

**Pilot receipt (dd-ep01):** 4,103 body words, 4,519 total, about 6,553 tokens estimated, 17 headings, 17 sources and 17 citation markers with **no citation warnings**, 8 images (6 captioned). 11 warnings: 8 image widths under 1,920 px, 2 uncaptioned (avatar 40×40, banner 976×72), 1 length (4,103 against the usual 5,000). Accepted as expected for now.

## 3. Stage 1, Ingest (built; first real run complete)

**Pieces:** `skeleton`, `claims-NN` (one per section with text; 14 on the pilot), `consistency`, `image-<file>` (vision; 6 on the pilot), `checks`, `report`, `save`.

Decisions (locked):

- **A.** Images run **last and without the article** (image + caption + paragraphs before and after), so Ollama never forgets the cached article mid-batch.
- **B.** Uncaptioned images under 300 px on a side are **decorative by rule**, no model call.
- **C.** The vision prompt asks for symbols and marks (ticks, crosses, arrows, icons, colour) and connections **only where a line or arrow is drawn**. Figure numbers come from captions only, never from text inside an image.
- **D.** Sections are the article's headings; sections with no facts return an empty list.
- **E.** Prompts are plain text files in `factory/stages/ingest/prompts/`, judged and tuned on the pilot's real output (wording only, never the design).

Build details:

- Every request: `num_ctx` 16,384, `num_gpu` 0, `think: false`, temperature 0.2, a JSON schema enforced by Ollama and re-checked in Python. 2 retries with the reason stated, then flagged; the run continues.
- Python gives every claim its ID (`F001` facts, `A001` analysis). Python checks: quotes found word for word (may span a paragraph break), section placement, source status by sentence and paragraph (sourced / sourced (paragraph) / unsourced), cause-and-effect words in facts, numbers in analysis traced to linked facts, arithmetic recomputed from the model's expressions.
- **Vision test (gemma4:26b, Figure 2):** 12 of 12 labels exact, summary right; missed the ✓ and ✗ marks (the point of the diagram) and invented one connection. 104 s, 323 prompt tokens for the image. Hence decision C.

### 3.1 Pilot Ingest results (reviewed in the 2026-10-01 chat)

**Quality, headline:** 99 facts and 84 analysis items. **All 99 fact quotes exact**; 82 of 84 analysis quotes exact (A023 added a comma; A068 dropped "or even a majority of it", a change of meaning). No retries. Cases tagged correctly (Zillow Offers, Knight Capital: real). All 17 arithmetic relations recomputed by Python **match** (the fixed article is consistent). **Figure 2's ✓ and ✗ were caught** this time (decision C works); Figure 3's drawn connections read correctly.

**The 99 flags, sorted:**

| Group | Count | Verdict |
|---|---|---|
| "Unsourced fact" | 56 | About 30 are the author's argument or explanation classed as facts (e.g. "Because risk is measurable, it is insurable", "A human still approves, overrides, and signs"): a claims-prompt problem. About 15 are real facts sourced nearby but not in their own paragraph (MIT NANDA's 52/153/300 sit one paragraph before citation 1; Knight and Mill definitions; Zillow background): a missing "sourced (section)" tier. About 10 are genuine (below). |
| "Links to facts that don't exist" | 21 | **Code gap:** analysis items citing other analysis items by their local id (c8, c13...). Python only translates local fact ids. Noise. |
| Cause-and-effect word in a fact | 6 | Mostly the misclassified argument chain (F038 to F040) and attributions of someone's reasoning (F044). Noise once the classification is fixed. |
| Sourced only at paragraph level | 6 | Working as designed: Siddarth confirms. |
| Quote not in its listed section | 5 | Low priority; check at review. |
| Quote not found | 2 | **Real**: A023, A068 (above). |
| Number not traced | 2 | Noise: "14" from "Article 14"; 73/103 not linked. |
| Doubt: verify | 1 | Noise: the model doubted 73 and 103; Python had already confirmed both. |

**Genuine findings for Siddarth (article):**
- **Kant has no source in the list.** *Groundwork of the Metaphysics of Morals* (1785) is cited by name in the text but sources 5 and 6 are Mill and Knight; no Kant entry exists.
- Unsourced claims: "Several countries are in the process of legislating AI governance frameworks" and "The EU AI Act has been around the longest" (F050, F051); vendor and board-deck generalisations (F014 to F016, fine if marked as own analysis); Zillow extending the Zestimate to cash offers in 2018 and the market's volatility (F079, F081, possibly covered by source 14).
- **Figure 6 shows numbers the text doesn't state:** RAND "~80.3%" (text: roughly 80%) and Gartner "~72%" failure (text: 28% fully succeed). Must be reconciled before the chart is redrawn.

**Script plan fits:** the plan request (99 facts and 84 analysis items, statements trimmed to 160 characters, plus the profile) is about 8,000 tokens at the pilot's measured ratio, under the guard. No design change needed.

**Proposed tuning (decide in the next chat):**
1. Claims prompt: a stricter fact definition (a checkable claim about the world that a source could back; explaining or restating an idea is analysis). Expected: fewer facts, less writing, far fewer "unsourced" flags.
2. Quote shortcut: the model writes only the first and last words; Python cuts the exact passage (fixes A023/A068-type drift; about a third less writing).
3. Known-facts list: compact (ID + short statement) or drop it and link analysis in one final step (reading stays flat instead of tripling).
4. Code fixes, no design change: translate local analysis ids (analysis may link analysis); add a "sourced (section)" status for facts in a section that cites a source, for Siddarth to confirm; skip the cause-and-effect check on attributions; mark model doubts "Python checked: matches" when the arithmetic agrees; ignore article and section numbers ("Article 14") in the number trace.
5. New check: numbers in a figure's labels compared with the facts, flagged before the figure is redrawn (catches the Figure 6 case).

## 4. Runner and command changes

- The runner **re-reads the piece list before every step** (Ingest and Script add pieces once earlier stages reveal the article's shape).
- Memory gate per piece: `model` needs 22 GB free (loading from scratch); `model-loaded` needs 2 GB (the model is already in memory for later pieces of the same batch). The model is unloaded at the end of each stage.
- Ollama unreachable or timed out is a clean, resumable stop.
- **`factory start <channel> <file.docx> --replace`**: redo Intake into the existing episode for that file name.
- **`factory start <channel> epNN --from=<ingest|script>`** (in the Script zip, §6): rerun an existing episode from that stage onward, reusing earlier stages' files.

## 5. Measured timings (pilot run `20261001-131405-datadomine`, HP, gemma4:26b)

| Call | Reading | Writing | Total |
|---|---|---|---|
| skeleton (cold read) | 6,806 tokens in 796 s | 798 tokens in 416 s | 20.6 min |
| claims-01 to 03 | 3.5 to 4 min | 1,484 to 1,595 tokens, about 12 min | about 16 min each |
| claims-07 to 09 | 8 to 9.5 min | 952 to 2,221 tokens | 16 to 30 min each |

- The article prefix **is** reused (claims calls do not repeat the 13-minute read).
- **Reading grows** because each claims call carries the growing list of facts found so far (not cacheable).
- **Writing is the main cost** (about 75%): every claim carries a statement, an exact quote, a type and links. Speed falls from 2.1 to 1.8 tokens/s as context grows.
- **Ingest on the pilot: finished 18:59 after 345 minutes of model time** (run 13:14 to 18:59), saved at `DataDomine` `d2a2d8f`. Breakdown: skeleton 21 min; 14 claims calls 271 min (13 to 30 min each; reading grew from 202 s to 682 s as the fact list grew); consistency 16 min; 6 images 37 min (about 6 min each, not the 1.5 to 2 estimated: image requests read at about 4 tokens/s); no retries on any call.

**Tuning candidates (decide after reviewing the real report):** (1) the model writes only the first and last words of each quote and Python cuts the exact passage from the article (about a third less writing; quotes exact by construction); (2) compact the known-facts list, or drop it and link analysis to facts in one separate step at the end (reading stays flat).

**Run-time picture:** Intake seconds; Ingest about 6 h (about 3 to 4 h tuned); Script about 2 to 2.5 h (estimated); spin-offs about 1 h; voice about 2 h (see §9); storyboard about 1 h; visual drafts 1 to 3 h (unknown). **First run about 12 to 16 h; about 10 to 12 h after tuning.** The HP runs unattended; the human steps (review, narration, Resolve) are the real limit, and weekly publishing is well within reach.

## 6. Stage 2, Script (built and tested with a stand-in model; NOT yet installed)

Delivered as `phase1-script.zip` (Content-Factory: `cli.py`, `jobs/datadomine.py`, `stages/script/`, Ingest prompt fixes; DataDomine: `channel.yaml` with a `script:` block). To be installed after the Ingest report is reviewed.

**Pieces:** `plan`, `section-NN` (one per planned section), `editor`, `apply`, `report`, `save`. Runs straight after Ingest, from `ingest.json` and `profile/voice.md` only.

Decisions (locked):

- **A.** Each section sees only the facts the plan gave it; only the profile is the shared, cached prefix.
- **B.** The model writes numbered sentences, each tagged with its fact and analysis IDs; numbers as digits.
- **C.** The planner picks the strongest of 3 hooks and says why; all three shown in review; switching hooks regenerates opening and ending.
- **D.** The editor proposes sentence edits (at most 12); Python applies only edits that pass every check; rejected edits listed in `script.md`.
- **E.** Banned words, openers and reference phrases are read from `voice.md`; patterns, punctuation, person and spelling are Python rules.
- **F.** Thresholds (in `channel.yaml` `script:`): total 1,260 to 1,680 words; 140 wpm; sponsor slot at 40 to 55% of words; promise within 105 words; sentences over 30 words flagged; sections within 25% of budget.
- **G.** Next-episode link is the placeholder `[NEXT EPISODE]` in the pilot.
- **H.** Certainty words (always, never, proves, certainly, undoubtedly) are flagged, not failed.
- **I.** Every sentence carries a **visual intent** (`evidence` or `tone`, plus what the viewer sees); Storyboard turns intents into templates.

Checks that trigger a rewrite: facts outside the section's allowance; numbers not in the tagged facts ("35 million" read as 35,000,000); I/me/my/we/our/you/your; dashes and exclamation marks; US spellings and -ize; banned words and patterns; section length; promise position; role questions and `[NEXT EPISODE]` in the ending. Flags only: names not in the tagged facts, long sentences, certainty words, figurative-use words.

Outputs: `script.json` (every sentence with facts, analysis, beat, visual intent) and `script.md` (hooks, flags, sections with timings, sponsor slot, rejected edits). The Ingest prompts' 5 em dashes are removed in the same zip.

## 7. DataDomine voice profile v1.1 (`DataDomine/profile/voice.md`, committed)

- **Identity** adds: DataDomine is a business that helps other businesses, and the people inside them, improve their AI system architecture, use data to make better design decisions, and use architecture as strategy.
- **The three roles:** The Architect designs the system; The Engineer builds and deploys it; The Principal signs off on the go-live date. Always third person.
- **Treatment:** Johnny Harris craft carried into an impersonal, voice-only, B2B channel (studied from How I Write with David Perell, 12 March 2025; restated in our own words). The business is the setting, the roles are the actors; organisations and systems are actors with motives. Promise in title and opening, answered by the end; start in the event; who did what to whom; plain, clear, concrete, visual; narration directs the eye without "I" or "you"; each section opens the next question; one human detail per case; fairness before criticism; paraphrased stances only for unnamed parties; reflective closing movement. **Not carried over:** first person, on-camera presence, field reporting, per-video art direction.
- **Titles:** stacked numbers, then the promise as a how or why question (e.g. "95%. 80%. 28%. Why 'autonomous' AI keeps failing"), under 100 characters.
- **Punctuation:** no em dashes, spaced en dashes or double hyphens in any generated text (Python-checked); en dashes only in on-screen ranges.
- Banned list includes reference-channel phrases ("let me show you", "look at this", "there's a lot more going on", "check this out", "stick around").
- **The Knight Capital Field Note is not a voice sample** (not in the DataDomine voice; 62 em dashes in about 5,000 words). The pilot article is the reference.
- Blog callout label: **"Finding · Source"**.
- Revisit after the first video, once the narration has been heard.

## 8. Theme source (`DataDomine/theme/cab-article.html`, committed)

Arch White `#F8F6F1` (light base) · Deep Ink `#0D1117` (text, dark bands) · Amber `#D97706` (the only accent) · Slate `#64748B` (secondary) · IBM Plex Serif (headings, stat numbers, quotes) · Inter (body, labels). All Rev 5 §7.5 page parts present. The Finding callout **has content** in the saved file (closes the Rev 5 open item).

## 9. Surface findings (tests only; Surface stays parked for v1)

- i5-8250U (4 cores / 8 threads), **7.2 GB memory**, 76 GB free, cool, on mains. Reboot pending (needs the disk passphrase at the keyboard). Ollama 0.34.2. `Content-Factory` clone stale (`ae0091e`). Node and pandoc absent. `/mnt/factory` mounted.
- **`gemma4:e4b` is 9.6 GB and cannot load in 7.2 GB without swap**: the Surface is not a viable Gemma text worker. Leftover `qwen3.5:4b` (3.4 GB) for the tidy-up list.
- **Chatterbox works** after installing `setuptools==80.9.0` into `~/voice-env` (the watermarker needs `pkg_resources`; **must stay below setuptools 81**). Watermark loads ("PerthNet (Implicit)").
- **Measured (stock voice, 64 words):** load 19 s; 19.2 s of audio in 200 s = **10.5 s of compute per second of audio**; peak memory 5.4 GB (Firefox must be closed). About **2 hours per 11-minute narration**. Pronunciation of Kant, Knightian, SHAP, Zillow, "Article 99(4)" and the euro figures: **no errors**. Pace about 200 wpm (to be set in the clone test).
- **Possible later decision:** run voice on the Surface in parallel with the HP's spin-offs and storyboard (about 2 hours off a first run), headless, with a per-sentence memory check. Decide after the clone test.

## 10. Deferred and later-channel items

- **Deferred until v1 proves itself:** an article queue (waiting list in front of the lock). Quality and fundamentals first.
- **Siddarth Rao and Data Odyssey:** shorter articles shorten Ingest (about 2 to 2.5 h), but Script, voice and visuals scale with video length; expect about 70 to 80% of a DataDomine run. With few or no citations: Intake's no-sources stop is per-channel and can be off; decide then how Ingest treats unsourced facts (e.g. "add a source" only for numbers, dates and quotations); Rev 3 still expects sources in descriptions (DO) and further reading plus a checked-on date (SR).

## 11. Open items (add to Rev 5 §15)

- Decide the Ingest tuning in §3.1 (items 1 to 5) and whether to rerun Ingest on ep01 before Script (`--from=ingest`, about 4 to 6 hours).
- Article fixes for Siddarth (§3.1): add a Kant source; source or mark as own analysis F050/F051 and F014 to F016; reconcile Figure 6's numbers with the text.
- Install and run Script on ep01 (`--from=script`); review `script.md`.
- Clone test (wait until Siddarth's voice is at its best).
- Check the Official Journal for Regulation (EU) 2026/1744 once.
- Tidy-ups: Surface `qwen3.5:4b`; Surface reboot and firmware (maintenance session); stale Surface repo.
- Status messages and receipts written by the engine still contain some em dashes (engine text, not generated content); clean when convenient.
