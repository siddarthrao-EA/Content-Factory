# Content Factory — Decision Record (Locked, Rev 5)

**Rev 5 locked:** 2026-09-29
**Scope:** Version 1 of the Content Factory — **DataDomine only**, pilot article *An Autonomous Enterprise*. **The design for v1 is complete**; next is build planning.
**How to use:** Rev 5 is the **complete v1 design** and **supersedes Rev 4 entirely** (Rev 4 stays in `docs/` as history). Read with `content-factory-decision-record.md` (Rev 3): where Rev 5 and Rev 3 disagree, **Rev 5 wins**; Rev 3 stays authoritative only for things Rev 5 doesn't mention (e.g. the other two channels' profiles, the long-term template menu). `mac-build-handoff.md` is context only.
Everything below is **Locked** unless Siddarth reopens it. §15 lists open items — resolve them, never assume answers.

---

## 1. Working rules (Siddarth's)

1. Always ask, do not assume.
2. Find the most effective and efficient way to solve the problem.
3. Free and open-source solutions only ($0 budget).
4. Ideate first; build only when the design is final. No design rework.
5. Quality over speed.
6. Respect hardware limits; make trade-offs so the system never crashes or hangs.

**Working style:** one thing at a time; max 5 steps per task; wait for real terminal output; plain-English explanation with the *why*; when Siddarth says he doesn't understand, explain without offering options. Standing test: consistent, credible, sponsor-safe.

---

## 2. Version 1 scope and machine roles

- **Channel:** DataDomine only. Siddarth Rao and Data Odyssey later (both shorter; Data Odyssey will use Manim + Python libraries).
- **HP runs the entire pipeline** — model, voice, renders, assembly, review page, files. **The Mac runs only Resolve**, plus light human-side tasks: the start command, a status watcher, the review page in a browser (via SSH tunnel), recording narration if needed, and holding the final YouTube export.
- **Not in v1 (parked, not deleted):** the full web console, the Surface, overnight multi-night scheduling, the GitHub inbox repo, MCP.
- **Deliverables per article:**
  1. Blog article for datadomine.com
  2. LinkedIn: 4 idea posts + 1 video post
  3. X: 4 idea posts + 1 video post
  4. YouTube script
  5. Narration in Siddarth's cloned voice (final or stand-in — decided by the clone test)
  6. Storyboard
  7–8. Moving visuals: architecture, data and process diagrams, charts
  9. Assembled cut (FFmpeg) + Resolve timeline
  10. Final edit and export in DaVinci Resolve
  Plus: YouTube titles, description with show-notes sources, chapters, tags, captions; 3 thumbnails; one video-post clip (square); one YouTube Short (vertical).

---

## 3. Verified state (2026-09-29)

### 3.1 Mac
- MacBook Air **M2, 8 GB memory**, 8 cores (4P + 4E), macOS 15.7.1 (24G231). 181 GB free after removing 5 unused Ollama models (~29 GB).
- **DaVinci Resolve 21.1.0, free edition** (Mac App Store, `/Applications/DaVinci Resolve.app`). Free edition blocks external scripting.
- Present but **no longer needed for the pipeline** (keep or remove at tidy-up, §15): Python 3.11 framework with Manim 0.21.0, ManimPango, matplotlib, numpy, pandas, torch 2.11, uv; other Pythons (3.10 framework, Homebrew 3.13/3.14, `/usr/local`, `/usr/bin`); FFmpeg 9.0.1; Node 26.4 + `node@22`; Ollama 0.30.4 (no models).
- Chrome and Brave stay (used extensively). WhatsApp and other unused apps removed.
- Memory at rest ~49% free, 1.8 GB swap with browsers open.
- Shares mounted: `factory`, `data-odyssey` (kept — still in the pipeline); `shared-inbox` visible.
- macOS privacy blocks Terminal from `~/Downloads`; use Finder or grant access (System Settings → Privacy & Security → Files & Folders).
- `datadomine_intro_outro_v3.py` in `~/Youtube/DataDomine/` and `~/Youtube/DataDomine/files (1) 09.18.20/` → moves into the repo at build (§12).

