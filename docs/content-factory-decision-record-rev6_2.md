# Content Factory: Decision Record, Rev 6.2 (addendum to Rev 6 and Rev 6.1)

**Date:** 2026-10-06 (the build chat).
**Status:** records what was decided or chosen while building the fix round. Rev 6.2 wins over Rev 6.1 where they differ. Items marked **(Siddarth)** are his decisions; the rest are build choices he has been told about and can reverse.

## 1. Figure placement **(Siddarth, choice A)**

Finding: the article puts a figure at the end of the section before the one it illustrates. Figure 2 (Kant) sits in "The word doing the heavy lifting"; Figure 3 (the boundary) sits in the Mill section and is about Knight.

Rule built: Python considers the section the figure sits in and the next one, and picks the one whose facts and analysis share more words with the figure's own labels and caption. A tie goes to its own section. No model call. On the pilot: Figure 2 to Kant, Figure 3 to Knight, Figures 1, 5, 6 stay.

Then, within that part of the article: the longest run of consecutive script sentences tagged with its facts, trimmed to `figure_max_s` (60 s, in `menu.yaml`), keeping the stretch that shares most words with the figure. Under 8 s: the figure is left out and flagged.

## 2. Figures in the Storyboard (how §4.7 was built)

- Pieces: `menu`, `figures`, `diagram-N`, `beats-NN`, `checks`, `lists`, `report`, `save`.
- A diagram description has: title; 1 to 3 zones; boxes (at most 3 in a zone, 4 outside); at most 6 arrows; a boundary between two neighbouring zones with an optional gate; 2 to 8 stages, each tied to a sentence.
- Python repairs structure itself (unknown ids, too many parts, stages out of order, parts never shown). It sends back only: too little to draw, labels too long, wording not found in the figure or the facts (under 75% of a label's content words), numbers the facts do not give.
- After three attempts: `figure_frame`, the article's image with its caption. If the diagram cannot be drawn at render time: the same. Never a placeholder.
- **Chart figures** get no request of their own. The planner is told which sentences they belong to and to use `bar_chart` from the facts. A chart whose numbers the facts mostly do not state (Figure 4, the illustrative SHAP output) is left out and flagged.
- The figure beat covers every sentence Python gave it; the section planner does not see those sentences.

## 3. Ingest

- `links` runs **after** `consistency`, not before. It carries no article, so placing it before would make the model read the article twice.
- Claim ids are given out once all claims pieces are done, in article order. A claims piece that runs again replaces its own section.

## 4. Script

- Ids that do not exist are dropped and flagged in the plan. They no longer cause a retry.
- The plan's `title` is checked against the facts' numbers but is **not** rejected for matching the profile's example (a plan retry costs about ten minutes). The YouTube titles are (P-07).
- The last sentence must end with `[NEXT EPISODE]`, and the words before it must end in a full stop, question mark or colon.

## 5. Spin-offs

- P-04 is done by Python, not by a retry.
- P-07: at least two different number stacks across the titles.
- Blog budgets: paragraphs times 65 words (`blog_paragraph_words`); 13 to 17 paragraphs in all for the 800 to 1,200 range.
- "Main parts nothing touches" (P-11) means Ingest sections with at least 5 claims.

## 6. Voice

- `pronunciation.yaml` `accept` gained: night / Knight, affirm / a firm, right down / write down.
- Left for Siddarth's ear (V-07): "Knightian", "error", "cash".

## 7. Storyboard checks

- SB-05, "a quotation the article gives": the passage of a fact whose kind is `quotation`, or any text of 20 characters or more inside quotation marks in a linked fact's passage.
- Small numbers the narrator says as words ("three to six months") may be shown as digits.

## 8. Assembly

- Caption breaks: punctuation first, then before a joining word, never after a weak word ("the", "of") or a bare number; between equal choices, the more even split.
- README caption step: "Insert Selected Subtitles to Timeline Using Timecode". **Unconfirmed**; this is the parked caption question.

## 9. Working method from here

Siddarth has Claude Code. From the install onwards the work moves there: it works in the real repos on the Mac and reaches the HP over ssh. `CLAUDE.md` in each repo holds the working rules. Decisions still go into a decision record as they are made.

## 10. Still open

Unchanged from Rev 6.1 §4.10, plus: confirm the caption step in Resolve; V-07 by ear; the article items (bug list §9); the second article (ask which).
