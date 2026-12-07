// Builds PolyAgents_Assignment4_Slides.pptx from the saved results (numbers copied from outputs/results/*.json).
// Run: node build_slides.js   (then export to PDF with export_pdf.ps1)
const pptxgen = require("pptxgenjs");
const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
pres.title = "PolyAgents: small heterogeneous team vs one mid-sized model";
pres.author = "Team PolyAgents";
pres.theme = { headFontFace: "Cambria", bodyFontFace: "Calibri" };

const NAVY = "15233B", INK = "1B1B1B", MUTED = "5A5A5A", LIGHT = "EEF2F7", WHITE = "FFFFFF";
const B0 = "2A78D6", B1 = "EB6834", T1 = "1BAF7A", RED = "C0392B";
const W = 10;

pres.defineSlideMaster({
  title: "DARK", background: { color: NAVY },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.9, w: 8.8, h: 1.9, fontFace: "Cambria", fontSize: 34, bold: true, color: WHITE, valign: "bottom" }, text: "" } }],
});
pres.defineSlideMaster({
  title: "CONTENT", background: { color: WHITE },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.25, w: 9.0, h: 0.75, fontFace: "Cambria", fontSize: 28, bold: true, color: NAVY, valign: "middle" }, text: "" } }],
  slideNumber: { x: 9.2, y: 5.2, w: 0.5, h: 0.3, fontSize: 10, color: MUTED },
});

const txt = (s, t, o) => s.addText(t, Object.assign({ isTextBox: true, fontFace: "Calibri", color: INK, fontSize: 14, margin: 0, valign: "top" }, o));
const card = (s, x, y, w, h, fill) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill || LIGHT }, line: { color: fill || LIGHT } });
const bullets = (s, items, o) => txt(s, items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1, paraSpaceAfter: 6 } })), o);
const chartBase = () => ({
  catAxisLabelColor: MUTED, valAxisLabelColor: MUTED, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
  catAxisLabelFontSize: 11, valAxisLabelFontSize: 10, dataLabelFontFace: "+mn-lt", dataLabelFontSize: 10, dataLabelColor: INK,
  valGridLine: { color: "E4E3DF", size: 0.75 }, catGridLine: { style: "none" }, legendFontFace: "+mn-lt", legendFontSize: 11,
});

// 1 Title
let s = pres.addSlide({ masterName: "DARK" });
s.addText("A Team of Small Models vs. One Mid-Sized Model on Distractor-Heavy Math Word Problems", { placeholder: "title" });
txt(s, "PolyAgents  |  Sirish Gurung, Dennis Carey, Matthew Russo, Justin Comellas", { x: 0.6, y: 3.25, w: 8.8, h: 0.4, color: "CADCFC", fontSize: 16 });
txt(s, "Florida Polytechnic University  |  NLP Assignment 4 (final)", { x: 0.6, y: 3.7, w: 8.8, h: 0.4, color: "CADCFC", fontSize: 14 });

// 2 Question
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("Can three ~3B models beat one 14B model?", { placeholder: "title" });
card(s, 0.5, 1.25, 5.3, 3.7);
txt(s, "Research question", { x: 0.75, y: 1.4, w: 4.9, h: 0.4, bold: true, fontSize: 16, color: NAVY });
txt(s, "On SVAMP, does a team of three ~3B open models from different families (Gemma, Llama, Qwen) with a Python executor answer more problems correctly than one Qwen2.5-14B model, at a matched parameter x token cost? Is any difference concentrated on problems with distractor numbers?",
  { x: 0.75, y: 1.85, w: 4.85, h: 2.0, fontSize: 14 });
txt(s, "Answer: no. The team lost by 23 points.", { x: 0.75, y: 4.15, w: 4.9, h: 0.5, bold: true, fontSize: 16, color: RED });
txt(s, "Why it was plausible", { x: 6.2, y: 1.3, w: 3.3, h: 0.4, bold: true, fontSize: 16, color: NAVY });
bullets(s, ["LLMs copy irrelevant numbers into solutions (Shi et al., ICML 2023)",
  "A dedicated Filter step could remove distractors before any math is done",
  "Program-aided reasoning removes arithmetic slips (PAL, ICML 2023)",
  "Small models do better with fixed roles than with debate (SLM-MUX)"], { x: 6.2, y: 1.8, w: 3.3, h: 3.2, fontSize: 14 });

