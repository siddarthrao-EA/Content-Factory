const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle,
  HeadingLevel, AlignmentType, PageOrientation, Footer, PageNumber, PageBreak, LevelFormat,
} = require("docx");

const D = JSON.parse(fs.readFileSync(__dirname + "/data.json", "utf8"));
const clock = (x) => `${Math.floor(x / 60)}:${String(Math.floor(x % 60)).padStart(2, "0")}`;
const secs = (x) => `${Math.round(x)} s`;

// ---------- shared pieces ----------
const GREY = "6B6F76", LINE = "C9CCD1", HEAD_FILL = "ECEEF1", AMBER = "FFF1D6", RED = "B00020";
const border = { style: BorderStyle.SINGLE, size: 4, color: LINE };
const borders = { top: border, bottom: border, left: border, right: border };
const styles = {
  default: { document: { run: { font: "Calibri", size: 22 } } },
  paragraphStyles: [
    { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
      run: { size: 34, bold: true, font: "Calibri", color: "111113" }, paragraph: { spacing: { before: 320, after: 140 }, outlineLevel: 0 } },
    { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
      run: { size: 28, bold: true, font: "Calibri", color: "111113" }, paragraph: { spacing: { before: 300, after: 100 }, outlineLevel: 1 } },
    { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
      run: { size: 24, bold: true, font: "Calibri", color: "333639" }, paragraph: { spacing: { before: 200, after: 80 }, outlineLevel: 2 } },
  ],
};
const numbering = { config: [{ reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
  style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] }] };

function runs(text, o = {}) {
  return [new TextRun({ text, ...o })];
}
function para(text, o = {}) {
  const { after = 100, before = 0, align, ...rest } = o;
  return new Paragraph({ spacing: { after, before }, alignment: align, children: Array.isArray(text) ? text : runs(text, rest) });
}
function bullet(text) {
  return new Paragraph({ numbering: { reference: "bul", level: 0 }, spacing: { after: 60 }, children: Array.isArray(text) ? text : runs(text) });
}
function cell(content, width, o = {}) {
  const kids = (Array.isArray(content) ? content : [content]).map((c) => (typeof c === "string" ? para(c, { after: 40, size: o.size || 20, color: o.color, bold: o.bold }) : c));
  return new TableCell({
    borders, width: { size: width, type: WidthType.DXA }, columnSpan: o.span,
    shading: o.fill ? { fill: o.fill, type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 60, bottom: 60, left: 100, right: 100 }, children: kids,
  });
}
function table(widths, header, rows, o = {}) {
  const total = widths.reduce((a, b) => a + b, 0);
  const head = new TableRow({ tableHeader: true, cantSplit: true, children: header.map((h, i) => cell(h, widths[i], { fill: HEAD_FILL, bold: true })) });
  return new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: widths, rows: [head, ...rows] });
}
function footer(label) {
  return new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [
    new TextRun({ text: `${label}   |   page `, size: 16, color: GREY }), new TextRun({ children: [PageNumber.CURRENT], size: 16, color: GREY })] })] });
}
const scenes = D.scenes;
const beatLabel = { hook: "hook", promise: "promise", role_question: "role question", next_episode: "next episode" };
const sponsorAfter = D.meta.sponsor_after;
const pageA4 = { size: { width: 11906, height: 16838 }, margin: { top: 1000, bottom: 1000, left: 1000, right: 1000 } };

