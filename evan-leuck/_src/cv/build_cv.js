// Builds Evan Leuck's CV in European (Europass-style) format as an editable Word file.
//   node _src/cv/build_cv.js        -> assets/docs/Evan-Leuck-CV.docx
// The PDF is made from the Word file afterwards (see _src/README.txt), so the two always match.
// Every fact below comes from his own resume or from the public pages of the videos listed.
// Numbers only Evan can supply. Add them to the key figures and the bullets when he sends them:
//   events and graduates photographed, videos delivered, usual turnaround time, repeat clients,
//   and what "increased sales" meant for the two business videos. None of these are invented here.
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, AlignmentType,
  BorderStyle, ShadingType, LevelFormat, VerticalAlign, Footer, PageNumber, ExternalHyperlink, HeadingLevel,
} = require("docx");

const ROOT = path.resolve(__dirname, "..", "..");
const OUT = path.join(ROOT, "assets", "docs");
fs.mkdirSync(OUT, { recursive: true });

const NAVY = "152238";
const DENIM = "3F5F8F";
const SOFT = "4A586E";
const TINT = "E6EEF8";
const FONT = "Arial";

// A4 with 2 cm margins: 11906 - 2 * 1134 = 9638 DXA of usable width.
const PAGE_W = 11906, PAGE_H = 16838, MARGIN = 1134, CONTENT = PAGE_W - 2 * MARGIN;
const DATE_COL = 2050, MAIN_COL = CONTENT - DATE_COL;

const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const noBorders = { top: none, bottom: none, left: none, right: none };

const run = (text, o = {}) => new TextRun({ text, font: FONT, size: 21, color: NAVY, ...o });
const para = (children, o = {}) => new Paragraph({ children: Array.isArray(children) ? children : [children], spacing: { after: 60 }, ...o });
const bullet = (text) => new Paragraph({ children: [run(text)], numbering: { reference: "bullets", level: 0 }, spacing: { after: 40 } });
const section = (text) => new Paragraph({
  heading: HeadingLevel.HEADING_1,
  children: [new TextRun({ text, font: FONT, size: 24, bold: true, color: DENIM })],
  border: { bottom: { style: BorderStyle.SINGLE, size: 8, color: DENIM, space: 3 } },
});

function cell(children, width, o = {}) {
  return new TableCell({
    children, width: { size: width, type: WidthType.DXA }, borders: noBorders,
    margins: { top: 60, bottom: 60, left: 0, right: 140 }, verticalAlign: VerticalAlign.TOP, ...o,
  });
}

// One dated entry: dates on the left, role and details on the right (the Europass layout).
function entry(dates, role, where, points) {
  return new TableRow({
    cantSplit: true,
    children: [
      cell([para(run(dates, { color: DENIM, bold: true }))], DATE_COL),
      cell([
        para(run(role, { bold: true, size: 23 }), { spacing: { after: 20 } }),
        para(run(where, { color: SOFT }), { spacing: { after: 70 } }),
        ...points.map(bullet),
      ], MAIN_COL, { margins: { top: 60, bottom: 140, left: 0, right: 0 } }),
    ],
  });
}

const entries = (rows) => new Table({ width: { size: CONTENT, type: WidthType.DXA }, columnWidths: [DATE_COL, MAIN_COL], rows });

// ---------- header: name, contact details, photo ----------
const PHOTO_COL = 2300, HEAD_COL = CONTENT - PHOTO_COL;
const link = (text, url) => new ExternalHyperlink({ link: url, children: [run(text, { color: DENIM, underline: {} })] });
const label = (t) => run(t, { color: SOFT });

const header = new Table({
  width: { size: CONTENT, type: WidthType.DXA }, columnWidths: [HEAD_COL, PHOTO_COL],
  rows: [new TableRow({
    children: [
      cell([
        para(run("Curriculum vitae", { color: DENIM, bold: true, size: 20 }), { spacing: { after: 40 } }),
        new Paragraph({ heading: HeadingLevel.TITLE, children: [new TextRun({ text: "Evan Leuck", font: FONT, size: 56, bold: true, color: NAVY })] }),
        para(run("Photographer, videographer and editor", { size: 26, color: DENIM }), { spacing: { after: 160 } }),
        para([label("Full name  "), run("Samuel Evan Leuck")]),
        para([label("Based in  "), run("Indianapolis area, Indiana, United States. Available to travel.")]),
        para([label("Email  "), link("evan.leuck@gmail.com", "mailto:evan.leuck@gmail.com")]),
        para([label("LinkedIn  "), link("linkedin.com/in/evan-leuck-619564144", "https://www.linkedin.com/in/evan-leuck-619564144/")]),
        para([label("Portfolio  "), link("leuckafilm.carrd.co", "https://leuckafilm.carrd.co/")]),
      ], HEAD_COL),
      cell([new Paragraph({
        alignment: AlignmentType.RIGHT,
        children: [new ImageRun({
          type: "jpg", data: fs.readFileSync(path.join(ROOT, "assets", "img", "evan-leuck-portrait-880.jpg")),
          transformation: { width: 140, height: 175 },
          altText: { title: "Evan Leuck", description: "Portrait of Evan Leuck", name: "Portrait" },
        })],
      })], PHOTO_COL, { margins: { top: 60, bottom: 60, left: 0, right: 0 } }),
    ],
  })],
});

