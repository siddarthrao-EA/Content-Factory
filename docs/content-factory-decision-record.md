# Content Factory — Decision Record (Locked)

**Date locked:** 2026-09-25
**Purpose:** Single source of truth for everything decided in the design session that followed the three first-draft handoff files (`content-engine-handoff.md`, `the-drafting-room.html`, `surface-data-odyssey-handoff.md`). Where this file and those drafts disagree, **this file wins** (see §15, Superseded).
**How to use:** Items under "Decided" are settled unless Siddarth reopens them. Items in §14 are open — help resolve them, never assume answers.

---

## 1. Working rules (unchanged, restated)

1. Reason and design first, then build. Build only when the design is final.
2. Explain every recommendation in simple, plain English, with the *why*.
3. $0 budget — open-source / free-to-use only.
4. One task at a time; max 5 steps per task; wait for real output before the next task.
5. Solo creator: automate everything — Python scripts where scripts can, agents where agents can.
6. Limited hardware: trade speed for extremely high quality.
7. Ask, do not assume.
8. Every decision is judged against: *does this make the channels consistent, credible, and sponsor-safe?*

---

## 2. What the system is

**One Content Factory, three YouTube channels, one shared engine:**

| Channel | Subject | Runs on |
|---|---|---|
| **DataDomine** | Judgement under constraint — architectural decisions are economic decisions; vendor-neutral | HP |
| **Siddarth Rao** | A Google Cloud capability → the business problem it solves; hands-on GCP build, regulated enterprise, production not pilots | HP |
| **Data Odyssey** | History and use of data and data visualization; the data/visualization is the hero | Surface |

- **Every episode on every channel starts from a seed article** (a `.docx`). No channel starts from a finished script.
- The three-brand "Profile" system from the first draft maps as: Business → DataDomine, Portfolio → Siddarth Rao, Hobby/Data-KPI → **replaced by Data Odyssey**.

**End-state goal (at maturity):** Siddarth feeds articles in; the HP and Surface work overnight; he reviews in the morning, records narration, finishes on the Mac, and publishes.

---

## 3. Machines and their roles

| | Mac | HP | Surface |
|---|---|---|---|
| Role | Creative seat + command point | "Thinker" for DD + SR; hosts the console | Dedicated to Data Odyssey (as much load as it can take) |
| Does | Writes articles (Pages / Google Docs → `.docx`), records narration, final edit in **DaVinci Resolve (Mac only)**, reviews/approves via browser | Intake, all DD + SR stages, console + job list, GitHub inbox polling, shared folder | All DO stages incl. script writing (E4B), rendering |
| Model | — | `gemma4:26b` | `gemma4:e4b` |
| Helps others | — | Takes DO jobs **ad hoc, only when Siddarth asks** (manual override in console) | Does not take HP work |

**Concurrency rule:** each machine runs **one heavy job at a time**; the HP and Surface **may work at the same time** on separate jobs. When a model is running on a machine, all other heavy jobs on that machine (renders etc.) wait.

### 3.1 HP — current state (verified by terminal output)

- Ubuntu 24.04.5 LTS · hostname `raakshus` · user `siddarth` · i7-10510U · 32 GB RAM · MX250 2 GB
- **Graphics mode: `prime-select on-demand`** — Intel renders the desktop; the MX250 sleeps unless asked. Result: MX250 83 °C → ~51 °C at idle.
- **Removed:** DaVinci Resolve (+ leftovers, udev rules, settings), Blender, CUDA toolkit (`nvidia-cuda-toolkit`, `nvidia-cuda-dev`, profilers, 66 dependent packages), all Qwen models and `mannix/gemma4-98e-v7-coderx`.
- **Kept and protected:** NVIDIA driver `580.178.04` (server branch); `nvidia-driver-580-server`, `libnvidia-compute-580-server`, `libnvidia-encode-580-server` marked manually installed so autoremove can never take them. `nvidia-prime` installed.
- **Disk:** ~410 GB free.
- **Ollama 0.33.3**, settings file `/etc/systemd/system/ollama.service.d/cpu-sequential.conf`:
  ```
  CUDA_VISIBLE_DEVICES=-1
  GGML_VK_VISIBLE_DEVICES=-1
  OLLAMA_VULKAN=0
  OLLAMA_MAX_LOADED_MODELS=1
  OLLAMA_NUM_PARALLEL=1
  OLLAMA_KEEP_ALIVE=30s
  ```
  Ollama had been using the MX250 via **Vulkan** (not CUDA); the Vulkan settings fixed it.