// =====================================================================================
// DOCUMENT 1: the script
// =====================================================================================
function scriptDoc() {
  const W = [1100, 5800, 3006]; // ID, narration, your notes (sum 9906)
  const kids = [];
  kids.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: runs("The Architecture of Trust: script") }));
  kids.push(para("Trial draft 1 for review. dd-ep03, 2026-10-12. Written by hand to the voice profile; the factory's own checks found 0 problems. Nothing here has been spoken or drawn.", { color: GREY, after: 160 }));

  const glance = [
    ["Title on screen", D.meta.title],
    ["Promise (spoken)", D.meta.promise],
    ["Thesis", D.meta.thesis],
    ["Length", `${D.meta.words.toLocaleString("en-GB")} spoken words, about ${D.meta.minutes} minutes at 140 words per minute, sponsor slot extra. About 30% of the essay's 5,413 body words.`],
    ["Sponsor slot", `After scene ${sponsorAfter}, at 42% of the words (the window is 40% to 55%).`],
    ["Structure", "12 scenes, mostly one for each heading of the essay. The opening gives scenes 1 and 2, the close of the Boeing section gives scene 9, and the architecture section gives scenes 10 and 11."],
  ];
  kids.push(new Table({ width: { size: 9906, type: WidthType.DXA }, columnWidths: [2200, 7706], rows: glance.map(([a, b]) =>
    new TableRow({ cantSplit: true, children: [cell(a, 2200, { fill: HEAD_FILL, bold: true }), cell(b, 7706)] })) }));

  kids.push(new Paragraph({ heading: HeadingLevel.HEADING_3, children: runs("How to read this") }));
  kids.push(bullet("Every sentence has an ID (S07-04: scene 7, sentence 4). Use it when you comment. The same IDs run through the scene breakdown document."));
  kids.push(bullet("The right-hand column is empty on purpose, for your notes. You can also use Word comments."));
  kids.push(bullet("Times are on a guide track at 140 words per minute and will move with your own narration."));
  kids.push(bullet("The facts each sentence rests on, and what appears on screen, are in the scene breakdown, not here."));
  kids.push(bullet("The reading copy at the end is the narration alone, scene by scene, for reading aloud."));

  kids.push(new Paragraph({ heading: HeadingLevel.HEADING_3, children: runs("The opening you approved (scene 1)") }));
  kids.push(para(scenes[0].sentences.map((s) => s.text).join(" "), { italics: true, after: 120 }));
  kids.push(new Paragraph({ children: [new PageBreak()] }));

  for (const sc of scenes) {
    kids.push(new Paragraph({ heading: HeadingLevel.HEADING_2, keepNext: true, children: runs(`Scene ${sc.n}: ${sc.name}`) }));
    kids.push(para(`YouTube chapter name: ${sc.chapter}   |   ${sc.words} words   |   ${clock(sc.start)} to ${clock(sc.end)} on the guide track (${secs(sc.dur)})`, { color: GREY, size: 19, after: 40, keepNext: true }));
    kids.push(para(sc.purpose, { italics: true, size: 20, after: 100, keepNext: true }));
    const rows = sc.sentences.map((s) => {
      const lab = beatLabel[s.beat];
      const idCell = [new Paragraph({ spacing: { after: 20 }, children: runs(s.id, { size: 18, bold: true, color: "333639" }) })];
      if (lab) idCell.push(new Paragraph({ spacing: { after: 20 }, children: runs(lab, { size: 16, italics: true, color: RED }) }));
      return new TableRow({ cantSplit: true, children: [
        cell(idCell, W[0]),
        cell(new Paragraph({ spacing: { after: 40 }, children: runs(s.text, { size: 23 }) }), W[1]),
        cell(new Paragraph({ children: [] }), W[2]),
      ] });
    });
    kids.push(table(W, ["ID", "Narration", "Your notes"], rows));
    if (sc.n === sponsorAfter) {
      kids.push(new Paragraph({ spacing: { before: 200, after: 120 }, shading: { fill: AMBER, type: ShadingType.CLEAR, color: "auto" },
        alignment: AlignmentType.CENTER, children: runs("[SPONSOR SLOT]  60 seconds, not counted in the word budget", { bold: true, size: 20 }) }));
    }
  }

  kids.push(new Paragraph({ children: [new PageBreak()] }));
  kids.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: runs("Reading copy") }));
  kids.push(para("The narration alone, scene by scene, with no IDs. For reading aloud.", { color: GREY, after: 140 }));
  for (const sc of scenes) {
    kids.push(new Paragraph({ heading: HeadingLevel.HEADING_3, keepNext: true, children: runs(`${sc.n}. ${sc.name}`) }));
    kids.push(para(sc.sentences.map((s) => s.text).join(" "), { size: 23, after: 140 }));
    if (sc.n === sponsorAfter) kids.push(para("[SPONSOR SLOT]", { bold: true, color: GREY, after: 140 }));
  }
  return new Document({ styles, numbering, sections: [{ properties: { page: pageA4 }, footers: { default: footer("The Architecture of Trust: script, trial draft 1") }, children: kids }] });
}

