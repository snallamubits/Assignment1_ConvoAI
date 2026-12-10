// Markdown -> Word (.docx) with docx-js. Usage: node build_docx.mjs doc.md out.docx "footer label"
// Handles: headings, paragraphs (bold, italic, code, links, <br>, <b>), bullet/numbered lists,
// GFM tables, code blocks, figures (![caption](img/x.png), wide ones on landscape pages),
// the cover block, page breaks (<div class="pb">) and chat transcripts (<div class="chat">).
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const { marked } = require("marked");
const d = require("docx");
const {
  Document, Packer, Paragraph, TextRun, ExternalHyperlink, HeadingLevel, AlignmentType,
  Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle, ImageRun, PageBreak,
  Footer, PageNumber, PageOrientation, LevelFormat, TableLayoutType,
} = d;

const [mdPath, outPath, label = "Assignment 1"] = process.argv.slice(2);
const baseDir = path.dirname(path.resolve(mdPath));
const LAND = ["fig2_class_dialogue", "fig3_class_domain", "fig4_sequence_turn"];
const FONT = "Calibri", MONO = "Consolas", BLUE = "12305A";
const PORTRAIT = { width: 11906, height: 16838 };           // A4 in DXA
const MARGIN = 1134;                                          // 2 cm
const TEXT_W = PORTRAIT.width - 2 * MARGIN;                   // 9638 DXA
const LAND_TEXT_W = PORTRAIT.height - 2 * MARGIN;

// ---------------------------------------------------------------- inline
const decode = (s) => s.replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">")
  .replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&nbsp;/g, " ");

function inlineRuns(tokens, style = {}) {
  const out = [];
  for (const t of tokens || []) {
    switch (t.type) {
      case "text":
        if (t.tokens) out.push(...inlineRuns(t.tokens, style));
        else out.push(new TextRun({ text: decode(t.text), ...style }));
        break;
      case "escape": out.push(new TextRun({ text: decode(t.text), ...style })); break;
      case "strong": out.push(...inlineRuns(t.tokens, { ...style, bold: true })); break;
      case "em": out.push(...inlineRuns(t.tokens, { ...style, italics: true })); break;
      case "codespan":
        out.push(new TextRun({ text: decode(t.text), ...style, font: MONO,
          size: Math.round((style.size || 20) * 0.9), shading: { type: ShadingType.CLEAR, fill: "F1F3F6" } }));
        break;
      case "br": out.push(new TextRun({ break: 1 })); break;
      case "link":
        out.push(new ExternalHyperlink({ link: t.href,
          children: inlineRuns(t.tokens, { ...style, color: "1F5FAD", underline: {} }) }));
        break;
      case "html": {
        const h = t.text.toLowerCase();
        if (h.startsWith("<br")) out.push(new TextRun({ break: 1 }));
        else if (h === "<b>") style = { ...style, bold: true };
        else if (h === "</b>") style = { ...style, bold: false };
        else if (h.startsWith('<span class="meta">')) style = { ...style, italics: true, color: "666666", size: 16 };
        else if (h === "</span>") style = { ...style, italics: false, color: undefined, size: undefined };
        break;
      }
      default:
        if (t.text) out.push(new TextRun({ text: decode(t.text), ...style }));
    }
  }
  return out;
}

// HTML snippets inside block html (cover lines): turn <br>, <b> into runs
function htmlRuns(html, style = {}) {
  const parts = html.replace(/<\/?p[^>]*>/g, "").split(/(<br\s*\/?>|<\/?b>)/i);
  const runs = [];
  let bold = false;
  for (const p of parts) {
    if (/^<br/i.test(p)) runs.push(new TextRun({ break: 1 }));
    else if (/^<b>$/i.test(p)) bold = true;
    else if (/^<\/b>$/i.test(p)) bold = false;
    else if (p.trim()) runs.push(new TextRun({ text: decode(p.replace(/<[^>]+>/g, "")), bold, ...style }));
  }
  return runs;
}

// ---------------------------------------------------------------- blocks
const sections = [];
let current = { land: false, children: [] };
let chat = false, cover = false;
const push = (x) => current.children.push(x);

function newSection(land) {
  if (current.children.length) sections.push(current);
  current = { land, children: [] };
}

function para(runs, opts = {}) {
  return new Paragraph({ children: runs, spacing: { after: 100 }, ...opts });
}

const HEAD = { 1: HeadingLevel.HEADING_1, 2: HeadingLevel.HEADING_1, 3: HeadingLevel.HEADING_2,
  4: HeadingLevel.HEADING_3, 5: HeadingLevel.HEADING_4, 6: HeadingLevel.HEADING_4 };