// 2b Data and one example (saved test outputs, chal-101)
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("Data: one word problem in, one number out", { placeholder: "title" });
card(s, 0.5, 1.2, 4.9, 3.95);
txt(s, "Test problem chal-101 (saved outputs)", { x: 0.7, y: 1.32, w: 4.5, h: 0.35, bold: true, fontSize: 15, color: NAVY });
txt(s, [
  { text: "Input: ", options: { bold: true } },
  { text: "\"Allan brought 3 balloons and Jake brought 5 balloons to the park. Allan then bought 2 more balloons at the park. How many balloons did Allan and Jake have in the park?\"", options: { breakLine: true } },
  { text: "Reference (from SVAMP): ", options: { bold: true } },
  { text: "(3 + 5) + 2 = 10; every number is used, so no distractor", options: { breakLine: true } },
  { text: "B0: ", options: { bold: true, color: B0 } }, { text: "\"3 + 2 + 5 = 10  Answer: 10\"", options: { breakLine: true } },
  { text: "B1: ", options: { bold: true, color: B1 } }, { text: "program sets answer = total_balloons, runs to 10", options: { breakLine: true } },
  { text: "T1: ", options: { bold: true, color: T1 } }, { text: "extracts 3, 5, 2; Filter keeps all three; Logic writes 3 + 5 + 2 = 10" }],
  { x: 0.7, y: 1.75, w: 4.5, h: 3.3, fontSize: 13, paraSpaceAfter: 6 });
txt(s, "Data and labels", { x: 5.75, y: 1.2, w: 3.8, h: 0.4, bold: true, fontSize: 16, color: NAVY });
bullets(s, ["SVAMP (Patel et al., NAACL 2021): 1,000 English one- and two-step problems, MIT licence, authors' repo commit 78e7276",
  "Reference answers and equations come from the SVAMP authors; we did not re-label them",
  "Distractor flag is our heuristic: a number in the text that the reference equation does not use (405 of 897 test problems); not human-validated",
  "Split by 105 variation groups (103 dev / 897 test), so variants of one problem never cross the split"],
  { x: 5.75, y: 1.65, w: 3.8, h: 3.5, fontSize: 13 });

// 3 Systems
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("Three systems, same inputs, same scorer", { placeholder: "title" });
const sys = [["B0", B0, "Chain-of-thought", "qwen2.5:14b, one call, ends in \"Answer: <n>\". Reference single model, no interpreter."],
  ["B1", B1, "Program-aided", "Same 14B model writes Python; our sandbox runs it. Same executor as the team, so tool access is controlled."],
  ["T1", T1, "PolyAgents team", "Gemma-2-2B extracts, Llama-3.2-3B filters, Qwen2.5-Coder-3B writes code; validator + executor; 1 rollback."]];
sys.forEach(([k, col, name, d], i) => {
  const x = 0.5 + i * 3.08;
  card(s, x, 1.25, 2.85, 3.4);
  s.addShape(pres.shapes.OVAL, { x: x + 0.25, y: 1.45, w: 0.75, h: 0.75, fill: { color: col }, line: { color: col } });
  txt(s, k, { x: x + 0.25, y: 1.45, w: 0.75, h: 0.75, align: "center", valign: "middle", bold: true, color: WHITE, fontSize: 18 });
  txt(s, name, { x: x + 1.1, y: 1.5, w: 1.65, h: 0.65, bold: true, fontSize: 16, color: NAVY, valign: "middle" });
  txt(s, d, { x: x + 0.25, y: 2.4, w: 2.4, h: 2.1, fontSize: 14, valign: "top" });
});
txt(s, "All: temperature 0, seed 42, same two worked examples, 4-bit weights via Ollama, frozen weights (no training).", { x: 0.5, y: 4.85, w: 9, h: 0.35, fontSize: 12, color: MUTED });