// =====================================================================================
// DOCUMENT 2: the scene breakdown
// =====================================================================================
const essay = {
  1: { sec: "Opening (495 words), and the Cruise section (499): the event is moved to the front", fig: "Fig 6 (the first two points)", kept: "The Cruise event, the AAA fall from 15 to 9, the industry's own statements, the promise.", cut: "The KPMG survey (moved to scene 2), the series set-up paragraphs, the walk-through of the essay's own plan." },
  2: { sec: "Opening (495 words)", fig: "Fig 1", kept: "The KPMG and University of Melbourne survey, 66 and 46 percent, the 20-point gap.", cut: "The AAA story (moved to scene 1) and the series set-up." },
  3: { sec: "Where trust starts: an accepted vulnerability (622 words)", fig: "Fig 2, Fig 3", kept: "Baier's 1986 paper and definition, the vending machine and the doctor, Holton's test, where the goodwill question lands.", cut: "Baier's third point (people are not self-sufficient), the McKnight et al. detail beyond one clause." },
  4: { sec: "From persons to systems: Luhmann's shift (494 words)", fig: "Fig 4 (and the AAA dip from Fig 6)", kept: "Luhmann 1968, personal against system trust, the bank, the robotaxi, the chain to non-adoption, the link back to Cruise.", cut: "The point that nobody using a robotaxi has met its engineers, and the fuller description of complexity reduction." },
  5: { sec: "The economic theory: trust as a priced input (640 words)", fig: "Fig 5", kept: "Arrow (1972, 1974), Williamson (1993), Knack and Keefer (1997, 29 economies), Fukuyama (1995), the single verdict.", cut: "Arrow's point that trust cannot simply be bought, the group-membership finding and Putnam, Fukuyama's family-firm detail." },
  6: { sec: "Extending the argument to autonomous systems (614 words)", fig: "Fig 6", kept: "The link to part 1 (judgement and action), vulnerability and verification, KPMG 66 and 56 percent, the AAA shared-resource idea.", cut: "The word 'externality', the fuller account of Kantian transfer, the repeated robotaxi argument." },
  7: { sec: "Cruise, 2023 (499 words)", fig: "Fig 7", kept: "Day one (ability failure), day two (integrity failure), the 7 seconds, more than 100 employees, the consequences to the end of 2024.", cut: "The wording of the Quinn Emanuel report on culture, the $500,000 and $112,500 fines, the Forbes quotation, the stakeholder paragraph (it moves to scene 9)." },
  8: { sec: "Boeing, 2018 to 2019 (693 words)", fig: "Fig 8", kept: "MCAS and the single sensor, both crashes, the manuals, the Senate finding, $2.7 billion against $20 billion, the market value.", cut: "The test pilot's criminal charge, the coaching of test pilots, the 9/11 stock comparison, the $53 billion estimate in the narration (it stays on screen)." },
  9: { sec: "The paragraph that sets the two failures side by side, and the stakeholder grid (inside the Boeing section)", fig: "Fig 9, Fig 10", kept: "The same pattern in both cases, who paid, the recoverable-against-existential split.", cut: "Most of the row-by-row detail of Figure 9." },
  10: { sec: "The architecture of trust (859 words)", fig: "Fig 11 (the hero), Fig 10", kept: "Mayer, Davis and Schoorman 1995, the three definitions, the three layers, Article 14, where each case lacked the third layer, policy against architecture.", cut: "Mayer et al.'s fuller case for independence beyond one clause, and the strategic-implication paragraph apart from the policy-against-architecture line." },
  11: { sec: "The end of the architecture section: the procurement questions (inside the 859 words)", fig: "Fig 12", kept: "The three requests, 'show an artefact, not an intention'.", cut: "The sentence that maps each question back to its layer." },
  12: { sec: "A caveat, and the actual thesis (380 words), and the author's note (117 words)", fig: "Fig 6, Fig 11 (the hero completes), Fig 1", kept: "The limits of the evidence, the narrower claim, trust as a load-bearing input, the bookend to scene 1, the role questions, the next episode.", cut: "Arrow's point about buying trust back, Baier's asymmetry argument, the author's note and the subscribe line." },
};
const act = { 1: "Act 1: hook and promise", 2: "Act 1: hook and promise", 3: "Act 2: theory", 4: "Act 2: theory", 5: "Act 2: theory", 6: "Act 2: theory", 7: "Act 3: the two failures", 8: "Act 3: the two failures", 9: "Act 3: the two failures", 10: "Act 4: the architecture", 11: "Act 4: the architecture", 12: "Act 4: the architecture" };
const gaps = {};
for (const sc of scenes) gaps[sc.n] = sc.sentences.filter((s) => s.visual.kind === "tone" && s.visual.show === "statement" && s.beat !== "next_episode").map((s) => s.id);
const long = scenes.filter((s) => s.dur > 60.5).map((s) => s.n);
const status = (d) => (d > 60.5 ? "over 60 s" : d >= 59 ? "at the limit" : d < 25 ? "short, within 20 s" : "within 60 s");

