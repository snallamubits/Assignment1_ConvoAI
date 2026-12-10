// Markdown -> HTML (marked) -> PDF (headless Chrome). Usage: node build_pdf.mjs doc.md out.pdf "footer label"
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const { marked } = require("marked");
const puppeteer = (await import("puppeteer-core")).default;
const [mdPath, pdfPath, label = "Assignment 1"] = process.argv.slice(2);
const CHROME = process.env.CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const css = `
@page land { size: A4 landscape; margin: 14mm 12mm 16mm 12mm; }
@page { size: A4; margin: 18mm 15mm 18mm 15mm; }
body { font-family: "Segoe UI", Arial, sans-serif; font-size: 10pt; line-height: 1.45; color: #1a1a1a; }
h1 { font-size: 24pt; margin: 0 0 4pt; color: #12305a; }
h2 { font-size: 15pt; color: #12305a; border-bottom: 1.5px solid #12305a; padding-bottom: 2pt; margin: 18pt 0 8pt; break-after: avoid; }
h3 { font-size: 11.5pt; color: #12305a; margin: 14pt 0 5pt; break-after: avoid; }
p { margin: 5pt 0; } li { margin: 2pt 0; }
table { border-collapse: collapse; width: 100%; margin: 7pt 0; font-size: 8.6pt; break-inside: auto; }
th, td { border: 0.8px solid #8a94a3; padding: 3pt 5pt; vertical-align: top; text-align: left; }
th { background: #e3eaf4; } tr { break-inside: avoid; }
code { font-family: Consolas, monospace; font-size: 8.6pt; background: #f1f3f6; padding: 0 2pt; border-radius: 2px; }
pre { background: #f1f3f6; border: 1px solid #d5dae1; padding: 6pt 8pt; font-size: 8.2pt; white-space: pre-wrap; break-inside: avoid; }
pre code { background: none; padding: 0; }
figure { margin: 8pt 0; text-align: center; break-inside: avoid; }
figure.land { page: land; break-before: page; break-after: page; }
figure.port { break-inside: avoid; }
figure.land h3 { text-align: left; margin-top: 0; }
figcaption { font-size: 9pt; font-style: italic; color: #333; margin-top: 4pt; }
figure.land img { max-height: 160mm; max-width: 100%; }
figure.port img { max-height: 225mm; max-width: 100%; }
img { max-width: 100%; display: block; margin: 6pt auto 2pt; object-fit: contain; }
.cover { margin-top: 38mm; } .course { color: #555; font-size: 11pt; } .sub { font-size: 11pt; color: #333; margin-bottom: 14pt; }
.pb { break-after: page; }
.chat { border-left: 3px solid #12305a; background: #f6f8fb; padding: 2pt 9pt; margin: 4pt 0 9pt; break-inside: avoid; font-size: 9pt; }
.meta { color: #666; font-size: 8pt; font-style: italic; }
`;
const LAND = ["fig2_class_dialogue", "fig3_class_domain", "fig4_sequence_turn"];
let md = fs.readFileSync(mdPath, "utf8").split("\r\n").join("\n");
// landscape figures carry their section heading so it is not stranded on the previous page
md = md.replace(/^(### .*)\n\n!\[(.*?)\]\((img\/(\w+)\.png)\)$/gm, (m, h, cap, src, name) =>
  LAND.includes(name) ? `<figure class="land"><h3>${h.slice(4)}</h3><img src="${src}"><figcaption>${cap}</figcaption></figure>` : m);
md = md.replace(/^!\[(.*?)\]\((img\/(\w+)\.png)\)$/gm, (_, cap, src, name) =>
  `<figure class="${LAND.includes(name) ? "land" : "port"}"><img src="${src}"><figcaption>${cap}</figcaption></figure>`);
const body = marked.parse(md, { gfm: true, breaks: false });
const html = `<!doctype html><html><head><meta charset="utf-8"><title>RecurTrack Technical Report</title><style>${css}</style></head><body>${body}</body></html>`;
const htmlPath = path.join(path.dirname(path.resolve(mdPath)), "_report.html");
fs.writeFileSync(htmlPath, html);
const browser = await puppeteer.launch({ executablePath: CHROME, headless: "new" });
const page = await browser.newPage();
await page.goto(pathToFileURL(htmlPath).href, { waitUntil: "networkidle0" });
await page.pdf({ path: pdfPath, printBackground: true, displayHeaderFooter: true,
  headerTemplate: "<span></span>",
  footerTemplate: `<div style="width:100%;font-size:8px;color:#666;padding:0 15mm;display:flex;justify-content:space-between"><span>RecurTrack · Group 17 · ${label}</span><span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span></div>`,
  preferCSSPageSize: true });
await browser.close();
fs.unlinkSync(htmlPath);
console.log("wrote", pdfPath);
