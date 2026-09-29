# Content Factory — Decision Record (Locked, Rev 4)

**Rev 4 locked:** 2026-09-29
**Scope:** Version 1 of the Content Factory — **DataDomine only, Mac + HP**, pilot article *An Autonomous Enterprise*.
**How to use:** Read with `content-factory-decision-record.md` (Rev 3). **Where Rev 4 and Rev 3 disagree, Rev 4 wins.** Rev 3 stays authoritative for everything Rev 4 does not change. `mac-build-handoff.md` (2026-09-25) is now context only; its open questions are either answered here or carried in §11.
Items marked **Locked** are settled unless Siddarth reopens them. Items in §11 are open — resolve them, never assume answers.

---

## 1. Working rules (Siddarth's, restated 2026-09-29)

1. Always ask, do not assume.
2. Find the most effective and efficient way to solve the problem.
3. Free and open-source solutions only ($0 budget).
4. Ideate first; build only when the design is final. No design rework.
5. Quality over speed.
6. Respect hardware limits; make trade-offs so the system never crashes or hangs.

**Working style:** one thing at a time; max 5 steps per task; wait for real terminal output; plain-English explanation with the *why*; when Siddarth says he doesn't understand, explain without offering options. Standing test: consistent, credible, sponsor-safe.

---

## 2. Version 1 scope (Locked)

- **Channel:** DataDomine only. Siddarth Rao and Data Odyssey come later (both will be shorter than DataDomine).
- **Hardware:** **Mac + HP.** Mac = control, renders, assembly, Resolve, narration recording. HP = **all model (text) work**. Surface not used in v1. More hardware is added as scope grows.
- **Not in v1 (parked, not deleted):** the web console, workers, overnight multi-night scheduling, the GitHub inbox repo, Surface as a worker.
- **Deliverables per article:**
  1. Short blog article (datadomine.com)
  2. LinkedIn: 4 idea posts + 1 video post
  3. X: 4 idea posts + 1 video post
  4. YouTube script
  5. Narration audio in Siddarth's voice (Section 4 — open)
  6. Storyboard for the narration
  7–8. Manim / Python moving visuals: architecture, data, process diagrams, charts and graphs (Section 5 — open)
  9. Stitched rough cut (FFmpeg)
  10. Final edit in DaVinci Resolve
  Plus: YouTube titles, description with show-notes sources, chapters, tags; the native video clip for the video posts.

---

## 3. Verified state (2026-09-29)

### 3.1 Mac
- MacBook Air **M2, 8 GB memory**, 8 cores (4P + 4E), macOS 15.7.1 (24G231). **8 GB is the binding constraint.**
- Disk: **181 GB free** (after removing 5 old Ollama models: llama3, deepseek-coder-v2, phi3:medium, qwen2.5, llama3.1:8b — ~29 GB freed). Extreme SSD attached. Shares mounted: `factory`, `data-odyssey` (**kept — still in the pipeline**); `shared-inbox` also visible on the HP.
- **DaVinci Resolve 21.1.0, free edition** (Mac App Store, `/Applications/DaVinci Resolve.app`). Free edition blocks external scripting → most Resolve MCP automation ruled out; FCPXML timeline import still works.
- Python: `/Library/Frameworks/Python.framework/Versions/3.11` (3.11.4) is the active one and holds **Manim Community 0.21.0**, ManimPango 0.6.1, matplotlib 3.10.0, numpy 2.2.2, pandas 2.2.3, **torch 2.11.0**, uv. Also present: Python 3.10 framework, Homebrew 3.13 and 3.14, `/usr/local/bin/python3`, `/usr/bin/python3`.
- FFmpeg 9.0.1, Node 26.4.0 (+ `node@22`), npm 11.17.0, Google Chrome, Brave.
- **Not installed:** pandoc, LaTeX, HyperFrames, voice tools. Ollama 0.30.4 installed with **no models** (the Mac runs no model in v1).
- Memory at rest (browsers open): ~49% free, 1.8 GB swap in use. WhatsApp and other unused apps removed; **Chrome and Brave stay** (used extensively).
- macOS privacy blocks Terminal from `~/Downloads` ("Operation not permitted"). Use Finder, or grant Terminal access in System Settings → Privacy & Security → Files & Folders.
- `datadomine_intro_outro_v3.py` found at `~/Youtube/DataDomine/` (a second copy in `~/Youtube/DataDomine/files (1) 09.18.20/`).

