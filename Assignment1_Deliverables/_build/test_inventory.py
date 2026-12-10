"""Generate the test-inventory section from tests/*.py and docs/evidence/junit.xml.

Usage (from the repository root):
    python Assignment1_Deliverables/_build/test_inventory.py > Assignment1_Deliverables/_build/sections/test_inventory.md
"""

import ast
import glob
import xml.etree.ElementTree as ET

OWNER = {"test_m1_nlu.py": "M1", "test_m2_detection.py": "M2", "test_m3_dialogue.py": "M3",
         "test_m4_integration.py": "M4", "test_use_cases.py": "M4 (end to end)",
         "test_edge_cases.py": "M4 (end to end)", "test_schemas.py": "shared", "test_report.py": "shared"}

# collected cases and outcomes per test function, from the recorded junit report
cases, failed = {}, set()
for tc in ET.parse("docs/evidence/junit.xml").getroot().iter("testcase"):
    func = tc.get("name").split("[")[0]
    key = (tc.get("classname").split(".")[-1] + ".py", func)
    cases[key] = cases.get(key, 0) + 1
    if tc.find("failure") is not None or tc.find("error") is not None:
        failed.add(key)

print("### Test inventory\n")
print("Every test function with what it checks (first line of its docstring, or its name), "
      "the number of collected cases (parametrised tests expand) and the recorded result from "
      "`docs/evidence/junit.xml`.\n")
for path in sorted(glob.glob("tests/test_*.py")):
    name = path.replace("\\", "/").split("/")[-1]
    tree = ast.parse(open(path, encoding="utf-8").read())
    rows = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
            doc = (ast.get_docstring(node) or "").strip().splitlines()
            what = doc[0] if doc else node.name.removeprefix("test_").replace("_", " ")
            n = cases.get((name, node.name), 0)
            res = "FAIL" if (name, node.name) in failed else ("PASS" if n else "not collected")
            rows.append((node.lineno, node.name, what.replace("|", "\\|"), n, res))
    rows.sort()
    total = sum(r[3] for r in rows)
    print(f"#### `{name}` ({OWNER.get(name, '')}, {total} collected)\n")
    print("| Test | What it checks | Cases | Result |\n|---|---|---|---|")
    for _, fn, what, n, res in rows:
        print(f"| `{fn}` | {what} | {n} | {res} |")
    print()
