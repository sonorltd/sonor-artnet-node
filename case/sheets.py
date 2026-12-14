#!/usr/bin/env python3
"""Drawing sheets for the ArtNet Node case, from build_case.py's own geometry (run it the same way, after build_case.py).
House sheet style = tools/lib/led_sign_sheets.py in the sonor-crystowl repo, read from the sibling folder. Writes out/sheets/*.svg."""
import importlib.util, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
def load(name, p):
    s = importlib.util.spec_from_file_location(name, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
C = load("build_case", HERE / "build_case.py")
SH = load("sheets_kit", HERE.parent.parent / "STUDIO - Crystowl" / "tools" / "lib" / "led_sign_sheets.py")
OUT = HERE / "out" / "sheets"; OUT.mkdir(parents=True, exist_ok=True)
f = SH.f; K = 5.0                                     # px per mm
GOLD, CUT, PCB, RS, MET = "#d9b96a", "#26324a", "#5fd3ff", "#78ba57", "#c9d3e0"


def path(cs, tf, fill="none", stroke=SH.TX2, w=1.1, extra=""):
    d = "".join("M" + " L".join("%s %s" % tuple(f(v) for v in tf(x, y)) for x, y in poly) + "Z" for poly in cs.to_polygons())
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}" fill-rule="evenodd" {extra}/>'
def rect(tf, x0, y0, x1, y1, stroke, fill="none", w=1.2, dash=""):
    (a, b), (c, d) = tf(x0, y0), tf(x1, y1); x, y = min(a, c), min(b, d)
    return f'<rect x="{f(x)}" y="{f(y)}" width="{f(abs(a - c))}" height="{f(abs(b - d))}" fill="{fill}" stroke="{stroke}" stroke-width="{w}"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>"
def circ(tf, x, y, r, stroke, dash="", fill="none"):
    a, b = tf(x, y); return f'<circle cx="{f(a)}" cy="{f(b)}" r="{f(r * K)}" fill="{fill}" stroke="{stroke}" stroke-width="1.2"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>"
def lab(x, y, t, cls="pt", anchor="middle", col=None):
    return f'<text x="{f(x)}" y="{f(y)}" class="{cls}" text-anchor="{anchor}"' + (f' style="fill:{col}"' if col else "") + f'>{SH.e(t)}</text>'
def bg(x, y, t, col=SH.TXT):                          # a label that stays readable over lines
    w = 6.1 * len(t) + 10
    return f'<rect x="{f(x - w / 2)}" y="{f(y - 11)}" width="{f(w)}" height="16" rx="3" fill="{SH.BG}" opacity=".85"/>' + lab(x, y + 1, t, "pt", col=col)
def view(m, how):
    """Project a solid: plan (x, y), side (x, z) or end (y, z)."""
    if how == "side": m = m.rotate([-90, 0, 0])        # (x, y, z) -> (x, z, -y)
    if how == "end": m = m.rotate([0, 0, -90]).rotate([-90, 0, 0])
    return m.project()
def frame(code, title, sub, w, h, body, legend=(), notes=(), tag="all"):
    (OUT / f"{code}_{title.lower().replace(' ', '-').replace(',', '')}_v{C.VERSION}.svg").write_text(
        SH.frame(code, title, sub, w, h, "".join(body), tag=tag, tag_label="board", legend=legend, notes=notes, gen=C.VERSION,
                 project="STUDIO · ARTNET NODE", generator="case/sheets.py"), encoding="utf-8")


