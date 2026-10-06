# Content Factory: fix round, change list and delivery notes

**Built:** 2026-10-06, on top of `Content-Factory` `d02e17d` and `DataDomine` `acabfee`.
**Read with:** Rev 6, Rev 6.1 (what was agreed), Rev 6.2 (choices made while building).

## 1. Install (once, in this order)

No run may be active when pulling.

1. **Mac, Terminal:** `cd ~/repos && unzip -o content-factory-fix-round.zip`
2. **Mac, Terminal:** `cd ~/repos/Content-Factory && git status --short` and the same in `~/repos/DataDomine`. Expect only the files listed in section 5.
3. **Mac, Terminal:** commit and push both repos.
4. **Mac, Terminal:** `ssh hp 'cd ~/repos/Content-Factory && git pull && cd ~/repos/DataDomine && git pull'`
5. **HP, turbo service (asks for your password):**
   `ssh -t hp 'sudo cp ~/repos/Content-Factory/setup/hp/no-turbo.service /etc/systemd/system/ && sudo systemctl daemon-reload && sudo systemctl enable --now no-turbo && cat /sys/devices/system/cpu/intel_pstate/no_turbo'`
   It must print `1`.
6. **HP, remove the dropped adapter:** `ssh hp '~/.venvs/factory/bin/pip uninstall -y otio-fcpx-xml-adapter'`

Then the confirming run, from the Mac: `factory start datadomine ep01 --from=ingest`
(add `--url=<the essay's address>` if it has changed; ep01 already has one in `metadata.yaml`).
Expect 11 to 13 hours. That figure is unproven until measured.

## 2. What changed, by ID

### Cross-stage
| ID | Change | Where |
|---|---|---|
| X-01 | Before any check, every id is filed in the right list by its letter; repeats and non-ids are dropped. Ids that do not exist are dropped and flagged, never sent back. | `textfix.py`; the three `call` helpers; Storyboard `_call` |
| X-02, X-03 | Python corrects American date order and the fixed spelling list itself. The checks stay as a safety net and now use the same function. | `textfix.british` |
| X-04 | 38 lines of engine text no longer use an em dash. Four places that handle the article's own text keep the character on purpose. | 16 files, `bin/factory` |
| X-05 | " — " in source entries becomes ", " in the blog references, the YouTube description and the source cards. | `blog.py`, `meta.py`, Storyboard |
| X-08 | The run reads the turbo setting at its start, logs it and shows it in `factory status` if turbo is on. It does not stop. A systemd unit keeps turbo off. | `runner/health.py`, `runner/core.py`, `setup/hp/no-turbo.service` |
| P-14 | `--url=` on `factory start`, for a new article and for `epNN --from=`. The Mac command now passes every option. | `cli.py`, `intake/episode.py`, `bin/factory` |

### Ingest
| ID | Change |
|---|---|
| I-01 | Claims prompt: a fact is a checkable claim a source could back; restating, explaining or generalising is analysis; when in doubt, analysis. |
| I-02 | Analysis may rest on analysis. The number trace follows the chain down to the facts. |
| I-03 | New status "sourced (section)" when the whole section cites exactly one source. With several, the report lists the paragraphs that need a marker. |
| I-04 | The model writes the first and last words of each passage; Python cuts the passage from the article in the article's own characters. |
| I-05 | The known-facts list is gone. New piece `links` adds links across sections; Python keeps only ids that exist. |
| I-06 | No cause-and-effect check on attributions. |
| I-07 | A doubt that Python's arithmetic has settled is listed as "Python checked: matches", not flagged. |
| I-08 | Numbers after Article, Chapter, Section, Annex are not treated as figures. |
| I-09 | Numbers in a figure's labels are compared with the facts; one flag per figure. Each figure also records the article section it sits in. |

