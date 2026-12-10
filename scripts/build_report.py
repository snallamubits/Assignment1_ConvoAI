"""Build the technical report (.md → .docx and .pdf) from the docs (shared, all members).

    python -m scripts.build_report

The report is assembled from the same Markdown files as the repository docs, so the two
cannot drift:

    front.md (cover, abstract) → 01 problem → 02 architecture → design.md → 03 implementation
    → 05 transcripts → 04 testing → 06 limitations/Phase II → 07 contribution matrix
    → back.md (links, references) → 09 AI disclosure

Assembly rules: each doc's own title is replaced by the report's section title; manual
heading numbers are removed (pandoc numbers sections); Mermaid blocks are replaced by the
exported PNG figure named in their caption; tables are renumbered in report order;
screenshots listed as ``[TODO: insert `x.png`]`` are embedded once the file exists in
``docs/evidence/screenshots/``.

Outputs (in ``docs/report/``): ``Technical_Report.md``, ``Technical_Report.docx`` (pandoc,
with a reference document that adds table borders and fonts) and ``Technical_Report.pdf``
(pandoc HTML printed by headless Chrome). Requires pandoc and Google Chrome.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DOCS = REPO_ROOT / "docs"
REPORT_DIR = DOCS / "report"
DIAGRAMS = DOCS / "diagrams"
SCREENSHOTS = DOCS / "evidence" / "screenshots"
CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

# (file, report section title or None to keep the file's own top-level headings)
PARTS: list[tuple[Path, str | None]] = [
    (REPORT_DIR / "front.md", None),
    (DOCS / "01_problem_and_use_cases.md", "Problem Definition, Use Cases and Objectives"),
    (DOCS / "02_architecture.md", "Architecture and Data Flow"),
    (REPORT_DIR / "design.md", None),
    (DOCS / "03_implementation.md", "Implementation"),
    (DOCS / "05_transcripts.md", "Conversation Transcripts"),
    (DOCS / "04_testing_and_results.md", "Test Cases and Results"),
    (DOCS / "06_limitations_and_phase2.md", "Limitations and Phase II Extension"),
    (DOCS / "07_contribution_matrix.md", "Individual Contribution Matrix"),
    (REPORT_DIR / "back.md", None),
    (DOCS / "09_ai_assistance_disclosure.md", "AI Assistance Disclosure"),
]

HEADING_NUMBER = re.compile(r"^(#{2,6})\s+\d+(?:\.\d+)*\.?\s+", re.MULTILINE)
FIGURE_SVG = re.compile(r"docs/diagrams/(fig\w+)\.svg")
MERMAID = re.compile(r"```mermaid\n.*?```", re.DOTALL)
IMAGE_SVG = re.compile(r"!\[([^\]]*)\]\(diagrams/(fig\w+)\.svg\)")
TABLE_CAPTION = re.compile(r"^\*?Table [\w.-]+[.:]\s*(.*?)\*?$", re.MULTILINE)
SCREENSHOT_TODO = re.compile(r"\[TODO: insert `(?:docs/evidence/screenshots/)?([\w.-]+\.png)`\]")

CSS = """
@page { size: A4; margin: 18mm 16mm; }
body { font-family: Arial, Helvetica, sans-serif; font-size: 10.5pt; line-height: 1.4;
       color: #111; max-width: none; margin: 0; }
h1 { font-size: 17pt; border-bottom: 2px solid #333; padding-bottom: 4px;
     break-before: page; margin-top: 0; }
h1.unnumbered:first-of-type { break-before: avoid; }
h2 { font-size: 13pt; margin-top: 18px; } h3 { font-size: 11.5pt; }
h1, h2, h3 { break-after: avoid; }
table { border-collapse: collapse; width: 100%; font-size: 8.6pt; margin: 8px 0 14px;
        break-inside: auto; }
th, td { border: 1px solid #999; padding: 3px 5px; vertical-align: top;
         overflow-wrap: anywhere; }
th { background: #eef1f5; }
tr { break-inside: avoid; }
code { font-size: 8.8pt; background: #f4f4f4; padding: 0 2px; overflow-wrap: anywhere; }
pre { background: #f6f6f6; padding: 8px; font-size: 8.4pt; white-space: pre-wrap;
      break-inside: avoid; }
img { max-width: 100%; break-inside: avoid; }
em { color: #333; }
nav#TOC { break-before: page; break-after: page; }
p.caption { break-after: avoid; margin-bottom: 2px; }
nav#TOC ul { list-style: none; padding-left: 14px; }
header#title-block-header { display: none; }
"""


def _section_body(text: str, title: str | None) -> str:
    """Replace the file's H1 with the report title (or keep it) and drop heading numbers."""
    if title is not None:
        lines = text.splitlines()
        first_h1 = next(i for i, line in enumerate(lines) if line.startswith("# "))
        text = "\n".join([f"# {title}", *lines[first_h1 + 1 :]])
    return HEADING_NUMBER.sub(r"\1 ", text)


def _figures(text: str) -> str:
    """Mermaid block after a caption naming an SVG → that figure's PNG; SVG images → PNG."""
    out, pos = [], 0
    for caption in FIGURE_SVG.finditer(text):
        block = MERMAID.search(text, caption.end())
        if block is None or text.count("\n\n", caption.end(), block.start()) > 1:
            continue
        png = f"../diagrams/{caption.group(1)}.png"  # relative to docs/report
        out += [text[pos : block.start()], f"![]({png}){{width=100%}}"]
        pos = block.end()
    text = "".join([*out, text[pos:]])
    return IMAGE_SVG.sub(lambda m: f"![](../diagrams/{m.group(2)}.png){{width=100%}}", text)


def _renumber_tables(text: str) -> str:
    counter = iter(range(1, 1000))
    return TABLE_CAPTION.sub(lambda m: f"*Table {next(counter)}. {m.group(1).rstrip('*')}*", text)


def _screenshots(text: str) -> str:
    def embed(m: re.Match[str]) -> str:
        if not (SCREENSHOTS / m.group(1)).is_file():
            return m.group(0)
        return f"![](../evidence/screenshots/{m.group(1)}){{width=90%}}"

    return SCREENSHOT_TODO.sub(embed, text)


def assemble() -> str:
    """The whole report as one Markdown document."""
    sections = [_section_body(p.read_text(encoding="utf-8"), t) for p, t in PARTS]
    text = "\n\n".join(sections)
    text = _figures(text)
    text = _renumber_tables(text)
    text = _screenshots(text)
    text = text.replace("<sub>", "*").replace("</sub>", "*")  # transcript captions
    return text + "\n"


def todos(text: str) -> list[str]:
    """Every ``[TODO: ...]`` left in the report, in order (for the final checklist)."""
    return re.findall(r"\[TODO:[^\]]*\]", text)


def reference_docx(workdir: Path) -> Path:
    """pandoc's default reference.docx with Arial fonts and bordered tables."""
    ref = workdir / "reference.docx"
    data = subprocess.run(
        ["pandoc", "--print-default-data-file", "reference.docx"],
        capture_output=True,
        check=True,
    ).stdout
    ref.write_bytes(data)
    patched = workdir / "patched.docx"
    borders = (
        "<w:tblBorders>"
        + "".join(
            f'<w:{side} w:val="single" w:sz="4" w:space="0" w:color="999999"/>'
            for side in ("top", "left", "bottom", "right", "insideH", "insideV")
        )
        + "</w:tblBorders>"
    )
    with zipfile.ZipFile(ref) as src, zipfile.ZipFile(patched, "w", zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            content = src.read(item.filename)
            if item.filename == "word/styles.xml":
                xml = content.decode("utf-8")
                xml = re.sub(r'w:ascii="[^"]*"', 'w:ascii="Arial"', xml)
                xml = re.sub(r'w:hAnsi="[^"]*"', 'w:hAnsi="Arial"', xml)
                xml = re.sub(r'w:asciiTheme="[^"]*"', "", xml)
                xml = re.sub(r'w:hAnsiTheme="[^"]*"', "", xml)
                xml = re.sub(
                    r'(<w:style w:type="table"[^>]*w:styleId="Table">.*?<w:tblPr>)',
                    lambda m: m.group(1) + borders,
                    xml,
                    count=1,
                    flags=re.DOTALL,
                )
                content = xml.encode("utf-8")
            dst.writestr(item, content)
    return patched


def _arrange_html(html: str) -> str:
    """Put the table of contents after the cover and abstract; keep captions with tables."""
    toc = re.search(r'<nav id="TOC".*?</nav>', html, re.DOTALL)
    rest = html.replace(toc.group(0), "", 1) if toc else html
    first_numbered = re.search(r"<h1 data-number=", rest)  # pandoc --number-sections
    if toc and first_numbered:
        at = first_numbered.start()
        html = rest[:at] + toc.group(0) + rest[at:]
    return re.sub(r"<p><em>(Table|Figure) ", r'<p class="caption"><em>\1 ', html)


def build(md_text: str, pdf: bool = True) -> dict[str, Path]:
    """Write the .md, .docx and (optionally) .pdf; returns their paths."""
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    md = REPORT_DIR / "Technical_Report.md"
    md.write_text(md_text, encoding="utf-8")
    out = {"md": md}
    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)
        docx = REPORT_DIR / "Technical_Report.docx"
        common = ["pandoc", md.name, "--from", "markdown", "--number-sections", "--toc"]
        subprocess.run(
            [*common, "--reference-doc", str(reference_docx(tmpdir)), "-o", str(docx)],
            check=True,
            cwd=REPORT_DIR,  # image paths are relative to docs/report
        )
        out["docx"] = docx
        if pdf:
            css = tmpdir / "report.css"
            css.write_text(CSS, encoding="utf-8")
            html = tmpdir / "report.html"
            subprocess.run(
                [
                    *common,
                    "--standalone",
                    "--embed-resources",
                    "--css",
                    str(css),
                    "--metadata",
                    "title=RecurTrack Technical Report",
                    "--toc-depth=2",
                    "-o",
                    str(html),
                ],
                check=True,
                cwd=REPORT_DIR,
            )
            html.write_text(_arrange_html(html.read_text(encoding="utf-8")), encoding="utf-8")
            pdf_path = REPORT_DIR / "Technical_Report.pdf"
            subprocess.run(
                [
                    str(CHROME),
                    "--headless",
                    "--disable-gpu",
                    "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf_path}",
                    html.as_uri(),
                ],
                check=True,
                capture_output=True,
            )
            out["pdf"] = pdf_path
    return out


def main(argv: list[str] | None = None) -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--no-pdf", action="store_true", help="skip the Chrome PDF step")
    args = parser.parse_args(argv)
    if shutil.which("pandoc") is None:
        raise SystemExit("pandoc is required (brew install pandoc)")
    if not args.no_pdf and not CHROME.is_file():
        raise SystemExit(f"Google Chrome not found at {CHROME}; use --no-pdf")
    text = assemble()
    paths = build(text, pdf=not args.no_pdf)
    for kind, path in paths.items():
        print(f"{kind}: {path.relative_to(REPO_ROOT)}")
    remaining = todos(text)
    print(f"{len(remaining)} TODO placeholders remain")


if __name__ == "__main__":
    main()
