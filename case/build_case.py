#!/usr/bin/env python3
"""ArtNet Node case v2.4.0: one printed case and lid for every shipped node board, a drop-in mount per board, RJ45 in and RJ45 out.

    uv run --with trimesh --with numpy --with scipy --with networkx --with manifold3d --with shapely --with mapbox-earcut \
           --with matplotlib python -I case/build_case.py

Writes out/*.stl (as printed), out/artnet-node-case_<board>_v<version>.glb (assembled, with the bought parts), out/case.json (every size the
page and the sheets use) and out/fit-report_v<version>.md, then exits 1 unless the mesh gate and every fit rule PASS for every board.
mm. x = 0 is the network end, x = L the DMX end; z = 0 is the bed side of the body. Every board's RJ45 sits at the same y and z,
so the body and lid never change: a new board only needs a row in BOARDS.
"""
import json, math, re, sys
from pathlib import Path
import numpy as np, trimesh, manifold3d as m3
from manifold3d import Manifold, CrossSection

VERSION = "2.4.0"                                     # in every output file name
HERE = Path(__file__).resolve().parent; OUT = HERE / "out"; OUT.mkdir(exist_ok=True)
Q = 72                                                # facets on every circle

# ---- case
W, EW, FL, LT, HI = 2.52, 2.52, 2.4, 2.8, 34.0        # side walls, DMX wall, floor, lid, inside height
L, B = 114.0, 53.04
ZT = FL + HI; H = ZT + LT; R = 4.0
PZ = FL + 10.0                                        # underside of every board: clears soldered header pins
T = 1.6                                               # board thickness (typical)
RJ = dict(w=16.0, h=13.5)                             # RJ45 jack on the boards (typical magjack)
RJY = W + 0.4 + 25.32 / 2                             # jack centre line, every board
NOTCH = RJ["w"] + 0.6
JT = PZ + T + RJ["h"]                                 # top of the jack
MX0, MX1, MY0, MY1 = W + 0.2, 89.0, W + 0.2, W + 0.4 + 25.32 + 0.3      # footprint of a mount

# ---- node boards. x0 = front edge of the PCB, jc = jack centre from the low-y edge, over = jack in front of the PCB
BOARDS = {
    "wt32": dict(name="WT32-ETH01", part="AN-P03", l=54.88, w=25.32, jc=12.66, x0=5.4, over=5.2, jl=21.5, pins=(15.7, 46.0), drop=8.54, slack=.3,
                 front=[(0, 6.5, 0, 3.4), (0, 6.5, 21.92, 25.32)], rear=[(7.4, 0, 2.7), (7.4, 22.62, 25.32)], lips=[(0, 2.9), (22.42, 25.32)], ov=1.8,
                 top=[(29.4, 54.88, 3.66, 21.66, 3.2)]),
    "p4": dict(name="Waveshare ESP32-P4-POE-ETH", part="AN-P04", l=78.0, w=21.0, jc=9.56, x0=W + 0.2, over=0, jl=22.26, pins=(23.8, 74.6), drop=8.54, slack=.4,
               front=[(0, 4.5, 0, 5.4), (0, 4.5, 15.6, 21.0)], rear=[(3.0, 0, 4.0), (3.0, 17.0, 21.0)], lips=[(0, 3.6), (17.4, 21.0)], ov=1.8,
               under=[(0.2, 4.9, 6.0, 15.0, 4.0), (15.5, 20.5, -.8, 21.8, 1.6), (62.4, 68.6, 4.2, 17.3, 2.0)],          # speaker socket, BOOT and RESET, SD card: Waveshare's own photo, scaled
               top=[(22.3, 54.5, 0, 21.0, 18.0), (54.5, 72.0, 3.0, 18.0, 6.0), (70.5, 79.2, 6.0, 15.0, 3.4)]),
}
for _b in BOARDS.values(): _b["y0"] = RJY - _b["jc"]

# ---- other bought parts
RS = dict(l=45.0, w=15.0, t=1.6)                      # listings say 44 x 14 and 45 x 15: the cradle takes both
KEY = dict(w=14.5, h=16.2, step=9.8, lug=1.4, arm=19.5, hook=20.7, catch=8.0, l=33.0, bw=19.7, below=2.0, above=22.0)   # keystone jack, makers' drawings
USB = dict(w=20.32, d=13.97, t=1.6, h=4.77)           # Adafruit 4090, its own STL
INS = dict(od=4.5, l=6.0, hole=4.2, depth=9.0, depth_key=7.3)
RX, RY = 25.0, 32.75                                  # RS-485 board corner
KY = RY + RS["w"] / 2                                 # keystone centre line = RS-485 centre line
KZ = 6.0                                              # bottom of the keystone's face
K = dict(skin=1.4, w=14.9, h=16.7, lw=14.9, lh=19.4, z0=KZ - 1.8, z1=KZ + 21.6, yw=10.2)
UX, UYB = W + 0.15, 47.2; UZ = 8.84                   # USB-C board: front edge, back face, bottom edge
UZC = UZ + USB["w"] / 2
USBO = (7.6, 13.4)                                    # opening for the plug's moulding, y x z
UYC = UYB - (USB["t"] + USB["h"]) / 2
BOSS = [(W + 4.2, W + 0.4 + 25.32 + 0.4 + 4.2), (L - EW - 4.0, W + 4.0), (L - 4.9, B - W - 4.0)]
BR = 4.2
ENG = 0.6                                             # depth of everything engraved in the lid
LOGO = dict(h=17.0, x=L / 2, y=30.8, deep=ENG)        # Sonor logo and wordmark, one, engraved in the lid
NAME = dict(h=3.6, x=L / 2, y=15.4)
STAT = dict(n=3, pitch=1000 / 144, y=20.4, z=11.5, w=12.0, t=2.1, sw=12.4, st=2.5, lip=2.7, hole=3.0, labels=('DMX', 'NET', 'PWR'), lh=3.4, ly=10.6)      # status lights: 3 LEDs cut from a 144 per metre strip, lowest first
EARS = dict(x=57.0, l=24.0, out=12.0, t=3.2, slot=4.5, run=7.0, head=9.5)      # head = widest screw head or washer
AIR = dict(x=[EARS['x'] + s * (EARS['l'] / 2 + 4.9 + i * 4) for s in (-1, 1) for i in range(4)], w=1.8, z0=5.2, z1=11.2)   # low air slots, four each side of the ear


