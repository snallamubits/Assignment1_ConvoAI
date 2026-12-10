"""Report repeated content inside each assembled document (run with KEEP_MD=1 builds).

Splits each _<doc>.md into sentences and table cells, normalises them, and lists every unit of
at least 45 characters that occurs more than once in the same document, plus near-duplicate
sentences (word-set Jaccard >= 0.8). Code blocks, the cover and test-inventory tables are skipped.

    python Assignment1_Deliverables/_build/find_duplicates.py
"""

import glob
import re
from collections import defaultdict
from pathlib import Path

BUILD = Path(__file__).resolve().parent


def units(md: str):
    md = re.sub(r"```.*?```", "", md, flags=re.S)
    md = re.sub(r'<div class="cover">.*?</div>', "", md, flags=re.S)
    md = md.split("### Test inventory")[0]
    out = []
    for line_no, line in enumerate(md.split("\n"), 1):
        if line.startswith("|"):
            parts = [c.strip() for c in line.strip("|").split("|")]
        else:
            parts = re.split(r"(?<=[.!?])\s+", line)
        for p in parts:
            norm = re.sub(r"[`*_#>]|\s+", " ", p).strip().lower()
            if len(norm) >= 45 and not set(norm) <= set("-| :"):
                out.append((line_no, norm))
    return out


for md in sorted(glob.glob(str(BUILD / "_*.md"))):
    us = units(open(md, encoding="utf-8").read())
    seen = defaultdict(list)
    for ln, u in us:
        seen[u].append(ln)
    exact = {u: l for u, l in seen.items() if len(l) > 1}
    near = []
    words = [(ln, u, set(re.findall(r"\w+", u))) for ln, u in us if len(u) >= 70]
    for i in range(len(words)):
        for j in range(i + 1, len(words)):
            a, b = words[i][2], words[j][2]
            if words[i][1] != words[j][1] and len(a & b) / len(a | b) >= 0.8:
                near.append((words[i][0], words[j][0], words[i][1][:110]))
    print(f"== {Path(md).name}: {len(exact)} exact, {len(near)} near")
    for u, l in sorted(exact.items(), key=lambda x: x[1][0]):
        print(f"   exact lines {l}: {u[:120]}")
    for a, b, u in near[:15]:
        print(f"   near  lines {a},{b}: {u}")