function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20), data: b };
}

function figure(src, caption) {
  const name = path.basename(src, ".png");
  const land = LAND.includes(name);
  const file = path.join(baseDir, src);
  const { w, h, data } = pngSize(file);
  // available area in pixels at 96 dpi (1 DXA = 1/1440 in)
  const maxW = ((land ? LAND_TEXT_W : TEXT_W) / 1440) * 96;
  const maxH = ((land ? 6.2 : 8.6) * 96);
  const scale = Math.min(maxW / w, maxH / h);
  if (land) {
    const prev = current.children[current.children.length - 1];
    const heading = prev && prev.__heading ? current.children.pop() : null;
    newSection(true);
    if (heading) push(heading);
  }
  push(new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 60 },
    children: [new ImageRun({ type: "png", data, transformation: { width: Math.round(w * scale), height: Math.round(h * scale) } })] }));
  push(new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 },
    children: [new TextRun({ text: caption, italics: true, size: 18, color: "333333" })] }));
  if (land) newSection(false);
}

function colWidths(rows, total) {
  const n = rows[0].length;
  const len = Array(n).fill(4);
  for (const r of rows) r.forEach((c, i) => { len[i] = Math.max(len[i], Math.min(60, c.length)); });
  const sum = len.reduce((a, b) => a + b, 0);
  const w = len.map((l) => Math.max(700, Math.floor((l / sum) * total)));
  const diff = total - w.reduce((a, b) => a + b, 0);
  w[w.indexOf(Math.max(...w))] += diff;
  return w;
}

function table(t) {
  const total = current.land ? LAND_TEXT_W : TEXT_W;
  const raw = [t.header.map((c) => c.text), ...t.rows.map((r) => r.map((c) => c.text))];
  const widths = colWidths(raw, total);
  const border = { style: BorderStyle.SINGLE, size: 4, color: "8A94A3" };
  const borders = { top: border, bottom: border, left: border, right: border };
  const mk = (cells, header) => new TableRow({ tableHeader: header, cantSplit: true,
    children: cells.map((c, i) => new TableCell({
      width: { size: widths[i], type: WidthType.DXA }, borders,
      shading: header ? { type: ShadingType.CLEAR, fill: "E3EAF4" } : undefined,
      margins: { top: 40, bottom: 40, left: 80, right: 80 },
      children: [new Paragraph({ spacing: { after: 0 },
        children: inlineRuns(c.tokens, { size: 17, bold: header || undefined }) })],
    })) });
  push(new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: widths,
    layout: TableLayoutType.FIXED, rows: [mk(t.header, true), ...t.rows.map((r) => mk(r, false))] }));
  push(new Paragraph({ spacing: { after: 120 }, children: [] }));
}

function list(t, level = 0) {
  for (const item of t.items) {
    let first = true;
    for (const sub of item.tokens) {
      if (sub.type === "list") { list(sub, level + 1); continue; }
      const runs = sub.type === "text" || sub.type === "paragraph" ? inlineRuns(sub.tokens || [{ type: "text", text: sub.text }]) : [];
      if (!runs.length) continue;
      push(new Paragraph({ children: runs, spacing: { after: 60 },
        numbering: first ? { reference: t.ordered ? `num${numCount}` : "bullets", level } : undefined,
        indent: first ? undefined : { left: 720 * (level + 1) } }));
      first = false;
    }
  }
}
let numCount = 0;
const numConfigs = [];