def box(x0, x1, y0, y1, z0, z1): return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])
def cyl(x, y, z0, z1, r): return Manifold.cylinder(z1 - z0, r, r, Q).translate([x, y, z0])
def xcyl(x0, x1, y, z, r): return Manifold.cylinder(x1 - x0, r, r, Q).rotate([0, 90, 0]).translate([x0, y, z])
def add(*a): return Manifold.batch_boolean([m for x in a for m in (x if isinstance(x, (list, tuple)) else [x])], m3.OpType.Add)


def rrect(x0, x1, y0, y1, r):
    return CrossSection.batch_hull([CrossSection.circle(r, Q).translate([x, y]) for x in (x0 + r, x1 - r) for y in (y0 + r, y1 - r)])


def slab(cs, z0, z1, chamfer="bottom"):
    """Extrude with a 0.4 mm chamfer on the bed edge, as two 0.2 mm layers."""
    a = [cs.offset(-0.4, m3.JoinType.Round, 2.0, Q).extrude(0.2), cs.offset(-0.2, m3.JoinType.Round, 2.0, Q).extrude(0.2).translate([0, 0, 0.2])]
    s = add(a, cs.extrude(z1 - z0 - 0.4).translate([0, 0, 0.4]))
    if chamfer == "top":
        s = s.mirror([0, 0, 1]).translate([0, 0, z1 - z0])
    return s.translate([0, 0, z0])


# ---------------------------------------------------------------- engraving: Gilroy text and the Sonor mark as polygons
def text_cs(s, h, x, y, rot=0):
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    font = next((HERE.parent.parent / "Branding - CORE" / "FONT").glob("**/*Bold.ttf"))
    p = TextPath((0, 0), s, size=100, prop=FontProperties(fname=str(font)))
    cs = CrossSection.even_odd([q[:-1] for q in p.to_polygons() if len(q) > 3])
    b = cs.bounds(); cap = TextPath((0, 0), "H", size=100, prop=FontProperties(fname=str(font))).get_extents().height
    k = h / cap
    return cs.translate([-(b[0] + b[2]) / 2, -cap / 2]).scale([k, k]).rotate(rot).translate([x, y])


def logo_cs():
    """The Sonor logo and wordmark (art/sonor-wordmark.svg, from the brand master), LOGO["h"] tall, centred on 0, 0."""
    from fontTools.svgLib.path import parse_path
    from fontTools.pens.recordingPen import RecordingPen
    svg = (HERE / "art" / "sonor-wordmark.svg").read_text(); vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', svg).group(1).split()]
    k = LOGO["h"] / vb[3]; loops = []
    for d in re.findall(r'<path[^>]*\sd="([^"]+)"', svg):
        pen = RecordingPen(); parse_path(d, pen); pts = []
        for op, a in pen.value:
            if op == "moveTo":
                if len(pts) > 2: loops.append(pts)
                pts = [a[0]]
            elif op == "lineTo": pts.append(a[0])
            elif op == "curveTo":
                p0, (p1, p2, p3) = pts[-1], a
                for i in range(1, 11):
                    t = i / 10; u = 1 - t; pts.append(tuple(u ** 3 * p0[j] + 3 * u * u * t * p1[j] + 3 * u * t * t * p2[j] + t ** 3 * p3[j] for j in (0, 1)))
            elif op in ("closePath", "endPath"):
                if len(pts) > 2: loops.append(pts)
                pts = []
            else: raise ValueError(op)
        if len(pts) > 2: loops.append(pts)
    return CrossSection.even_odd([[((x - vb[0] - vb[2] / 2) * k, -(y - vb[1] - vb[3] / 2) * k) for x, y in q] for q in loops]).simplify(.02)