// 4 Pipeline
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("The team pipeline (T1)", { placeholder: "title" });
const steps = [["Extraction", "Gemma-2-2B", true], ["Grounding", "code", false], ["Filter", "Llama-3.2-3B", true], ["Logic", "Qwen2.5-Coder-3B", true], ["Validator", "code", false], ["Executor", "sandbox", false]];
steps.forEach(([a, b, model], i) => {
  const x = 0.45 + i * 1.55;
  s.addShape(model ? pres.shapes.ROUNDED_RECTANGLE : pres.shapes.RECTANGLE, Object.assign({ x, y: 1.9, w: 1.3, h: 0.95, fill: { color: model ? "D8E6F7" : "EDEDED" }, line: { color: model ? B0 : "9A9A9A", width: 1 } }, model ? { rectRadius: 0.1 } : {}));
  txt(s, [{ text: a, options: { bold: true, breakLine: true } }, { text: b, options: { fontSize: 11, color: MUTED } }], { x, y: 1.9, w: 1.3, h: 0.95, align: "center", valign: "middle", fontSize: 14 });
  if (i < steps.length - 1) s.addShape(pres.shapes.LINE, { x: x + 1.3, y: 2.375, w: 0.25, h: 0, line: { color: INK, width: 1.5, endArrowType: "triangle" } });
});
s.addShape(pres.shapes.LINE, { x: 3.75, y: 1.55, w: 4.6, h: 0, line: { color: RED, width: 1.5, dashType: "dash" } });
s.addShape(pres.shapes.LINE, { x: 3.75, y: 1.55, w: 0, h: 0.35, line: { color: RED, width: 1.5, dashType: "dash", endArrowType: "triangle" } });
s.addShape(pres.shapes.LINE, { x: 8.35, y: 1.55, w: 0, h: 0.35, line: { color: RED, width: 1.5, dashType: "dash" } });
txt(s, "rollback on mismatch or execution error (max 1)", { x: 4.3, y: 1.2, w: 4.0, h: 0.3, fontSize: 12, color: RED, align: "center" });
bullets(s, ["Validator: every number in the program must be a kept quantity, and every kept quantity must be used",
  "Sandbox: AST whitelist (arithmetic, comparisons, 6 numeric functions), isolated process, 5 s limit; B1 uses the same one",
  "Development revisions: Filter prompt markers; Logic sees the full problem; extractor copies numbers exactly; grounding added"],
  { x: 0.6, y: 3.2, w: 8.8, h: 1.9, fontSize: 14 });

// 5 Setup
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("Evaluation setup", { placeholder: "title" });
const stats = [["897", "test problems in 93 variation groups (group split, 103 dev)"], ["405", "test problems with a heuristic distractor number"], ["1.12x", "team cost relative to B1 (target 0.8 to 1.25x)"], ["2,000", "group-bootstrap resamples for every 95% interval"]];
stats.forEach(([n, l], i) => {
  const x = 0.5 + (i % 2) * 4.6, y = 1.25 + Math.floor(i / 2) * 1.45;
  card(s, x, y, 4.3, 1.25);
  txt(s, n, { x: x + 0.25, y: y + 0.15, w: 1.6, h: 0.95, fontSize: 36, bold: true, color: NAVY, fontFace: "Cambria", valign: "middle" });
  txt(s, l, { x: x + 1.95, y: y + 0.15, w: 2.2, h: 0.95, fontSize: 14, valign: "middle" });
});
txt(s, "Cost = sum over every call (retries and rollbacks included) of params (B) x (input + output tokens). Settings chosen on dev only; config frozen and hashed before the single test run (20.5 h on a CPU laptop).",
  { x: 0.5, y: 4.2, w: 9, h: 0.9, fontSize: 14, color: MUTED });

