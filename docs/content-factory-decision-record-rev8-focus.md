# Content Factory: Rev 8, the factory focuses on visuals (decided 2026-10-11)

Supersedes the scope of Rev 6 and Rev 7 where they differ. Rev 7 (look, components, families) stands unless a later record changes it.

## Decisions (Siddarth, 2026-10-11)

- **D26. The visuals tool comes first.** The factory is a tool that turns an article, a script and a narration into animated design and architecture visuals. Writing is not its job.
- **D27. The script is a separate, smaller, simpler solution.** It is to be tried on the Surface with Gemma 4 e4b, to see whether that machine and model can write it. It is not part of the factory's run. The existing Script, Spin-offs (blog, posts, titles) and Voice stages stay in the repository as separate commands and are not run with the visuals tool.
- **D28. Siddarth records the narration in his own voice and hands it in.** If he cannot or will not, the Surface can make it with Kokoro (it has already turned a whole PDF into an audiobook). The factory's own Voice stage is not needed for the main path.
- **D29. The factory's aim is extremely high quality, visually engaging content.** Quality over speed and over breadth: one thing done very well.
- **D30. The factory makes the parts Manim can do; Siddarth makes the rest in Resolve.** The published video uses stock images, stock video and his own treatment in Resolve. The factory supplies the design and architecture parts: diagrams, charts, comparisons, numbers, timelines, rankings, evidence call-outs, statement and figure sequences, and the chrome cards.

## What follows from them (proposed, not yet decided; to be settled one question at a time)

1. **Input.** The article (docx), the script (text), and the narration audio. The factory finds the time of every sentence by aligning the audio to the script with a free speech tool, in place of the timings the synthetic voice gave. Not yet tried on a real recording.
2. **Stages kept:** Ingest (the facts), alignment (new), Storyboard (redesigned as scene design), Visuals, Assembly (captions, timeline, Resolve package).
3. **Coverage changes.** Today every spoken sentence gets a visual. With stock footage coming from Siddarth, the factory should draw only where a drawing adds something, and leave marked gaps for his footage. The "empty image slot" family and the Statement-for-everything fallback stop making sense.
4. **Clips as overlays or as full screens.** Some parts need the whole screen (a diagram); some are better as transparent overlays on his footage (a number, a call-out). Today each clip is drawn on the base colour. The lossless transparent master already exists for every clip.
5. **Scene design** replaces one-card-per-sentence: a scene spans several sentences and builds one canvas in stages, one element per sentence, with the key phrase highlighted and keywords on screen, not sentences (findings in `content-factory-rev8-story-to-visual-findings.md`).
6. **Dark theme** for the video is open (Nero, `docs/design/colour-board-v0.png`).