- **`gemma4:26b` first measurement:** `100% CPU`, 6.1 tokens/s writing, 21.9 s load, ~9.6 GB RAM still free with the model loaded (at the default 4,096 context).
- Idle CPU ~67–69 °C even after the GPU fix — possible physical cooling issue (see §14).

### 3.2 Surface — current state

- Ubuntu 26.04.1 · hostname `raakshus-Surface` · user `raakshus` · LAN IP 192.168.0.206 (DHCP — always address it as `raakshus-surface.local`)
- Ollama with **`gemma4:e4b` only** (no Qwen).
- `openssh-server` running; `tmux` installed (run long jobs inside it: `tmux new -s <name>` / `tmux attach -t <name>`).
- **Chatterbox TTS installed** in `~/voice-env` (uv, Python 3.11, `torch 2.6.0+cpu`), separate from `~/odyssey-env` (Python 3.12).

### 3.3 Connectivity (verified working)

- **HP → Surface SSH, password-free:** dedicated automation key `~/.ssh/id_surface` (no passphrase, used only for this). HP `~/.ssh/config`:
  ```
  Host surface
      HostName raakshus-surface.local
      User raakshus
      IdentityFile ~/.ssh/id_surface
      IdentitiesOnly yes
  ```
  Test: `ssh surface hostname` → `raakshus-Surface`, no prompt.
- The GitHub key `~/.ssh/id_ed25519` keeps its passphrase and is not used for machine-to-machine automation.
- **One shared folder only:** HP `~/data-odyssey-shared` (Samba share `data-odyssey`) mounted on the Surface at `/mnt/hp-odyssey`. It works both ways; no second share on the Surface.

---

## 4. Models (Decided)

- **Gemma 4 everywhere.** HP: `gemma4:26b` (MoE, ~4B active — chosen over 31B dense because CPU speed). Surface: `gemma4:e4b`.
- **No fine-tuning.** Quality comes from narrowing the model's job: the model **chooses content and fills template values; Python templates and the theme module enforce all style.**
- **Every request the pipeline sends must set:**
  - `"num_gpu": 0` (belt-and-braces CPU-only)
  - `"num_ctx"` explicitly — the 4,096 default silently truncates a 5,000-word article; ~16k is the working assumption for DD, to be confirmed by measurement
  - `"think": false` for structured/code jobs
- Always call the **Ollama HTTP API**, never `ollama run`, for anything programmatic.
- Learning/adapting to Siddarth's style happens through **retrieved examples of approved work and his edits** (RAG), not training.

---

## 5. Production rhythm (Decided)

- **Overnight, multi-night, overlapping.** One video takes 2–3 nights; the job list holds many episodes at different stages, so each machine stays busy every night (~1 finished video per night per machine at steady state).
  - **Night 1:** ingest, script, spin-offs, stand-in voice, storyboard, renders that need no data; placeholders for charts and fetched assets.
  - **Morning 1:** review; receive the **data request list** and **asset shopping list**.
  - **Day:** Siddarth fetches data/assets, records narration, uploads.
  - **Night 2:** three chart-option previews per chart; re-time to real narration.
  - **Morning 2:** pick chart options.
  - **Night 3 / whenever free:** final renders + music mix → finish on the Mac.
