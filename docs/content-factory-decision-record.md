# Content Factory — Decision Record (Locked, Rev 3)

**Rev 1 locked:** 2026-09-25 (design decisions)
**Rev 2 locked:** 2026-09-25 (adds §3.3–3.4 connectivity and Mac, §16 GitHub accounts and repositories, §17 shared folder; updates §8, §12, §14, §15)
**Rev 3 locked:** 2026-09-25 (§6 console/command center in full; §18–§23 Stages 2–6, template menu, production format; §24 blog/social/sites; updates §3, §11, §14, §15)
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
| Does | Writes articles (Pages / Google Docs → `.docx`), records narration, final edit in **DaVinci Resolve (Mac only)**, reviews/approves via browser; holds clones of all four repos | Intake, all DD + SR stages, console + job list, GitHub inbox polling, shared folder | All DO stages incl. script writing (E4B), rendering |
| Model | Gemma 4 installed (variant TBD) — optional on-demand helper only, not part of the overnight flow | `gemma4:26b` | `gemma4:e4b` |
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
- The HP's old personal key `~/.ssh/id_ed25519` keeps its passphrase; it is no longer used for GitHub on the HP (see §16).
- The Surface also has an SSH alias `hp` → `192.168.0.151`, user `siddarth`.
- **Shared folder:** one three-way Samba share, `factory`, hosted on the HP — see §17.
- **DHCP reservations (done):** TP-Link router at `192.168.0.1` (admin page `http://192.168.0.1/webpages/login.html`; menu **Address Reservation**; MACs must be entered dashed and uppercase). HP `B0-68-E6-15-53-47` (Wi-Fi `wlo1`) → `192.168.0.151`; Surface `70-BC-10-7C-E8-F8` (Wi-Fi `wlp2s0`) → `192.168.0.206`. Both genuine hardware MACs (not randomised). All devices are Wi-Fi only (no LAN cables).

### 3.4 Mac — current state (verified)

- macOS 15.7.1 · Apple Silicon (arm64) · user `raakshus.` · home `/Users/raakshus.` · shell **zsh** (not bash: an unmatched wildcard aborts the whole command line)
- Homebrew at `/opt/homebrew`; Git 2.54.0 and GitHub CLI (`gh`) installed via Homebrew.
- **Folders:** `~/Projects` = personal/portfolio work (`raosiddharthp`, HTTPS remotes); `~/repos` = factory work (`siddarthrao-EA`, SSH via `github-ea`).
- `gh` is logged in to **both** accounts; `raosiddharthp` is the active one. Use `gh auth switch --user <name>` if a factory `gh` command is ever needed, then switch back.
- `DSDontWriteNetworkStores` set, so the Mac doesn't write `.DS_Store` files to network shares.
- `factory` share mounted at `/Volumes/factory` (see §17).
- **Mac → HP and Surface SSH (password-free, verified):** key `~/.ssh/id_homelab` (passphrase, in Keychain). Aliases in `~/.ssh/config`: `hp` → `raakshus.local`, user `siddarth`; `surface` → `raakshus-surface.local`, user `raakshus`; both `IdentityFile ~/.ssh/id_homelab`, `IdentitiesOnly yes`. The catch-all block is now `Host * !github-ea !hp !surface`. Usage: `ssh hp`, `ssh surface`.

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
- **Travel (the ~1% case): a private GitHub "inbox" repo** (under `siddarthrao-EA`; not yet created). Upload `.docx` to `inbox/<channel>/`; the HP polls it every few minutes with a token scoped to that repo only; the morning report is written back to the repo as text. Inbox files are treated as data, never executed. Review/approval waits until home.
- **Rejected:** Tailscale, port forwarding, SSH exposed to the internet, a public console, GitHub Actions self-hosted runners, and hosting the console under `raosiddharth.com/factory` (would expose a console that can kill jobs and publish; mixes personal site with the factory; the site's certificate can't be reused).

