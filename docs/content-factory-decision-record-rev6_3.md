# Content Factory: Decision Record, Rev 6.3 (addendum to Rev 6, 6.1 and 6.2)

**Date:** 2026-10-07 (first session in Claude Code, after the confirming run).
**Status:** records what the confirming run showed and what was decided after it. Rev 6.3 wins where it differs.

## 1. The confirming run

Run `20261006-131136-datadomine`, `factory start datadomine ep01 --from=ingest`: 235 of 235 pieces, about 13 h 40 min (expected 11 to 13). Model time: Ingest 5.0 h, Script about 3.3 h, Spin-offs 2.7 h, Storyboard 1.5 h; Visuals render 11 min; Assembly ProRes about 48 min. Rough cut 11:09, 155 captions, 70 clips, package 2.45 GB. Turbo is off permanently (the service is installed; the live setting reads 1).

## 2. Decisions (Siddarth, 2026-10-07)

- **Captions in Resolve (parked question): closed.** The first caption lands at about 00:00:04. The README step "Insert Selected Subtitles to Timeline Using Timecode" stands.
- **V-07: no change.** "Knightian", "error" and "cash" are fine as spoken.
- **Bug list section 9 (Kant's missing source, the MIT link, Figure 6's numbers, S01-04): not bugs.** They stay as flags. Kant gets an image of him and his book, added in Resolve.

## 3. Findings from the run

1. Two of four diagram figures fell back to the article's own image. Figure 5: the check rejected 1848, 1921 and 2024. Cause: the check allowed only numbers in the facts tagged on the figure's own sentences, so it rejected numbers the figure itself shows, which are the article's. Figure 1 also failed on labels over 36 characters and on wording not found in the figure or facts.
2. Seven beats became placeholder cards: the planner asked for a template the menu lacks (a bar chart with no numbers, a collage, an architecture picture, a document with no quotation). **Open: needs a menu decision.**
3. Script section 7 failed its checks three times: "we", and no `[NEXT EPISODE]` on the last sentence.
4. Blog parts 1 to 3 stayed 25 to 30 percent under their word budget after three attempts.
5. Em dashes in the generated `blog.html` come from the theme page `theme/cab-article.html` itself (a CSS comment, two `aria-label`s and the call-to-action line). The engine adds none. **Open: Siddarth decides whether to edit the theme page.**

## 4. Fixes built

| Finding | Change |
|---|---|
| 1 | `check_diagram` accepts a number the figure's own reading shows (the vocabulary check already did the same for words). A number from nowhere is still rejected. |
| 3 | If the model leaves `[NEXT EPISODE]` out of the ending's last sentence, Python adds it after the sentence's own end. A marker the model placed itself, mid-sentence, is left alone and goes back for a retry. "We" still goes back for a retry. |
| 4 | Blog part length is a flag, never a retry (the model reached the count in 3 of 6 parts, so a retry bought little). The page total is still flagged outside 800 to 1,200 words. |

## 5. Not tested

No model ran. Whether the diagram request now succeeds on Figures 1 and 5 is proven only by a run. Figure 1's length and wording failures are not addressed. Tests ran against the pilot data (`DataDomine` at `fd0845b`), because the confirming run replaced that data in `main`.

## 6. Still open

Placeholder beats (menu decision), the theme page's em dashes, Figure 1's label length, the second article (ask which), and the stand-in voice, which is expected until the real voice is chosen.

## 7. Placeholder beats become text cards (Siddarth, 2026-10-10: option a)

Finding 2 of section 3: 7 of 70 beats on ep01 were "TEMPLATE NEEDED" cards. The cause was that the planner asked for something the menu cannot draw, or a beat failed a content check.

Rule built: a beat that would have become a placeholder is shown as a **text card** (`text_card`) instead. The card shows the beat's own narration: the first sentence large, up to two more below it in a smaller grey type. Nothing is written for the screen, so every number on it is one the narrator says. The planner's request ("a bar chart of ...") is kept as `wanted` and still appears in the storyboard flags, so the reviewer sees what was asked for.

Details:
- Python-placed, never picked by the model; no model call. Only a beat with no narration at all stays a `placeholder_card`.
- A beat that is planned correctly but cannot be rendered in Visuals still falls back to `placeholder_card`, as before. That path is unchanged.
- The Storyboard flag "beats are placeholders: the plan needs another pass" now counts text cards and placeholders together (over 20 percent of the model's beats).
- The storyboard report and the Storyboard summary line show text cards separately from placeholders.

**Install note:** the engine does not need a menu entry for `text_card`. For the record, add this line under "Placed by the engine" in `DataDomine/templates/menu.yaml` after the confirming run on ep02 has finished (the HP pushes to `DataDomine` during a run, so it must not be edited before):
`text_card: {tool: manim, pick: python}     # the beat's own narration, when no template fits`

**Tested:** the card was drawn with real Manim in normal, single-line and worst-case (very long lines) forms and the frames were looked at; the Storyboard path is covered by `test_storyboard.py`; the full Visuals and Assembly test passes. **Not tested:** whether the card looks right in a real episode cut, and how often it is used on ep02 (the run will show).