### 3.2 HP
- `ssh hp` (hostname `raakshus`), password-free. i7-10510U, 31 GiB memory (~27 GB available), 392 GB free, no usable GPU for Resolve (MX250 2 GB).
- **Ollama 0.33.3 with `gemma4:26b` only** (18 GB). Settings live: `CUDA_VISIBLE_DEVICES=-1`, `GGML_VK_VISIBLE_DEVICES=-1`, `OLLAMA_VULKAN=0`, `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_NUM_PARALLEL=1`, `OLLAMA_KEEP_ALIVE=30s`.
- **Cannot sleep** (sleep/suspend masked; idle sleep "nothing"). Always plugged in; lid may stay open permanently. Idle 49 °C.
- **pandoc 3.1.3** installed. `flock` available.
- Test files in `~/factory/handoff/pilot-test/` (to be cleared at build start, §12).

---

## 4. Safety rules (Locked)

**HP (everything except Resolve):**
- **One heavy job at a time**, from a queue, never in parallel.
- **Lock:** a second start refuses and says why.
- **Memory check before every job**; if there isn't room, wait and say why.
- **Heat:** don't start a job above **80 °C**; pause at the next save point if **≥ 90 °C for a full minute**. Brief spikes don't trigger.
- **Save progress in small pieces** (per section, post, sentence, clip); a crash loses only the piece in progress.
- Ollama settings as in §3.2.

**Mac:**
- **Resolve runs alone**; nothing else heavy ever runs on the Mac.
- The status watcher (§10.1) is tiny and exits when the run ends.
- Browsers can stay open; Memory Saver on in Chrome and Brave.

**Links:** the Mac reaches the HP only through the existing `ssh hp` key — for the start command, the watcher, the review page tunnel, and the manual Resolve-package copy. Nothing on the HP is opened to the network.

---

## 5. Model (Locked)