// 6 Main result
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("The single model wins clearly", { placeholder: "title" });
[["B0", "93.6%", B0, "[91.5, 95.4]"], ["B1", "94.7%", B1, "[92.8, 96.4]"], ["T1", "71.4%", T1, "[66.3, 76.1]"]].forEach(([k, v, col, ci], i) => {
  const y = 1.25 + i * 1.25;
  s.addShape(pres.shapes.OVAL, { x: 0.5, y: y + 0.15, w: 0.7, h: 0.7, fill: { color: col }, line: { color: col } });
  txt(s, k, { x: 0.5, y: y + 0.15, w: 0.7, h: 0.7, align: "center", valign: "middle", bold: true, color: WHITE, fontSize: 16 });
  txt(s, v, { x: 1.35, y, w: 1.9, h: 0.65, fontSize: 32, bold: true, fontFace: "Cambria", color: NAVY });
  txt(s, "95% CI " + ci, { x: 1.35, y: y + 0.62, w: 1.9, h: 0.35, fontSize: 12, color: MUTED });
});
s.addChart(pres.charts.BAR, [
  { name: "B0", labels: ["All", "Distractor", "No distractor", "1 op", "2 ops"], values: [93.6, 93.1, 94.1, 94.7, 90.1] },
  { name: "B1", labels: ["All", "Distractor", "No distractor", "1 op", "2 ops"], values: [94.7, 92.8, 96.1, 95.0, 93.4] },
  { name: "T1", labels: ["All", "Distractor", "No distractor", "1 op", "2 ops"], values: [71.4, 70.6, 72.0, 76.9, 53.8] },
], Object.assign(chartBase(), { x: 3.4, y: 1.1, w: 6.2, h: 4.0, barDir: "col", barGapWidthPct: 60, chartColors: [B0, B1, T1],
  valAxisMinVal: 0, valAxisMaxVal: 100, showLegend: true, legendPos: "t", showTitle: true, title: "Test accuracy (%) by subset, 897 problems (higher is better)",
  titleFontFace: "+mn-lt", titleFontSize: 13, titleColor: INK }));

// 7 Paired
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("No advantage on distractor problems", { placeholder: "title" });
const rows = [["Paired difference (points)", "Diff.", "95% CI", "1st / 2nd only"],
  ["T1 - B1, all", "-23.3", "[-28.4, -18.3]", "14 / 223"], ["T1 - B1, distractor", "-22.2", "[-29.8, -14.5]", "11 / 101"],
  ["T1 - B1, no distractor", "-24.2", "[-29.5, -19.0]", "3 / 122"], ["T1 - B0, all", "-22.3", "[-27.1, -17.4]", "20 / 220"],
  ["B1 - B0, all", "+1.0", "[-0.8, +2.9]", "32 / 23"]];
s.addTable(rows.map((r, i) => r.map((c, j) => ({ text: c, options: { bold: i === 0, color: i === 0 ? WHITE : INK, fill: { color: i === 0 ? NAVY : (i % 2 ? WHITE : LIGHT) }, align: j ? "center" : "left" } }))),
  { x: 0.5, y: 1.2, w: 5.6, colW: [2.1, 0.8, 1.4, 1.3], fontFace: "Calibri", fontSize: 13, rowH: 0.42, border: { type: "solid", color: "D0D7E2", pt: 0.5 } });
txt(s, "Intervals: group bootstrap over 93 groups. All T1 differences have McNemar p < 0.0001; B1 - B0 p = 0.28.", { x: 0.5, y: 4.2, w: 5.6, h: 0.6, fontSize: 12, color: MUTED });
card(s, 6.4, 1.2, 3.1, 3.7);
txt(s, "Read it as", { x: 6.6, y: 1.35, w: 2.7, h: 0.4, bold: true, fontSize: 16, color: NAVY });
bullets(s, ["Team deficit is the same with or without distractors",
  "Team Filter kept an unused number on 45% of flagged problems; B1's code used one on 41%",
  "The interpreter alone does not change the 14B model's accuracy"], { x: 6.6, y: 1.8, w: 2.75, h: 3.0, fontSize: 14 });

// 8 Cost
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("Matched cost, more tokens, slower", { placeholder: "title" });
s.addChart(pres.charts.BAR, [{ name: "Cost per problem", labels: ["B0", "B1", "T1"], values: [5965, 5666, 6357] }],
  Object.assign(chartBase(), { x: 0.4, y: 1.15, w: 4.5, h: 3.4, barDir: "col", chartColors: [B0, B1, T1], showValue: true, dataLabelPosition: "outEnd",
    dataLabelFormatCode: "#,##0", valAxisMinVal: 0, showLegend: false, showTitle: true, title: "Cost: params (B) x tokens per problem", titleFontFace: "+mn-lt", titleFontSize: 13, titleColor: INK, valAxisLabelFormatCode: "#,##0" }));