# ---------------------------------------------------------------- printed parts
def body():
    outer = rrect(0, L, 0, B, R)
    inner = rrect(W, L - EW, W, B - W, 1.6)
    e = EARS
    ear = [rrect(e["x"] - e["l"] / 2, e["x"] + e["l"] / 2, -e["out"], 8, 3), rrect(e["x"] - e["l"] / 2, e["x"] + e["l"] / 2, B - 8, B + e["out"], 3)]
    base = outer + ear[0] + ear[1]
    for y in (-e["out"] / 2 - 0.4, B + e["out"] / 2 + 0.4):
        base -= CrossSection.batch_hull([CrossSection.circle(e["slot"] / 2, Q).translate([e["x"] + d, y]) for d in (-e["run"] / 2, e["run"] / 2)])
    b = slab(base, 0, e["t"]) + (outer - inner).extrude(ZT - 1).translate([0, 0, 1])
    b -= inner.extrude(2).translate([0, 0, FL])                                     # floor back to 2.4 inside
    for x in (e["x"] - e["l"] / 2 + 0.4, e["x"] + e["l"] / 2 - 2.08):               # ear gussets
        for s in (0, 1):
            g = Manifold.hull_points(np.array([[x + dx, y, z] for dx in (0, 1.68) for y, z in ((0.5, 2), (-6, 2), (0.5, 10), (-6, 3.2))]))
            b += g if s == 0 else g.mirror([0, 1, 0]).translate([0, B, 0])
    solids = [cyl(x, y, FL - 1, ZT, BR) for x, y in BOSS[:2]] + [cyl(*BOSS[2], K["z1"], ZT, BR)]
    solids += [box(W - 1, BOSS[0][0], BOSS[0][1] - BR, BOSS[0][1] + BR, FL - 1, ZT)]
    x, y = BOSS[1]; solids += [box(x, L - EW + 1, W - 1, y + BR, FL - 1, ZT), box(x - BR, x, W - 1, y, FL - 1, ZT)]
    x, y = BOSS[2]; solids += [box(x, L - EW + 1, y - BR, B - W + 1, K["z1"], ZT), box(x - BR, x, y, B - W + 1, K["z1"], ZT)]
    # keystone housing: solid block on the DMX wall, its pocket is cut below
    solids.append(box(L - KEY["step"] + 0.1, L - EW + 1, KY - K["yw"], B - W + 1, FL - 1, K["z1"] + 1.5))
    # the mounts' bay: ribs beside it and a stop behind it
    top = PZ + T + 1.5
    for xa, xb in ((14.5, 19.5), (34, 40), (80, 86)): solids.append(box(xa, xb, MY1 + 0.1, MY1 + 1.8, FL - 1, top))
    solids.append(box(MX1 + 0.3, MX1 + 2.8, MY0 + 2, MY0 + 12, FL - 1, FL + 5))
    # RS-485: corner cradle + a saddle for one 2.5 mm cable tie
    cx0, cx1, cy0, cy1 = RX - 0.2, RX + RS["l"] + 0.2, RY - 0.15, RY + RS["w"] + 0.15
    for sx in (0, 1):
        for sy in (0, 1):
            xa, xb = (cx0 - 1.68, cx0 + 4) if sx == 0 else (cx1 - 4, cx1 + 1.68)
            ya, yb = (cy0 - 1.68, cy0 + 2.2) if sy == 0 else (cy1 - 2.2, cy1 + 1.68)
            q = box(xa, xb, ya, yb, FL - 1, top)
            q -= box(cx0, cx1, cy0, cy1, PZ, top + 1)
            solids.append(q)
    sm = RX + 19.0
    solids.append(box(sm - 3.4, sm + 3.4, cy0 + 1.5, cy1 - 1.5, FL - 1, PZ) - box(sm - 2, sm + 2, cy0, cy1, PZ - 4.4, PZ - 2.2))
    # USB-C: lower half of the holder (the lid carries the upper half)
    solids += [box(W - 1, UX + USB["d"] + 2.4, UYB - 3.6, UYB + 1.9, FL - 1, UZ - 0.1),
               box(UX + USB["d"] + 0.25, UX + USB["d"] + 2.4, UYB - 3.0, UYB + 1.4, FL - 1, UZ + 3.4),
               box(W - 1, UX + 4.8, UYB - 3.6, UYB + 1.9, FL - 1, UZ + 3.1) - box(W - 2, UX + 6, UYB - USB["t"] - 0.12, UYB + 0.13, UZ - 0.1, UZ + 9)]
    g = STAT; ix = L - EW; z0 = g["z"] - g["pitch"] / 2 - .1; z1 = z0 + g["n"] * g["pitch"] - 3; y0, y1 = g["y"] - g["sw"] / 2, g["y"] + g["sw"] / 2      # slot for the status light strip
    solids += [box(ix - g["st"] - 1.5, ix + 1, y0 - 1.6, y1 + 1.6, FL - 1, z1) - box(ix - g["st"], ix, y0, y1, z0, 60) - box(0, ix - g["st"] + .01, y0 + g["lip"], y1 - g["lip"], z0, 60)]
    b = add(b, solids) ^ box(-1, L + 1, -20, B + 20, 0, ZT)
    # cuts
    cuts = [box(-1, W, RJY - NOTCH / 2, RJY + NOTCH / 2, PZ + T - 0.5, ZT + 1)]
    oy, oz = USBO; o = rrect(-oz / 2, oz / 2, -oy / 2, oy / 2, 2.2).extrude(W + 1).rotate([0, 90, 0]).translate([-1, UYC, UZC])
    cuts.append(o)
    s0, s1 = L - K["skin"], L - KEY["catch"]                                        # keystone pocket: face hole, hook room, ledge
    cuts += [box(s0 - 1, L + 1, KY - K["w"] / 2, KY + K["w"] / 2, KZ - 0.15, KZ + K["h"] - 0.15),
             box(s1, s0, KY - 7.6, KY + 7.6, K["z0"], K["z1"]),
             box(L - 12, s1 + 1, KY - K["lw"] / 2, KY + K["lw"] / 2, KZ - 0.1, KZ - 0.1 + K["lh"])]
    for i in range(g["n"]):                                                         # light holes, each with its label engraved beside it
        z = g["z"] + i * g["pitch"]; cuts.append(xcyl(L - EW - .5, L + 1, g["y"], z, g["hole"] / 2))
        cuts.append(text_cs(g["labels"][i], g["lh"], g["ly"], z).extrude(2).rotate([90, 0, 90]).translate([L - ENG, 0, 0]))
    for x, y in BOSS:
        cuts.append(cyl(x, y, ZT - INS["depth_key" if x == BOSS[2][0] else "depth"], ZT + 1, INS["hole"] / 2))
        cuts.append(Manifold.cylinder(0.6, INS["hole"] / 2, INS["hole"] / 2 + 0.4, Q).translate([x, y, ZT - 0.5]))
    cuts += [box(x - AIR['w'] / 2, x + AIR['w'] / 2, -1, W + 1, AIR['z0'], AIR['z1']) for x in AIR['x']]
    return b - add(cuts)