function breakdownDoc() {
  const kids = [];
  kids.push(new Paragraph({ heading: HeadingLevel.HEADING_1, children: runs("The Architecture of Trust: scene breakdown") }));
  kids.push(para("Companion to the script, for comparing the two side by side. Trial draft 1, 2026-10-12. Sentence IDs (S07-04) are the same in both documents.", { color: GREY, after: 160 }));

  kids.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: runs("1. The 12 scenes at a glance") }));
  const OW = [500, 2100, 3000, 1700, 1700, 700, 1000, 1300, 3238];
  const orows = scenes.map((s) => new TableRow({ cantSplit: true, children: [
    cell(String(s.n), OW[0]), cell(s.name, OW[1], { bold: true }), cell(essay[s.n].sec, OW[2]), cell(essay[s.n].fig, OW[3]),
    cell(act[s.n], OW[4]), cell(String(s.sentences.length), OW[5]), cell(`${s.words} w, ${secs(s.dur)}`, OW[6]),
    cell(status(s.dur), OW[7], { fill: s.dur > 60.5 ? AMBER : undefined }), cell(s.purpose, OW[8]),
  ] }));
  kids.push(table(OW, ["#", "Scene", "From the essay", "Essay figures", "Act", "Steps", "Words, time", "Against 60 s", "Job of the scene"], orows));
  kids.push(para(`Total: ${D.meta.words.toLocaleString("en-GB")} words, about ${D.meta.minutes} minutes of narration at 140 words per minute. The sponsor slot (60 s) falls after scene ${sponsorAfter}. Times are a guide track at 140 words per minute and will shift with your own pace.`, { before: 120, color: GREY, size: 20 }));

  // ---- point 1
  kids.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: runs("2. Point 1: scene length") }));
  kids.push(para("The plan was clips of 20 to 60 seconds. Written out in full, five scenes run well past that: 4 (65 s), 7 (82 s), 8 (89 s), 10 (75 s) and 12 (73 s). Scene 6 sits exactly at the limit (60.4 s), scenes 3 and 5 are just inside it, and scene 2 is the shortest (22 s)."));
  kids.push(para("For reference: the longest clips already designed in Clips are 58 to 60 seconds (user stories 58 s, the chain 60 s), and the factory menu already caps a figure at 60 seconds. None of those has been drawn on the real machines yet, so 60 s is a design limit, not a measured one."));
  kids.push(new Paragraph({ heading: HeadingLevel.HEADING_3, children: runs("Options") }));
  kids.push(bullet([new TextRun({ text: "A. Split each long scene into two clips at a turn in the argument (recommended). ", bold: true }),
    new TextRun("The scene stays the unit of the story and of the chapter list; each clip stays within 60 s. Every part below is 23 to 55 seconds. Cost: 5 more clips (17 in all) and a cut inside a scene. The second clip must pick up the diagram where the first left it, or redraw the shared part.")]));
  kids.push(bullet([new TextRun({ text: "B. Raise the limit to about 90 s for those scenes. ", bold: true }),
    new TextRun("Keeps 12 clips. Each would build for longer than any motion approved so far, and draw time is unmeasured. A long build is also the likeliest place for the screen to feel slow.")]));
  kids.push(bullet([new TextRun({ text: "C. Shorten the narration to fit 60 s. ", bold: true }),
    new TextRun("About 13, 52, 68, 34 and 30 words would go from scenes 4, 7, 8, 10 and 12, around 200 words in all. The video would be about 10.1 minutes, but the Cruise consequences, the Boeing money and part of the close would thin out.")]));
  kids.push(para("Proposed split (option A), at sentence boundaries:", { before: 140, bold: true }));
  const PW = [800, 4800, 1800, 1800, 1000, 3000];
  const prows = [];
  for (const sc of scenes) for (const p of sc.parts) prows.push(new TableRow({ cantSplit: true, children: [
    cell(p.id, PW[0], { bold: true }), cell(p.label, PW[1]), cell(p.first, PW[2]), cell(p.last, PW[3]), cell(secs(p.dur), PW[4]),
    cell(`${p.n} sentences`, PW[5])] }));
  kids.push(table(PW, ["Clip", "What it covers", "From", "To", "Length", "Size"], prows));
  kids.push(para("Scenes 1, 2, 3, 5, 6, 9 and 11 stay as one clip each. The cuts are marked in the scene tables below.", { before: 100, color: GREY, size: 20 }));

  kids.push(new Paragraph({ children: [new PageBreak()] }));
  kids.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: runs("3. Scene by scene") }));
  kids.push(para("For each step: when it appears (seconds from the start of the scene on the guide track), the sentence it is tied to, the visual family, what appears, and what the sentence rests on. Evidence means the screen proves the sentence; tone means it sets the mood. The narration is repeated so the page can be read without the script.", { color: GREY, size: 20 }));

  const SW = [700, 850, 1100, 3600, 1000, 1300, 6688]; // 15238
  for (const sc of scenes) {
    kids.push(new Paragraph({ heading: HeadingLevel.HEADING_3, keepNext: true, children: runs(`Scene ${sc.n}: ${sc.name}   (${secs(sc.dur)}, ${sc.sentences.length} steps, ${sc.words} words)`) }));
    kids.push(para([new TextRun({ text: "Job: ", bold: true }), new TextRun(sc.purpose)], { after: 40, keepNext: true }));
    kids.push(para([new TextRun({ text: "From the essay: ", bold: true }), new TextRun(`${essay[sc.n].sec}. Figures: ${essay[sc.n].fig}.`)], { after: 40, keepNext: true }));
    kids.push(para([new TextRun({ text: "Kept: ", bold: true }), new TextRun(essay[sc.n].kept)], { after: 40, keepNext: true }));
    kids.push(para([new TextRun({ text: "Cut: ", bold: true }), new TextRun(essay[sc.n].cut)], { after: 40, keepNext: true }));
    kids.push(para([new TextRun({ text: "YouTube chapter: ", bold: true }), new TextRun(sc.chapter)], { after: 40, keepNext: true }));
    if (sc.parts.length) kids.push(para([new TextRun({ text: "Proposed clips: ", bold: true, color: "8A5A00" }),
      new TextRun(sc.parts.map((p) => `${p.id} ${p.first} to ${p.last} (${secs(p.dur)})`).join("; "))], { after: 40, keepNext: true }));
    if (gaps[sc.n].length) kids.push(para([new TextRun({ text: "To review: ", bold: true, color: RED }),
      new TextRun(`these steps are tone statements, where the screen would mostly restate the line: ${gaps[sc.n].join(", ")}.`)], { after: 100, keepNext: true }));
    else kids.push(para("", { after: 60 }));

    const rows = [];
    sc.sentences.forEach((s, i) => {
      const v = s.visual, rest = [...s.facts, ...s.analysis].join(", ") || "none";
      const weak = v.kind === "tone" && v.show === "statement" && s.beat !== "next_episode";
      rows.push(new TableRow({ cantSplit: true, children: [
        cell(`${s.rel.toFixed(1)} s`, SW[0]), cell(s.id, SW[1], { bold: true }), cell(v.show, SW[2], { fill: weak ? AMBER : undefined }),
        cell(v.what, SW[3]), cell(v.kind, SW[4]), cell(rest, SW[5], { size: 18, color: GREY }), cell(s.text, SW[6]),
      ] }));
      for (const p of sc.parts) if (p.last === s.id && i < sc.sentences.length - 1) {
        const nxt = sc.parts[sc.parts.indexOf(p) + 1];
        rows.push(new TableRow({ cantSplit: true, children: [cell(`Proposed cut: clip ${p.id} ends (${secs(p.dur)}), clip ${nxt.id} starts`, 15238, { span: 7, fill: AMBER, bold: true, size: 18 })] }));
      }
    });
    kids.push(table(SW, ["At", "ID", "Family", "What appears", "Kind", "Rests on", "Narration"], rows));
  }

  kids.push(new Paragraph({ children: [new PageBreak()] }));
  kids.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: runs("4. Devices that run across the scenes") }));
  kids.push(bullet([new TextRun({ text: "Bookend 1, seven seconds: ", bold: true }), new TextRun("opens scene 1 (the Cruise event) and closes scene 12 (S12-05, S12-06). Agreed in principle; to be confirmed when seen.")]));
  kids.push(bullet([new TextRun({ text: "Bookend 2, the 20-point gap: ", bold: true }), new TextRun("opens in scene 2 (S02-04). In this draft it does not return in the narration of scene 12; it would return only on screen.")]));
  kids.push(bullet([new TextRun({ text: "Hero diagram, Figure 11: ", bold: true }), new TextRun("the three layers build in scene 10 (S10-03 to S10-05), Cruise and Boeing fall onto it (S10-06), and it completes in scene 12 (S12-03).")]));
  kids.push(bullet([new TextRun({ text: "Open loops: ", bold: true }), new TextRun("scene 1 poses the promise; scene 6 ends on 'what does it cost when it breaks' (S06-07); scene 9 ends on 'a framework from 1995' (S09-06). The other scenes end without a pointer to the next.")]));
  kids.push(bullet([new TextRun({ text: "Fairness before criticism: ", bold: true }), new TextRun("Cruise's vehicle braked (S07-01); MCAS was built to compensate for new engines (S08-01).")]));
  kids.push(bullet([new TextRun({ text: "One human detail per case: ", bold: true }), new TextRun("more than 100 employees knew (S07-05); most pilots did not know MCAS existed (S08-06).")]));
  kids.push(bullet([new TextRun({ text: "The three roles: ", bold: true }), new TextRun("appear only in the closing questions (S12-07 to S12-09). The essay does not assign roles to its cases.")]));

  kids.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: runs("5. Steps flagged for review (tone statements)") }));
  const all = scenes.flatMap((s) => gaps[s.n].map((id) => ({ sc: s.n, id, st: s.sentences.find((x) => x.id === id) })));
  const FW = [900, 1000, 5000, 8338];
  kids.push(table(FW, ["Scene", "ID", "What the screen would show", "Narration"], all.map((a) => new TableRow({ cantSplit: true,
    children: [cell(String(a.sc), FW[0]), cell(a.id, FW[1], { bold: true }), cell(a.st.visual.what, FW[2]), cell(a.st.text, FW[3])] }))));
  kids.push(para(`${all.length} of ${scenes.reduce((n, s) => n + s.sentences.length, 0)} steps. The next-episode card (S12-10) is a planned chrome card and is not counted. These are the ones where the screen adds least; each needs a better visual in the scene build-up (for example the hero diagram, the AAA line or a chain), not a text card.`, { before: 100, color: GREY, size: 20 }));

  return new Document({ styles, numbering, sections: [{ properties: { page: { size: { width: 11906, height: 16838, orientation: PageOrientation.LANDSCAPE }, margin: { top: 800, bottom: 800, left: 800, right: 800 } } },
    footers: { default: footer("The Architecture of Trust: scene breakdown, trial draft 1") }, children: kids }] });
}

(async () => {
  const out = process.argv[2];
  fs.writeFileSync(`${out}/architecture-of-trust-script-trial-1.docx`, await Packer.toBuffer(scriptDoc()));
  fs.writeFileSync(`${out}/architecture-of-trust-scene-breakdown-trial-1.docx`, await Packer.toBuffer(breakdownDoc()));
  console.log("written");
})();
