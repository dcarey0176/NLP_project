"""Package PolyAgents_Assignment4_Project.zip next to this folder.

Excluded: the SVAMP data files (not redistributed; README gives the download command), node_modules, backups and
Python caches. Run: python make_zip.py
"""
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / "PolyAgents_Assignment4_Project.zip"
EXCLUDE_DIRS = {"node_modules", "__pycache__", ".git", "raw", "processed"}
EXCLUDE_SUFFIX = {".bak", ".pyc", ".tmp", ".aux", ".log", ".bbl", ".blg", ".out"}
KEEP_LOGS = ROOT / "outputs" / "logs"  # run logs are evidence; keep them despite the .log rule

n = 0
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(ROOT.rglob("*")):
        rel = p.relative_to(ROOT)
        if p.is_dir() or any(part in EXCLUDE_DIRS for part in rel.parts):
            continue
        if p.suffix in EXCLUDE_SUFFIX and not (p.suffix == ".log" and KEEP_LOGS in p.parents):
            continue
        z.write(p, Path("PolyAgents_A4") / rel)
        n += 1
print(f"wrote {OUT} ({n} files, {OUT.stat().st_size / 1e6:.1f} MB)")