def mount(b):
    """Drop-in mount. Tuck the board's back edge under the lips, lower the jack end on to the front shelf, drop the lot into the body."""
    x0, y0, xr = b["x0"], b["y0"], b["x0"] + b["l"]; g = b["slack"]; st = xr + g; top = PZ + T
    s = [box(MX0, MX1, RJY - 4, RJY + 4, FL, FL + 3), box(MX0, MX0 + 8, MY0, MY1, FL, FL + 3), box(MX1 - 9, MX1, MY0, MY1, FL, FL + 3)]
    for a, c, d, e in b["front"]: s.append(box(max(x0 + a, MX0), x0 + c, max(MY0, y0 + d), min(MY1, y0 + e), FL, PZ))
    ya = min(r[1] for r in b["rear"] + [(0, *l) for l in b["lips"]]); yb = max(r[-1] for r in b["rear"] + [(0, *l) for l in b["lips"]])
    s.append(box(st, st + 4, max(MY0, y0 + ya), min(MY1, y0 + yb), FL, FL + 3))                                    # foot across the back
    for d, ra, rb in b["rear"]: s.append(box(xr - d, st + 2.6, max(MY0, y0 + ra), min(MY1, y0 + rb), FL, PZ))
    for la, lb in b["lips"]:                                                                                       # stop + 45 degree lip
        a, c = max(MY0, y0 + la), min(MY1, y0 + lb); z = top + .1
        s.append(box(st, st + 2.6, a, c, FL, z + b["ov"] + 1))
        s.append(Manifold.hull_points(np.array([[x, y, zz] for y in (a, c) for x, zz in ((st + 1, z), (st, z), (st - b["ov"], z + b["ov"]), (st - b["ov"], z + b["ov"] + 1), (st + 1, z + b["ov"] + 1))], float)))
    if x0 > MX0 + 1: s += [box(MX0, x0 - .2, max(MY0, y0 + d), min(MY1, y0 + e), FL, top + 1.2) for a, c, d, e in b["front"]]    # front stops
    for lo, hi in ((y0 - .2 - 1.7, y0 - .2), (y0 + b["w"] + .2, y0 + b["w"] + 1.9)):                              # side guides, where there is room
        lo, hi = max(lo, MY0), min(hi, MY1)
        if hi - lo > 1.1: s.append(box(MX0, MX0 + 7, lo, hi, FL, top + 1.2))
    s.append(box(MX1 - 3.4, MX1, 5.0, 10.0, FL, ZT - .3))                                                           # tower the lid holds down
    s.append(Manifold.hull_points(np.array([[x, y, z] for y in (6.6, 8.4) for x, z in ((MX1 - 9, FL), (MX1 - 2, FL), (MX1 - 2, ZT - 8), (MX1 - 3.4, ZT - 8))], float)))
    return add(s) ^ rrect(W + 0.2, L, W + 0.2, B, 1.4).extrude(ZT)                                                  # corner follows the body's


def blank():
    """Fills the USB-C opening on a PoE node. Same outline as the USB-C board, with a nose that closes the opening. Built as printed in place."""
    oy, oz = USBO
    nose = rrect(-oz / 2 + .15, oz / 2 - .15, -oy / 2 + .15, oy / 2 - .15, 2.0).extrude(W + .3).rotate([0, 90, 0]).translate([0, UYC, UZC]) ^ box(-1, 9, 0, UYB, 0, H)
    return add(box(UX, UX + USB["d"], UYB - USB["t"], UYB, UZ, UZ + USB["w"]), box(UX, UX + 1.6, UYC - oy / 2 + .15, UYB, UZC - oz / 2 + .15, UZC + oz / 2 - .15), nose)


