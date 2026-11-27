#!/usr/bin/env python3
"""Write the one version (src/version.lua: VERSION = "X.Y.Z") into every place a
Sonor Control4 driver repeats it. Run by build.sh before the harness, so you only
ever edit src/version.lua (then add the changelog line in README.md).

Same file in every sonor-c4-* driver repo and STUDIO - ArtNet Node/control4.
Usage:  python3 tools/stamp_version.py [root] [--check]
  root     folder holding version.lua (default: src/ of the repo this tool sits in)
  --check  change nothing; exit 1 if any file disagrees

Sites written:
  driver.lua    DRIVER_VERSION = "X.Y.Z"  and the header banner "... driver  ·  vX.Y.Z"
  driver.xml    <version>N</version> (N = X*10000 + Y*100 + Z, so 1.0.10 can never
                collide with 1.1.0), the "Driver Version" property default, and
                <modified> (today, only when something in that file changed)
  *.html        the "Version X.Y.Z" line of documentation.html
  README.md     the "**vX.Y.Z**" banner (the changelog line stays a hand edit)
"""
import datetime
import pathlib
import re
import sys

args = [a for a in sys.argv[1:] if not a.startswith("--")]
CHECK = "--check" in sys.argv
here = pathlib.Path(__file__).resolve().parent.parent
root = pathlib.Path(args[0]).resolve() if args else here / "src"
vfile = root / "version.lua"
m = re.search(r'^VERSION = "(\d+)\.(\d+)\.(\d+)"\s*$', vfile.read_text(), re.M)
if not m:
    sys.exit(f"stamp_version: no VERSION = \"X.Y.Z\" line in {vfile}")
X, Y, Z = (int(g) for g in m.groups())
if Y > 99 or Z > 99:
    sys.exit("stamp_version: minor and patch must stay below 100")
V = f"{X}.{Y}.{Z}"
BUILD = str(X * 10000 + Y * 100 + Z)
NOW = datetime.datetime.now().strftime("%m/%d/%Y %H:%M")
SKIP = {"build", "dist", "test", "tools", ".git"}


def files(pattern):
    for p in sorted(root.rglob(pattern)):
        if not SKIP.intersection(p.relative_to(root).parts):
            yield p


changed = []


def write(p, old, new):
    if new != old:
        changed.append(str(p.relative_to(here)))
        if not CHECK:
            p.write_text(new)


for p in files("driver.lua"):
    s = p.read_text()
    n = re.sub(r'^DRIVER_VERSION = "[\d.]+"', f'DRIVER_VERSION = "{V}"', s, count=1, flags=re.M)
    head, sep, rest = n.partition("\n\n")
    head = re.sub(r"(Control4 DriverWorks driver\s+·\s+)v[\d.]+", r"\g<1>v" + V, head, count=1)
    write(p, s, head + sep + rest)

for p in files("driver.xml"):
    s = p.read_text()
    n = re.sub(r"<version>\d+</version>", f"<version>{BUILD}</version>", s, count=1)
    n = re.sub(r"(<name>Driver Version</name>.*?<default>)[\d.]+(</default>)", r"\g<1>" + V + r"\g<2>", n, count=1, flags=re.S)
    if n != s:
        n = re.sub(r"<modified>[^<]*</modified>", f"<modified>{NOW}</modified>", n, count=1)
    write(p, s, n)

for p in files("*.html"):
    s = p.read_text()
    write(p, s, re.sub(r'(<p class="muted">Version )\d+\.\d+\.\d+', r"\g<1>" + V, s, count=1))

readme = here / "README.md"
if readme.exists():
    s = readme.read_text()
    write(readme, s, re.sub(r"\*\*v\d+\.\d+\.\d+\*\*", f"**v{V}**", s, count=1))

if CHECK and changed:
    print("version sites out of step with version.lua (" + V + "): " + ", ".join(changed))
    sys.exit(1)
print(f"version {V} (build {BUILD})" + (": stamped " + ", ".join(changed) if changed and not CHECK else ": all sites agree"))