// ---------- key figures ----------
const FIG_COL = Math.floor(CONTENT / 4);
const figure = (big, small, last) => new TableCell({
  width: { size: last ? CONTENT - 3 * FIG_COL : FIG_COL, type: WidthType.DXA },
  shading: { type: ShadingType.CLEAR, fill: TINT, color: "auto" },
  borders: { top: none, bottom: none, left: none, right: last ? none : { style: BorderStyle.SINGLE, size: 12, color: "FFFFFF" } },
  margins: { top: 130, bottom: 130, left: 160, right: 120 },
  children: [
    new Paragraph({ spacing: { after: 30 }, children: [new TextRun({ text: big, font: FONT, size: 40, bold: true, color: NAVY })] }),
    new Paragraph({ spacing: { after: 0 }, children: [new TextRun({ text: small, font: FONT, size: 18, color: SOFT })] }),
  ],
});
const figures = new Table({
  width: { size: CONTENT, type: WidthType.DXA }, columnWidths: [FIG_COL, FIG_COL, FIG_COL, CONTENT - 3 * FIG_COL],
  rows: [new TableRow({ children: [
    figure("10+ years", "freelancing in photo, video and editing, since 2015"),
    figure("3", "television series worked on as production assistant"),
    figure("6", "named video clients: 3 galleries, 2 businesses, 1 foundation"),
    figure("19,000+", "YouTube views on one 26-minute episode in under 3 months", true),
  ] })],
});

// ---------- selected projects ----------
const P_COLS = [4738, 2500, 1300, 1100];
const pcell = (text, w, o = {}, head = false) => new TableCell({
  width: { size: w, type: WidthType.DXA },
  shading: head ? { type: ShadingType.CLEAR, fill: TINT, color: "auto" } : undefined,
  borders: { top: none, left: none, right: none, bottom: { style: BorderStyle.SINGLE, size: 4, color: "C9D5E6" } },
  margins: { top: 70, bottom: 70, left: 100, right: 100 },
  children: [new Paragraph({ spacing: { after: 0 }, children: [run(text, { bold: head, size: 20, ...o })] })],
});
const prow = (cells, head = false) => new TableRow({ tableHeader: head, cantSplit: true, children: cells.map((c, i) => pcell(c, P_COLS[i], {}, head)) });
const projects = new Table({
  width: { size: CONTENT, type: WidthType.DXA }, columnWidths: P_COLS,
  rows: [
    prow(["Project", "Type", "Length", "Year"], true),
    prow(["EvanTodd Salon & Spa recruitment video", "Business video", "2 min 11 s", "2023"]),
    prow(["The Loft LSG Association", "Business video", "56 s", "2024"]),
    prow(["Magic Thread Cabaret promo", "Event promo", "8 min 5 s", "2026"]),
    prow(["Gumaelius: Art as Music", "Arts film", "2 min 16 s", "2018"]),
    prow(["The Slippery Slope of Keywords in Card Games", "YouTube, 19,000+ views", "26 min", "2026"]),
  ],
});

// ---------- skills ----------
const SK_COL = 2500;
const skill = (name, text) => new TableRow({ children: [
  cell([para(run(name, { color: DENIM, bold: true }))], SK_COL),
  cell([para(run(text))], CONTENT - SK_COL, { margins: { top: 60, bottom: 60, left: 0, right: 0 } }),
] });
const skills = new Table({
  width: { size: CONTENT, type: WidthType.DXA }, columnWidths: [SK_COL, CONTENT - SK_COL],
  rows: [
    skill("Working language", "English"),
    skill("Job-related skills", "Videography for businesses, events and the arts. Editing from one-minute promos to 26-minute YouTube episodes. Graduation, event, portrait and interior photography."),
    skill("Organisational skills", "Scheduling, staff coordination and daily operations as a guest coordinator."),
    skill("Communication skills", "Teaching and demonstrating games to convention visitors since 2017."),
  ],
});