def lid():
    outer = rrect(0, L, 0, B, R)
    p = slab(outer, ZT, H, "top")
    lipo, lipi = rrect(W + 0.2, L - EW - 0.2, W + 0.2, B - W - 0.2, 1.4), rrect(W + 1.46, L - EW - 1.46, W + 1.46, B - W - 1.46, 0.8)
    s = [(lipo - lipi).extrude(3.4).translate([0, 0, ZT - 2.4])]
    for x, y in BOSS:
        s[0] -= cyl(x, y, 0, ZT + 0.001, BR + 0.35)
    s[0] -= box(0, BOSS[0][0], BOSS[0][1] - BR - 0.35, BOSS[0][1] + BR + 0.35, 0, ZT)
    for x, y in BOSS[1:]:
        s[0] -= box(x - BR - 0.35, L, *((0, y + BR + 0.35) if y < B / 2 else (y - BR - 0.35, B)), 0, ZT)
    s.append(box(0, W - 0.02, RJY - NOTCH / 2 + 0.2, RJY + NOTCH / 2 - 0.2, JT + 0.6, ZT + 1))                     # closes the notch over the jack
    s.append(box(W + 1.6, W + 10, RJY - 5, RJY + 5, JT + 0.4, ZT + 1))                                             # holds every board down by its jack
    ut = UZ + USB["w"]
    s += [box(W + 0.2, UX + USB["d"] + 2.4, UYB - 3.6, UYB + 1.9, ut + 0.25, ZT + 1),
          box(UX + USB["d"] + 0.35, UX + USB["d"] + 2.4, UYB - 3.0, UYB + 1.4, ut - 3.4, ZT + 1),
          box(W + 0.2, UX + 4.8, UYB - 3.6, UYB + 1.9, ut - 3.1, ZT + 1) - box(0, UX + 6, UYB - USB["t"] - 0.2, UYB + 0.2, 0, ut + 0.25)]
    p = add(p, s)
    cuts = []
    for x, y in BOSS:
        cuts += [cyl(x, y, ZT - 5, H + 1, 1.7), Manifold.cylinder(1.9, 1.5, 3.4, Q).translate([x, y, H - 1.9]), cyl(x, y, H - 0.001, H + 1, 3.4)]
    eng = [text_cs("NETWORK", 3.2, 7.2, RJY, -90), text_cs("5 V", 3.2, 7.2, 44.3, -90), text_cs("DMX OUT", 3.2, L - 13.4, KY, 90),
           text_cs("ART-NET NODE", NAME["h"], NAME["x"], NAME["y"]), logo_cs().translate([LOGO["x"], LOGO["y"]])]
    cuts += [c.extrude(2).translate([0, 0, H - ENG]) for c in eng]
    return p - add(cuts)


# ---------------------------------------------------------------- the bought parts, as convex solids (so they can be swept)
def board_solids(b, part="all"):
    x0, y0, l, w = b["x0"], b["y0"], b["l"], b["w"]; z = PZ; t = z + T; a, c = b["pins"]
    r = dict(pcb=[box(x0, x0 + l, y0, y0 + w, z, t)], jack=[box(x0 - b["over"], x0 - b["over"] + b["jl"], RJY - 8, RJY + 8, t, JT)],
             pins=[box(x0 + a, x0 + c, y0 + d, y0 + d + 2.54, z - b["drop"], z) for d in (0, w - 2.54)], top=[])
    for xa, xb, ya, yb, h in b["top"]:
        r["top"].append(box(x0 + xa, x0 + xb, y0 + ya, y0 + yb, t + (.01 if h > 4 else 0), t + h))
    r["under"] = [box(x0 + xa, x0 + xb, y0 + ya, y0 + yb, z - h, z) for xa, xb, ya, yb, h in b.get("under", [])]
    return r if part == "split" else sum(r.values(), [])


def bought():
    z = PZ; t = RS["t"]; x1, ry1, ry = RX + RS["l"], RY + RS["w"], KY
    rs = [box(RX, x1, RY, ry1, z, z + t), box(x1 - 14, x1 - 4, ry - 5.1, ry + 5.1, z + t, z + t + 10.2)]
    dup = [box(RX + .7, RX + 3.3, ry - 5.1, ry + 5.1, z - 2, z + t + 2.54 + 14.0), box(x1 - 3.3, x1 - .7, ry - 5.1, ry + 5.1, z - 2, z + t + 2.54 + 14.0)]
    k = KEY; w = k["w"] / 2; s = L - k["step"]
    lug = Manifold.hull_points(np.array([[x, y, zz] for y in (KY - 5, KY + 5) for x, zz in ((L - 5.2, KZ), (L - k["catch"] + .1, KZ), (L - k["catch"] + .1, KZ - k["lug"]))], float))
    hook = Manifold.hull_points(np.array([[x, y, zz] for y in (KY - 5, KY + 5) for x, zz in ((L - 5.2, KZ + 18.4), (L - k["catch"] + .1, KZ + 18.4), (L - k["catch"] + .1, KZ + k["hook"]))], float))
    key = [box(s, L - .1, KY - w, KY + w, KZ, KZ + k["h"]), box(L - k["l"], s, KY - k["bw"] / 2, KY + k["bw"] / 2, KZ - k["below"], KZ + 17), lug, hook,
           box(L - k["l"] + 8, L - 5.2, KY - 4.5, KY + 4.5, KZ + 17.6, KZ + 19.2)]
    g = STAT; z0 = g["z"] - g["pitch"] / 2; ix = L - EW - .15
    strip = [box(ix - g["t"], ix, g["y"] - g["w"] / 2, g["y"] + g["w"] / 2, z0, z0 + g["n"] * g["pitch"]), box(ix - g["t"] - 1.5, ix, g["y"] - 4, g["y"] + 4, z0 + g["n"] * g["pitch"], z0 + g["n"] * g["pitch"] + 3)]      # with room for its solder joints
    return {"Status light strip": strip, "RS-485 module": rs, "Jumper plugs": dup, "RJ45 keystone jack": key}


