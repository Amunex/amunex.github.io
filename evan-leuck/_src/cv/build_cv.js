// Builds Evan Leuck's CV as an editable Word file.
//   node _src/cv/build_cv.js        -> assets/docs/Evan-Leuck-CV.docx
// The PDF is made from the Word file afterwards (see _src/README.txt), so the two always match.
//
// The words come from "cv" in _src/data.json, the same place the CV page on the site (cv/) reads them from.
// Change the CV there, then run this again.
//
// Layout: one page, US Letter, Arial, set the same way as Matias Amunategui's own CV
// (name and one contact line; section titles in capitals with a grey rule under each; each entry is a bold
// line with the place at the right, then an italic line with the dates at the right, then bullets).
//
// Numbers only Evan can supply. Add them to the bullets in data.json when he sends them:
//   events and graduates photographed, videos delivered, usual turnaround time, repeat clients,
//   and what "increased sales" meant for the two business videos. None of these are invented here.
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Tab, TabStopType, AlignmentType, BorderStyle, LevelFormat, ExternalHyperlink,
} = require("docx");

const ROOT = path.resolve(__dirname, "..", "..");
const OUT = path.join(ROOT, "assets", "docs");
fs.mkdirSync(OUT, { recursive: true });
const data = JSON.parse(fs.readFileSync(path.join(ROOT, "_src", "data.json"), "utf8"));
const cv = data.cv;
const site = data.site;

const FONT = "Arial";
const LINK = "1155CC";
const RULE = "888888";

// US Letter. Margins measured from the reference CV: 0.625in left, 0.5in right.
const PAGE_W = 12240, PAGE_H = 15840;
const MARGIN = { top: 1020, bottom: 620, left: 900, right: 720 };
const CONTENT = PAGE_W - MARGIN.left - MARGIN.right;   // 10620 DXA: where the right-hand column (places, dates) ends

const BODY = 22;      // 11pt, half-points
const BULLET = 21;    // 10.5pt for experience bullets, as in the reference
const LINE = 276;     // 1.15 line spacing

// "**bold**" inside a string becomes bold text.
function runs(text, o = {}) {
  return text.split(/(\*\*[^*]+\*\*)/).filter(Boolean).map((part) => {
    const bold = part.startsWith("**");
    return new TextRun({ text: bold ? part.slice(2, -2) : part, font: FONT, size: BODY, ...o, ...(bold ? { bold: true } : {}) });
  });
}

const link = (text, url) => new ExternalHyperlink({ link: url, children: [new TextRun({ text, font: FONT, size: BODY, color: LINK, underline: {} })] });
const plain = (text) => new TextRun({ text, font: FONT, size: BODY });

const line = (children, o = {}) => new Paragraph({ children, spacing: { line: LINE, before: 0, after: 0 }, ...o });

// Section title: bold capitals with a colon, and a thin grey rule under it.
const section = (text) => new Paragraph({
  children: [new TextRun({ text: text.toUpperCase() + ":", font: FONT, size: BODY, bold: true })],
  spacing: { line: LINE, before: 70, after: 50 },
  border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: RULE, space: 1 } },
  keepNext: true,
});

// Two-sided line: text at the left, place or dates pushed to the right edge.
const sided = (left, right, leftStyle = {}, rightStyle = {}, o = {}) => new Paragraph({
  children: [...runs(left, leftStyle), new TextRun({ children: [new Tab(), right], font: FONT, size: BODY, ...rightStyle })],
  tabStops: [{ type: TabStopType.RIGHT, position: CONTENT }],
  spacing: { line: LINE, before: 0, after: 0 },
  keepNext: true,
  ...o,
});

const bullet = (text, size = BULLET) => new Paragraph({
  children: runs(text, { size }),
  numbering: { reference: "bullets", level: 0 },
  spacing: { line: LINE, before: 0, after: 0 },
});

// One entry: bold line + place, italic line + dates, then bullets.
function entry(e, first) {
  return [
    sided(e.title, e.place, { bold: true }, { bold: true }, first ? {} : { spacing: { line: LINE, before: 50, after: 0 } }),
    sided(e.detail, e.dates, { italics: true }),
    ...e.points.map((p) => bullet(p)),
  ];
}

const doc = new Document({
  creator: "Evan Leuck",
  title: "Evan Leuck - CV",
  description: "CV of Evan Leuck, photographer, videographer and editor",
  styles: { default: { document: { run: { font: FONT, size: BODY, color: "000000" } } } },
  numbering: { config: [{ reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "\u25CF", alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 360, hanging: 360 } }, run: { font: FONT } } }] }] },
  sections: [{
    properties: { page: { size: { width: PAGE_W, height: PAGE_H }, margin: MARGIN } },
    children: [
      // Name, then one contact line set tight under it.
      new Paragraph({ children: [new TextRun({ text: cv.name.toUpperCase(), font: FONT, size: 26, bold: true })], spacing: { line: 240, before: 0, after: 0 } }),
      new Paragraph({
        spacing: { line: 250, before: 0, after: 0 },
        children: [
          plain(cv.location + " | "),
          link(site.email, "mailto:" + site.email),
          plain(" | "),
          link("LinkedIn", site.linkedin),
          plain(" | "),
          link("Portfolio", cv.portfolio_url),
          plain(" | " + cv.tagline),
        ],
      }),

      section("Executive summary"),
      line(runs(cv.summary)),

      section("Education"),
      ...cv.education.flatMap((e) => [
        sided(e.school.toUpperCase(), e.place, { bold: true }, { bold: true }),
        sided(e.degree, e.dates, { italics: true }),
      ]),

      section("Professional experience"),
      ...cv.experience.flatMap((e, i) => entry(e, i === 0)),

      section("Skills"),
      ...cv.skills.map((s) => bullet("**" + s.label + ":** " + s.items, BODY)),

      section("Major projects"),
      ...cv.projects.map((p) => bullet(p, BODY)),

      section("Other interesting information and hobbies"),
      bullet(cv.other, BODY),
    ],
  }],
});

Packer.toBuffer(doc).then((buf) => {
  const file = path.join(OUT, "Evan-Leuck-CV.docx");
  fs.writeFileSync(file, buf);
  console.log("wrote", file, buf.length, "bytes");
});
