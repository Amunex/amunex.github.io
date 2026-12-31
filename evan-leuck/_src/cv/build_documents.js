// Builds Evan Leuck's resume and curriculum vitae as editable Word files.
//   node _src/cv/build_documents.js [output folder]     -> Evan-Leuck-Resume.docx, Evan-Leuck-CV.docx
//
// The website offers PDFs only (assets/docs/). They are exported from these Word files, so the two always match;
// the Word files go in the zip that is handed over, not on the site. See "Resume and CV" in _src/README.txt.
//
// The words come from "resume" and "cv" in _src/data.json, the same place the web pages (resume/, cv/) read them from.
// Change them there, then run this again.
//
//   Resume: one page, the short version.          CV: the full record, about two pages.
//
// Layout: US Letter, Arial, set the same way as Matias Amunategui's own CV (name and one contact line; section titles
// in capitals with a grey rule under each; each entry is a bold line with the place at the right, then an italic line
// with the dates at the right, then bullets).
//
// Numbers only Evan can supply are not in either document: events and graduates photographed, videos delivered,
// usual turnaround time, repeat clients, and what "increased sales" meant. Add them in data.json when he sends them.
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Tab, TabStopType, AlignmentType, BorderStyle, LevelFormat, ExternalHyperlink, Footer, PageNumber,
} = require("docx");

const ROOT = path.resolve(__dirname, "..", "..");
const OUT = path.resolve(process.argv[2] || path.join(ROOT, "..", "evan-leuck-documents"));
fs.mkdirSync(OUT, { recursive: true });
const data = JSON.parse(fs.readFileSync(path.join(ROOT, "_src", "data.json"), "utf8"));
const site = data.site;
const video = Object.fromEntries(data.videos.map((v) => [v.slug, v]));

const FONT = "Arial";
const LINK = "1155CC";
const RULE = "888888";

// US Letter. Side margins measured from the reference CV: 0.625in left, 0.5in right.
const PAGE_W = 12240, PAGE_H = 15840;
const SIDE = { left: 900, right: 720 };
const CONTENT = PAGE_W - SIDE.left - SIDE.right;   // 10620 DXA: where the right-hand column (places, dates) ends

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

const link = (text, url, o = {}) => new ExternalHyperlink({ link: url, children: [new TextRun({ text, font: FONT, size: BODY, color: LINK, underline: {}, ...o })] });
const plain = (text) => new TextRun({ text, font: FONT, size: BODY });
const line = (children, o = {}) => new Paragraph({ children, spacing: { line: LINE, before: 0, after: 0 }, ...o });

// Section title: bold capitals with a colon, and a thin grey rule under it.
const section = (text, before = 70, o = {}) => new Paragraph({
  children: [new TextRun({ text: text.toUpperCase() + ":", font: FONT, size: BODY, bold: true })],
  spacing: { line: LINE, before, after: 50 },
  border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: RULE, space: 1 } },
  keepNext: true,
  ...o,
});

// Two-sided line: text at the left, place or dates pushed to the right edge.
const sided = (left, right, leftStyle = {}, rightStyle = {}, o = {}) => new Paragraph({
  children: [...runs(left, leftStyle), new TextRun({ children: [new Tab(), right], font: FONT, size: BODY, ...rightStyle })],
  tabStops: [{ type: TabStopType.RIGHT, position: CONTENT }],
  spacing: { line: LINE, before: 0, after: 0 },
  keepNext: true,
  ...o,
});

const bulletOf = (children, o = {}) => new Paragraph({ children, numbering: { reference: "bullets", level: 0 }, spacing: { line: LINE, before: 0, after: 0 }, ...o });
const bullet = (text, size = BULLET, o = {}) => bulletOf(runs(text, { size }), o);

// One entry: bold line + place, italic line + dates, then bullets. An entry never splits right after its first bullet.
function entry(e, first, gap) {
  return [
    sided(e.title, e.place, { bold: true }, { bold: true }, first ? {} : { spacing: { line: LINE, before: gap, after: 0 } }),
    sided(e.detail, e.dates, { italics: true }),
    ...e.points.map((p, i) => bullet(p, BULLET, i === 0 && e.points.length > 2 ? { keepNext: true } : {})),
  ];
}
const entries = (list, gap) => list.flatMap((e, i) => entry(e, i === 0, gap));

