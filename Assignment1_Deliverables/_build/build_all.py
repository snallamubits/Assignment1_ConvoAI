"""Assemble every deliverable document and write it as a Word file (.docx) into its folder.

    python Assignment1_Deliverables/_build/build_all.py            (from the repository root)

Steps: regenerate the code profile, test inventory and commit tables from the source tree;
expand the ``@include`` directives of each ``sections/<doc>.md``; write ``_<doc>.md`` next to
this script (so ``img/`` resolves); then call ``build_docx.mjs`` (marked + docx-js).
Set KEEP_MD=1 to keep the assembled ``_<doc>.md`` files for review.

``@include <path> [key=value ...]`` options:
    title=, sub=      fill {{title}} / {{sub}} in the included template (cover.md)
    demote=N          add N '#' to every Markdown heading (code blocks untouched)
    skipfirst=1       drop the first heading line of the included file (its own title)
    stopat="## 9."    stop before the first line starting with this text
    section="## 7."   include only the section that starts with this heading
    code=1            include the file verbatim inside a code block

Node needs the packages ``marked`` and ``docx`` (``mermaid`` and ``puppeteer-core`` only to re-render diagrams); set NODE_DIR to a folder whose
``node_modules`` holds them (default: the scratch folder used while building).
"""

from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

BUILD = Path(__file__).resolve().parent
ROOT = BUILD.parents[1]
SECTIONS = BUILD / "sections"
NODE_DIR = Path(os.environ.get(
    "NODE_DIR",
    r"C:\Users\saravanan.nallamuthu\AppData\Local\Temp\claude\s\856695807959\scratchpad\mm"))

# (section file, output .docx relative to Assignment1_Deliverables, footer label)
DOCS = [
    ("D1.md", "D1_Problem_and_Use_Cases/D1_Problem_and_Use_Cases.docx", "D1 Problem definition and use cases"),
    ("D2.md", "D2_Architecture_and_Design/D2_Architecture_and_Design.docx", "D2 Architecture and design"),
    ("D3.md", "D3_Working_Core_Implementation/D3_Working_Core_Implementation.docx", "D3 Working core implementation"),
    ("D4.md", "D4_Tests_and_Limitations/D4_Tests_and_Limitations.docx", "D4 Tests and limitations"),
    ("D5.md", "D5_Member_Owned_Implementation/D5_Member_Owned_Implementation.docx", "D5 Member-owned implementation"),
    ("technical_report.md", "Technical_Report/Technical_Report.docx", "Technical report"),
    ("Video.md", "Video_Demonstration/Video_Demonstration_Plan.docx", "Video demonstration plan"),
    ("Submission.md", "Submission_Package/Submission_Package.docx", "Submission package"),
]
INCLUDE = re.compile(r"^@include\s+(.*)$")
FENCE = re.compile(r"^(```|~~~)")


def parse_opts(spec: str) -> tuple[str, dict[str, str]]:
    parts = shlex.split(spec, posix=True)
    return parts[0], dict(p.split("=", 1) for p in parts[1:])


def transform(text: str, opts: dict[str, str]) -> str:
    if opts.get("code"):
        return "```\n" + text.rstrip() + "\n```"
    for key in ("title", "sub"):
        text = text.replace("{{%s}}" % key, opts.get(key, ""))
    lines = text.replace("\r\n", "\n").split("\n")
    if "section" in opts:
        start = next(i for i, l in enumerate(lines) if l.startswith(opts["section"]))
        level = len(lines[start]) - len(lines[start].lstrip("#"))
        end = next((i for i in range(start + 1, len(lines))
                    if re.match(r"^#{1,%d} " % level, lines[i])), len(lines))
        lines = lines[start:end]
    if "stopat" in opts:
        cut = next((i for i, l in enumerate(lines) if l.startswith(opts["stopat"])), len(lines))
        lines = lines[:cut]
    if opts.get("skipfirst"):
        first = next(i for i, l in enumerate(lines) if l.startswith("#"))
        lines = lines[:first] + lines[first + 1:]
    demote = int(opts.get("demote", 0))
    if demote:
        in_code = False
        for i, l in enumerate(lines):
            if FENCE.match(l):
                in_code = not in_code
            elif not in_code and re.match(r"^#{1,6} ", l):
                lines[i] = "#" * demote + l
    return "\n".join(lines)


def expand(path: Path, depth: int = 0) -> str:
    out = []
    for line in path.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n"):
        m = INCLUDE.match(line)
        if not m:
            out.append(line)
            continue
        target, opts = parse_opts(m.group(1))
        child = (path.parent / target).resolve()
        body = expand(child, depth + 1) if child.suffix == ".md" and not opts.get("code") \
            else child.read_text(encoding="utf-8")
        out.append(transform(body, opts))
    return "\n".join(out)


def main() -> int:
    py = [sys.executable, "-I", "-X", "utf8"]
    for script, target in (("code_profile.py", "code_profile.md"), ("test_inventory.py", "test_inventory.md")):
        with open(SECTIONS / target, "w", encoding="utf-8") as fh:
            subprocess.run([*py, str(BUILD / script)], cwd=ROOT, stdout=fh, check=True)
    subprocess.run([*py, str(BUILD / "commit_evidence.py")], cwd=ROOT, check=True)

    shutil.copy(BUILD / "build_docx.mjs", NODE_DIR / "build_docx.mjs")
    only = set(sys.argv[1:])
    for src, pdf, label in DOCS:
        if only and src not in only:
            continue
        md = BUILD / f"_{Path(src).stem}.md"
        md.write_text(expand(SECTIONS / src), encoding="utf-8")
        out = BUILD.parent / pdf
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["node", str(NODE_DIR / "build_docx.mjs"), str(md), str(out), label], check=True)
        if not os.environ.get("KEEP_MD"):
            md.unlink()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