### Script
| ID | Change |
|---|---|
| S-01 | Python removes square-bracket notes (and id marks) from sentence text, in sections and in editor edits. The editor prompt states its answer format exactly. |
| S-02 | A section made for the sponsor slot is removed and its position kept. Minimum budget 40 words per section. |
| S-03 | The ending may use the chosen hook's facts. |
| S-04 | A hint that names a number outside the sentence and its facts is cleared and flagged. |
| S-05 | The name check accepts "MIT's", "Kantian", "Knightian". |
| S-06 | Each role question must end in a question mark. |
| S-08, S-09, S-12, S-13 | Prompt wording: ruled-out explanations as strong as the facts and no stronger; the hook is an action by a named actor on a date and reaches the writer as a sentence (`opening`); the ending reframes, and the last sentence is complete with `[NEXT EPISODE]` standing alone after it (checked). Order of ideas follows the article unless `order_reason` says why (flagged, not retried). |
| S-10 | The plan carries `title` (screen) and `promise` (a plain spoken sentence). They may not be the same text. |
| S-11 | The hint is `kind`, `show` (one of eight) and `what`. |
| S-14 | Budgets are given as words and as a sentence count. |
| S-15 | Each section has a `chapter` name for viewers. |
| V-01 | Every length in the Script is counted in spoken words. |

### Spin-offs
| ID | Change |
|---|---|
| P-01 | Python removes id marks from posts, blog and titles and adds them to the tags. |
| P-02 | The finding callout must rest on a sourced fact; otherwise it is left off the page and flagged. |
| P-03 | Blog plan: one line of argument, at most 6 facts and 4 analysis items per section (cut by Python), budgets as paragraphs, target about 1,000 words. |
| P-04 | Python shapes paragraphs to 2 to 4 sentences (splits long ones, joins single sentences). |
| P-05 | A part that never says "you" is flagged. |
| P-07 | A title equal to the profile's example is rejected; so is a set of titles that all use the same numbers. |
| P-08 | Chapters use the viewer-facing names and skip sections with nothing said. |
| P-09 | Blocked link checks are one grouped line: "open each by hand once". |
| P-10 | Video posts get the script's closing and may use the ending's facts and analysis. |
| P-11 | Among equally rated ideas, the one from a part of the article not yet covered wins. The report lists main parts nothing touches. |
| P-12, P-13 | Python corrects "a"/"an" and writes "95%" in blog, posts and titles. |
| P-15 | LinkedIn takes only ideas that rest on a fact and an analysis item. |

### Voice
| ID | Change |
|---|---|
| V-01 | Pace is counted in spoken words. |
| V-02, V-03 | The comparison reads "€500m" as 500 million euros and turns every figure into words on both sides. |
| V-04 | Spelling variants are handled by the engine; same-sounding pairs from the pilot are in `pronunciation.yaml` (`accept`). |
| V-06 | One `speak` piece for the whole narration. Each sentence is its own file with a stamp; a resume skips finished ones. Pieces: `spoken`, `speak`, `listen`, `join`, `report`, `save`. |

### Storyboard
| ID | Change |
|---|---|
| SB-01 | New template `event_card`. A one-item `timeline` is told to use it. |
| SB-02 | List numbering and ordinals ("Component 1") are not figures. |
| SB-03 | A number is fine on screen if the narrator says it in that beat (digits or small number words) or it is in the beat's facts. |
| SB-04 | Up to 25% over the hold time passes silently; beyond that is a flag. Neither costs a retry. |
| SB-05 | `quote_card` and `document_highlight` may show only a quotation the article gives, word for word. The planner is shown those quotations. |
| SB-06, SB-07 | Prompt and menu wording; the report shows each template's share. |
| SB-08 | Chart, ledger and timeline items need a number or date; bars share one unit. |
| SB-09 | New pieces `figures` (Python) and `diagram-N` (one model request per diagram figure). See Rev 6.2. |
| VZ-05 | `role_triptych` only for the three roles. |
| VZ-01 | At most 7 sources per source card; the storyboard makes as many cards as needed. |