def usb_mesh():
    m = trimesh.load(HERE / "ref" / "adafruit-4090.stl")
    M = np.eye(4); M[:3, :3] = [[0, -1, 0], [0, 0, -1], [1, 0, 0]]; M[:3, 3] = [UX + USB["d"], UYB, UZ]
    m.apply_transform(M); return m


def usb_solids():
    """Its board and shell as boxes, from the STL's own sections; every loose body of the STL is boxed too."""
    m = usb_mesh(); out = []
    for c in m.split(only_watertight=False):
        (a0, b0, c0), (a1, b1, c1) = c.bounds
        if min(a1 - a0, b1 - b0, c1 - c0) > 0.05: out.append(box(a0, a1, b0, b1, c0, c1))
    return out


# ---------------------------------------------------------------- checks
def tri(m):
    g = m.to_mesh(); return trimesh.Trimesh(g.vert_properties[:, :3], g.tri_verts, process=True)


def gate(t):
    e = np.sort(t.edges, axis=1); _, n = np.unique(e, axis=0, return_counts=True)
    return dict(nonmanifold=int((n != 2).sum()), watertight=bool(t.is_watertight), bodies=len(t.split(only_watertight=False)))


def tilt_in(b, mt):
    """The board goes into its mount back edge first, tilted: some shift must leave it clear at every angle on the way down."""
    lo = add([*board_solids(b, "split")["pcb"], *board_solids(b, "split")["pins"]]); px, pz = b["x0"] + b["l"], PZ; worst = 0
    for a in (0, 1, 2, 4, 7, 11):
        r = lo.translate([-px, 0, -pz]).rotate([0, a, 0]).translate([px, 0, pz])
        worst = max(worst, min((r.translate([dx, 0, dz]) ^ mt).volume() for dx in np.arange(-1.6, b["slack"] + .01, .1) for dz in np.arange(0, 1.6, .2)))
    return worst