### 6.1 Command center (the console, designed in full)

- **Everything in the browser**, served by the HP; nothing installed on the Mac.
- **Technology:** FastAPI + HTMX (lightweight Python server + plain HTML pages that update without full reloads).
- **Security:** HTTPS on home Wi-Fi with a local certificate from `mkcert` (free), trusted once on the Mac and the phone. **One password**, remembered **30 days** on trusted devices, with "log out everywhere".
- **Sections:**
  | Section | Purpose |
  |---|---|
  | Home | Machine status, what each is doing, 7-video bank progress per channel, everything waiting for Siddarth |
  | Submit | `.docx` + channel + optional notes → instant intake receipt |
  | Episodes | Every episode per channel with its stage; per-episode files, history, flags |
  | Review | Morning queue: script, shots, rough-cut preview, chart options, shopping list, data requests, spin-offs; publish with second confirmation |
  | Machines | Live temperature, RAM, load, loaded model, disk for HP and Surface; queue controls; recent logs |
  | Admin | Repo sync status and "pull latest" per machine; service status (Ollama, Samba); preset buttons |
- **Workers:** a small worker program on each Ubuntu machine pulls its own jobs and reports health to the console every ~30 s. The console cannot see the Mac's repo clones (no worker there).
- **Stop controls (three levels):** pause queue (current job finishes) · stop current job at its next safe checkpoint · **hard kill** (asks for confirmation, explains what is lost — at most the clip in progress; retries a killed model call — and logs time, machine, job).
- **Admin access:** preset buttons in the console for everyday actions; **no terminal in the browser**; troubleshooting via the Mac's Terminal (`ssh hp` / `ssh surface`).
- **Alerts ("Factory needs you"):**
  - Alarm badge with a count on every page; browser tab title becomes `(n) Factory needs you`.
  - **Two levels:** *Needs you now* (escalation after 2 failures, overheating, a killed job) = alarm sound + spoken callout "Hey, factory needs you" (browser speech, or later a clip in the cloned voice); *Ready when you are* (morning report, chart options) = gentle chime.
  - A "click to enable alerts" note until the page has been clicked once (browsers block sound until then).
  - **Desktop notifications** when the console tab is in the background (Mac; phones are restrictive).
  - Alerts only sound while a console tab is open → keep it pinned on the Mac; unacknowledged alerts persist.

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
- **Episode naming:** episodes are numbered in **production order** (`ep01` = first made), numbers are **never reused** (an abandoned episode's number is retired). Folder: `episodes/ep01-<short-title>/` in the channel repo. Internal ID = channel prefix + number: `dd-ep03`, `sr-ep02`, `do-ep01`. Publish date lives in `metadata.yaml`; public YouTube titles carry no number and are generated separately as styled options to pick from.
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
| Narration pace | ~140 wpm (measured, forensic) | ~150 wpm (conversational) | ~130 wpm (deliberate) |
| Script word budget | ~1,260–1,680 | ~1,350–1,650 | ~1,170–1,430 |
| Spin-offs | YouTube + blog + LinkedIn + X | YouTube + blog + LinkedIn + X | **YouTube only** (no website, no socials) |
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
| `ep01-the-chart-that-shamed-the-british-army.v2.md` | DO reference example: impersonal, ~1,241 words (~9.5 min at 130 wpm), American spelling, change log, `[VERIFY]` and `[SPONSOR BRIEF]` flags retained | `DataOdyssey/profile/examples/` (committed and pushed) |
| This decision record | Locked, Rev 2 | `Content-Factory/docs/` (Rev 1 committed; Rev 2 replaces it) |

---

## 13. Voice-clone test (Designed, not yet run)

- **Tool:** Chatterbox (MIT licence — commercial use allowed), installed on the Surface.
- **Test:** Clip A `ref_voice.wav` (~25 s reference, Data Odyssey delivery) + Clip B `test_real.wav` (~60 s test paragraph read by Siddarth). Chatterbox reads the Clip B paragraph in the cloned voice; compare by ear (likeness, pronunciation of Scutari/typhus/dysentery, pacing); measure Surface time and peak RAM.
- **Handover:** Mac → `/Volumes/factory/inbox/voice-test/` (the `factory` share; the Surface sees it at `/mnt/factory/inbox/voice-test/`).
- **If it passes:** it becomes the stand-in voice; possibly the final voice for Data Odyssey.
- Check YouTube's official altered/synthetic-content disclosure guidance before the first upload using a cloned voice.

---

## 14. Open items (do not assume answers)

**Next topics (Siddarth's order):**
1. **Stages 7–9** — visual specs, render, automatic QA (designed together; next).
2. Stages 10–15 — assemble, thumbnails, morning review screens, real narration, finalize pass, finish & publish.
3. Channel-wise episode lists and their associated Word documents.
4. Build: Ep01's six templates first (see §21).

**Content / profiles**
- Minor edits to all three voice profiles → then lock as v1.0.
- Data Odyssey writing samples.
- Sponsor placement for DataDomine and Siddarth Rao (DO answered by Ep01).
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
- HP↔Surface model lease lock — likely superseded by console routing (whole jobs go to the HP on request) — **confirm**.
- Tidy-up: remove the old GitHub key from the Surface's `authorized_keys`.
- Carried over from the first drafts: Version Control Agent (now also enforces the 10 MB-per-file rule before every commit), Syncthing (role now doubtful — the `factory` share may replace it), Playfair Display install, thumbnail template, analytics dashboard. (Resolve project format now decided: 1080p30, §23.)

**Added in Rev 2**
- Retire the old shares `shared-inbox` and `data-odyssey` after moving anything worth keeping; remove the Surface's old `/mnt/hp-odyssey` line from `/etc/fstab`.
- Mac: add `/Volumes/factory` to Login Items (if not yet done).
- Mac Gemma 4: which variant, and whether the console may ever send it work.
- Part A parser (`parse_docx.py`) was never saved on any machine — rebuild on pandoc (was already planned).
- Surface's old `~/data-odyssey` repo (benchmark scripts, placeholder theme): fold useful parts in when templates/theme are built, then archive or delete.
- GitHub account `raakshus`: unknown/forgotten account; its GitHub CLI token was removed from the HP but may still be valid server-side. **Parked, low risk** — revisit only if `raakshus` ever appears as a collaborator on a factory or personal repo.
- Tidy-ups: Mac Git leftovers (`core.gitproxy`, `core.compression=0`, 1 GB `http.postbuffer`); redundant personal key `~/.ssh/id_ed25519_github` on the Mac; the HP's old GitHub key in the Surface's `authorized_keys`; Samba server installed but unused on the Surface.
- Surface: reboot pending for updates (needs the disk passphrase at the keyboard); 3 firmware updates available — do in a deliberate maintenance session.
- Check whether `gh` is logged in on the Surface (`gh auth status`).

**Added in Rev 3**
- Collect **one example article page per website** (datadomine.com, raosiddharth.com) as templates for ready-to-upload blog pages.
- Router **model name** for the record (TP-Link; model not yet noted).
- Verify at build time (do not assume): LinkedIn **company-page** posting via API (likely needs approval → fallback is prepared post + one-click copy); X API free-tier limits and multi-account posting; Google Cloud architecture icon usage terms; Kokoro licence and CPU speed; forced-aligner choice (WhisperX was the first-draft pick).
- Audio sample rate 48 kHz recorded as the default (no objection raised) — confirm when narration recording is set up.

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
| Repo `raosiddharthp/Content-Factory`; separate `data-odyssey` repo on the Surface | Four private repos under `siddarthrao-EA` (§16) |
| Local repo at `~/content-engine` | `~/repos/Content-Factory` on every machine |
| Shares `shared-inbox` (Mac↔HP) and `data-odyssey` (HP↔Surface) | One three-way share `factory` (§17) |
| Date-based internal episode ID | `dd-ep03` / `sr-ep02` / `do-ep01`, production-order numbering |
| HP IP hard-coded without reservation | DHCP reservations on the router (§3.3) |
| "Chat interface" + separate project view (first draft) | One browser command center (§6.1) |
| Pipeline pass structure unspecified | Stages 2–6 designed (§18–§22) |

---

## 16. GitHub accounts and repositories (Decided, verified)

### 16.1 Accounts

| Account | Email on commits | Used for | Where |
|---|---|---|---|
| **`siddarthrao-EA`** | `siddarth.rao@datadomine.com` (name `Siddarth Rao`) | Everything Content Factory — all three channels | HP (only account), Surface, Mac (`~/repos`) |
| **`raosiddharthp`** | `info@raosiddharth.com` (name `Siddharth Rao Potukuchi`) | Personal/portfolio projects | Mac only (`~/Projects`) |
| `raakshus` | unknown | Nothing — forgotten account, parked (§14) | — |

### 16.2 Keys (all `ed25519`, file `~/.ssh/id_factory`, registered on `siddarthrao-EA` as Authentication keys)

| Machine | Title on GitHub | Passphrase | Why |
|---|---|---|---|
| HP | `HP` | none | Unattended overnight commits, pushes, inbox polling |
| Surface | `Surface` | none | Same |
| Mac | `Mac` | yes (stored in Keychain) | Interactive use only |

A passphrase-less key is acceptable on the Ubuntu machines **because the account is dedicated** — at worst it reaches this project's repos, never personal ones.

### 16.3 SSH / Git configuration

- **HP and Surface** `~/.ssh/config`: `Host github.com` → `IdentityFile ~/.ssh/id_factory`, `IdentitiesOnly yes`. Global Git identity = factory. HP's `gh` CLI logged out.
- **Mac** `~/.ssh/config` (order matters):
  ```
  Host github-ea
    HostName github.com
    User git
    IdentityFile ~/.ssh/id_factory
    IdentitiesOnly yes
    AddKeysToAgent yes
    UseKeychain yes

  Host * !github-ea
    AddKeysToAgent yes
    UseKeychain yes
    IdentityFile ~/.ssh/id_ed25519
  ```
  The `!github-ea` exclusion is essential: without it SSH offered the already-unlocked personal key first and GitHub logged the factory alias in as `raosiddharthp`.
- **Mac identity switching is automatic by folder:** `~/.gitconfig-factory` holds the factory name/email; global config has `includeIf.gitdir:~/repos/.path = ~/.gitconfig-factory`. Personal settings stay the global default.
- **Factory remotes on the Mac** use `git@github-ea:siddarthrao-EA/<repo>.git`; on the HP/Surface `git@github.com:siddarthrao-EA/<repo>.git`.
- Checks: `ssh -T git@github-ea` → `Hi siddarthrao-EA!`; `ssh -T git@github.com` (Mac) → `Hi raosiddharthp!`; `ssh -G github-ea | grep -i ^identityfile` → only `id_factory`.

### 16.4 Repositories (all private, under `siddarthrao-EA`, branch `main`)

| Repo | Role | HP | Surface | Mac |
|---|---|---|---|---|
| `Content-Factory` | The engine: `pipeline/`, `console/`, shared `templates/`, `setup/`, `docs/` | ✓ | ✓ | ✓ |
| `DataDomine` | Channel repo | ✓ | — | ✓ |
| `SiddarthRao` | Channel repo | ✓ | — | ✓ |
| `DataOdyssey` | Channel repo | ✓ (for ad hoc help) | ✓ | ✓ |

- **Same path on every machine:** `~/repos/<Repo>`. Repos never live in the `factory` share (two machines working on one Git folder over the network can corrupt it); each machine has its own clone and GitHub keeps them in sync.
- **Names are exact** — channel repos are joined words with no hyphens; only the engine has a hyphen.
- **No licence file** (removed): all rights reserved by default.
- **Channel repo layout:**
  ```
  <Channel>/
    profile/            voice profile + examples/ (e.g. DataOdyssey/profile/examples/ep01…v2.md)
    theme/              the channel's look, enforced in code
    templates/          channel-only visual templates
    episodes/
      ep01-<short-title>/
        source/           original .docx + converted text
        ingest.json · script.md · storyboard.yaml · specs/ · scenes/
        metadata.yaml · credits.yaml · captions.srt · media.yaml
  ```
- **Profiles and themes live in the channel repos**; the engine stays channel-neutral.
- **What goes in Git:** the episode "recipe" (text, code, specs) plus **images up to 10 MB each** (`.png`, `.jpg`, `.webp`, `.svg`). **Never:** video, audio, TIFF scans, Manim's `media/` render folder, or any file over 10 MB — those live on the `factory` share and are listed in `media.yaml`. `.gitignore` in each channel repo already excludes video/audio/TIFF/`media/`/secrets; the 10 MB check will be enforced by the Version Control Agent before every commit.

---

## 17. Shared folder — `factory` (Decided, verified three-way)

- **Hub on the HP** (always on, does most of the work, reads the files from its own disk). Rejected: Syncthing (a copy on every machine; costly on the Surface's 128 GB, sync lag, conflicting copies).
- HP folder `~/factory`, Samba share `factory`:
  ```
  [factory]
     path = /home/siddarth/factory
     read only = no
     valid users = siddarth
     create mask = 0664
     directory mask = 0775
     veto files = /._*/.DS_Store/
     delete veto files = yes
  ```
  One Samba login (`siddarth`) for all machines, so every file ends up owned by one user. Backup of the previous config: `/etc/samba/smb.conf.bak-<date>`.
- **Surface:** `/mnt/factory`, `/etc/fstab` line (on-demand mount, never blocks boot):
  `//192.168.0.151/factory /mnt/factory cifs credentials=/home/raakshus/.smbcreds,uid=raakshus,gid=raakshus,iocharset=utf8,x-systemd.automount,_netdev 0 0` (backup: `/etc/fstab.bak-<date>`).
- **Mac:** Finder → ⌘K → `smb://raakshus.local/factory` (fallback `smb://192.168.0.151/factory`), user `siddarth`, Samba password saved in Keychain; mounted at `/Volumes/factory`; reconnect via Login Items.
- **Starter layout** (final layout decided with media storage): `inbox/` (Siddarth's drops), `handoff/` (machine-to-machine work), `outbox/` (deliverables to the Mac).
- Verified: `hello-from-surface` and `hello-from-mac` both visible in `handoff/`.
- Old shares `shared-inbox` and `data-odyssey` still exist → retire after migration (§14).

---

## 18. Stage 2 — Script (Designed)

- **Several small, checkable passes, not one big prompt** (vital for E4B on the Surface):
  1. **Plan:** hook (**3 genuinely different hook options** for Siddarth to pick), thesis line, sections/acts, which claims and cases go where, sponsor slot, **word budget per section**.
  2. **Draft section by section:** the model sees only the profile, the plan, the facts assigned to that section, and the end of the previous section → fact-lock by construction.
  3. **Automatic checks (plain Python):** fact-lock (numbers, dates, names vs Ingest); voice rules (banned phrases, person rules per channel, British/American spelling, sentence rhythm); length (words → minutes at the channel pace); anonymisation (Siddarth Rao); structure (hook, promise within ~45 s, sponsor slot, required beats). Failures → targeted rewrite of that section with a plain-English reason; 2 retries, then flag.
  4. **Editor pass:** a separate editor prompt reviews the full draft against the profile's techniques and proposes specific edits; a revise pass applies them.
  5. **Output:** `script.md` (sections, timings, inline flags) + `script_report.json` (check results; the Ingest fact behind every factual sentence).
- **Morning:** flagged sentences highlighted, timing bar per section, sources linked, approve per section or all. **Siddarth edits the text directly.**
- **Learning from edits (the delta):** every approved edit is saved as before/after with channel, section type and date → classified overnight (cut, wording/tone, structure, factual fix, emphasis) with a one-line plain-English lesson → used as (a) retrieved examples next time, (b) a **proposed profile rule after 3 repeats** of the same kind of edit — takes effect only when Siddarth accepts, (c) approved scripts gradually replacing profile samples. Factual edits require a source or "own analysis". Hook choices are recorded as preferences. The console tracks **% of each script changed** per section/episode/channel — it should fall across the 7-video bank.

## 19. Stage 3 — Spin-offs and YouTube metadata (Designed)

- **Derived from the approved script**, never the raw article: drafted on night 1, **regenerated after script approval**, timing-based items (chapters) finalized after the finalize pass.
- **All channels:** YouTube title options (3–5, reference-style techniques, no numbers, ≤100 chars, aim ~60); description (hook lines, link back, chapters, sources, auto-credits, sponsor + link, Siddarth Rao's "facts checked on" date, anonymised-case note); chapters (first at 0:00, ≥3, each ≥10 s); tags; sponsor-fit notes + draft bridge line.
- **DataDomine and Siddarth Rao only:** shorter blog rewrite (see §24); LinkedIn post (per-channel page, ~3,000 chars); X thread of **3–5 posts** (each ≤280 chars; first stands alone; last carries the link).
- Same rules everywhere: fact-lock, channel voice/spelling, banned phrases, anonymisation; edits feed the learning loop.
- **Publish checklist** adds: YouTube "includes paid promotion" for sponsored videos; altered/synthetic-content disclosure if a cloned voice is ever used in a final video.

## 20. Stage 4 — Stand-in voice (Designed)

- **Voice:** **Kokoro** (free, CPU-friendly, no cloning) as the fallback; **Chatterbox cloned voice** if the clone test passes.
- **Steps:** spoken-text cleanup (numbers, symbols, acronyms → spoken form; written text untouched for captions) → generate **sentence by sentence**, joined with silences for `[Beat]` / `[Long beat]`, speed tuned to the channel pace → **round-trip check** (speech recognition compares what was said with the script; mismatches regenerated, 2 retries then flag) → **forced alignment** for word-level timings (same tool later aligns the real narration).
- **Outputs:** `standin.wav`, `timings.json` (per word and sentence), per-sentence clips, check report; sentence IDs let the finalize pass swap in real narration sentence by sentence.
- **Runs on the channel's machine** as a heavy job (never alongside a model or render).
- **No learning pronunciation list:** pronunciation is fixed only in the real recording (revisit if the clone becomes Data Odyssey's final voice).

## 21. Stage 5 — Storyboard and template menu (Designed)

- **The model picks from a fixed template menu and describes content only; it never improvises code or style.** If nothing fits → flag **"template needed"** + placeholder; new templates are authored on the HP and reviewed once.
- **Passes:** group sentences into beats → assign a visual type from the menu + content description → automatic checks → outputs.
- **Checks:** coverage and readability — **min 2 s on screen; max 6 s without change (DataDomine, Data Odyssey); up to ~15 s for Siddarth Rao layered builds if a layer is added at least every sentence**; variety (no template several times in a row); feasibility (template exists; data/assets available or requested); channel rules (DO data-as-hero; DD provenance labels; SR generic unbranded imagery for anonymised cases); chart beats marked for 3-option previews.
- **Outputs:** `storyboard.yaml` (beats, timings, template, content), data request list, asset shopping list, re-draw jobs for article diagrams.
- **Morning:** reviewed rendered (placeholders where pending); change template via dropdown or edit description; edits feed the learning loop.
- **Template rules:** every template is **time-parametric** (accepts a duration, stretches, holds the last frame); **shared templates live in the engine**, skinned by each channel's theme; channel templates live in channel repos.

**Approved starting menu**

- **Shared (20):** `kinetic_text`, `thesis_card`, `big_number`, `bar_chart`, `bar_race`, `line_reveal` (incl. shaded gap), `proportional_area`, `comparison`, `table_build`, `timeline`, `process_flow`, `map_focus` (public-domain map data), `document_highlight`, `photo_frame`, `callout`, `source_card`, `chapter_card`, `sponsor_card`, `end_screen`, `placeholder_card`.
- **DataDomine (4):** `framework_grid`, `role_triptych`, `cost_accumulator`, `brand_intro_outro` (existing `datadomine_intro_outro_v3.py`).
- **Siddarth Rao (5):** `layered_architecture` (Google Cloud icons — terms to verify), `cause_chain`, `cost_gap`, `anonymised_label`, `code_panel`.
- **Data Odyssey (6):** `polar_area`, `dot_map`, `flow_map`, `historic_line_pie`, `table_to_chart`, `polaroid_frame`.
- **Build order:** Ep01's six first — `polar_area`, `proportional_area`, `line_reveal` (shaded gap), `photo_frame`/`polaroid_frame`, `placeholder_card`, `end_screen` — so one episode renders end to end; the rest as episodes need them.
- **Siddarth Rao screen recordings** of the Google Cloud console are an asset type (recorded by Siddarth on the Mac with ⌘⇧5; the shopping list specifies screens, clicks, length, script lines).

## 22. Stage 6 — Data and assets (Designed)

**6a Data:** data request list per chart beat (what it shows, columns + units, range, granularity, example rows, script lines, suggested typical sources — never numbers) → Siddarth uploads CSV/Excel with **source, licence, date retrieved** (required) → checks: shape, plausibility, and the **script-to-data consistency check** (every number the narration states must match the dataset) → cleaning only as a **proposed before/after preview Siddarth approves**, every change logged → stored as CSV in the episode folder (Excel converted, original kept).

**6b Assets:** shopping list entry (ID e.g. `ARCH-03`, type, what, why, placement, duration, minimum quality — images ≥1920 px wide, footage 1080p30 — search terms, suggested free sources, rights notes) → delivery by **dropping files in `factory/inbox/<episode>/` or uploading via the console**, named by ID for automatic matching, with source link, licence, credit line → checks: resolution, aspect, footage length/frame rate, auto-conversion to 1080p30; images ≤10 MB into Git, larger to the share + `media.yaml` → **licence gate: no licence information = no final render** (placeholder stays) → article photos registered at intake, licence confirmed once.

**Morning:** both lists as checklists with progress; missing items hold back only their own beats.

## 23. Production format (Decided)

- **Video:** 1920×1080 at **30 fps** — every template, render, screen recording, and the Resolve projects on the Mac.
- **Audio:** **48 kHz** (stand-in, narration recordings, music).

## 24. Blog, social accounts and websites (Decided)

- **Blog (DataDomine, Siddarth Rao):** a shorter rewrite, **~800–1,200 words**, derived from the approved script + article, published on the channel's own site with a **canonical link to the original article**. Prepared by the console as a **ready-to-upload page matching the site's article layout** (one example page per site to be supplied), placed in `factory/outbox/`.
- **Websites:** datadomine.com and raosiddharth.com are hosted on **Hostinger** (`hcdn`). **Publishing is manual for now** (Siddarth uploads). raosiddharth.com has no repo (edited on Hostinger). `DD-website` (a DataDomine working folder incl. the site's `Website/` folder, brand material, pitch deck) **stays in the personal account** for now; revisit if publishing is automated.
- **Social:** separate LinkedIn page and X account **per channel** for DataDomine and Siddarth Rao (all exist). Automated posting where free; **LinkedIn page fallback = console prepares the post + one-click copy**. Per-account tokens, posting scope only.
- **Data Odyssey:** YouTube only — no website, no socials; descriptions link to sources/datasets.