const doc = new Document({
  creator: "Evan Leuck",
  title: "Evan Leuck - Curriculum vitae",
  description: "Curriculum vitae of Evan Leuck, photographer, videographer and editor",
  styles: {
    default: {
      document: { run: { font: FONT, size: 21, color: NAVY } },
      title: { run: { font: FONT, size: 56, bold: true, color: NAVY }, paragraph: { spacing: { before: 0, after: 40 }, keepNext: true } },
      heading1: { run: { font: FONT, size: 24, bold: true, color: DENIM }, paragraph: { spacing: { before: 300, after: 140 }, keepNext: true } },
    },
  },
  numbering: { config: [{ reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "\u2022", alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 300, hanging: 220 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: PAGE_W, height: PAGE_H }, margin: { top: MARGIN, bottom: MARGIN, left: MARGIN, right: MARGIN } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [
      new TextRun({ text: "Evan Leuck, curriculum vitae, page ", font: FONT, size: 17, color: SOFT }),
      new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 17, color: SOFT }),
      new TextRun({ text: " of ", font: FONT, size: 17, color: SOFT }),
      new TextRun({ children: [PageNumber.TOTAL_PAGES], font: FONT, size: 17, color: SOFT }),
    ] })] }) },
    children: [
      header,
      section("Profile"),
      para(run("Freelance photographer, videographer and editor since 2015, with a degree in Film and Visual Studies from Purdue University. Production assistant on television series and commercial shoots since 2019. Films, photographs and edits for small businesses, galleries, events and YouTube channels."), { spacing: { after: 160 } }),
      figures,

      section("Work experience"),
      entries([
        entry("2019 \u2013 present", "Production assistant", "Freelance, commercial and television productions, Indiana, United States", [
          "Assisted in filming episodes of 3 television series: Modern Marvels, Panic 911 and Should I Stay or Go?",
          "Worked on location on commercial shoots, including Aaron's Furniture and Tools of America.",
          "Worked on productions for major companies such as VISA.",
          "Recommended by multiple producers across Indiana.",
        ]),
        entry("2015 \u2013 present", "Freelance videographer and editor", "Self-employed, Indianapolis area, Indiana, United States", [
          "Produced business videos for EvanTodd Salon & Spa and The Sages' Shoppe, which led to increased sales.",
          "Produced films showcasing artwork for 3 galleries: Long-Sharp Gallery, Artists' Own and GumaeliusArt.",
          "Filmed conferences for the Women Like Us Foundation, a women's rights organisation.",
          "Publicised sporting events with the Big Ten Network as a Purdue student.",
          "Filmed racquetball tournaments to promote the events and their players.",
          "Long-form YouTube work, including a 26-minute episode for the APS Amplifier channel that passed 19,000 views in under three months (2026).",
        ]),
        entry("2015 \u2013 present", "Freelance photographer", "Self-employed, Indianapolis area, Indiana, United States", [
          "Graduation photographer for GradImages, covering ceremonies and posed portraits.",
          "Documented historical art pieces for Long-Sharp Gallery, preserving art that was otherwise unrecorded.",
          "Produced promotional photos for local businesses' social media.",
        ]),
        entry("11/2020 \u2013 06/2024", "Guest coordinator", "EvanTodd Salon & Spa, West Lafayette, Indiana, United States", [
          "Coordinated all guest services for a medium-sized business: scheduling, working with staff, opening and closing.",
          "Handled many of the day-to-day activities required to run the business.",
          "Worked with the owners to promote the business through video advertising.",
        ]),
      ]),

      section("Volunteering"),
      entries([
        entry("08/2017 \u2013 present", "Volunteer staff", "Bushiroad, Indianapolis, Indiana, United States", [
          "Demonstrated the company's games at conventions, growing the player base and sales.",
          "Promoted the company and its games around the convention floor.",
          "Taught participants the games and how to buy the products they wanted.",
        ]),
      ]),

      section("Education and training"),
      entries([
        entry("2017", "Bachelor of Arts, Film and Visual Studies", "Purdue University, West Lafayette, Indiana, United States", []),
      ]),

      section("Selected projects"),
      projects,

      section("Personal skills"),
      skills,
    ],
  }],
});

Packer.toBuffer(doc).then((buf) => {
  const file = path.join(OUT, "Evan-Leuck-CV.docx");
  fs.writeFileSync(file, buf);
  console.log("wrote", file, buf.length, "bytes");
});
