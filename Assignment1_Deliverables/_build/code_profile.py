"""Generate the code-profile section (module sizes, file inventory) from the source tree.

Usage (from the repository root): python Assignment1_Deliverables/_build/code_profile.py > Assignment1_Deliverables/_build/sections/code_profile.md
"""

import ast
import glob
import re

OWN = {
    "M1": ["src/recurtrack/nlu/"],
    "M2": ["src/recurtrack/detection/", "src/recurtrack/schemas.py"],
    "M3": ["src/recurtrack/dialogue/"],
    "M4": ["src/recurtrack/llm/", "src/recurtrack/ui/", "src/recurtrack/config.py",
           "src/recurtrack/service.py", "src/recurtrack/api.py"],
}
SCRIPTS = {
    "M1": ["build_nlu_data", "evaluate_nlu", "evaluate_llm_nlu"],
    "M2": ["generate_statements", "evaluate_detection"],
    "M3": [],
    "M4": ["run_transcripts", "build_evidence", "check_secrets", "build_report", "metrics_io"],
}
TESTS = {"M1": "test_m1_nlu.py", "M2": "test_m2_detection.py",
         "M3": "test_m3_dialogue.py", "M4": "test_m4_integration.py"}
COLLECTED = {"M1": 59, "M2": 50, "M3": 44, "M4": 57}
NAMES = {"M1": "Bharath M", "M2": "Rakeshkumar Pudi", "M3": "Saravanan Nallamuthu",
         "M4": "Shweta Gaur", "shared": "all"}


def norm(path):
    return path.replace("\\", "/")


def owner(path):
    p = norm(path)
    for m, prefixes in OWN.items():
        if any(p.startswith(x) for x in prefixes):
            return m
    for m, names in SCRIPTS.items():
        if any(p.endswith("/" + n + ".py") for n in names):
            return m
    return "shared"


def loc(src):
    return sum(1 for line in src.splitlines() if line.strip())


files = [f for f in sorted(glob.glob("src/recurtrack/**/*.py", recursive=True))
         + sorted(glob.glob("scripts/*.py")) if not f.endswith("__init__.py")]

stats = {}
for f in files:
    src = open(f, encoding="utf-8").read()
    tree = ast.parse(src)
    s = stats.setdefault(owner(f), [0, 0, 0, 0])
    s[0] += 1
    s[1] += loc(src)
    s[2] += sum(isinstance(n, ast.ClassDef) for n in ast.walk(tree))
    s[3] += sum(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) for n in ast.walk(tree))

print("### Code profile\n")
print("Generated from the source tree with Python `ast` by `_build/code_profile.py` "
      "(non-blank lines; application code in `src/recurtrack/` plus the module's scripts).\n")
print("| Module | Owner | Files | Non-blank lines | Classes | Functions / methods | Own unit tests (collected) |")
print("|---|---|---|---|---|---|---|")
for m in ["M1", "M2", "M3", "M4", "shared"]:
    s = stats.get(m, [0, 0, 0, 0])
    if m in TESTS:
        n_def = len(re.findall(r"^\s*def test_", open("tests/" + TESTS[m], encoding="utf-8").read(), re.M))
        t = f"{COLLECTED[m]} ({n_def} test functions)"
    else:
        t = "-"
    print(f"| {m} | {NAMES[m]} | {s[0]} | {s[1]:,} | {s[2]} | {s[3]} | {t} |")
print("\nEnd-to-end tests (`test_use_cases.py` 21, `test_edge_cases.py` 9) are owned by M4; "
      "`test_schemas.py` and `test_report.py` (10) are shared.\n")

print("Each module section in Section 4 lists that module's files with their line counts and "
      "main classes and functions.")
