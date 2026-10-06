# Content Factory: Session Handoff (2026-10-06, fix round built, not yet installed)

This handoff replaces `session-handoff-2026-10-06.md`. It is written for Claude Code working in `~/repos` on the Mac.

**Read first, in this order (all in `Content-Factory/docs/`):**

1. `content-factory-decision-record-rev6.md`: what the factory is and how it is built.
2. `content-factory-decision-record-rev6_1.md`: every decision of the fix round.
3. `content-factory-decision-record-rev6_2.md`: choices made while building it.
4. `fix-round-change-list.md`: what changed by ID, what was tested, what was not, and the install steps.
5. `content-factory-bug-list-2026-10-05.md`: the evidence behind each ID.

## Where we are

- Task A (Resolve import) and Task B (fix list) are done.
- **Task C is built and delivered as one zip.** Nothing is installed yet. The next step is the install in `fix-round-change-list.md` section 1, then one full run: `factory start datadomine ep01 --from=ingest`.
- The run uses the article as it is. The article items (bug list §9) will show up again as flags; that is expected.

## Next tasks, in order

1. **Install** (change list §1). One step at a time, wait for Siddarth's real output. Confirm no run is active first: `factory status`.
2. **Start the confirming run.** Expect 11 to 13 hours, unproven. Never pull on the HP while it runs: prompts are read from disk at every model call.
3. **Read the run.** Logs: `hp:factory/logs/<RUN_ID>.log`. For each stage compare against the bug list: attempts per piece (the pilot lost 5 to 6 hours to retries that could never pass), flags, placeholders (16 of 84 on the pilot), time per stage. Record measured times.
4. **Judge the prompts.** These were never run against the model: the claims prompt (are explanations now analysis?), quote cutting (how many "quote not found"?), `links`, the plan (hook is an event, title and promise differ, chapter names, no sponsor section), the editor (no notes in text), the blog (about 1,000 words, one argument, "you"), titles, and above all the `diagram-N` requests (did any pass, or did all fall back to the framed figure?).
5. **After the run:** copy the package, prove the copies identical, clean up the HP. The exact commands are printed in the episode's `assembly_report.md`.
6. **In Resolve:** import per the package `README.txt`. Confirm the caption step (below).
7. Then Task D: the second article. Ask which.

## Parked, bring back at the right time

- **Captions in Resolve.** The README says: File > Import > Subtitle, then right-click `captions.srt` in the Media Pool and choose "Insert Selected Subtitles to Timeline Using Timecode". Not tried. Check that the first caption starts at about 00:00:04 and nothing shows at 00:00:02. If the menu wording differs, correct `README` in `factory/stages/assembly/steps.py`.
- **V-07, by ear on the new narration:** "Knightian", "error", "cash". Respellings go under `say:` in `DataDomine/profile/pronunciation.yaml`.
- A hard share limit per template (SB-07) only if the run still leans on one template; the report now shows shares.
- S-16 (hook switch), overlay clips for the tag, image intake and the licence gate, real document captures, AS-05, the HP leftovers, the clone test.

## Things that are easy to get wrong

- `factory` is the Mac command; it hands the run to the HP. On the HP the engine is `~/.venvs/factory`; voice is `~/voice-env`; visuals is `~/visuals-env`. Never `~/pipeline-env`.
- Tests: `bash tests/run_all.sh` from `Content-Factory`. They copy the pilot episode to a temp folder and never touch the real repos or `~/factory`. The drawing test needs Manim, so run that one on the HP (the command is at the top of the file).
- `pick: off` in `menu.yaml` is read by YAML as `false`; the loader handles both.
- The Voice stage's pieces changed (`speak` replaces `voice-NN`). A run started before the install cannot be resumed after it; start a new one.
- A change to `kit.py`, `templates.py` or `worker.py` makes every clip draw again (by design).
- The sandbox that built this had no model, no Kokoro and no Resolve. Anything touching those is unproven.

## State of the machines (as last known)

- **HP:** no run active. Turbo off but temporary until the service is installed. ep01 media: `assembly`, `visuals`, `voice`.
- **Mac:** ep01 package at `/Users/raakshus./Movies/Factory/dd-ep01/`. Loose files `~/repos/for-chat` and `~/repos/factory-code.txt` can be deleted.
- **Commits before this zip:** `Content-Factory` `d02e17d`; `DataDomine` `acabfee`.

## Lessons from the build chat

1. A long build in a chat runs out of room twice. Work in the repo (Claude Code) where the state is on disk.
2. I miscounted in my own tests four times. When a test fails, check the test's expectation before the code.
3. The article's layout held a surprise (figures sit before their section). Look at the data before trusting a rule that was agreed without it.