### Visuals
| ID | Change |
|---|---|
| New templates | `event_card`, `figure_diagram`, `figure_frame` (23 templates in all). |
| VZ-02 | `architecture_evolve` with 2 or 3 stages: larger type, centred in the box. |
| VZ-04 | `bar_chart` and `cost_accumulator` refuse fewer than two real numbers; the beat becomes a placeholder. |
| VZ-06 | The tag is 30 px, set by `provenance_tag_px` in `theme.yaml`. |
| VZ-08 | `photo_frame` is `pick: off` in the menu. |
| Menu | Every `tool:` reads `manim`. |

### Assembly
| ID | Change |
|---|---|
| AS-02 | Captions break at phrase boundaries and are timed from the word timings in `voice.json`. |
| AS-06 | No `timeline.fcpxml`. A leftover one in the package folder is removed. |
| AS-07 | `README.txt` is the procedure that worked, including project settings first. |
| Clean-up | `assembly_report.md` prints the copy, the proof and the clean-up command (package and assembly folders). |

## 3. What was tested, and how

| Test | What it proves |
|---|---|
| `test_textfix.py` | The shared fixes. |
| `test_engine.py` | `--url`, the turbo check, no em dashes left. The Mac command was run in zsh with a stand-in for ssh: options arrive, quoted. |
| `test_ingest.py` | The Python parts on the pilot article. The new checks were also run over the pilot's 99 real facts: unsourced 56 to 35, 21 "sourced (section)", Figure 6's 80.3 and 72 flagged. |
| `test_script.py`, `test_spinoffs.py`, `test_storyboard.py` | A scripted stand-in for the model repeats the pilot's own mistakes (ids in the wrong list, "[visual: ...]", "(F005)" in posts, A009 as the finding, a one-item timeline, "1. 2. 3.", "98% confidence"). Each is now repaired by Python or sent back with a message the model can act on. |
| `test_voice.py` | The pilot's flagged sentences compare as equal. The stage runs end to end with a stand-in voice and recogniser, including a resume. |
| `test_visuals_assembly.py` | Real Manim, FFmpeg, ProRes and OpenTimelineIO on a short timeline: new templates, both fallbacks, exact clip lengths, captions, the package. All 24 gallery samples were drawn and the new and changed ones looked at. |

Run them: `bash tests/run_all.sh` (add `--all` for the last one; it takes several minutes).
The Voice test needs `numpy` and `soundfile` in the Python that runs it.

## 4. What was NOT tested (the confirming run proves these)

- **Every prompt.** No model runs in the chat. I-01, I-04, I-05, S-08 to S-15, P-03, P-05, P-07, P-10, SB-06, SB-07 and the diagram request are wording changes whose effect is unknown until the run.
- **The diagram request (§4.7).** The template and the fallback are proven; whether gemma4:26b writes a usable description is not.
- **Kokoro and faster-whisper.** The one-process worker was tested with stand-ins only.
- **Resolve.** The README's caption step ("Insert Selected Subtitles to Timeline Using Timecode") is from Resolve's menus as I know them; it was not tried. This is the parked caption question: please confirm the wording and that the first caption lands at about 00:00:04.
- **Timings.** All run-time expectations.
- **The systemd unit** was not installed anywhere.

## 5. Files in the zip

`Content-Factory`: everything under `factory/` that `git status` shows as changed, plus new: `factory/textfix.py`, `factory/stages/ingest/prompts/links.txt`, `factory/stages/storyboard/figures.py`, `factory/stages/storyboard/prompts/diagram.txt`, `setup/hp/no-turbo.service`, `tests/`, `docs/`, `CLAUDE.md`. Changed: `bin/factory`.

`DataDomine`: `channel.yaml` (comments only), `profile/pronunciation.yaml`, `templates/menu.yaml`, `theme/theme.yaml`, new `CLAUDE.md`.