- **`gemma4:26b` on the HP is the only text model.** `e4b` revisited only if `26b` proves too slow. The model is called locally on the HP (no tunnel).
- **Every request sets:** `num_ctx: 16384` (tokens counted first; warn if an article won't fit); `num_gpu: 0`; `think: false` for structured jobs; JSON output where a job returns data; temperature **0.2** for extraction (writing jobs tuned on the pilot).
- **Reading reuse:** only Ingest reads the full article, as one uninterrupted batch — article first and byte-identical in every request, model kept loaded for the batch, unloaded at the end (`keep_alive: 0`). Every later stage works from the Ingest file.
- **The model never acts** — it only writes content. **Python does every action**, in a fixed order. (This is why MCP is not needed; Resolve MCP also needs the paid Studio edition.)

**Measurements (pilot article, HP):**

| Measure | Result |
|---|---|
| Model load | 24.5 s |
| Reading, cold (~6,300 tokens) | 632–769 s (≈ 11–13 min) |
| Reading, reused (same prefix) | 2.9 s |
| Writing | 2.3 tokens/s |
| Memory at 16,384 context | ~19.6 GB resident; ≥ 8.1 GB free throughout |
| Temperature | 66–78 °C sustained; one brief 95 °C spike |
| Estimated model time per episode | ≈ 3–4 hours |

---

## 6. Pipeline overview (Locked)

All stages run on the HP except Resolve.

| # | Stage | Produces |
|---|---|---|
| 0 | Intake | Clean text, images, source list, receipt |
| 1 | Ingest | Facts, analysis, sources, images, flags |
| 2 | Script | Script + fact report |
| 3 | Spin-offs | Blog, social posts, YouTube metadata |
| 4 | Voice | Narration + word timings |
| 5 | Storyboard | Beats, templates, request lists |
| 6 | Visuals | Specs → draft renders → checks |
| 7 | Rough cut | Half-resolution assembly with placeholders |
| — | **Review** | One session, on the review page |
| 8 | Finalize | Changes check → final renders, mix, Resolve package |
| 9 | Resolve (Mac) | Siddarth's polish and export |
| 10 | Publish-prep | Chapters, clip, Short, thumbnails, final checks from the Resolve export |

**Review model:** one review session after the first run, covering everything; no pauses after Ingest or Script. **Dependency tracking:** every script sentence, post, blog paragraph and show-notes source records the fact IDs it used, so a correction regenerates only what depended on it. Edits feed Rev 3's learning-from-edits loop (proposed profile rule after 3 repeats; takes effect only when Siddarth accepts).

---

## 7. Text stages (Locked)

### 7.1 Intake
- Siddarth drops the `.docx` (always `.docx`, < 6,000 words) into `factory/inbox/datadomine/` with an optional `notes.md`, then runs **one command on the Mac** (e.g. `factory start datadomine <file>.docx`), which hands the run to the HP and returns.
- pandoc → structured markdown (pipeline) + plain text (model). **Sources:** real Word footnotes **or** superscript numbers + numbered list; Python matches every citation number. Images extracted with captions ("Figure N" rule), ≥ 1920 px check, duplicate figure numbers flagged. Token count. Receipt.
- **Continues automatically unless a serious problem.**
  - **Stops:** file can't be opened; duplicate article; **DataDomine only: no sources found at all** (per-channel setting).
  - **Warns and continues:** cited number with no source (marked "missing" in source lists); listed-but-uncited source; out-of-order citations; image < 1920 px; duplicate figure numbers; article shorter than usual.

### 7.2 Ingest (one batch, ≈ 45–60 min)
1. **Skeleton:** thesis + section purposes.
2. **Claims, section by section:** each is a **fact** (one checkable statement) or **analysis** (Siddarth's argument, linked to fact IDs); each quotes its exact sentence.
3. **Images:** diagram / photo / decorative — by vision if `gemma4:26b` passes a vision test at build, otherwise from caption + surrounding text; same output either way.
4. **Consistency:** Python recalculates dates/arithmetic; model doubts labelled "doubt — verify", never change content.

**Python checks:** quotes exist word for word; **sources attached by Python at paragraph level** — "sourced", "sourced (paragraph)" (Siddarth confirms), "unsourced" (add source / mark own analysis / cut; choice logged); "because / due to / caused / as a result" in a fact → flagged for splitting; every number in analysis traces to a linked fact. Case tags; `notes.md` feeds every job.

### 7.3 Script (≈ 45–75 min)
- Plan (3 hooks, thesis, sections, fact assignment, 1,260–1,680 words) → draft section by section (only assigned facts) → Python checks (fact trace, fully impersonal voice, British spelling, banned phrases, three roles in the third person, first-person converted, length, beats; 2 retries then flag) → editor pass + revise → script + fact report.
- Drafted with the strongest hook; switching hooks in review regenerates **opening and ending** (bookend).
- **Sponsor:** ~60 s `[SPONSOR SLOT]` placeholder at a natural break ~40–55% through (after the diagnosis); joins cleanly with or without a sponsor; **excluded from the word budget**.

### 7.4 Social posts
- **Per platform: 4 idea posts + 1 video post**, posted from the **DataDomine accounts only** (personal profile may reshare with commentary).
- Every post complete in itself; takeaway stated first by the model or the post is rewritten; cliffhanger phrases rejected by Python; theme *Architecture as Strategy*; **voice "you", no speaker**; no citations shown (fact check still runs).
- LinkedIn brief: decision-makers, consequence and decision framing. X brief: practitioners, one precise insight, ≤ 280 chars incl. link.
- ~8 candidate ideas; each platform picks its own 4; shared ideas written from scratch per platform.
- **Links:** X — first reply carries the links; LinkedIn — placement and destination are a tested setting, measured via Substack and YouTube Analytics. No shorteners.
- **Video post:** the square clip (§10.5), uploaded natively, captions burned in, **narration only, no music**.

### 7.5 Blog
- 800–1,200 words; British spelling; **voice "you", no speaker**; canonical link to Substack + pointer to the full essay; video embed once live; **its own source list of only the sources it uses**.
- Built from the site's components (model fills content, never page code): dark hero band, body with serif headings and dividers, stat row, "Finding — source" callout, figure panel, framework box, References, closing CTA band, footer.
- Ready-to-upload page in `factory/outbox/`; manual upload to Hostinger. **Needed at build:** the CAB article saved as "Webpage, HTML Only".

### 7.6 YouTube metadata
- 3–5 titles (stacked-number style, < 100 chars). Description: hook lines, Substack link, chapters, **show-notes sources** (only those the video uses, in order, links checked, "couldn't check" / "missing" marked), credits, sponsor placeholder. Tags. Final chapter times from publish-prep.

### 7.7 Voice by destination

| Destination | Voice |
|---|---|
| YouTube script | Fully impersonal; three roles in the third person |
| Blog | "You", no speaker |
| LinkedIn and X | "You", no speaker |

---

## 8. Voice (Locked)

- **Tool: Chatterbox** (MIT; licence of code and weights re-checked at install). **Kokoro** (Apache 2.0, no cloning) is the fallback stand-in only.
- **Per-channel pronunciation file** (word → spoken respelling), applied only to the text the voice reads; grows from review flags; carries into every later episode.
- **Steps:** spoken-text cleanup (numbers, symbols, acronyms, pronunciation file; written script untouched) → generate sentence by sentence with sentence IDs, `[Beat]` pauses, 140 wpm → pace check per section → **round-trip speech-recognition check** (2 retries then flag) → word timings → join, level, 48 kHz.
- Speech-recognition and timing tools chosen at build (free, open-source).
- **Final vs stand-in decided by the clone test**, judged by Siddarth by ear (likeness, pronunciation, pace) and measured on the HP. Stand-in path: Siddarth's recording (48 kHz, on the Mac, dropped in the inbox) replaces sentences one by one; middle path: clone final, re-record only the sentences it gets wrong.
- **Clone test:** Clip A ~25 s reference in DataDomine delivery; Clip B ~60 s paragraph from the pilot incl. Kant, Knightian, SHAP, Zillow, "€35 million", "Article 99(4)"; recording setup settled when preparing the test.
- Check YouTube's synthetic-content disclosure rules before the first upload with the clone (Chatterbox adds a built-in watermark).

---

## 9. Visuals (Locked)

### 9.1 Tools — best tool for each kind of visual

| Kind of visual | Tool |
|---|---|
| Architecture/process diagrams that evolve with trade-offs and constraints | **Manim** |
| Data preparation and number checks | **Python (pandas)** |
| Simple charts where it fits best | **matplotlib** |
| Rich animated charts, timelines, maps | **D3.js, rendered through HyperFrames** |
| Editorial: kinetic text, big numbers, quotes, document highlights, photo frames, tags | **HyperFrames** (HTML/CSS) |
| Joining and encoding | **FFmpeg** |

- **One contract for every template:** content description + duration in → 1920×1080, 30 fps out (transparency for overlays); time-parametric, holds the last frame. The storyboard never needs to know which tool made a visual.
- **One theme file** read by every tool (Python for Manim/matplotlib, CSS for HyperFrames/D3).
- No bake-off; HyperFrames starts with the simplest editorial templates; any template can be rebuilt in another tool without touching anything else.

### 9.2 Look
- **The video adopts the website's look** — colours, heading serif, body sans-serif, spacing — extracted from the saved HTML at build (replaces Rev 3's oxblood + Playfair Display).
- **Light base** (warm off-white), dark bands for contrast (e.g. cold open, chapter cards, key findings), **orange as the only accent**.
- Style principles unchanged: Economist restraint, Johnny Harris-style evidence density.
- Provenance tags follow the site's small-caps label style.
- Intro/outro re-themed at build. 1920×1080, 30 fps.

### 9.3 Pilot template menu (18 + `thumbnail`)
- **Manim (4):** `architecture_evolve` (new — series of states: components, connections, constraints, changes; the risk/uncertainty boundary, confidence/SHAP, human gate, "mandatory parameter"), `concept_diagram` (new — Kant's two conditions; convergence of three disciplines), `process_flow` (the three questions), `brand_intro_outro` (existing script, re-themed).
- **D3 via HyperFrames (3):** `bar_chart` (failure-rate comparison), `timeline` (1785→1848→1921→2024; Zillow and Knight sequences), `cost_accumulator` (EU AI Act fine tiers; ~€500M worked example).
- **HyperFrames (11):** `big_number`, `kinetic_text`, `thesis_card`, `quote_card` (new — Barton), `document_highlight`, `photo_frame`, `role_triptych`, `provenance_tag` (new — transparent overlay), `chapter_card`, `source_card`, `placeholder_card`, `sponsor_card`, `end_screen`.
- **Plus `thumbnail`** (HyperFrames still, 1280×720) — §10.6.
- Rev 3 rules: the model picks and describes only; "template needed" → placeholder; new templates reviewed once. Build order: simple HyperFrames templates first; `architecture_evolve` the first Manim priority.

### 9.4 Storyboard
- Beats → template + content description → Python checks (coverage, ≥ 2 s, ≤ 6 s without change, variety, feasibility).
- **Automatic provenance labels:** sourced-fact beats get a source tag; analysis beats get "Analysis".
- Outputs: storyboard, data request list, asset shopping list + `assets.csv`, re-draw jobs, music mood suggestions.
- Timed at 140 wpm first, then to the narration's word timings.

### 9.5 Data and assets
- **Charts built from Ingest facts** wherever the article has the numbers (each data point = a fact ID with source). A data request (no numbers) only when a chart needs data beyond the article; supplied CSV/Excel with source, licence, date; checks for shape, plausibility, script-to-data match; cleaning only as an approved before/after.
- **Document screenshots captured automatically** from source URLs with headless Chrome on the HP where the site allows; otherwise shopping list. Siddarth confirms captures and licences.
- **`assets.csv`** fill-in sheet (asset ID, source link, licence, credit) opened in Numbers; files dropped in `factory/inbox/<episode>/`, named by ID.
- Shopping-list entries, delivery checks (≥ 1920 px, 1080p30, auto-conversion), **licence gate** (no licence = no final render), missing items hold back only their beats, article photos registered at Intake — as Rev 3 §22. Pilot: Kant and Mill portraits public domain; Knight likely in copyright → alternative (e.g. stylised illustration).

### 9.6 Specs, rendering, checks
- **Specs:** numbers filled from Ingest facts by Python; descriptive parts by the model (incl. `architecture_evolve` states); strict per-template checks (required fields, text length, referenced components exist, fact ID on every number); 2 retries then flag.
- **Rendering (HP, one clip at a time, progress saved per clip):** first run = **half-resolution drafts** (960×540); finalize run = **1080p30 only for approved new/changed clips**. **Charts: 3 genuinely different options** as drafts; the chosen one gets the final render.
- **Formats:** base clips **ProRes 422**; transparent overlays **ProRes 4444** (exact HyperFrames transparent output confirmed at build).
- **Automatic checks per clip:** length, resolution, frame rate; no blank/black frames; no overflowing/clipped text, inside safe margins (HyperFrames `lint`/`check`; Python for Manim); theme colours/fonts only; on-screen numbers = Ingest values; provenance tag on sourced beats; readable contrast. Targeted fix, 2 retries, then flag.
- **Contact sheet:** one still per beat for review.

---

## 10. Assembly, review, Resolve, publishing (Locked)

### 10.1 Rough cut and review page
- **Rough cut (HP):** FFmpeg joins the half-resolution drafts at the narration timings; provenance tags overlaid; labelled placeholder cards for missing assets; draft captions.
- **Review page:** a small app **on the HP**, reachable **only through an SSH tunnel** from the Mac (the SSH key is the lock; nothing exposed); opened with one Mac command. One page, in order: Intake warnings → Ingest columns and confirmations → script (hooks, timing) → narration (pronunciation flags) → rough cut, contact sheet, chart options → blog, posts, metadata, video-post segment choice → to-do for finalize (shopping list, `assets.csv`, data requests, music). Edits saved as the pipeline needs them, with before/after for learning. Designed as the first piece of Rev 3's console.
- **Status watcher (Mac):** started by the start command; asks the HP for status over SSH every few minutes; **macOS notification** when a run finishes, stops on a serious problem, or needs an OK; then quits.

### 10.2 Finalize run
- Started from the **"Finalize" button** on the review page after a **readiness check** (unapproved items, missing assets, missing licences, missing real narration if stand-in). Can proceed with gaps → placeholders stay, episode marked **"not publish-ready"**; the licence gate is absolute.
- **Order:** (1) regenerate changed text → (2) update narration (regenerated sentences or real recording, sentence by sentence) and word timings → **changes check** (only what changed since review: before/after text, old/new audio; approve or edit; skipped if nothing changed) → (3) re-time storyboard → (4) swap in assets, data, chosen chart options → (5) final 1080p30 renders for new/changed clips → (6) music and captions → (7) master, **Resolve package** → (8) automatic checks → `factory/outbox/<episode>/`.

### 10.3 Resolve handoff
- **An editable timeline:** V1 one clip per beat; V2 transparent overlays; subtitle track (`.srt`); A1 narration; A2 music; a muted reference master.
- Built in Python with **OpenTimelineIO** (Pixar, open source), written as OTIO or FCPXML (whichever Resolve 21 imports best — confirmed at build); imported via File → Import → Timeline.
- **Clips: ProRes 422** (visually lossless for graphics, text and diagrams); **overlays ProRes 4444**. Package ≈ 12–14 GB per episode.
- **Getting it to the Mac:** a **manual** Mac command copies the package from the HP over SSH, checking every file (suggested folder `~/Movies/Factory/<episode>/`); Siddarth clears it afterwards. No proxies.
- Resolve presets created once: project 1920×1080 / 30 fps / 48 kHz; **YouTube export preset** (H.264 1080p30, high bitrate for sharp text; final export ≈ 1.5–3 GB).

### 10.4 Music and captions
- **Music:** YouTube Audio Library, downloaded once by Siddarth into `factory/library/music/` via `factory/inbox/music/` with a `music.csv` (mood tags, licence, credit). Used sparingly (cold open, chapter changes, ending); moods suggested by the storyboard, swappable in review. FFmpeg ducking under narration; mix levelled to **−14 LUFS** with safe peaks; credits auto-added. **YouTube only** (main video and Short); LinkedIn/X clips carry narration only.
- **Captions:** from the script text + word timings (exact spelling); ≤ 2 lines × ~42 chars, ≥ 1 s, phrase breaks. Main video: separate `.srt` upload (also the Resolve subtitle track). Clips: burned in. Real narration: captions follow what was said; differences from the script flagged.

### 10.5 Publish-prep (after Resolve)
- Siddarth drops his **Resolve export** into `factory/inbox/<episode>/`. The HP: matches the narration against the export → **final chapter times** (YouTube rules checked: first at 0:00, ≥ 3, each ≥ 10 s) → description updated; cuts the **video-post clip** and the **Short**; takes thumbnail candidates; final checks (length, loudness, resolution).
- **Video-post clip:** 3 candidate 60–90 s segments proposed from the script (sentence boundaries, one complete idea, no dependence on earlier context); Siddarth picks one in review. **Same clip on LinkedIn and X**; **square 1080×1080** (full 16:9 picture centred, headline above, burned-in captions below); soundtrack replaced with the matching stretch of the final narration (narration only).
- **YouTube Short:** same moment, **vertical 9:16** (same layout idea, larger captions), full mix incl. music, linked to the full video.

### 10.6 Thumbnails
- **3 candidates**, **light background**, from the `thumbnail` template: hero frame + one big number or ≤ 4-word line + orange accent; text complements the title. Automatic readability check at YouTube sidebar size. Siddarth picks at publish time (or uploads all 3 to YouTube's Test & Compare if available).

---

## 11. Where files live (Locked)

| What | Where |
|---|---|
| Engine code (pipeline, shared templates, review page, setup) | `Content-Factory` repo, run from the HP's clone |
| Channel setup (voice profile, theme, platform briefs, pronunciation file, channel templates) | `DataDomine` repo |
| Episode recipe (Ingest, script, storyboard, specs, posts, blog, metadata, review edits, images ≤ 10 MB) | `DataDomine/episodes/ep01-…/`, **committed automatically by the HP** |
| Working media (narration, clips, rough cut, caches) | HP: `factory/media/datadomine/ep01-…/` |
| Siddarth's drops (articles, assets, recordings, Resolve export, music) | `factory/inbox/` |
| Deliverables | `factory/outbox/ep01-…/` |
| Music library | `factory/library/music/` |
| Models and voice weights | HP only |
| Final YouTube export; Resolve package while editing | Mac only |

- **Git never holds audio, video or screen recordings** — only the recipe and images ≤ 10 MB. Git's hard limit is 100 MB per file; the Version Control Agent enforces the 10 MB rule before every commit.
- **Every code file has exactly one home: its repo.** No copies anywhere else. A setup check lists stray code files.
- **No automatic transfers; the Extreme SSD is not used.** Siddarth moves files manually for now; cheap cloud storage and a separate data drive come later (free tiers — Google 15 GB, iCloud 5 GB — fit final exports, not Resolve packages).
- **After publishing:** intermediates deleted from the HP (drafts, caches, unused chart options); final clips and audio kept. Anything deleted can be re-rendered from the recipe.
- **Warning:** Siddarth's own recordings (clone reference clips, any recorded narration) exist only on the HP until cloud storage exists — copy them somewhere by hand.

---

## 12. Build preview (for build planning — nothing installed yet)

**Install on the HP (single planned task, after build planning):** Manim + its system libraries (Cairo, Pango; LaTeX only if a template needs it); HyperFrames (Node 22+, Chromium, FFmpeg); D3; Chatterbox (+ PyTorch CPU); Kokoro; speech-recognition and word-timing tools; OpenTimelineIO; pandas, matplotlib; the review page's framework (Rev 3: FastAPI + HTMX); the theme's web fonts.
**Install on the Mac:** nothing new.
**Clear at build start:** HP test scripts in `~/factory/handoff/pilot-test/` (keep the measurement script by moving it into the engine repo first); move `datadomine_intro_outro_v3.py` into the `DataDomine` repo and delete both loose copies.
**Needed from Siddarth at build:** the CAB article saved as HTML only; clone-test recordings; the pilot `.docx` with citations 18/13 fixed.

---

## 13. Pilot article — Intake test findings

- 4,502 words (plain text); 17 headings; 8 images; ≈ 6,300–6,400 tokens; sources as superscripts + numbered list (0 real footnotes).
- **Fix before the first real run (warnings, not blockers):** body cites **18** but the list ends at 17; source **13** never cited; citations out of order; "Figure 3" used twice; "63 and 76 years" (1848→1921 = 73); harm-principle attribution (1848 vs *On Liberty* 1859) worth a check; first-person lines converted by the Script stage.

---

## 14. What changed from Rev 3 and Rev 4

| Earlier | Rev 5 |
|---|---|
| Rev 3: HP + Surface + console; Rev 4: Mac renders/assembles, HP model via SSH tunnel | **HP runs everything except Resolve**; Mac = Resolve + light human tasks |
| Rev 4: Mac memory rules for renders | Mac: Resolve runs alone |
| Rev 4: model reached through an SSH tunnel | Model local on the HP; SSH tunnel only for the review page |
| Rev 3: overnight multi-night, morning reviews | One run → one review session → finalize (with changes check) → Resolve → publish-prep |
| Rev 3: console | Review page on the HP via SSH tunnel (first piece of the console) + Mac status watcher |
| Rev 3: Chatterbox if the clone passes; no pronunciation list | Chatterbox locked; Kokoro fallback; per-channel pronunciation file; final vs stand-in by clone test |
| Rev 3: Manim/matplotlib; oxblood + Playfair | Best tool per visual (Manim, pandas, matplotlib, D3 via HyperFrames, HyperFrames, FFmpeg); **website look, light base, orange accent** |
| Rev 3: 3 chart options, full renders | Half-res drafts first; 1080p only for approved clips; 3 chart options as drafts |
| Rev 3: timeline file (FCPXML) | OpenTimelineIO → OTIO/FCPXML; multi-track editable timeline; ProRes 422 / 4444 |
| Rev 4: clips and chapters in finalize | Publish-prep after Resolve (chapters, clip, Short, thumbnails) |
| Rev 3: music bed with ducking | Sparing music, YouTube only; −14 LUFS; clips narration-only |
| Rev 3: media on the `factory` share, archive to SSD | Everything on the HP; no SSD, no automatic transfers; Git = recipe only; no audio/video in Git |
| Rev 3/4: MCP optional | Not in v1 |

---

## 15. Open items (do not assume answers)

- **Clone test** → final vs stand-in; recording setup; generation time on the HP.
- **Build-time verifications:** Gemma 4 vision on the HP; Chatterbox licence (code + weights); speech-recognition and timing tool choice; HyperFrames transparent output format; OTIO vs FCPXML import in Resolve 21; exact theme values and fonts from the saved HTML; writing-job temperature.
- YouTube synthetic-content disclosure rules — before the first upload with the clone.
- Pilot article fixes (§13).
- Check the live CAB page's empty "Finding" callout.
- Optional later: `robots.txt` + sitemap for datadomine.com.
- **Tidy-ups (after the build is working):** Mac — decide whether to keep or remove Python/Manim/torch/Node/FFmpeg/Ollama now that the pipeline doesn't need them there; retire `shared-inbox`; Mac Git leftovers and redundant key (Rev 2).
- Later: cloud storage + data drive; other channels; full console; Surface.
- Carried from Rev 3 §14 where still relevant: voice-profile edits → v1.0; LinkedIn company-page API posting; X API free tier.
