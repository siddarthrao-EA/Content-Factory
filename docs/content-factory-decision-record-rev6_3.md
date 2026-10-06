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