- **Stand-in voice:** the draft is timed to a stand-in narration (ideally Siddarth's cloned voice); his real narration re-times the final cut.
- **Principle changes (explicitly accepted):**
  - Narration is still the **final** timing authority, but no longer the **first**.
  - Script and storyboard approvals happen by **reviewing the rendered overnight output**, not before rendering.
- **Content bank:** build **7 videos per channel** before starting a **weekly** publishing cadence.
- **Bank the recipe, not just the MP4:** approved script, narration, timings, and visual specs are kept so a pivot (thumbnail style, colour, etc.) is an overnight re-render.
- The design supports a **step-by-step mode** for early episodes and the **overnight mode** at maturity.

---

## 6. Console, routing and remote access (Decided)

- **A web console hosted on the HP**, opened from any browser on home Wi-Fi (Mac or phone). Nothing installed on the Mac.
- **One console for everything:** submit articles, job progress, morning report, review, approve, download deliverables. Must work on a phone; review uses **light preview versions** of clips (NVENC may be used briefly for previews).
- **Routing:** Siddarth picks the channel (never auto-detected — hard context boundary); channel decides the machine (DD, SR → HP; DO → Surface), with a manual "send to HP instead" override.
- **Workers pull, the console doesn't push:** each machine asks the console's job list for its own jobs and starts only when its own safety checks (temperature, free RAM) allow.
- **Approvals from the phone are allowed.** **Publishing requires a deliberate second confirmation** on any device. Every approval is logged in the episode's `metadata.yaml` with time and device.
- **Travel (the ~1% case): a private GitHub "inbox" repo.** Upload `.docx` to `inbox/<channel>/`; the HP polls it every few minutes with a token scoped to that repo only; the morning report is written back to the repo as text. Inbox files are treated as data, never executed. Review/approval waits until home.
- **Rejected:** Tailscale, port forwarding, SSH exposed to the internet, a public console, GitHub Actions self-hosted runners.

---

## 7. Pipeline stage map (Decided)

| # | Stage | What happens |
|---|---|---|
| 0 | Intake | `.docx` + channel + optional notes → pandoc conversion, episode folder, job queued, intake receipt |
| 1 | Ingest | Structured brief: thesis, claims, evidence, images, citations, flags |
| 2 | Script | Profile-conditioned narration script; self-critique; automatic checks |
| 3 | Spin-offs | Blog, LinkedIn, X drafts; YouTube title options, description, chapters, tags; sponsor-fit notes and draft bridge line |
| 4 | Stand-in voice | Script read aloud (cloned voice if the test passes) + word timings |
| 5 | Storyboard | A visual beat per sentence: template + what it shows |
| 6a | Data | Match Siddarth's datasets to chart beats (datasets arrive **after** the storyboard asks for them, via a precise data request list) |
| 6b | Asset request list | "Shopping list" for images, b-roll, stock footage: what, why, where, how long, search terms |
| 7 | Visual specs | Filled template values, validated against strict rules |
| 8 | Render | Manim / matplotlib clips, checkpointed per clip; **3 genuinely different options per chart, rendered as short low-res previews first; only the chosen one gets the final render** |
| 9 | Automatic QA | Technical checks (length, resolution, blank frames, style rules); 2 retries then escalate in plain English |
| 10 | Assemble | Rough cut; labelled placeholder cards for missing assets; preview proxies; captions |
| 11 | Thumbnails | Several variants from hero frames |
| 12 | Morning review | Script, shots, rough cut, spin-offs, chart options, shopping list, music suggestions, flags |
| 13 | Real narration | Recorded on the Mac, uploaded via console |
| 14 | Finalize pass | Real narration + fetched assets + chosen chart options + music → final renders and mix |
| 15 | Finish & publish | Resolve polish on the Mac → publish (second confirm) → archive (archive → verify → delete, unchanged) |

### 7.1 Assets, data, music, rights

- **Images:** Siddarth fetches archival/stock images and footage himself (third-party archives **and** his own photos/screenshots); the system only recommends descriptions via the shopping list.
- **Article diagrams are re-drawn** in the channel's style (Gemma reads the diagram; the original and the model's structural reading are shown side by side in review).
- **Article photos are reused as-is**, with a resolution check (≥ ~1920 px wide for full-screen; smaller flagged).
- **Datasets:** Siddarth supplies CSV / Excel; read directly with Python (no Office needed).
- **Music & SFX: YouTube Audio Library.** No API — Siddarth downloads tracks once into a local, mood-tagged library on the HP; the system suggests moods per section, picks from the library, and ducks music under narration with ffmpeg. Caution: tracks are licensed for YouTube; check terms before using in clips on LinkedIn/X.
- **Credits log:** every image, clip, and track records source + licence; it auto-fills YouTube description credits.

