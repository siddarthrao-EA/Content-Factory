# Content Factory: turning the story into pictures (findings, 2026-10-11, nothing decided, nothing built)

**Trigger.** Siddarth watched the ep02 rough cut made with the Rev 7 system. The look (colour, type, transitions) is right. The translation of a written story into visuals is not: the first two minutes mostly show the narrator's own sentences as text, there are no charts or comparisons of the figures in the story, and where the narration makes its critical point the screen shows the sentence before it.

## 1. What the first two minutes of ep02 actually contain

13 beats in 127 seconds, about 10 seconds each. For each: the narration, the hint the Script stage gave it, and what the screen showed.

| Time | Narration (shortened) | Script hint | Screen |
|---|---|---|---|
| 0 to 9 s | The Dutch authority fined the tax authority €2.75 million | "the fine" | Event card: the date |
| 9 to 22 s | ... wrongly accused up to 35,000 families | "35,000 families" | Number card: 35,000 |
| 22 to 31 s | This video establishes why harm prevention is a structural design problem | "central thesis" | Statement: the same sentence |
| 31 to 38 s | The crisis was a failure of structural design | "conceptual diagram" | Structure: two empty-looking boxes |
| 38 to 58 s | The cost was a collapse of political trust / the Dutch case / the Tessa case | "the Dutch government", "a union protest sign" | Three empty image slots |
| 58 to 68 s | A real underlying problem existed. Automating was not the mistake | "underlying problems" | Statement: the same sentences |
| 68 to 77 s | The case studies are not clean natural experiments | "complexity of cases" | Comparison panel holding the narrator's sentences as rows |
| 77 to 90 s | The mistake was not the automation. **The failure occurred because there was no structural point at which the harmful output had to stop** | "system flow without a stop point" | Statement: "The mistake was not the automation itself." (the critical sentence is not shown) |

## 2. Causes, in order of weight

1. **The Script writes one-line claims, and a label for each.** The "visual hint" is a topic ("architecture vs harm", "complexity of cases"), not a picture. Nothing in the pipeline ever decides what picture carries an idea. The Storyboard can only make a card per claim.
2. **One sentence, one beat.** Beats are 3 to 13 seconds. A chart or a diagram that builds needs 20 to 45 seconds and several narration sentences; the planner has no "scene" that spans them. The staged build (an element appears when its sentence is spoken) exists in the renderer, but is only used for the article's own figures.
3. **The critical sentence is lost on a fallback.** The planner did choose a process for the "no stop point" beat. Python then dropped it to Statement because it read list numbers as figures (fixed in round 2), and the Statement showed the first sentence of the beat, not the key one. This is a defect of mine, and the visible example in the review.
4. **Screen text copies the voice.** Comparison rows and statements carry full sentences. The screen should carry keywords, numbers and shapes; the voice carries the sentences.
5. **Numbers must already be in the facts.** So the story's own figures cannot be set against each other (a €2.75 million fine against 35,000 families is about €79 a family, a number nobody wrote). The rule protects accuracy and also forbids the most useful kind of comparison.
6. **The story is abstract.** The narration is commentary about the idea. The concrete case (who, what happened, in what order, with which numbers) is thin, so there is little for a picture to show.
7. **No imagery.** Nine beats are empty "add in Resolve" slots, because the system has no source of pictures.
8. **Icons are optional and rarely given.** Panels and nodes get an icon only when the planner's wording happens to match one of 51 concept words.

## 3. What the Clips project teaches (siddarthrao-EA/Clips, read 2026-10-11)

Clips does a different job (clips from a finished design page), and it does it well because of one thing the Factory lacks: **the structure is already in the source.** A figure on the page has boxes, arrows, people and numbers as data; Clips draws that data. It never guesses a picture from prose.

- **Claim, then proof, in one clip.** The statement plays, then shrinks and moves up while its supporting figure builds underneath (his reference clip: "The sentence this document exists to make true", then the quote, then the map building box by box). The visual is the argument, not a repeat of it.
- **Highlight the point.** A rule picks the phrase that matters ("structurally cannot scale") and puts it on a coloured block. The screen shows the critical phrase, not the whole sentence.
- **Same thing, same icon, same colour, every time.** A person or organisation has one icon and one colour across clips (the Chairman, the regulator). Recurring actors become a visual language.
- **Section clips.** A table, a statement and a figure play as one clip with one title, with chosen transitions between them.
- **Closed list of content types, designed one at a time, each watched as a real clip before it is settled.** The Factory's ten families follow the same idea, but they were judged on single frames, not watched as motion.
- **No invention.** Every word on screen is on the page.

## 4. Options (a menu, not a plan)

- **A. Scenes in the Storyboard (Python and prompt).** Group several sentences into a 20 to 45 second scene with one canvas that builds in stages: each sentence adds one element (a node, a bar, a row) and highlights the key phrase. Statement may not stand alone for more than a few seconds, and a fallback shows the key sentence. Keywords only on screen. Cheapest; improves the layout but not the story.
- **B. A visual treatment in the Script.** Before the narration is written, the Script stage plans each section as scenes: the claim, the picture that proves it (the data, the diagram, the comparison, as objects with ids), then writes the sentences that point at the picture, as Clips does with its structured page. This is where the story and the visuals are written together. More model time; the biggest gain.
- **C. Derived numbers.** Python computes a figure from two facts and shows the working ("€2.75 million ÷ 35,000 families = about €79 each"), marked as derived. Allows comparisons.
- **D. Dark theme for the video.** "Nero" exists on the approved colour board (`docs/design/colour-board-v0.png`); it is a change of colour roles, not of layout. Write-ups stay light.
- **E. Pictures.** Documents and headlines from the article's own sources, or free licensed images (for example Wikimedia Commons) fetched with their licence recorded; or leave the slots.
- **F. Concrete case first.** The Script plan requires each section to open with the concrete case (who, what, when, how much) before the idea.

## 5. Not known

How much of the weakness is the Script's writing and how much the Storyboard: only a rewrite of one section's treatment, drawn and watched, would show it. How the local model (gemma4:26b) copes with planning scenes with objects is untested.