def main():
    bd, ld, bl = body(), lid(), blank(); mts = {k: mount(b) for k, b in BOARDS.items()}; buy = bought(); buy["USB-C board"] = usb_solids()
    rows = []
    def rule(name, ok, got): rows.append((name, bool(ok), got))
    vol = lambda a, b: (a ^ b).volume()
    def clear(a, an, b, bn): v = vol(a, b); rule(f"{an} clear of {bn}", v < .01, f"{v:.3f} mm³ overlap")
    def drops(sol, n): v = vol(add([Manifold.batch_hull([s, s.translate([0, 0, 45])]) for s in sol]), bd); rule(f"{n} drops straight in from above", v < .01, f"{v:.3f} mm³ in the way")
    clear(bd, "Body", ld, "the lid")
    for k, sol in buy.items(): clear(add(sol), k, bd, "the body"); clear(add(sol), k, ld, "the lid")
    ks = list(buy)
    for i, a in enumerate(ks):
        for c in ks[i + 1:]:
            if {a, c} != {"RS-485 module", "Jumper plugs"}: clear(add(buy[a]), a, add(buy[c]), c)
    for k in ("RS-485 module", "USB-C board", "Status light strip"): drops(buy[k], k)
    clear(bl, "USB-C blank", bd, "the body"); clear(bl, "USB-C blank", ld, "the lid")
    for k, b in BOARDS.items():
        n = b["name"]; mt = mts[k]; sol = board_solids(b); u = add(sol)
        clear(mt, f"{n}: mount", bd, "the body"); clear(mt, f"{n}: mount", ld, "the lid"); clear(u, f"{n}: board", mt, "its mount")
        clear(u, f"{n}: board", bd, "the body"); clear(u, f"{n}: board", ld, "the lid")
        for kk, o in buy.items(): clear(add([u, mt]), f"{n}: board and mount", add(o), kk)
        v = tilt_in(b, mt); rule(f"{n}: board tilts into its mount", v < .01, f"{v:.3f} mm³ at the worst angle")
        drops(sol, f"{n}: board")
        col = add([(mt ^ box(0, L, 0, B, z, z + .4)).translate([0, 0, d]) for z in np.arange(FL, ZT, .4) for d in (3, 9, 18, 30)]); v = vol(col, bd)
        rule(f"{n}: mount drops straight in from above", v < .01, f"{v:.3f} mm³ in the way")
        held = (add(board_solids(b, "split")["pcb"]).translate([0, 0, -.2]) ^ mt).volume() / .2; rule(f"{n}: board sits on its shelves", held > 30, f"{held:.0f} mm² held")
        lift = (add(board_solids(b, "split")["pcb"]).translate([b["slack"], 0, 1.2]) ^ mt).volume(); rule(f"{n}: lips stop the back edge lifting", lift > .1, "caught within 1.2 mm")
        rec = b["x0"] - b["over"]; rule(f"{n}: RJ45 reachable from outside", -.3 <= rec <= W + .4, f"{rec:.1f} mm inside the face")
    lc = logo_cs().translate([LOGO["x"], LOGO["y"]]); lb = lc.bounds(); near = min(math.hypot(max(lb[0] - x, 0, x - lb[2]), max(lb[1] - y, 0, y - lb[3])) - 3.4 for x, y in BOSS)
    rule("Engraved logo clear of the lid screws and edges", near >= 5 and min(lb[0], lb[1], L - lb[2], B - lb[3]) >= 8, f"{near:.1f} mm from the nearest screw head")
    rule("Lid closed: no openings but the three screw holes", abs((ld ^ box(W + 10.5, L - 15, W + 2, B - W - 2, ZT + .01, H - ENG - .01)).volume() / ((L - 15 - W - 10.5) * (B - 2 * W - 4) * (LT - ENG - .02)) - 1) < 1e-6, f"{LT - ENG:.1f} mm left under the engraving")
    e = EARS; gap = min(abs(x - e["x"]) - AIR["w"] / 2 - e["l"] / 2 for x in AIR["x"]); rule("Air slots clear of the mounting ears", gap >= 3, f"{gap:.1f} mm")
    air = add([box(x - AIR["w"] / 2, x + AIR["w"] / 2, -e["out"], W, AIR["z0"], AIR["z1"]) for x in AIR["x"]]); clear(air, "Air slots", bd, "the body, from outside in")
    for k, b in BOARDS.items():
        a = add([box(x - AIR["w"] / 2, x + AIR["w"] / 2, W, W + 3, AIR["z0"], AIR["z1"]) for x in AIR["x"]]); f = 1 - vol(a, mts[k]) / a.volume(); rule(f"{b['name']}: air slots open behind the wall", f >= .5, f"{100 * f:.0f} % open")
    for n, y in (("front", -e["out"] / 2 - .4), ("back", B + e["out"] / 2 + .4)):
        run = lambda d, z0, z1: Manifold.batch_hull([cyl(e["x"] + t, y, z0, z1, d / 2) for t in (-e["run"] / 2, e["run"] / 2)])
        clear(run(e["head"], e["t"] + .01, H + 60), f"Mounting screw head and driver ({n} ear)", add([bd, ld]), "the case"); clear(run(e["slot"] - .02, -1, e["t"] + 1), f"Mounting slot ({n} ear)", add([bd, ld]), "everything")
    g = STAT; st = add(buy["Status light strip"]); v = vol(st.translate([-1.5, 0, 0]), bd); rule("Status light strip cannot fall inwards", v > 5, f"{v:.0f} mm³ of lip behind it")
    v = vol(box(L - EW - 1.9, L - EW - .2, g["y"] + g["sw"] / 2 - 10, g["y"] + g["sw"] / 2, g["z"], g["z"] + 5).translate([-1.5, 0, 0]), bd); rule("A 10 mm wide strip is held too", v > 1, f"{v:.0f} mm³ of lip behind it")
    lt = add([xcyl(L - EW - .1, L + 5, g["y"], g["z"] + i * g["pitch"], g["hole"] / 2 - .05) for i in range(g["n"])]); clear(lt, "Light from the three LEDs", bd, "the end wall")
    cs = logo_cs(); thin = (cs - cs.offset(-.4, m3.JoinType.Round).offset(.45, m3.JoinType.Round)).area(); rule("Engraved logo strokes are at least 0.8 wide", thin < .02 * cs.area(), f"{100 * thin / cs.area():.1f} % of it is thinner")
    small = box(RX + .5, RX + 44.5, RY + .5, RY + 14.5, PZ, PZ + 1.6); under = (small.translate([0, 0, -0.2]) ^ bd).volume() / .2
    rule("The smaller 44 × 14 module still sits on the cradle", under > 25, f"{under:.0f} mm² held")
    rule("USB-C plug moulding (12.35 × 6.5 maximum) passes the opening", USBO[1] - 12.35 >= .8 and USBO[0] - 6.5 >= .8, f"{USBO[1]} × {USBO[0]} opening")
    key = add(buy["RJ45 keystone jack"]); h = key.translate([-1.2, 0, 0]); v = vol(h, bd); rule("Keystone jack is held when a plug is pushed in", v > 1, f"{v:.0f} mm³ of hook behind the ledge")
    v = vol(key.translate([1.0, 0, 0]), bd); rule("Keystone jack is held when a plug is pulled out", v > 10, f"{v:.0f} mm³ of shoulder on the ledge")
    led = KEY["step"] - .1 - KEY["catch"]; rule("Keystone ledge is the recommended 1.6 panel", 1.5 <= led <= 1.75, f"{led:.1f} mm")
    g1 = (L - KEY["l"]) - (RX + RS["l"] + 1.9); rule("Wiring room, RS-485 module to the jack", g1 >= 7, f"{g1:.1f} mm")
    g3 = ZT - (PZ + 1.6 + 2.54 + 14); rule("Room over the jumper plugs", g3 >= 4, f"{g3:.1f} mm")
    parts = dict(body=(bd, 0, "AN-P01", "case body"), lid=(ld, 180, "AN-P02", "case lid"), **{f"mount-{k}": (mts[k], 0, b["part"], "mount, " + b["name"]) for k, b in BOARDS.items()}, blank=(bl, None, "AN-P06", "USB-C blank"))
    mesh = {}
    for n, (p, rot, no, title) in parts.items():
        t = tri(p)
        if rot: t.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
        if rot is None: t.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))           # blank lies on its back face
        t.apply_translation(-t.bounds[0]); t.export(OUT / f"artnet-node-case_{n}_v{VERSION}.stl")
        g = gate(trimesh.load(OUT / f"artnet-node-case_{n}_v{VERSION}.stl"))
        ok = g["nonmanifold"] == 0 and g["watertight"] and g["bodies"] == 1 and max(t.extents[:2]) <= 250
        mesh[n] = dict(no=no, title=title, size=[round(float(v), 1) for v in t.extents], cm3=round(p.volume() / 1000, 1), **g)
        rule(f"Mesh gate: {n}", ok, f"{g}")
    for k in BOARDS: write_glb(k, bd, ld, mts[k], buy, bl)
    ok = all(r[1] for r in rows)
    data = dict(version=VERSION, boards={k: dict(b, mount=mesh[f"mount-{k}"]) for k, b in BOARDS.items()}, outer=dict(l=L, w=B, h=round(H, 1), w_ears=round(B + 2 * EARS["out"], 1)),
                inner=dict(l=round(L - W - EW, 1), w=round(B - 2 * W, 1), h=HI), walls=dict(side=W, dmx=EW, floor=FL, lid=LT), key=dict(KEY, y=KY, z=KZ, cut=K), rs=dict(RS, x=RX, y=RY, z=PZ),
                usb=dict(USB, x=UX, yb=UYB, z=UZ, yc=UYC, zc=UZC, open=USBO), rj=dict(RJ, y=RJY, notch=NOTCH, z0=PZ + 1.1, z1=JT + .6), boss=BOSS, status=STAT, logo=LOGO, name=NAME, insert=INS, ears=EARS, air=AIR,
                pz=PZ, t=T, zt=ZT, mesh=mesh, fit=[dict(rule=a, ok=b, got=c) for a, b, c in rows], result="PASS" if ok else "FAIL")
    (OUT / "case.json").write_text(json.dumps(data, indent=1, ensure_ascii=False))
    (OUT / f"fit-report_v{VERSION}.md").write_text(f"# ArtNet Node case v{VERSION}: fit report\n\n**{data['result']}**\n\n| Rule | Result | Measured |\n|---|---|---|\n" +
                                       "".join(f"| {a} | {'PASS' if b else 'FAIL'} | {c} |\n" for a, b, c in rows), encoding="utf-8")
    for a, b, c in rows:
        if not b: print("FAIL", a, "·", c)
    print(data["result"], len(rows), "rules", data["outer"]); [print(k, v) for k, v in mesh.items()]; sys.exit(0 if ok else 1)