### 3.2 HP
- Reached from the Mac with `ssh hp` (hostname `raakshus`), password-free.
- 31 GiB memory (~27 GB available at rest), 392 GB free disk.
- **Ollama 0.33.3 with `gemma4:26b` only** (18 GB). *(Siddarth recalled `e4b`; the HP reports `26b`. Rev 3 was correct.)*
- Ollama settings confirmed live after `daemon-reload` + restart: `CUDA_VISIBLE_DEVICES=-1`, `GGML_VK_VISIBLE_DEVICES=-1`, `OLLAMA_VULKAN=0`, `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_NUM_PARALLEL=1`, `OLLAMA_KEEP_ALIVE=30s`.
- **Cannot sleep:** `sleep.target` and `suspend.target` masked; idle sleep "nothing". Always plugged in. Lid may stay open permanently (tests ran lid open).
- Idle temperature **49 °C** (Rev 3's 67–69 °C concern no longer observed).
- **pandoc 3.1.3 installed** (apt) 2026-09-29.
- Test files: `~/factory/handoff/pilot-test/` (`article.md`, `article.txt`, `media/`, test scripts, logs).

---

## 4. Section 1 — Memory and safety rules (Locked)

**Mac (renders, assembly, Resolve):**
- One heavy job at a time, from a queue, never in parallel.
- Memory check before every job; if there isn't room, wait and say why — never run squeezed.
- Save progress per clip; a crash loses only the piece in progress.
- `caffeinate` keeps the Mac awake only while jobs run. Lid open, charger in.
- The queue pauses while Resolve is open.
- Browsers may stay open; go easy on tabs during renders; turn on Memory Saver in Chrome and Brave.

**HP (all model work):**
- Existing Ollama settings kept (CPU only, one model, one request).
- Save progress per script section / post.
- **Heat:** don't start a job above **80 °C**; pause at the next save point if **≥ 90 °C for a full minute**. Brief spikes don't trigger.

**Link:** the Mac opens an **SSH tunnel** to the HP's Ollama using the existing `ssh hp` key; nothing on the HP is exposed to the network. If the tunnel drops or the HP is off, text jobs wait and resume from the last saved piece.

**Lock:** only one job can run at a time. A second start refuses and says why. (Added after a double-start contaminated a test.)

---

## 5. Section 2 — Model (Locked)

- **`gemma4:26b` on the HP is the only text model for v1.** `e4b` revisited only if `26b` proves too slow in practice.
- **Every request sets:** `num_ctx: 16384` (runner counts tokens first and warns if an article won't fit); `num_gpu: 0`; `think: false` for structured jobs; JSON output where a job returns data; temperature **0.2** for extraction (writing jobs tuned on the pilot).
- **Reading reuse:** only Ingest reads the full article. Ingest runs as one uninterrupted batch — article first and byte-identical in every request, model kept loaded (`keep_alive` set per request for the batch), unloaded deliberately at the end (`keep_alive: 0`). All later stages work from the Ingest file, never the article.

**Measurements on the pilot article (HP, lid open):**

| Measure | Result |
|---|---|
| Model load | 24.5 s |
| Reading, cold (6,314–6,374 tokens) | 632–769 s (≈ 8–10 tokens/s, ≈ 11–13 min) |
| Reading, reused (same article prefix) | **2.9 s** |
| Writing | 1,604 tokens in 709 s (**2.3 tokens/s**) |
| Model in memory at 16,384 context | ~19.6 GB resident; min 8.1 GB free throughout |
| Temperature | 66–78 °C sustained (per-minute samples); one brief 95 °C spike |
| **Estimated model time per episode** | **≈ 3–4 hours**, unattended |

**Quality test (single big extraction job):** structure and thesis correct; **no invented numbers**; but only 13 claims (too few), one claim mixed analysis into a sourced fact (Zillow "due to treating Knightian uncertainty as risk"), and source-number attribution unreliable → drove the Ingest design in §6.3.

---

## 6. Section 3 — Deliverables and stages (Locked)

### 6.1 Stage map (v1)

| Stage | Produces | Runs on |
|---|---|---|
| 0 Intake | Clean text, images, source list matched to citation numbers, receipt | HP (pandoc) |
| 1 Ingest | Facts, analysis, sources, images, flags | HP model + Python |
| 2 Script | YouTube script + fact report | HP model + Python |
| 3 Spin-offs | Blog, LinkedIn, X, YouTube metadata | HP model + Python |
| 4 Narration | Audio in Siddarth's voice | Section 4 (open) |
| 5 Storyboard | A visual for every sentence + request lists | HP model + Python |
| 6 Visuals | Diagrams, charts, process visuals | Mac (Section 5, open) |
| 7 Assembly | Rough cut | Mac, FFmpeg (Section 6, open) |
| 8 Resolve | Timeline to polish and export | Mac (Section 6, open) |

### 6.2 Review model (Locked)
- **One review session at the end of the pipeline**, covering everything. No pause after Ingest or Script.
- **Dependency tracking:** every script sentence, post, blog paragraph and show-notes source records the fact IDs it used. A correction regenerates **only** the pieces that depended on it.
- In the review session, Ingest's columns come first, then everything built on them.
- Edits feed Rev 3's learning-from-edits loop (proposed profile rule after 3 repeats; takes effect only when Siddarth accepts).

### 6.3 Stage 0 — Intake (Locked)
- **Start:** Siddarth drops the `.docx` (always `.docx`, always < 6,000 words) into `factory/inbox/datadomine/` with an optional `notes.md`, then runs **one command on the Mac** (e.g. `factory start datadomine <file>.docx`; exact name at build). The command checks the HP, takes the lock, runs Intake.
- **Steps:** validate → pandoc to structured markdown (pipeline use) + plain text (model input) → source list → images → token count → receipt.
- **Sources:** supports **both** real Word footnotes **and** "superscript number + numbered list" (the pilot's form). Python matches every citation number to its source.
- **Images:** extracted with captions ("Figure N" rule, Rev 3 §8); ≥ 1920 px wide check; duplicate figure numbers flagged.
- **Continues automatically unless a serious problem is found.**
  - **Stops:** file can't be opened; duplicate of an earlier article; **DataDomine only: no sources found at all** (per-channel setting; later channels may switch it off).
  - **Warns and continues:** cited number with no source (marked "missing" in source lists until fixed); listed-but-uncited source; out-of-order citations; image < 1920 px; duplicate figure numbers; article shorter than the channel's usual length.
  - Silent safety check for context size remains (should never fire at < 6,000 words ≈ 8,500 tokens).
- **Notification:** macOS notification either way; receipt saved in the episode folder.

### 6.4 Stage 1 — Ingest (Locked)
One batch on the HP, article read once; ≈ 45–60 min total.
1. **Skeleton:** thesis + one-line purpose per section.
2. **Claims, section by section:** each claim is a **fact** (one checkable statement: number, date, name, event) or **analysis** (Siddarth's argument, linked to the fact IDs it builds on). Every claim quotes its exact sentence.
3. **Images:** diagram (re-draw + structural description) / photo (reuse) / decorative. Uses vision if `gemma4:26b` passes a vision test at build time; **fallback** = classify from caption + surrounding text; Siddarth confirms. Output shape identical either way.
4. **Consistency:** Python recalculates year/date arithmetic exactly; model doubts labelled **"doubt — verify"**, never change content.

**Python checks (water-tight parts):** quote exists word for word; **sources attached by Python, never the model**, at **paragraph level** — "sourced" (citation in the sentence), "sourced (paragraph)" (citation elsewhere in the paragraph; Siddarth confirms), "unsourced" (none → add source / mark own analysis / cut; choice logged). A fact containing "because / due to / caused / as a result" is flagged for splitting. Every number, date, name in an analysis claim must come from a linked fact.
Also: case tags (real / anonymised / illustrative); `notes.md` feeds every job.

### 6.5 Stage 2 — Script (Locked)
- Passes (Rev 3 §18): **Plan** (3 genuinely different hooks, thesis line, sections, fact assignment, word budget 1,260–1,680) → **Draft section by section** (model sees only profile, plan, assigned Ingest facts, end of previous section) → **Python checks** (fact trace, voice/person/British spelling/banned phrases, three roles in the third person, first-person lines converted, length, beats; 2 retries then flag) → **Editor pass + revise** → **Output** script + fact report.
- **Hooks:** drafted with the plan's strongest hook; all 3 shown in review; choosing another regenerates **opening and ending** (DataDomine bookend).
- Pilot note: DataDomine's hook rule (dated event → consequence → obvious explanations ruled out → bridge) → likely hooks are Zillow 2021 or Knight Capital 2012; statistics follow the hook.
- **Sponsor:** ~60 s **placeholder slot** at a natural break ~40–55% through (after the diagnosis, before the money/framework — for the pilot, likely after the Knight section). Marked `[SPONSOR SLOT]`; surrounding sentences join cleanly with or without a sponsor. **Word budget excludes the slot** (9–12 min without; +~1 min with).
- ≈ 45–75 min of HP time.

### 6.6 Stage 3a — Social posts (Locked)
- **Per platform: 4 idea posts + 1 video post.** Idea posts can go out while the video is being made (linking to Substack); the video post closes the series once the video is live.
- **Posted from the DataDomine LinkedIn page and X account only.** Siddarth's personal profile may reshare with its own commentary; it pushes its own content.
- **Every post complete in itself:** the reader leaves with one real takeaway; the link is an offer at the end. No cliffhangers — Python rejects "subscribe to read more", "find out in the video", trailing "…", unanswered questions. The model must state the takeaway in one sentence first, or the post is rewritten.
- **Theme:** always *Architecture as Strategy*; readers are people with budget or authority who understand AI system design.
- **Voice:** direct address — **"you", no speaker** (no "I", "we", "our").
- **No citations shown** in posts; the fact check still runs behind the scenes.
- **Per-platform briefs:** LinkedIn = decision-makers (CTOs, CIOs, heads of data/AI, enterprise architects, approvers of vendor spend), framed as consequence and decision, opening line that stands alone before "see more", well under ~3,000 characters. X = practitioners and architects, one sharp precise insight, ≤ 280 characters incl. link.
- **Ideas:** model proposes ~8 candidates; **each platform picks its own 4**; an idea may appear on both but is written from scratch for each; ideas with decision/economic stakes rank higher; Siddarth approves all.
- **Links:** X — no link in the post; **first reply** carries the links (video + Substack). LinkedIn — link placement and destination are a **setting, tested across posts** and measured with Substack and YouTube Analytics. No link shorteners.
- **Video post:** 60–90 s clip **uploaded natively** to each platform, captions burned in, one complete insight (not a teaser); cut from the final video with FFmpeg on the Mac (details in Section 6).

### 6.7 Stage 3b — Blog (Locked)
- 800–1,200-word rewrite from script + Ingest; British spelling; **voice "you", no speaker** (matches existing Field Notes).
- **Canonical link to the Substack original**, plus a pointer to the full essay; video embed once live (before References).
- **Its own source list: only the sources the blog uses** (numbered in order, links checked, missing marked).
- Assembled from the site's existing components (model fills content, never writes page code): dark hero band (back link, category + date + read time, serif headline, italic standfirst, orange rule), body column with serif section headings and dividers, stat row, "Finding — source" callout, figure panel with source line, "one question" framework box, References, closing CTA band, footer.
- Ready-to-upload page in `factory/outbox/`; Siddarth uploads to Hostinger manually.
- **Needed at build:** `article-a1-cab-approved-every-change.html` saved via Chrome → File → Save Page As → "Webpage, HTML Only".

### 6.8 Stage 3c — YouTube metadata (Locked)
- 3–5 titles, stacked-number style, < 100 chars (aim ~60).
- Description: hook lines, Substack link, chapters, **show-notes source list** (only sources the video uses, numbered in order of appearance, links checked — sites that block automated checks marked "couldn't check" — missing marked), credits, sponsor placeholder line.
- Chapters drafted; final times after Assembly. Tags.

### 6.9 Stage 5 — Storyboard (Locked)
- On the HP, automatically after the Script. Sentences grouped into beats → template from the fixed menu + content description (never code/style; "template needed" + placeholder if nothing fits) → Python checks (coverage, ≥ 2 s on screen, ≤ 6 s without change, variety, feasibility).
- **Automatic provenance labels:** beats carry fact IDs → sourced-fact beats get a source tag (e.g. "MIT Project NANDA, 2025"); analysis beats get "Analysis".
- Outputs: storyboard, **data request list** (never numbers), **asset shopping list** (e.g. EU AI Act Art. 14 and SEC order screenshots; Kant and Mill portraits; Knight alternative such as a stylised illustration — likely still in copyright), re-draw jobs for article diagrams.
- Sources appear visually in the video (chart, graph, or source-document screenshot) — Rev 3's `source_card` and `document_highlight`.
- Timed first at 140 wpm, then re-timed to the narration (Section 4). Template menu split between Manim and HyperFrames decided in Section 5.
- Reviewed as a rendered rough cut (placeholders where assets are missing).

### 6.10 Voice by destination (Locked)

| Destination | Voice |
|---|---|
| YouTube script | Fully impersonal (no "I", no "you"); three roles in the third person |
| Blog | "You", no speaker |
| LinkedIn and X posts | "You", no speaker |

The voice checker applies the rule for each destination.

---

## 7. Pilot article — Intake test findings

- `.docx` 378 KB; **4,502 words** as plain text (4,633 as markdown); **17 headings**; **8 images**; ≈ 6,300–6,400 tokens.
- Sources are superscripts (`^n^`) + numbered list under **Sources** / **Footnotes**, entries with links; pandoc found 0 real footnotes (expected for Substack → Google Docs/Pages).
- **To fix before the first real run (warnings, not blockers):** body cites **18** but the list ends at 17; source **13** listed but never cited; citations out of order (10 appears between 5 and 6). Handoff also notes "Figure 3" used twice and the "63 and 76 years" arithmetic (1848→1921 = 73).

---

## 8. Other findings (for later sections)

- **Website vs video look:** the site's accent is **orange** and its serif doesn't appear to be Playfair Display; Rev 3's video look is oxblood `#8C1D18` + Playfair Display. Decide in Section 5 whether they should match.
- The CAB article's "Finding — Forsgren, Humble & Kim, 2018" callout appeared **empty** in screenshots — check the live page.
- datadomine.com has **no `robots.txt`** (Hostinger 404) → search engines allowed by default. Optional later: `robots.txt` + sitemap.
- **Platform research (2026):** LinkedIn external links cut reach (studies range from −18.8% median to ~60%; one Q1 2026 study found link-rich posts did better); link-in-comment workaround now suppressed. X link penalty consistent (~30–50%+; near-zero median engagement for free accounts); first-reply links unaffected. Native video favoured on both; YouTube links don't get the video boost. LinkedIn company pages reach ~1.6% of followers — kept anyway (DataDomine accounts only), personal reshares with commentary help.

---

## 9. What changes from Rev 3 (supersedes)

| Rev 3 said | Rev 4 (v1) |
|---|---|
| HP = thinker + console host; Surface = Data Odyssey worker; Mac = creative seat | Mac = control, renders, assembly, Resolve, narration; HP = all model work via SSH tunnel; no console, no Surface in v1 |
| Mac Gemma as optional helper | Mac runs no model |
| Overnight, multi-night, overlapping rhythm; morning reviews | One run per episode, then **one review session at the end**; dependency tracking regenerates only affected pieces |
| Submit via console | Drop `.docx` in `factory/inbox/datadomine/` + one command on the Mac |
| Intake receipt only | Intake continues automatically unless a serious problem (stop list in §6.3) |
| Ingest job 4 = citations & flags by the model | Sources attached by Python at paragraph level; job 4 = consistency check |
| One LinkedIn post + one X thread (3–5 posts) | Per platform 4 standalone idea posts + 1 native-clip video post; per-platform briefs |
| Socials and blog in DataDomine's impersonal voice | Socials and blog: "you", no speaker; script stays impersonal |
| Blog sources unspecified | Blog carries its own list of only the sources it uses |
| Hook chosen at morning review before downstream work | Drafted with strongest hook; switching regenerates opening + ending |
| DataDomine sponsor placement open | ~60 s placeholder slot at ~40–55%, excluded from word budget |
| Watchdog thresholds open | HP heat: start < 80 °C; pause at ≥ 90 °C for 60 s; Mac memory check before every job |
| One heavy job per machine | Same, **plus an enforced lock** |
| HP idle 67–69 °C | Now 49 °C idle; 66–78 °C under sustained load |
| `datadomine_intro_outro_v3.py` location unknown | `~/Youtube/DataDomine/` |

---

## 10. Remaining design sections (order agreed)

4. **Voice** — cloned voice as stand-in or final narration; where it runs (Mac 8 GB vs HP); Kokoro fallback; alignment tool.
5. **Visuals** — Manim vs HyperFrames split; bake-off on one real DataDomine diagram; template menu; theme (incl. website-vs-video look); data & assets (Rev 3 §22); visual specs, render, QA (Rev 3 Stages 7–9); 3-option chart previews; LaTeX need.
6. **Assembly and Resolve handoff** — FFmpeg rough cut; FCPXML into Resolve free; captions; music; thumbnails; video-post clips (moment, shape); YouTube Shorts question; chapter times.
7. **Where files live** — episode folders (Mac vs Extreme SSD vs `factory` share), Git vs media, what gets committed.

---

## 11. Open items (do not assume answers)

- Voice: clone as stand-in only, or final narration? (Handoff §7 Q3 "short form" partly answered: the video-post clip may double as a YouTube Short — confirm in Section 6.)
- Manim-vs-HyperFrames bake-off: run before building templates?
- Gemma 4 vision test on the HP (Ingest job 3) — at build time.
- Writing-job temperature settings — tune on the pilot.
- Fix citation 18 / 13 in the pilot article before the first real run.
- Blog template HTML (saved page) — at build time.
- Tidy-ups (only after the build design settles, to avoid breaking things): consolidate to one Python setup; remove the extra Node; keep torch until the voice decision; retire `shared-inbox` (Rev 2); Mac Git leftovers and redundant key (Rev 2).
- Carried from Rev 3 §14 where still relevant: voice-profile edits → v1.0; LinkedIn company-page API posting; X API free tier; Kokoro licence/speed; forced-aligner choice; music library; credits log; Google Cloud icon terms (later channels).