s.addChart(pres.charts.BAR, [{ name: "Median seconds", labels: ["B0", "B1", "T1"], values: [23.3, 19.3, 31.5] }],
  Object.assign(chartBase(), { x: 5.1, y: 1.15, w: 4.5, h: 3.4, barDir: "col", chartColors: [B0, B1, T1], showValue: true, dataLabelPosition: "outEnd",
    valAxisMinVal: 0, showLegend: false, showTitle: true, title: "Median seconds per problem (CPU)", titleFontFace: "+mn-lt", titleFontSize: 13, titleColor: INK }));
txt(s, "Team: 3.3 calls and 2,123 tokens per problem vs 385 for B1, through models one-fifth the size. The Filter is 46% of team cost. Rollback was used on 127 problems and rescued 29 (+3.2 points).",
  { x: 0.5, y: 4.6, w: 9, h: 0.6, fontSize: 13, color: MUTED });

// 9 Errors
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("Two-thirds of team errors start at the Filter", { placeholder: "title" });
s.addChart(pres.charts.BAR, [{ name: "T1 errors", labels: ["Filter: dropped needed number", "Filter: kept extra number", "Logic: wrong program", "Logic: no answer variable", "Logic: rejected / crashed", "Extraction"],
  values: [104, 65, 56, 22, 8, 2] }], Object.assign(chartBase(), { x: 0.4, y: 1.1, w: 5.8, h: 3.9, barDir: "bar", catAxisOrientation: "maxMin", chartColors: [T1],
  showValue: true, dataLabelPosition: "outEnd", valAxisMinVal: 0, showLegend: false, showTitle: true, title: "T1's 257 test errors by first failing stage", titleFontFace: "+mn-lt", titleFontSize: 13, titleColor: INK }));
card(s, 6.5, 1.2, 3.0, 3.75);
txt(s, "Compared with B1", { x: 6.7, y: 1.35, w: 2.6, h: 0.4, bold: true, fontSize: 16, color: NAVY });
bullets(s, ["B1's 48 errors: 24 used an unused number, 19 wrong operations",
  "Only 2 B1 errors drop a needed number; the team does it 104 times",
  "B0's 57 errors include 22 arithmetic slips (e.g. 146 x 157)"], { x: 6.7, y: 1.8, w: 2.65, h: 3.1, fontSize: 14 });

// 10 Cases
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("What the failures look like", { placeholder: "title" });
const cases = [["Filter drops a needed number", "chal-275: cookies for 10 guests, 9 did not come, 18 cookies. Filter discards the 9; Logic computes 18 // 10 = 1. Answer is 18."],
  ["Validator forces a distractor in", "chal-935: 27 books and 80 magazines on each of 23 shelves; how many books? Filter keeps 80, the validator demands it be used: 2,461 instead of 621."],
  ["Validator rejects a correct program", "chal-162: Logic writes goldfish + catfish - 15 = 4 (correct), but 15 was not kept, so it is rejected; the retry repeats the same Filter choice."]];
cases.forEach(([h, d], i) => {
  const x = 0.5 + i * 3.08;
  card(s, x, 1.25, 2.85, 3.75);
  txt(s, String(i + 1), { x: x + 0.25, y: 1.4, w: 0.5, h: 0.5, fontSize: 26, bold: true, color: RED, fontFace: "Cambria" });
  txt(s, h, { x: x + 0.25, y: 1.95, w: 2.4, h: 0.7, bold: true, fontSize: 15, color: NAVY });
  txt(s, d, { x: x + 0.25, y: 2.7, w: 2.4, h: 2.2, fontSize: 13, valign: "top" });
});