---

## 8. Stage 0 — Intake (Designed)

- **Inputs:** `.docx` (Google Docs download or Pages → Export to Word), channel, **optional notes box** (angle, must-include points — treated as Siddarth's sourced instructions/facts). `.pages` files must be exported first. Paste is a fallback only.
- **Runs instantly on the HP, no model**, even for Data Odyssey (the Surface receives a clean package).
- **Steps:** validate file (real `.docx`, readable, not a duplicate) → **pandoc** conversion keeping headings, links, emphasis, **footnotes**; extract every image with caption and position → create episode folder (original `.docx` stored untouched) → create `metadata.yaml` (ID, channel, machine, stage, approval log) → queue job → show **intake receipt**.
- **Intake receipt:** word count, headings found, footnote count, image thumbnails with sizes (low-res flagged) — errors caught at submit time.
- **Episode naming:** automatic internal ID (e.g. `do-2026-09-23-nightingale`); public YouTube titles are generated separately as styled options to pick from.
- **Caption rule:** the closest paragraph *after* an image starting with "Figure"/"Fig." + number; fallback: the paragraph before. In-text references ("as Figure 3 shows") are linked to the image. Captions are labels, not narration. (Confirm on a real article at build time.)

---

## 9. Stage 1 — Ingest (Designed)

- **Part A (deterministic parser) moves into Intake.** Existing `parse_docx.py` (python-docx) is **re-engined on pandoc**, keeping the existing `raw_extract.json` output format so nothing downstream changes. Reason: footnotes (sources) survive reliably — the sponsor-credibility deciding factor.
- **Part B (AI) = four focused jobs**, each output validated against a strict schema (2 retries, then escalate):
  1. Skeleton — thesis + one-line purpose per section
  2. Claims & evidence — each claim, its supporting examples/numbers, sourced or not
  3. Images (vision) — each image classed **diagram** (re-draw; structural description), **photo** (reuse as-is), or **decorative**
  4. Citations & flags — source list; flags for **unsourced factual claims** and **low-res images**
- **Models:** HP `gemma4:26b` for DD + SR; Surface `gemma4:e4b` for DO. Notes box feeds every job.
- **Unsourced-claim flag** covers dates, numbers, named events, attributions, quotations — not arguments or opinions. In the morning report Siddarth chooses: add a source / mark as own analysis / cut. The choice is logged so the claim isn't re-flagged.
- **Case tagging:** each case is tagged real / real-anonymised / illustrative.

---

## 10. Cross-stage rules (Decided)

- **Fact-lock:** the script may only state facts present in the Ingest file (article + notes box). An automatic check compares every date, number, and name; anything new is flagged, never silently published. The model must never fill gaps from its own memory (critical for Google Cloud feature claims).
- **Real, anonymised client cases** (Siddarth Rao's cases are real and anonymised):
  1. Flag clusters of identifying details; Siddarth decides whether to round/generalize.
  2. Block every company name in anonymised cases; shopping list asks for generic, unbranded imagery only.
  3. On-screen label: "Anonymised client case".
- **No padding:** if an article can't honestly support the channel's minimum length, the Script stage says so in the morning report; Siddarth decides.
- **Reference channels:** profiles capture **techniques, never words**; the local model never sees reference-channel material; reference catchphrases are on the banned list.

---

## 11. Channel settings (Decided)

| | DataDomine | Siddarth Rao | Data Odyssey |
|---|---|---|---|
| Seed article length | 5,000+ words | ~2,500 words | ~2,500 words |
| Video length | 9–12 min | 9–11 min | 9–11 min |
| Narration pace | — (to set) | — (to set) | ~130 wpm (deliberate) → ~1,200–1,430 words |
| Spelling | British | British | American |
| Person | Fully impersonal (no "I", no "you") | "I" only in the promise; body impersonal | Fully impersonal (no "I", "you", "we") |
| Technique reference | Johnny Harris (structure, on-screen evidence) | Search Party / Vox Atlas (layered builds) | PolyMatter |
| Voice source | DataDomine Field Notes (Knight Capital, Issue 01) | raosiddharth.com Construct (€40M design note) | Pending samples; Ep01 v2 as reference |
| Look | Economist restraint; oxblood `#8C1D18`, Playfair Display | Search Party pacing; Google style guide | PolyMatter-inspired: crimson field, bold condensed type, gold accent, white geometric corner motifs, polaroid archival photos |

**Why 9+ minutes:** mid-roll ads unlock at 8+ min; sponsors price on average views, audience fit, and growth — not length. Length is only good when it holds attention, hence the no-padding rule.

### 11.1 Voice profiles v0.2 (structure final; minor edits pending)

One short file per channel in `profiles/`, used by every text stage (script, titles, spin-offs, thumbnail text). Parts: Identity · Techniques (hook, promise, structure, evidence, transitions, rhythm, tone, ending, sponsor placement, writing for the screen) · Language rules + banned list · Examples (Siddarth's writing → replaced over time by approved scripts). Must stay short enough for E4B's context.

**Shared:** banned AI-writing habits and reference catchphrases; fact-lock; unsourced flags.

**Data Odyssey:** data is the hero · hook = surprising fact/paradox, no warm-up · central question within ~45 s · argued essay, escalating sections · numbers spoken rounded, exact figures + sources on screen · each section opens the next question · short declarative sentences · dry understatement, no hype, no exclamations · ending returns to the opening, reframed · no spoken subscribe ask (end-screen card) · narration points at the visual · **7-act template:** Cold Open 0:00–0:50 · Premise 0:50–1:40 · Investigation 1:40–3:50 · Revelation 3:50–5:10 · **Sponsor 5:10–6:10 (after the revelation; bridge → demo → offer → return line; ~60 s fixed)** · Expansion 6:10–8:50 (obvious → surprising → unexpected; seeds next episode) · Close 8:50–10:00.

**Siddarth Rao:** identity = GCP capability → business problem, practitioner who has shipped AI into regulated enterprise · hook = an invisible cost / absence · symptom → cause · "not X, it's Y" · cause-and-effect chains · set-apart thesis card · jargon defined inline · layered diagram builds · the fix = hands-on GCP build (detail must come from article/notes) · real anonymised case protections · sources as further reading + date GCP facts were checked · series linking · Google developer-docs style (active voice, present tense, acronyms defined; exact product names) · banned: marketing language.

**DataDomine:** identity = judgement under constraint; *Production-Ready. By Design.* · stacked numeric-fragment titles · hook = dated event → consequence → obvious explanations ruled out → bridge to today · categorisation, then the method stated (diagnosis, not retelling) · primary-source anchoring · **three roles (The Architect, The Engineer, The Principal) in the third person** · enumerated frameworks as on-screen graphics · provenance labels (sourced fact vs original analysis) · compression rule (2 distinct cases if 2+; a sole case becomes the spine) · clinical with rare dry understatement (≤ ~1 aside per section) · certainty words only when warranted · bookend ending → the questions each role must answer → next episode link.

---

## 12. Reference files created in this session

| File | Status | Destination |
|---|---|---|
| `ep01-the-chart-that-shamed-the-british-army.v2.md` | DO reference example: impersonal, ~1,241 words (~9.5 min at 130 wpm), American spelling, change log, `[VERIFY]` and `[SPONSOR BRIEF]` flags retained | `profiles/data-odyssey/examples/` |
| This decision record | Locked | repo root or `docs/` |

---

## 13. Voice-clone test (Designed, not yet run)

- **Tool:** Chatterbox (MIT licence — commercial use allowed), installed on the Surface.
- **Test:** Clip A `ref_voice.wav` (~25 s reference, Data Odyssey delivery) + Clip B `test_real.wav` (~60 s test paragraph read by Siddarth). Chatterbox reads the Clip B paragraph in the cloned voice; compare by ear (likeness, pronunciation of Scutari/typhus/dysentery, pacing); measure Surface time and peak RAM.
- **Handover:** Mac → Finder → `smb://raakshus.local/data-odyssey` → `voice-test/` (Mac access to this share is untested).
- **If it passes:** it becomes the stand-in voice; possibly the final voice for Data Odyssey.
- Check YouTube's official altered/synthetic-content disclosure guidance before the first upload using a cloned voice.

---

## 14. Open items (do not assume answers)

**Next topics (Siddarth's order):**
1. **Command center on the Mac** — how Siddarth drives everything from the Mac (next topic).
2. Channel-wise episode lists and their associated Word documents.
3. Stage 2 onward — script mechanics (passes, checks, morning view), then stages 3–15.

**Content / profiles**
- Minor edits to all three voice profiles → then lock as v1.0.
- Data Odyssey writing samples.
- Sponsor placement for DataDomine and Siddarth Rao (DO answered by Ep01).
- Narration pace for DataDomine and Siddarth Rao.
- Ep01 seed article (undecided); clear Ep01 `[VERIFY]` items.
- Knight Capital Field Note — facts to check against primary sources: EU AI Act penalty articles/percentages (draft-vs-final regulation), Article 47 vs the ten-year documentation duty, Getco acquisition timeline, staged deployment dates, "80 positions in 154 stocks", and the two unsourced AI-pattern statistics.

**Infrastructure / measurement**
- Real-article benchmark on HP (`gemma4:26b`) and Surface (`gemma4:e4b`), including context-window size and memory at that size.
- E4B memory on the Surface (9.4 GB loaded on 7.2 GB usable) — test headless.
- Surface 20-minute thermal soak test.
- Watchdog thresholds (RAM, load, **temperature**) for both machines.
- HP idle CPU ~67–69 °C — check vents/dust/thermal paste.
- Where episode media lives long-term (HP / Surface / shared folder); Syncthing's role.
- Console build specifics (framework, auth on home Wi-Fi, preview pipeline).
- Music library setup and mood tags.
- Repo structure: one `Content-Factory` repo for all three channels (proposed, since both machines run the same code) vs the separate `data-odyssey` repo from the Surface handoff — **confirm**.
- HP↔Surface model lease lock — likely superseded by console routing (whole jobs go to the HP on request) — **confirm**.
- Tidy-up: remove the old GitHub key from the Surface's `authorized_keys`.
- Carried over from the first drafts: Version Control Agent, Syncthing configuration, Playfair Display install, thumbnail template, analytics dashboard, DaVinci Resolve project resolution/frame rate (now on the Mac).

---

## 15. Superseded from the first-draft handoff files

| First draft said | Now |
|---|---|
| Three brands: Business / Portfolio / Hobby-KPI | DataDomine / Siddarth Rao / Data Odyssey |
| Data Odyssey is a separate system with its own pipeline and person-written, sponsor-first scripts | Data Odyssey is one of the three Content Factory channels, article-seeded like the others; Surface is its worker |
| DaVinci Resolve installed on the HP | Removed; Resolve is Mac-only |
| Blender as fallback on the HP | Removed; any future fallback location to be decided |
| CUDA toolkit on the HP | Removed; driver kept |
| Models: `qwen3:14b`, `qwen3-coder:30b`, `mannix/gemma4-98e-v7-coderx` (HP); `qwen3.5:4b` (Surface) | `gemma4:26b` (HP), `gemma4:e4b` (Surface) only |
| Coder-model benchmark as an open decision | Closed — Gemma 4 everywhere |
| Watchdog pauses if Resolve runs on the HP | Not applicable (Resolve removed) |
| Script and storyboard approved before downstream work | Approved by reviewing rendered overnight output |
| Narration recorded first, visuals timed to it | Stand-in voice times the draft; real narration is the final timing authority |
| Mac does word-level alignment and storyboard tagging (Surface doc) | Alignment runs on the Ubuntu machines; storyboard is generated and reviewed in the console |
| DO Ep01 draft at 18 min | Data Odyssey target 9–11 min |
| "Sequential-only" across the whole system | One heavy job at a time **per machine**; HP and Surface run concurrently |
