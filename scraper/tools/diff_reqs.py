"""Diff requirement tags, main's details.py vs the working tree, over every stored description.

Prints each tag that appears or disappears with the sentence around its trigger, so every flip can be read.
Run it before committing a details.py rule change, and read every line it prints.
Needs a local scrape (data/jobs.json and data/descriptions.json.gz).
Usage, from scraper/: .venv/Scripts/python.exe tools/diff_reqs.py [--base main]
"""
import gzip
import importlib.util
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
base = sys.argv[sys.argv.index("--base") + 1] if "--base" in sys.argv else "main"


def load(name: str, source: str):
    spec = importlib.util.spec_from_loader(name, loader=None)
    mod = importlib.util.module_from_spec(spec)
    exec(compile(source, name, "exec"), mod.__dict__)
    return mod


old = load("details_old", subprocess.run(["git", "show", f"{base}:scraper/src/processors/details.py"],
                                         cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout)
new = load("details_new", (ROOT / "src/processors/details.py").read_text(encoding="utf-8"))

rows = json.loads((ROOT / "data/jobs.json").read_text(encoding="utf-8"))
texts = json.loads(gzip.decompress((ROOT / "data/descriptions.json.gz").read_bytes()))
TRIGGER = dict(old.REQUIREMENTS) | {"year": old.YEAR, "Min": old.GPA, "Undergrad only": old.UNDERGRAD,
                                     "Grad students only (Master's/PhD)": old.GRAD}


def context(text: str, label: str) -> str:
    pat = TRIGGER.get(label) or TRIGGER.get("year" if label.endswith(" year") else "Min" if label.startswith("Min") else "")
    m = pat.search(text) if pat else None
    if not m:
        return "?"
    s = max(text.rfind(c, 0, m.start()) for c in ".;!?\n") + 1
    e = min([i for i in (text.find(c, m.end()) for c in ".;!?\n") if i != -1] or [len(text)])
    return " ".join(text[s:e + 1].split())[:230]


gone, added, scanned = Counter(), Counter(), 0
for row in rows:
    text = texts.get(row["job_url"])
    if not text:
        continue
    scanned += 1
    full = (row.get("title") or "") + "\n" + text
    a, b = set(old.requirements(full) or []), set(new.requirements(full) or [])
    for label in sorted(a - b):
        gone[label] += 1
        print(f"- {label:34} {context(full, label)}\n    {row['job_url']}")
    for label in sorted(b - a):
        added[label] += 1
        print(f"+ {label:34} {context(full, label)}\n    {row['job_url']}")
print(f"\nscanned {scanned} descriptions; removed {sum(gone.values())} tags {dict(gone)}; added {sum(added.values())} {dict(added)}")
