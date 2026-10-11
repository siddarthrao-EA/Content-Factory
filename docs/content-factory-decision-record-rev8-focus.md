# Content Factory: Rev 8, the factory focuses on visuals (decided 2026-10-11)

Supersedes the scope of Rev 6 and Rev 7 where they differ. Rev 7 (look, components, families) stands unless a later record changes it.

## Decisions (Siddarth, 2026-10-11)

- **D26. The visuals tool comes first.** The factory is a tool that turns an article, a script and a narration into animated design and architecture visuals. Writing is not its job.
- **D27. The script is a separate, smaller, simpler solution.** It is to be tried on the Surface with Gemma 4 e4b, to see whether that machine and model can write it. It is not part of the factory's run. The existing Script, Spin-offs (blog, posts, titles) and Voice stages stay in the repository as separate commands and are not run with the visuals tool.
- **D28. Siddarth records the narration in his own voice and hands it in.** If he cannot or will not, the Surface can make it with Kokoro (it has already turned a whole PDF into an audiobook). The factory's own Voice stage is not needed for the main path.
- **D29. The factory's aim is extremely high quality, visually engaging content.** Quality over speed and over breadth: one thing done very well.
- **D30 (corrected the same day).** My first wording was "the factory makes only the parts Manim can do; Siddarth makes the rest in Resolve". Siddarth rejected it: that means more manual work. **The factory does as much of the video as it possibly can, at a very high quality; if that means doing more than Manim cards, it does more.** Stock images and stock video in the published video are still his treatment in Resolve for now, but the aim is to take work off him, not to hand it back. What the factory should draw beyond today's families is open.
- **D31. The script, and perhaps the storyboard, move to a separate application.** Siddarth is starting a new conversation to spin that off. This factory then does only the video. Whether the storyboard (the plan of what is on screen, scene by scene) belongs to the new application or stays here is **open**; it decides what the hand-over file between the two is (a script and a recording, or a script with a storyboard).

## What follows from them (proposed, not yet decided; to be settled one question at a time)

1. **Input.** The article (docx), the script (text), and the narration audio. The factory finds the time of every sentence by aligning the audio to the script with a free speech tool, in place of the timings the synthetic voice gave. Not yet tried on a real recording.
2. **Stages kept:** Ingest (the facts), alignment (new), Storyboard (redesigned as scene design), Visuals, Assembly (captions, timeline, Resolve package).
3. **Coverage.** Under the corrected D30 the factory should cover as much as it can, not leave gaps for Siddarth. The Statement-for-everything fallback is still wrong (it repeats the voice); what fills those stretches instead is open.
4. **Clips as overlays or as full screens.** Some parts need the whole screen (a diagram); some are better as transparent overlays on his footage (a number, a call-out). Today each clip is drawn on the base colour. The lossless transparent master already exists for every clip.
5. **Scene design** replaces one-card-per-sentence: a scene spans several sentences and builds one canvas in stages, one element per sentence, with the key phrase highlighted and keywords on screen, not sentences (findings in `content-factory-rev8-story-to-visual-findings.md`).
6. **Dark theme** for the video is open (Nero, `docs/design/colour-board-v0.png`).
