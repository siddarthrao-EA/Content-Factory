# Rules ledger

**Started:** 2026-10-12, at Siddarth's yes ("a general rules ledger, for whenever and wherever possible"). One place for every rule that came out of a review, so a subtle incoherence is caught once and never again. Decisions about the design stay in the decision records; this ledger holds the rules that decision-making throws up, with the example that caused each one.

## How it works

1. Siddarth comments on something (a script line, a clip, a title).
2. Claude restates it in plain words and says whether it is a one-off fix or a general rule.
3. A general rule gets an entry below: ID, the example, the rule in plain words, how it can be checked, where it applies, its status.
4. **Check type**, chosen by what can be done about a failure (CLAUDE.md: a check the model cannot satisfy wastes hours):
   - **Python**: a plain test the engine can run, with a fix or a flag. Preferred.
   - **Model yes or no**: one narrow question for the model, which flags and never retries.
   - **Human**: only Siddarth can judge it. Caught at the scene list approval and the first-clip review.
5. If Python can check it, the check is first tried on the trial material (as R-001 and R-002 were), and built into the engine only when the design is final.

**Status words:** *recorded* (written down, nothing built), *prototyped* (a Python check exists and was run on the trial, not in the engine), *built* (in the engine), *candidate* (proposed, waiting for Siddarth).

## Rules from reviews

### R-001 The unit follows the claim

- **Raised:** 2026-10-12, Siddarth, on scene 1 of the Architecture of Trust trial.
- **Example:** the title carried "66%. 46%. 9%." under the promise "why trust carries a price". The numbers were survey percentages, and a price is paid in money.
- **Rule:** the numbers shown with a claim must be in the unit the claim is about. A price, cost, bill, fine or budget is shown in money. A failure or a share of people is shown as a rate. A delay is shown as a duration.
- **Check:** Python. If the promise or title contains a price word (price, cost, pay, paid, bill, budget, fine), every number shown with it, other than a year, must be an amount of money.
- **Applies to:** the plan (title and promise), the script, the storyboard.
- **Status:** built (`factory/rules.py`, `r001_unit_follows_claim`; checked in the Scenes plan and the Metadata titles; the model gets the reason once, then it is flagged).

### R-002 A number is shown only once it has been said

- **Raised:** 2026-10-12, Siddarth, same example.
- **Example:** 66 and 46 were on screen in scene 1 and are first spoken in scene 2.
- **Rule:** a number on screen must already have been spoken in the same scene, by the end of the sentence the step belongs to. **Exempt:** axis ticks, source lines, and the intro card and the thumbnail, which sit outside the narration.
- **Check:** Python. Compare each step's numbers with the numbers in the narration so far. The storyboard prompt already says "only if the narrator says it in that beat or it is in the facts", but a plan-level item such as a title card bypasses it.
- **Applies to:** every card and step inside the narration.
- **Status:** built (`r002_unsaid_numbers`; Scenes hints, Storyboard beats and steps. A number not yet said is dropped from the screen by Python, never retried). Article figures keep their own numbers (they come from the docx via `figures.py`).

### R-003 A price is an absolute amount, not a percentage

- **Raised:** 2026-10-12, Siddarth ("when the title describes price, it shouldn't be in percentages but in absolute values, because that's how people pay").
- **Rule:** an amount of money is shown as an absolute figure with its currency sign and scale (for example $10 billion), never as a percentage of something, when it stands for a price or cost. A percentage may appear beside it as context, with its baseline.
- **Check:** Python. R-001's test covers the title and promise. Screen text outside the title is not yet covered.
- **Status:** built (`r003_price_as_percent`; Storyboard flag).

## Candidates (waiting for Siddarth)

### R-004 A screen that only repeats the sentence

- **Raised:** from the ep01 review and the trial. Siddarth agreed with the aim and asked for exceptions.
- **Proposed rule:** a step whose screen only restates the narration is allowed only when it is an anchor on purpose: a chapter or title card, a quote read aloud, a big number, the end card. Anywhere else it is flagged.
- **Check:** Python can flag a tone step in the Statement family whose text matches its sentence; whether the step is an anchor is marked in the scene list.
- **Status:** built as a flag only (`r004_restates`, threshold 0.8 of the screen words in the sentence); nothing is dropped or retried. Waiting for Siddarth to confirm. The trial's scene 1 now ends on an anchor of this kind (the promise in words).

## Already enforced in the engine (seeded from reading the code, 2026-10-12)

| ID | Rule | Where |
|---|---|---|
| E-01 | The title's numbers must be in the facts the plan uses. | `script/steps.py`, plan check |
| E-02 | A number goes on screen only if the narrator says it in that beat or it is in the facts. | `storyboard/prompts/beats.txt`, per-family checks |
| E-03 | A change needs a baseline and a period. | storyboard checks (Rev 7 R7-09) |
| E-04 | Dates month first; British spelling. | `textfix.py` |
| E-05 | No em dashes, no exclamation marks, no banned words or openers. | `script/common.py`, `voice.md` |
| E-06 | The promise sits inside the hook section, within 105 spoken words. | `script/steps.py` |
| E-07 | The sponsor slot falls at 40% to 55% of the words. | `script/steps.py`, plan check |
| E-08 | Nothing the viewer reads is smaller than 28 px. | `kit.py`, theme `min_px` |
| E-09 | A beat that cannot be drawn drops to Statement or Slot; never a placeholder card. | Rev 7 R7-10 |
| E-10 | When a check cannot be satisfied by the model, Python fixes or flags it; never a retry. | CLAUDE.md |

## Raised in review, not yet a rule

- **Text cards still 27% of the sentences** in the trial script (trial report, finding 2).
- **The three roles appear only in the closing questions** (trial report, finding 3).
- **A label that states a claim** ("Underlying technology: unchanged") drawn on a chart as if it were data: should it be a statement instead? Not yet ruled on.