function block(t) {
  switch (t.type) {
    case "heading": {
      if (t.depth === 1) {
        const p = new Paragraph({ heading: HeadingLevel.TITLE, children: inlineRuns(t.tokens), spacing: { after: 200 } });
        push(p); break;
      }
      const p = new Paragraph({ heading: HEAD[t.depth], children: inlineRuns(t.tokens) });
      p.__heading = true; push(p); break;
    }
    case "paragraph": {
      const img = t.tokens.length === 1 && t.tokens[0].type === "image" ? t.tokens[0] : null;
      if (img) { figure(img.href, img.text); break; }
      const opts = chat ? { indent: { left: 280 }, shading: { type: ShadingType.CLEAR, fill: "F6F8FB" },
        border: { left: { style: BorderStyle.SINGLE, size: 18, color: BLUE, space: 6 } }, spacing: { after: 60 } } : {};
      push(para(inlineRuns(t.tokens, chat ? { size: 19 } : {}), opts)); break;
    }
    case "list":
      if (t.ordered) { numCount += 1; numConfigs.push(`num${numCount}`); }
      list(t); break;
    case "table": table(t); break;
    case "code": {
      const lines = t.text.split("\n");
      lines.forEach((line, i) => push(new Paragraph({
        spacing: { after: 0, before: i === 0 ? 80 : 0 }, keepLines: true,
        shading: { type: ShadingType.CLEAR, fill: "F1F3F6" },
        children: [new TextRun({ text: line.replace(/\t/g, "    ") || " ", font: MONO, size: 16 })] })));
      push(new Paragraph({ spacing: { after: 120 }, children: [] }));
      break;
    }
    case "html": {
      const h = t.text.trim();
      if (h.startsWith('<div class="pb">')) { push(new Paragraph({ children: [new PageBreak()] })); break; }
      if (h.startsWith('<div class="cover">')) { cover = true; push(new Paragraph({ spacing: { before: 2400 }, children: [] })); break; }
      if (h.startsWith('<div class="chat">')) { chat = true; break; }
      if (h.startsWith("</div>")) { chat = false; cover = false; break; }
      if (h.startsWith("<p")) {
        const cls = (h.match(/class="(\w+)"/) || [])[1];
        push(para(htmlRuns(h, { size: cls === "course" ? 22 : 22, color: cls === "course" ? "555555" : "333333" }),
          { spacing: { after: 200 } }));
      }
      break;
    }
    case "hr": push(new Paragraph({ border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: "BBBBBB", space: 1 } }, children: [] })); break;
    case "blockquote": t.tokens.forEach(block); break;
    case "space": break;
    default: if (t.text) push(para([new TextRun(decode(t.text))]));
  }
}

const md = fs.readFileSync(mdPath, "utf8").split("\r\n").join("\n");
marked.lexer(md, { gfm: true }).forEach(block);
sections.push(current);

const footer = () => new Footer({ children: [new Paragraph({
  border: { top: { style: BorderStyle.SINGLE, size: 4, color: "BBBBBB", space: 4 } },
  children: [new TextRun({ text: `RecurTrack · Group 17 · ${label}\tPage `, size: 16, color: "666666" }),
    new TextRun({ children: [PageNumber.CURRENT], size: 16, color: "666666" }),
    new TextRun({ text: " of ", size: 16, color: "666666" }),
    new TextRun({ children: [PageNumber.TOTAL_PAGES], size: 16, color: "666666" })],
  tabStops: [{ type: "right", position: TEXT_W }] })] });

const heading = (size, before) => ({ run: { font: FONT, size, bold: true, color: BLUE },
  paragraph: { spacing: { before, after: 120 }, keepNext: true, keepLines: true } });

const doc = new Document({
  creator: "Group 17", title: label,
  styles: {
    default: { document: { run: { font: FONT, size: 20 } } },
    paragraphStyles: [
      { id: "Title", name: "Title", basedOn: "Normal", next: "Normal", run: { font: FONT, size: 48, bold: true, color: BLUE }, paragraph: { spacing: { before: 0, after: 200 } } },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, ...heading(30, 360),
        paragraph: { spacing: { before: 360, after: 160 }, keepNext: true, keepLines: true, outlineLevel: 0,
          border: { bottom: { style: BorderStyle.SINGLE, size: 8, color: BLUE, space: 2 } } } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, ...heading(24, 280), paragraph: { spacing: { before: 280, after: 120 }, keepNext: true, keepLines: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true, ...heading(21, 220), paragraph: { spacing: { before: 220, after: 100 }, keepNext: true, keepLines: true, outlineLevel: 2 } },
      { id: "Heading4", name: "Heading 4", basedOn: "Normal", next: "Normal", quickFormat: true, ...heading(20, 180), paragraph: { spacing: { before: 180, after: 80 }, keepNext: true, keepLines: true, outlineLevel: 3 } },
    ],
  },
  numbering: { config: [
    { reference: "bullets", levels: [0, 1, 2].map((level) => ({ level, format: LevelFormat.BULLET, text: ["•", "◦", "▪"][level],
      alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720 * (level + 1) - 360, hanging: 300 } } } })) },
    ...numConfigs.map((ref) => ({ reference: ref, levels: [0, 1].map((level) => ({ level, format: LevelFormat.DECIMAL,
      text: `%${level + 1}.`, alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720 * (level + 1) - 360, hanging: 360 } } } })) })),
  ] },
  sections: sections.map((s) => ({
    properties: { page: { size: { width: PORTRAIT.width, height: PORTRAIT.height,
      orientation: s.land ? PageOrientation.LANDSCAPE : PageOrientation.PORTRAIT },
      margin: { top: MARGIN, bottom: MARGIN, left: MARGIN, right: MARGIN } } },
    footers: { default: footer() },
    children: s.children,
  })),
});

fs.writeFileSync(outPath, await Packer.toBuffer(doc));
console.log("wrote", outPath);