def write_glb(k, bd, ld, mt, buy, bl):
    s = trimesh.Scene(); b = BOARDS[k]
    def put(name, t, rgb, met=.0, ro=.6):
        t = t.copy(); t.unmerge_vertices(); rgb = [round(255 * (v / 255) ** 2.2) for v in rgb]          # glTF colours are linear
        t.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(name=name, baseColorFactor=[*rgb, 255], metallicFactor=met, roughnessFactor=ro))
        M = trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]) @ trimesh.transformations.translation_matrix([-L / 2, -B / 2, 0])
        t.apply_transform(M); t.apply_scale(.001); s.add_geometry(t, geom_name=name, node_name=name)
    put("case_body", tri(bd), (34, 34, 37)); put("case_lid", tri(ld), (34, 34, 37)); put("mount", tri(mt), (200, 150, 60))
    p = board_solids(b, "split"); f = b["x0"] - b["over"]
    jack = box(f - 1, f + 9, RJY - 5.9, RJY + 5.9, PZ + 4.2, PZ + 11.4) + box(f - 1, f + 9, RJY - 3, RJY + 3, PZ + 11, PZ + 13.6)
    put("board", tri(p["pcb"][0]), (20, 24, 30)); put("board_rj45", tri(p["jack"][0] - jack), (190, 194, 200), .8, .35)
    put("board_pins", tri(add(p["pins"])), (205, 170, 90), .6)
    if k == "p4": x, y, t = b["x0"], b["y0"], PZ + T; put("board_top", tri(add(box(x + 22.3, x + 54.5, y, y + 21, t + 12.4, t + 14), box(x + 22.6, x + 25.2, y + 3, y + 18, t, t + 12.4), box(x + 36, x + 50, y + 3, y + 16, t + 3, t + 12.4))), (28, 30, 34)); put("board_usb", tri(p["top"][2]), (190, 194, 200), .8, .35)
    else: put("board_top", tri(add(p["top"])), (170, 174, 180), .8, .35)
    g = STAT; put("status_strip", tri(buy["Status light strip"][0]), (24, 24, 28))
    for i, c in enumerate(((245, 170, 40), (60, 210, 90), (60, 210, 90))): put(f"light_{g['labels'][i].lower()}", tri(xcyl(L - EW - .2, L - .3, g["y"], g["z"] + i * g["pitch"], g["hole"] / 2 - .02)), c, 0, .3)
    r = buy["RS-485 module"]; put("rs485_pcb", tri(r[0]), (25, 80, 170)); put("rs485_terminal", tri(r[1]), (70, 165, 80)); put("jumper_plugs", tri(add(buy["Jumper plugs"])), (60, 60, 66))
    hole = box(L - 9, L + 1, KY - 5.9, KY + 5.9, KZ + 2.8, KZ + 10) + box(L - 9, L + 1, KY - 3, KY + 3, KZ + 9, KZ + 12.4)
    put("dmx_rj45", tri(add(buy["RJ45 keystone jack"]) - hole), (150, 152, 158))
    put("usb_c", tri(bl), (200, 150, 60)) if k == "p4" else put("usb_c", usb_mesh(), (150, 154, 165), .5, .4)
    put("screws", tri(add([Manifold.cylinder(1.7, 1.5, 3.0, Q).translate([a, c, H - 1.75]) for a, c in BOSS])), (150, 150, 156), .8, .45)
    s.export(OUT / f"artnet-node-case_{k}_v{VERSION}.glb")


if __name__ == "__main__":
    main()