// 11 Checks backfire
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("The team's checks reinforce the Filter's mistakes", { placeholder: "title" });
[["82 / 118", "validator-rejected programs would have been correct"], ["33", "problems lost only because of the validator (upper bound ~75%)"], ["91 / 127", "rollbacks where the Filter repeated its first selection"], ["167", "wrong answers the pipeline cannot detect (program runs fine)"]].forEach(([n, l], i) => {
  const x = 0.5 + (i % 2) * 4.6, y = 1.25 + Math.floor(i / 2) * 1.45;
  card(s, x, y, 4.3, 1.25);
  txt(s, n, { x: x + 0.25, y: y + 0.15, w: 1.9, h: 0.95, fontSize: 30, bold: true, color: RED, fontFace: "Cambria", valign: "middle" });
  txt(s, l, { x: x + 2.2, y: y + 0.15, w: 1.95, h: 0.95, fontSize: 14, valign: "middle" });
});
txt(s, "The Logic agent sees the whole problem and often knows better, but the pipeline makes it obey the 3B Filter. A later, better-informed stage should be able to overrule an earlier one.",
  { x: 0.5, y: 4.2, w: 9, h: 0.9, fontSize: 14, color: INK });

// 12 Dev vs test and limitations
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("Development did not predict test", { placeholder: "title" });
s.addChart(pres.charts.BAR, [
  { name: "Dev (101)", labels: ["B0", "B1", "T1"], values: [98.0, 94.1, 86.1] },
  { name: "Test (897)", labels: ["B0", "B1", "T1"], values: [93.6, 94.7, 71.4] }],
  Object.assign(chartBase(), { x: 0.4, y: 1.1, w: 4.6, h: 3.9, barDir: "col", chartColors: ["9DB4D3", NAVY], showValue: true, dataLabelPosition: "outEnd",
    dataLabelFormatCode: "0.0", valAxisMinVal: 0, valAxisMaxVal: 100, showLegend: true, legendPos: "t", showTitle: true, title: "Accuracy (%), dev vs test", titleFontFace: "+mn-lt", titleFontSize: 13, titleColor: INK }));
txt(s, "Limitations", { x: 5.4, y: 1.2, w: 4.1, h: 0.4, bold: true, fontSize: 16, color: NAVY });
bullets(s, ["Only T1's prompts were revised on dev (12 groups): its 15-point drop is overfitting; B0/B1 were not tuned",
  "Same-family team (T2) and majority vote (B2) not run: no claim about diversity",
  "Distractor flag is heuristic; one CPU host; one run per condition",
  "SVAMP is public since 2021; some references are ill-posed"], { x: 5.4, y: 1.65, w: 4.1, h: 3.4, fontSize: 14 });

// 13 Conclusion
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("Conclusions", { placeholder: "title" });
[["We can conclude", T1, ["At matched cost (1.12x), the 3B team is 23 points below one 14B model on SVAMP (95% CI 18 to 28)",
    "The gap is the same with and without distractors",
    "Two-thirds of team errors start at the Filter, and the checks reinforce them"]],
  ["We cannot conclude", RED, ["Whether model diversity helps (same-family team not run)",
    "Whether results hold on human-labelled distractors, harder problems or other models",
    "Which single component causes the gap (complete-system comparison)"]],
  ["Next step", NAVY, ["Run the same-family team with the frozen settings",
    "Make the Filter advisory, so the Logic agent can use any number",
    "Finish the 200-problem distractor annotation"]]].forEach(([h, col, items], i) => {
  const x = 0.5 + i * 3.08;
  card(s, x, 1.2, 2.85, 3.55);
  s.addShape(pres.shapes.RECTANGLE, { x, y: 1.2, w: 2.85, h: 0.08, fill: { color: col }, line: { color: col } });
  txt(s, h, { x: x + 0.2, y: 1.4, w: 2.45, h: 0.4, bold: true, fontSize: 16, color: NAVY });
  bullets(s, items, { x: x + 0.2, y: 1.85, w: 2.5, h: 2.85, fontSize: 13 });
});
txt(s, "Code, frozen config, every call and trace, and tests: PolyAgents_Assignment4_Project.zip", { x: 0.5, y: 4.85, w: 8.6, h: 0.35, fontSize: 12, color: MUTED });

pres.writeFile({ fileName: "PolyAgents_Assignment4_Slides.pptx" }).then(f => console.log("wrote", f));