// The name, then one contact line set tight under it. Both documents open the same way.
const top = (d) => [
  new Paragraph({ children: [new TextRun({ text: d.name.toUpperCase(), font: FONT, size: 26, bold: true })], spacing: { line: 240, before: 0, after: 0 } }),
  new Paragraph({
    spacing: { line: 250, before: 0, after: 0 },
    children: [
      plain(d.location + " | "), link(site.email, "mailto:" + site.email), plain(" | "), link("LinkedIn", site.linkedin), plain(" | "),
      link("Portfolio", d.portfolio_url), plain(" | " + d.tagline),
    ],
  }),
];
const education = (d) => d.education.flatMap((e) => [
  sided(e.school.toUpperCase(), e.place, { bold: true }, { bold: true }),
  sided(e.degree, e.dates, { italics: true }, {}, { keepNext: false }),
]);
const skills = (d) => d.skills.map((s) => bullet("**" + s.label + ":** " + s.items, BODY));

function save(name, title, description, margin, children, footer) {
  const doc = new Document({
    creator: "Evan Leuck",
    title, description,
    styles: {
      default: { document: { run: { font: FONT, size: BODY, color: "000000" } } },
      paragraphStyles: [{ id: "FooterNote", name: "Footer Note", basedOn: "Normal", run: { font: FONT, size: 18, color: "666666" } }],   // the page numbers take their size from here
    },
    numbering: { config: [{ reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "\u25CF", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 360, hanging: 360 } }, run: { font: FONT } } }] }] },
    sections: [{
      properties: { page: { size: { width: PAGE_W, height: PAGE_H }, margin: { ...SIDE, ...margin } } },
      ...(footer ? { footers: { default: new Footer({ children: [new Paragraph({ style: "FooterNote", alignment: AlignmentType.RIGHT, children: [
        ...[footer + ", page ", PageNumber.CURRENT, " of ", PageNumber.TOTAL_PAGES].map((x) => new TextRun({ font: FONT, size: 18, color: "666666", children: [x] }))] })] }) } } : {}),
      children,
    }],
  });
  return Packer.toBuffer(doc).then((buf) => {
    const file = path.join(OUT, name);
    fs.writeFileSync(file, buf);
    console.log("wrote", file, buf.length, "bytes");
  });
}

const r = data.resume;
const c = { ...data.cv };
for (const k of ["name", "location", "tagline", "portfolio_url", "education"]) c[k] = c[k] || r[k];

save("Evan-Leuck-Resume.docx", "Evan Leuck - Resume", "Resume of Evan Leuck, photographer, videographer and editor", { top: 1020, bottom: 620 }, [
  ...top(r),
  section("Executive summary"), line(runs(r.summary)),
  section("Education"), ...education(r),
  section("Professional experience"), ...entries(r.experience, 50),
  section("Skills"), ...skills(r),
  section("Major projects"), ...r.projects.map((p) => bullet(p, BODY)),
  section("Other interesting information and hobbies"), bullet(r.other, BODY),
]).then(() => save("Evan-Leuck-CV.docx", "Evan Leuck - Curriculum Vitae", "Curriculum vitae of Evan Leuck, photographer, videographer and editor", { top: 1020, bottom: 900, footer: 480 }, [
  ...top(c),
  section("Profile", 130), line(runs(c.summary)),
  section("Education", 170), ...education(c),
  section("Professional experience", 170), ...entries(c.experience, 110),
  section("Television and commercial credits", 0, { pageBreakBefore: true }), ...c.credits.map((x) => bullet("**" + x.name + "**: " + x.text, BODY)),
  section("Selected video work", 170), ...c.video_work.map((x) => {
    const v = video[x.slug];
    return bulletOf([link(v.title, "https://www.youtube.com/watch?v=" + v.yt), plain(" (" + v.date.slice(0, 4) + "): " + x.text)]);
  }),
  section("Clients", 170), ...c.clients.map((x) => bullet("**" + x.label + ":** " + x.items, BODY)),
  section("Skills", 170), ...skills(c),
  section("Volunteering", 170), ...entries(c.volunteering, 110),
  section("Other interesting information and hobbies", 170), bullet(c.other, BODY),
], "Evan Leuck, curriculum vitae"));
