// Renders every diagrams/*.mmd to a 2x PNG with Mermaid in headless Chrome.
// Usage: node render_diagrams.mjs <diagrams_dir> <out_dir>   (needs: npm i mermaid puppeteer-core)
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const puppeteer = (await import("puppeteer-core")).default;
const mermaidJs = fs.readFileSync(require.resolve("mermaid/dist/mermaid.min.js"), "utf8");
const [src, out] = process.argv.slice(2);
const CHROME = process.env.CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
fs.mkdirSync(out, { recursive: true });
const browser = await puppeteer.launch({ executablePath: CHROME, headless: "new" });
for (const f of fs.readdirSync(src).filter((f) => f.endsWith(".mmd"))) {
  const code = fs.readFileSync(path.join(src, f), "utf8");
  const page = await browser.newPage();
  await page.setViewport({ width: 1400, height: 900, deviceScaleFactor: 2 });
  await page.setContent(`<html><body style="margin:0;background:#fff"><div id="g" style="display:inline-block;padding:12px"></div></body></html>`);
  await page.addScriptTag({ content: mermaidJs });
  const err = await page.evaluate(async (code) => {
    try {
      mermaid.initialize({ startOnLoad: false, theme: "neutral", securityLevel: "loose",
        fontFamily: "Arial, Helvetica, sans-serif", flowchart: { htmlLabels: true, useMaxWidth: false },
        sequence: { useMaxWidth: false }, class: { useMaxWidth: false }, state: { useMaxWidth: false } });
      const { svg } = await mermaid.render("d", code);
      document.getElementById("g").innerHTML = svg;
      return svg;
    } catch (e) { return String(e.message || e); }
  }, code);
  const isErr = typeof err === "string" && !err.startsWith("<svg");
  if (!isErr) fs.writeFileSync(path.join(out, f.replace(".mmd", ".svg")), err);
  if (isErr) { console.error(f, "FAILED:", err); await page.close(); continue; }
  const el = await page.$("#g");
  await el.screenshot({ path: path.join(out, f.replace(".mmd", ".png")) });
  console.log("ok", f);
  await page.close();
}
await browser.close();
