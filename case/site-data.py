#!/usr/bin/env python3
"""Copies the sliced print figures from Dropbox beside the page and writes out/files.json (every download, with size and sha256)."""
import hashlib, json, shutil
from pathlib import Path
H = Path(__file__).resolve().parent; O = H / "out"
P = Path.home() / "Sonor Dropbox/Sonor Ltd/3D Print/07 Projects/sonor__artnet-node-case/print"
B = {}; V = json.loads((O / "case.json").read_text())["version"]
for k in ("wt32", "p4"):
    m = json.loads((P / k / "metrics.json").read_text()); B[k] = m; assert m["version"] == V, f"{k} pack is v{m['version']}, case is v{V}: run make_pack.py"
    for p in m["parts"]: p["source"] = "case/out/" + Path(p["source"]).name
    shutil.copyfile(P / k / f"artnet-node-case_{k}_v{V}.3mf", O / f"artnet-node-case_{k}_v{V}.3mf")
(O / "print.json").write_text(json.dumps(B, indent=1, ensure_ascii=False))
fs = [f for f in sorted([*O.glob("*.3mf"), *O.glob("*.stl"), *O.glob("*.glb"), O / f"fit-report_v{V}.md", *O.glob("sheets/*.svg"), H / "build_case.py", H / "sheets.py"])]
(O / "files.json").write_text(json.dumps([dict(path=f.relative_to(H).as_posix(), bytes=f.stat().st_size, sha=hashlib.sha256(f.read_bytes()).hexdigest()[:16]) for f in fs], indent=1))
print(len(fs), "files")