def general():
    b, l = C.body(), C.lid(); s = []
    L, B, H, E = C.L, C.B, C.H, C.EARS["out"]
    ox, oy = 70, 40 + (B + E) * K
    plan = lambda x, y: (ox + x * K, oy - y * K)
    s += [path(view(b, "plan"), plan, SH.FRAME), path(view(l, "plan"), plan, SH.BOX)]
    for t, h, x, y, r in (("NETWORK", 3.2, 7.2, C.RJY, -90), ("5 V", 3.2, 7.2, 44.3, -90), ("DMX OUT", 3.2, L - 13.4, C.KY, 90), ("ART-NET NODE", C.NAME["h"], C.NAME["x"], C.NAME["y"], 0)):
        s.append(path(C.text_cs(t, h, x, y, r), plan, GOLD, "none", 0))
    lg = C.LOGO; s.append(path(C.logo_cs().translate([lg["x"], lg["y"]]), plan, GOLD, "none", 0))
    for x, y in C.BOSS: s += [circ(plan, x, y, 3.4, SH.TX2), circ(plan, x, y, 1.7, SH.TX2)]
    s.append(SH.dim_h(*[plan(x, 0)[0] for x in (0, L)], plan(0, -E)[1] + 34, f"{L:g}", ext_from=plan(0, 0)[1]))
    s.append(SH.dim_v(plan(0, 0)[0] - 18, plan(0, B)[1], plan(0, 0)[1], f"{B:.0f}", ext_from=plan(0, 0)[0]))
    e0 = C.EARS["x"]; cy = -E / 2 - .4
    s.append(SH.dim_v(plan(L, 0)[0] + 22, plan(0, B - cy)[1], plan(0, cy)[1], f"{B - 2 * cy:.1f} fixing centres", ext_from=plan(e0 + 6, 0)[0], side="right"))
    s.append(lab(plan(L / 2, 0)[0], plan(0, -E)[1] + 58, "PLAN", "h"))
    sy = plan(0, -E)[1] + 100 + H * K
    side = lambda x, z: (ox + x * K, sy - z * K)
    s += [path(view(b, "side"), side, SH.FRAME), rect(side, 0, C.ZT, L, H, SH.TX2, SH.BOX)]
    a, e = C.AIR, C.EARS; s += [rect(side, x - a["w"] / 2, a["z0"], x + a["w"] / 2, a["z1"], SH.TX2, SH.BG, .8) for x in a["x"]]
    x0, x1 = e["x"] - e["l"] / 2, e["x"] + e["l"] / 2; s.append(rect(side, x0, 0, x1, e["t"], SH.TX2, SH.FRAME)); s += [rect(side, x, e["t"], x + 1.68, 10, SH.TX2, SH.FRAME, .8) for x in (x0 + .4, x1 - 2.08)]
    s.append(SH.dim_h(side(x0, 0)[0], side(x1, 0)[0], side(0, 0)[1] + 18, f"ear {e['l']:g}", ext_from=side(0, 0)[1]))
    s.append(SH.dim_v(side(0, 0)[0] - 18, side(0, H)[1], side(0, 0)[1], f"{H:.1f}", ext_from=side(0, 0)[0]))
    s.append(lab(side(L / 2, 0)[0], side(0, 0)[1] + 44, "SIDE", "h"))
    ex = plan(L, 0)[0] + 270
    def end(name, y0, flip, draw):
        t = (lambda y, z: (ex + (E + (B - y if flip else y)) * K, y0 - z * K))
        s.append(rect(t, 0, 0, B, C.ZT, SH.TX2, SH.FRAME)); s.append(rect(t, 0, C.ZT, B, H, SH.TX2, SH.BOX))
        s.append(rect(t, -E, 0, 0, 3.2, SH.TX2, SH.FRAME)); s.append(rect(t, B, 0, B + E, 3.2, SH.TX2, SH.FRAME)); draw(t)
        s.append(lab(ex + (E + B / 2) * K, y0 + 44, name, "h"))
        return t
    def dmx(t):
        y, z, k = C.KY, C.KZ, C.K
        s.extend([rect(t, y - k["w"] / 2, z - .15, y + k["w"] / 2, z + k["h"] - .15, GOLD, SH.BG), rect(t, y - 7.25, z, y + 7.25, z + 16.2, MET, CUT), rect(t, y - 5.9, z + 2.8, y + 5.9, z + 10, MET, SH.BG), rect(t, y - 3, z + 10, y + 3, z + 12.4, MET, SH.BG)])
        g = C.STAT
        for i, n in enumerate(g["labels"]):
            zz = g["z"] + i * g["pitch"]; c = t(g["y"], zz); s.append(f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="{g["hole"] / 2 * K:.1f}" fill="{("#f5aa28", "#3cd25a", "#3cd25a")[i]}" stroke="{GOLD}"/>')
            s.append(path(C.text_cs(n, g["lh"], g["ly"], zz), t, GOLD, "none", 0))
        s.append(SH.dim_h(t(y, 0)[0], t(B, 0)[0], t(0, 0)[1] + 22, f"{B - y:.1f}", ext_from=t(0, z)[1]))
        s.append(SH.dim_v(t(B, 0)[0] + 16, t(0, z + k["h"])[1], t(0, z)[1], "14.9 × 16.7 opening", ext_from=t(y + 8, 0)[0], side="right"))
    def net(t):
        s.append(rect(t, C.RJY - C.NOTCH / 2, C.PZ + 1.1, C.RJY + C.NOTCH / 2, C.ZT, SH.TX2, SH.BOX)); s.append(rect(t, C.RJY - 8, C.PZ + C.T, C.RJY + 8, C.JT, PCB, CUT))
        oy_, oz = C.USBO; s.append(rect(t, C.UYC - oy_ / 2, C.UZC - oz / 2, C.UYC + oy_ / 2, C.UZC + oz / 2, GOLD, SH.BG)); s.append(rect(t, C.UYC - 1.6, C.UZC - 4.5, C.UYC + 1.6, C.UZC + 4.5, MET, CUT))
        a, b_ = sorted((t(C.RJY, 0)[0], t(C.UYC, 0)[0])); s.append(SH.dim_h(a, b_, t(0, 0)[1] + 22, f"{C.UYC - C.RJY:.1f}", ext_from=t(0, 10)[1]))
        s.append(lab(t(C.RJY, 0)[0], t(0, 20)[1], "RJ45", col=PCB)); s.append(SH.dim_h(*sorted((t(0, 0)[0], t(B, 0)[0])), t(0, H)[1] - 12, f"{B:.0f}", ext_from=t(0, H)[1]))
    t1 = end("NETWORK END", 40 + H * K, True, net)
    s.append(SH.dim_h(t1(B + E, 0)[0], t1(-E, 0)[0], 40 + H * K + 76, f"{B + 2 * E:.0f} over the ears", ext_from=40 + H * K))
    end("DMX END", sy, False, dmx)
    frame("G-01", "General arrangement", "Outside sizes in mm, all views to one scale · the same body and lid for every board", int(ex + (B + 2 * E) * K + 150), int(sy + 60), s,
          legend=[("box", SH.FRAME, "AN-P01 body", None), ("box", SH.BOX, "AN-P02 lid", None), ("box", CUT, "bought part", None), ("line", GOLD, "engraving and openings", None)],
          notes=[f"Sonor logo and wordmark engraved {C.LOGO['deep']} deep in the lid, {C.LOGO['h']:g} high. No vents in the lid. Lid: 3 × M3 × 8 countersunk. Three Ø3 light holes on the DMX end: power, network, DMX.", "Fixing slots Ø4.5 × 11.5 long, one each side. Walls 2.5, floor 2.4, lid 2.8. The 5 V opening is 7.6 × 13.4 for a USB-C plug's moulding; the PoE node closes it with AN-P06."])


def board_marks(k, t, sec=False):
    b = C.BOARDS[k]; p = C.board_solids(b, "split"); o = []
    for part, col, fill in (("pcb", PCB, "rgba(95,211,255,.14)"), ("jack", MET, "rgba(201,211,224,.14)"), ("top", PCB, "rgba(95,211,255,.08)"), ("pins", GOLD, "none")):
        for m in p[part]:
            x0, y0, z0, x1, y1, z1 = m.bounding_box(); u = (x0, z0, x1, z1) if sec else (x0, y0, x1, y1)
            o.append(rect(t, *u, col, fill, 1, "4 3" if part == "pins" else ""))
    return o


def inside():
    """Three plans with the lid off, one per board, then the section through the jack line of the tallest."""
    bd, ld = C.body(), C.lid(); s = []; L, B, H = C.L, C.B, C.H; kk = list(C.BOARDS); gap = 120; W_ = L * K + gap; x0, y0 = 40, 40 + B * K
    for i, k in enumerate(kk):
        c, r = i % 2, i // 2; ox, oy = x0 + c * W_, y0 + r * (B * K + 110)
        p = lambda x, y, ox=ox, oy=oy: (ox + x * K, oy - y * K); b = C.BOARDS[k]; mt = C.mount(b)
        s += [path(bd.slice(C.PZ - 1), p, CUT, SH.EDGE), path(bd.slice(C.PZ + 2), p, SH.EDGE, SH.TX2), path(view(mt, "plan"), p, "rgba(217,185,106,.22)", GOLD, .9)] + board_marks(k, p)
        s.append(rect(p, C.RX, C.RY, C.RX + 45, C.RY + 15, RS, "rgba(120,186,87,.12)")); y = C.KY
        s += [rect(p, L - 9.8, y - 7.25, L - .1, y + 7.25, MET, "rgba(201,211,224,.14)"), rect(p, L - 33, y - 9.85, L - 9.8, y + 9.85, MET, "rgba(201,211,224,.14)")]
        if k == "p4": s.append(rect(p, C.UX, C.UYB - 6.8, C.UX + 13.97, C.UYB, GOLD, "rgba(217,185,106,.22)"))
        else: s.append(rect(p, C.UX, C.UYB - 4.77, C.UX + 13.97, C.UYB, GOLD))
        for x, yy in C.BOSS: s.append(circ(p, x, yy, 2.1, GOLD))
        s += [bg(*p(C.RX + 22, C.RY + 7.5), "RS-485 module"), bg(*p(L - 18, C.KY), "DMX RJ45"), bg(*p(13, C.RJY), "RJ45"), bg(*p(b["x0"] + b["l"] * .62, C.RJY), {"wt32": "WT32-ETH01", "p4": "P4 + PoE module"}[k])]
        g = C.STAT; s.append(rect(p, L - C.EW - 2.25, g["y"] - 6, L - C.EW - .15, g["y"] + 6, "#3cd25a", "rgba(60,210,90,.2)")); s.append(bg(*p(L - 10, g["y"] - 10), "lights"))
        s.append(SH.dim_h(p(b["x0"], 0)[0], p(b["x0"] + b["l"], 0)[0], p(0, 0)[1] + 22, f"{b['l']:g} board", ext_from=p(0, b["y0"])[1]))
        s.append(SH.dim_h(p(C.RX + 45, 0)[0], p(L - 33, 0)[0], p(0, B)[1] - 14, f"{L - 33 - C.RX - 45:.0f}", ext_from=p(0, 40)[1]))
        s.append(lab(p(L / 2, 0)[0], p(0, 0)[1] + 48, f"{b['part']} · {b['name']}", "h"))
    tx, ty = x0 + W_, y0 + 130 + H * K * 1.5 + 70
    rows = [["WT32-ETH01", "54.88 × 25.32", "5 V at the 5V pin", "AN-P03"], ["ESP32-P4-POE-ETH", "78 × 21", "PoE from the switch", "AN-P04 + P06"], ["Status light strip", "3 LEDs, 20.8 × 12", "5 V through a diode", "slot in the DMX end"], ["RS-485 module", "44-45 × 14-15", "", "cradle, 1 cable tie"], ["RJ45 keystone jack", "14.5 × 16.2 face", "", "clicks in from inside"], ["USB-C board", "20.32 × 13.97", "", "slot in body and lid"]]
    t, h = SH.table(x0, ty, ["part", "size", "power", "held by"], rows, [150, 130, 150, 150]); s.append(t)
    # section
    sy = y0 + 130 + H * K * 1.5; q = lambda x, z: (x0 + x * K, sy - z * K); cut = C.RJY; sec = lambda m, y: m.rotate([-90, 0, 0]).slice(-y)
    s += [path(sec(bd, cut), q, SH.EDGE, SH.TX2), path(sec(ld, cut), q, "#4a5a78", SH.TX2), path(sec(C.mount(C.BOARDS["p4"]), cut), q, "rgba(217,185,106,.35)", GOLD)] + board_marks("p4", q, True)
    s += [SH.dim_v(q(L, 0)[0] + 18, q(0, H)[1], q(0, 0)[1], f"{H:.1f}", ext_from=q(L, 0)[0], side="right"), SH.dim_v(q(98, 0)[0], q(0, C.ZT)[1], q(0, C.FL)[1], "34 inside", side="right"),
          bg(*q(13, C.PZ + 8), "RJ45"), bg(*q(46, C.PZ + 18), "PoE module"), bg(*q(42, C.PZ - 4.5), "header pins, 8.5 long", GOLD), lab(q(L / 2, 0)[0], q(0, 0)[1] + 26, "SECTION THROUGH THE NETWORK JACK, WAVESHARE FITTED (THE TALLEST)", "h")]
    ky = C.KY; q2 = lambda x, z: (tx + (x - 70) * K * 1.5, sy - z * K * 1.5 + 0)
    cutb = (lambda m: (sec(m, ky) ^ C.CrossSection.square([60, 60]).translate([70, 0])))
    s += [path(cutb(bd), q2, SH.EDGE, SH.TX2), path(cutb(ld), q2, "#4a5a78", SH.TX2)] + [path(m.rotate([-90, 0, 0]).project(), q2, "rgba(201,211,224,.16)", MET) for m in C.bought()["RJ45 keystone jack"]]
    s += [bg(*q2(88, 13), "keystone jack"), lab(*[v + d for v, d in zip(q2(98, 0), (0, 26))], "SECTION THROUGH THE DMX JACK (1.5 ×)", "h"), SH.dim_h(q2(L - 9.7, 0)[0], q2(L - 8, 0)[0], q2(0, 34)[1], "1.7 ledge", ext_from=q2(0, 27)[1])]
    frame("X-01", "Inside, layout and section", "One body and lid · the gold mount changes with the board, and puts every RJ45 in the same place", int(tx + 600), int(ty + h + 20), s,
          legend=[("line", PCB, "node board", None), ("line", GOLD, "printed mount", None), ("line", RS, "RS-485 module", None), ("line", MET, "RJ45 jacks", None)],
          notes=["RJ45 height (13.5) and board thickness (1.6) are typical values. The Waveshare outline is the maker's drawing; its PoE module height (18) is an estimate. Check on the real boards before printing."])


def wiring():
    s = []; V5, G, D, A_, B_ = SH.V5, SH.V0, "#5fd3ff", "#78ba57", "#f5d05c"
    b, p0, _ = SH.block(0, 90, 150, "5 V supply", "USB-C, 1 A or more", R=[("USB-C", "o")], kind="ext"); s.append(b)
    b, p1, _ = SH.block(230, 70, 170, "USB-C breakout", "Adafruit 4090 (no PoE)", L=[("USB-C", "i")], R=[("VBUS", "v"), ("GND", "g")]); s.append(b)
    b, p2, _ = SH.block(500, 50, 190, "Node board", "pins per board: table below", L=[("5V", "v"), ("GND", "g"), ("RJ45", "n")], R=[("DMX TX", "d"), ("enable", "e"), ("lights", "s")], kind="hi"); s.append(b)
    b, p3, _ = SH.block(820, 30, 190, "RS-485 module", "MAX485 or MAX3485", L=[("DI", "d"), ("DE", "e"), ("RE", "r"), ("VCC", "v"), ("GND", "g")], R=[("A", "a"), ("B", "b"), ("GND", "c")]); s.append(b)
    b, p4, _ = SH.block(1140, 50, 190, "RJ45 keystone jack", "DMX out, T568B colours", L=[("1  data +", "a"), ("2  data −", "b"), ("7, 8  common", "c")]); s.append(b)
    b, p6, _ = SH.block(820, 250, 190, "Status light strip", "3 × SK6812: power, network, DMX", L=[("DIN", "d"), ("5V", "v"), ("GND", "g")]); s.append(b)
    b, p5, _ = SH.block(230, 270, 170, "Network switch", "Art-Net, UDP 6454", R=[("RJ45", "o")], kind="ext"); s.append(b)
    def w(a, c, mid, col, cid, at=None): s.append(SH.cable([a, (mid, a[1]), (mid, c[1]), c], [col], cid, at))
    w(p0["o"], p1["i"], 190, "#c9d3e0", "P1"); w(p1["v"], p2["v"], 440, V5, "W1", (470, p2["v"][1])); w(p1["g"], p2["g"], 420, G, "W2", (452, p2["g"][1]))
    w(p5["o"], p2["n"], 450, "#c9d3e0", "N1", (450, 250))
    w(p2["d"], p3["d"], 760, D, "W3", (725, p2["d"][1])); w(p2["e"], p3["e"], 780, "#e67eb1", "W4", (725, p2["e"][1])); s.append(SH.cable([p3["e"], (800, p3["e"][1]), (800, p3["r"][1]), p3["r"]], ["#e67eb1"]))
    s.append(SH.cable([(440, p1["v"][1]), (440, 210), (770, 210), (770, p3["v"][1]), p3["v"]], [V5], "W5", (620, 210))); s.append(SH.cable([(420, p1["g"][1]), (420, 230), (790, 230), (790, p3["g"][1]), p3["g"]], [G], "W6", (620, 230)))
    LC = "#b48cff"; w(p2["s"], p6["d"], 730, LC, "W10", (775, p6["d"][1]))
    s.append(SH.cable([(440, 210), (440, p6["v"][1]), p6["v"]], [V5], "W11", (620, p6["v"][1]))); s.append(SH.cable([(420, 230), (420, p6["g"][1]), p6["g"]], [G], "W12", (620, p6["g"][1])))
    w(p3["a"], p4["a"], 1060, A_, "W7", (1090, p4["a"][1])); w(p3["b"], p4["b"], 1075, B_, "W8", (1108, p4["b"][1])); w(p3["c"], p4["c"], 1050, G, "W9", (1090, p4["c"][1]))
    rows = [["WT32-ETH01", "IO17", "IO4", "IO14", "5V pin, from the USB-C board", "MAX485, 5 V"], ["ESP32-P4-POE-ETH", "GPIO23", "GPIO22", "GPIO21", "PoE. No USB-C board, no W1, W2", "MAX3485, VCC from the board's 3V3"]]
    s.append(lab(0, 420, "Which pins on which board", "h", "start")); t, h1 = SH.table(0, 432, ["board", "DMX TX", "enable", "lights", "power in", "RS-485 module"], rows, [170, 80, 80, 80, 230, 260]); s.append(t)
    rows = [["1", "white / orange", "data +  (A)", "3"], ["2", "orange", "data −  (B)", "2"], ["7", "white / brown", "common  (GND)", "1"], ["8", "brown", "common  (GND)", "1"], ["3, 4, 5, 6", "", "not connected", ""]]
    s.append(lab(950, 420, "DMX on the RJ45", "h", "start")); t, h2 = SH.table(950, 432, ["RJ45 pin", "T568B colour", "DMX", "XLR pin"], rows, [90, 120, 130, 60]); s.append(t)
    y2 = 432 + h1 + 40
    rows = [["W1 · W2", "USB-C VBUS, GND → board 5V, GND", "0.5 mm²", "red, black"], ["W3 · W4", "DMX TX → DI, enable → DE + RE (linked)", "0.14 mm²", "blue, pink"], ["W5 · W6", "5 V (3V3 on the PoE board), GND → module VCC, GND", "0.25 mm²", "red, black"], ["W7 · W8 · W9", "A → pin 1, B → pin 2, GND → pins 7 and 8", "solid Cat5e core", "T568B"], ["W10", "lights pin → 330 Ω → DIN, the end the arrows point away from", "0.14 mm²", "violet"], ["W11 · W12", "5 V → 1N4001 diode → 5V, GND → GND (PoE board: 5 V from VSYS)", "0.25 mm²", "red, black"]]
    s.append(lab(0, y2, "Wire schedule", "h", "start")); t, h3 = SH.table(0, y2 + 12, ["id", "from → to", "size", "colour"], rows, [120, 480, 150, 110]); s.append(t)
    frame("E-01", "Wiring", "DMX out, the normal mode · signal runs left to right", 1370, y2 + 12 + h3 + 10, s,
          legend=[("line", V5, "supply", None), ("line", G, "0 V", None), ("line", D, "DMX data", None), ("line", "#e67eb1", "driver enable", None), ("line", "#b48cff", "status lights", None), ("line", A_, "data + (A)", None), ("line", B_, "data − (B)", None)],
          notes=["Strip: 3 LEDs cut from the bare SK6812 RGBW 144 per metre strip used in the LED sign. The diode drops its supply to about 4.3 V, so it accepts the 3.3 V signal.", "Solder to the node board's pins: jumper plugs do not fit under it. Allow 0.3 A at 5 V, 1.5 W (estimate). DMX on the RJ45 follows ANSI E1.27-2, as listed by ETC.", "Logger mode only: use a 3.3 V MAX3485, because RO would put 5 V on an ESP32 pin, and take off the module's 120 Ω (R7) so it does not load the line."])


general(); inside(); wiring(); print("sheets:", *[p.name for p in sorted(OUT.glob("*.svg"))])
