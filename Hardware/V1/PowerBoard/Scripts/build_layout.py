#!/usr/bin/env python3
"""Robot power board V1, Layout3 (Layout3b: Draft8 DNP SNSOUT cap): outline, holes, placement, planes, pours and vias (no signal routing).

Run with KiCad's bundled Python (pcbnew 10.0.6), headless:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
      Hardware/V1/PowerBoard/Scripts/build_layout.py <netlist.net>

Inputs: design.py (parts, footprints) and the schematic's kicadsexpr netlist (pad -> net), so the board's nets are
the schematic's. Writes PowerBoardV1.kicad_pcb, sets the project's Board Setup values for JLCPCB (4 layers, 2 oz outer;
Tools/JlcpcbRules/BoardSetup-2026-12-23-V2.md) and copies the 2 oz rules file (V3, unchanged) in as PowerBoardV1.kicad_dru.

Coordinates: mm, board origin at its top-left corner, y down. The board is 100 x 100 mm. The left wheel (sheet 4) is
on the left half; the right wheel (sheet 5) takes the mirrored positions (its half-bridge 1 is its inner column, see
FET_CFG). Port at the top edge (facing the main board); bus and motor terminals along the bottom edge, off the heatsink;
each half-bridge a column (high side over low side) above its terminal, over the heatsink.
Layout2 also checks what it places (checker S6): support parts within a set distance of the pin they serve, Kelvin
ties at their pads, the NTC at the hottest high side, clamp holes, nuts and bare copper against the heatsink. The
table goes to LayoutChecks.txt; any miss makes the script exit 3 (after saving the board, so it can be inspected).
Layout3 (checker's Layout2 review): 20 filled vias in each high-side drain pad and as many as fit in each TOLL tab,
two rows of vias beside each high-side drain pad, more bare bottom copper; and the every-IC rows (S6 built from the
netlist for every IC, so a new part can't slip through), which also place each IC's parts at its pins.
Every assumption is marked on the fab layer and in README "Layout2" and "Layout3".
"""
import itertools
import json
import math
import os
import re
import shutil
import sys

import pcbnew as p

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import design  # noqa: E402
from sexpr import parse, find, findall  # noqa: E402

PROJECT = "PowerBoardV1"
FPDIR = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
RULES_SRC = "/Users/afuglem/Initiatives/Projects/ElectricalTeam/Tools/JlcpcbRules/JLCPCB-2oz-2026-12-23-V3.kicad_dru"
W = H = 100.0
mm = p.FromMM


def V(x, y):
    return p.VECTOR2I(mm(x), mm(y))


# ------------------------------------------------------------------ options
# Fit studies (lead, 2026-12-23: FET comparison): try another FET-area arrangement WITHOUT touching the project files.
#   --hs-per-switch=2   two high-side parts in parallel per switch, each with its own gate resistor. If design.py has
#                       only one, the extra FETs and gate resistors are cloned here (refs like Q401B / R413B, gate
#                       nets like GH1G2_L) so the fit can be judged before anyone commits to a part.
#   --rg-fp=0402        gate resistors in 0402 instead of design.py's footprint.
#   --out=<dir>         write the board, LayoutStats.json and LayoutChecks.txt there (required for a fit study).
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
OPTS = dict((a[2:].split("=", 1) + [""])[:2] for a in sys.argv[1:] if a.startswith("--"))
DST = os.path.abspath(OPTS["out"]) if OPTS.get("out") else OUT
FIT = {k: OPTS[k] for k in ("hs-per-switch", "rg-fp") if k in OPTS}
if FIT and DST == OUT:
    raise SystemExit("a fit study (%s) must write elsewhere: add --out=<dir>" % ", ".join(FIT))
if DST != OUT:
    os.makedirs(DST, exist_ok=True)
    shutil.copyfile(os.path.join(OUT, PROJECT + ".kicad_pro"), os.path.join(DST, PROJECT + ".kicad_pro"))

# ------------------------------------------------------------------ netlist
net_of = {}          # (ref, pad) -> net name
ptype_of = {}        # (ref, pad) -> KiCad pin type (power_in, power_out, input, passive, ...): Layout3's every-IC rows
for net in findall(find(parse(open(ARGS[0]).read())[0], "nets"), "net"):
    name = find(net, "name")[1]
    for node in findall(net, "node"):
        net_of[(find(node, "ref")[1], find(node, "pin")[1])] = name
        pt = find(node, "pintype")
        ptype_of[(find(node, "ref")[1], find(node, "pin")[1])] = pt[1] if pt else ""

board = p.CreateEmptyBoard()
board.SetCopperLayerCount(4)
nets = {}


def get_net(name):
    if name not in nets:
        n = p.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n
    return nets[name]


def short(name):
    return name.lstrip("/").split("/")[-1]


def net_by_short(s):
    for k in set(net_of.values()):
        if short(k) == s:
            return get_net(k)
    raise KeyError(s)


# ------------------------------------------------------------------ outline
def seg(layer, a, b, w=0.1):
    s = p.PCB_SHAPE(board)
    s.SetShape(p.SHAPE_T_SEGMENT)
    s.SetLayer(layer)
    s.SetStart(V(*a))
    s.SetEnd(V(*b))
    s.SetWidth(mm(w))
    board.Add(s)


def rect(layer, x0, y0, x1, y1, w=0.1, fill=False):
    s = p.PCB_SHAPE(board)
    s.SetShape(p.SHAPE_T_RECT)
    s.SetLayer(layer)
    s.SetStart(V(x0, y0))
    s.SetEnd(V(x1, y1))
    s.SetWidth(mm(w))
    s.SetFilled(fill)
    board.Add(s)


def text(layer, x, y, t, size=1.0, mirror=False):
    tx = p.PCB_TEXT(board)
    tx.SetText(t)
    tx.SetLayer(layer)
    tx.SetPosition(V(x, y))
    tx.SetTextSize(V(size, size))
    tx.SetTextThickness(mm(size * 0.15))
    tx.SetHorizJustify(p.GR_TEXT_H_ALIGN_LEFT)
    if mirror:
        tx.SetMirrored(True)
    board.Add(tx)


for a, b in (((0, 0), (W, 0)), ((W, 0), (W, H)), ((W, H), (0, H)), ((0, H), (0, 0))):
    seg(p.Edge_Cuts, a, b)

# ------------------------------------------------------------------ footprints
parts = {q["ref"]: q for q in design.PARTS}
role = {q["role"]: q["ref"] for q in design.PARTS if q["role"]}
fps = {}


def load(ref):
    q = parts[ref]
    lib, name = q["fp"].split(":")
    path = os.path.join(OUT, PROJECT + ".pretty") if lib == PROJECT else os.path.join(FPDIR, lib + ".pretty")
    f = p.FootprintLoad(path, name)
    if f is None:
        raise RuntimeError("footprint not found: " + q["fp"])
    f.SetFPID(p.LIB_ID(lib, name))
    f.SetReference(ref)
    f.SetValue(q["value"])
    for pad in f.Pads():
        n = net_of.get((ref, pad.GetNumber()))
        if n:
            pad.SetNet(get_net(n))
    if q.get("dnp"):
        f.SetDNP(True)
    board.Add(f)
    fps[ref] = f
    return f


RG_FP = {"0402": "Resistor_SMD:R_0402_1005Metric", "0603": "Resistor_SMD:R_0603_1608Metric"}
if FIT.get("rg-fp"):
    for q in design.PARTS:
        if (q["role"] or "").startswith("R_GH"):
            parts[q["ref"]] = dict(parts[q["ref"]], fp=RG_FP[FIT["rg-fp"]])
CLONES = []          # fit study only: (clone ref, original ref)
if FIT.get("hs-per-switch"):
    for X in ("L", "R"):
        for leg in ("1", "2"):
            base = "Q_HS%s_%s" % (leg, X)
            for k in range(2, int(FIT["hs-per-switch"]) + 1):
                if "%s_%d" % (base, k) in role:
                    continue
                for orig_role, gate_pin_net in ((base, "GH%sG_%s" % (leg, X)), ("R_GH%s_%s" % (leg, X), None)):
                    o = role[orig_role]
                    c = o + chr(ord("A") + k - 1)
                    gnet = "/GH%sG%d_%s" % (leg, k, X)
                    parts[c] = dict(parts[o], ref=c, role="%s_%d" % (orig_role, k))
                    role["%s_%d" % (orig_role, k)] = c
                    for (r_, pin), n in list(net_of.items()):
                        if r_ == o:
                            net_of[(c, pin)] = gnet if short(n) == "GH%sG_%s" % (leg, X) else n
                    CLONES.append((c, o))
for ref in parts:
    load(ref)

# Stage 1: reference designators on F.Fab (assembly drawing); silk legends get placed with routing (stage 2)
for f in fps.values():
    f.Reference().SetLayer(p.F_Fab)
    f.Value().SetVisible(False)      # values are in the BOM; hidden to keep the assembly drawing legible


def place(ref, x, y, rot=0):
    f = fps[ref]
    f.SetOrientationDegrees(rot)
    f.SetPosition(V(x, y))
    placed.add(ref)


def mirror(x):
    return W - x


def mrot(rot):
    return (180 - rot) % 360


# Bands, top to bottom (left wheel; the right wheel takes the mirrored positions, see FET_CFG for its roles):
#   y  0.6-12.4  port (centre) and logic corners
#   y 12.6-25.5  wheel inputs, VREF RC, short comparator (slow signals); one hybrid per wheel in the middle
#   y 25.5-58.9  7 hybrids in a 3 x 3 grid; the middle column's two lower slots are the driver column (DRV8701 at the
#                bottom, its support parts around it, gate pins facing the FETs)
#   y 59.0-84.6  FET block: per half-bridge a column, high side on top in a VBUS field, low side below it, the phase
#                node between them, the LSS strip and wheel shunt at the bottom
#   y 85-99      bolt terminals (y 92), off the heatsink
# Centre column x 38.6-61.4: local rail, buffers, test points (top) and the bus input and bus sense (bottom).

# ------------------------------------------------------------------ Layout2 configuration
HEATSINK = (0.0, 9.6, W, 83.6)     # ASSUMED H1: 100 x 74 mm heatsink under the board (Owner's decision, plan only)
BARE = (2.0, HEATSINK[1] + 2.0, W - 2.0, HEATSINK[3] - 2.0)   # bare copper >= 2 mm inside the heatsink (lead, S1)
TERM_Y = 92.0                      # terminals: nuts and washers >= 3 mm off the heatsink edge (S1)
NUT_R = {"M5": 4.55, "M6": 5.4}    # Nord-Lock NL5 / NL6 outer radius (estimate, as build_schematic.py)
CLAMP = {"H_FET3": (50.0, 56.0), "H_FET4": (50.0, 18.0)}   # H_FET1/2: in each wheel's low-side channel (below)
CLAMP_EDGE = 4.0                   # clamp hole edge >= 4 mm inside the heatsink (S1)
M3_HOLE_R = 1.6

# FET block, parametric (lead, 2026-12-23: the package may change after the FET comparison). A swap is a config change:
#   hs / ls: footprint (design.py), rotation, parts per switch ("per_switch" > 1 needs those parts in design.py,
#            roles Q_HS1_L, Q_HS1_L_2, ...), and whether its drain pad gets filled via-in-pad.
#   heatsink: "bottom" (heat goes down through the board: bare bottom pads, thermal vias, via-in-pad) or "top"
#            (top-side-cooled packages: no bottom heatsink pads or in-pad vias; the heatsink sits on the packages).
#   cols: per wheel, (column x, half-bridge) from the left. The right wheel takes the mirrored x positions but its
#         half-bridge 1 is the INNER column, so both drivers keep the same orientation and every gate pair runs
#         straight (TDSON's gate pin is always at the right end of its source row: it can't be mirrored).
FET_CFG = dict(
    hs=dict(fp=design.SON5X6, rot=90, per_switch=2, inpad=True),     # Draft6, ASSUMED H2b: 2 dies per switch
    ls=dict(fp=design.TOLL, rot=90, per_switch=1, inpad=True),
    heatsink="bottom",
    cols="auto",         # "auto" (auto_cols) or {"L": ((x, leg), ...), "R": ...}; Layout2 single-die was
                         # {"L": ((16.0, "1"), (32.7, "2")), "R": ((W - 32.7, "1"), (W - 16.0, "2"))}
    hs_y=63.6,           # high-side centre
    gap=1.6,             # high-side source pins to low-side drain pad (the phase row the gate pairs run along)
    lane_w=2.5,          # gate lane right of the lane column's high side: holds its last gate resistor and the GH/SH pair
    lane_gap=0.55,       # high-side courtyard to the lane (single-die Layout2: 2.0)
    ls_shift=1.5,        # low sides moved outward from the channel between a wheel's columns (room for a clamp screw)
    centre=(39.2, 60.8), # the wheels' inner limits: left wheel's notch resistor <= 39.2, right wheel's high side >= 60.8
    inpad_via=(0.6, 0.3),            # filled and capped via-in-pad: 0.6 / 0.3 mm (2 oz floor; JLCPCB fills 0.2-0.5 mm)
    inpad_pitch={"hs": 0.9, "ls": 0.9},  # Layout3 (checker B1): 5 x 4 = 20 per SON drain pad; TOLL tab as many as fit
    beside=dict(rows=2, pitch=0.9, first=0.6),  # Layout3 (B1): two rows of 0.6/0.3 vias beside each high-side drain
                                                # pad, in its VBUS pour; first row 0.6 mm off the pad edge (centre)
)
if FIT.get("hs-per-switch"):
    FET_CFG["hs"]["per_switch"] = int(FIT["hs-per-switch"])
DRV_ROT = 180        # both drivers: gate pins (17-24) face the FETs, VM and charge pump to the right, AVDD/DVDD on top
DRV_COL = (14.0, 36.65, 27.4, 58.85)    # left driver column (the middle hybrid column's two lower slots)
NTC_AT = "Q_HS1_L"   # the hottest high side by the thermal model (README "Layout2"); the NTC sits beside its drain
TERM_X = {"J_MP_L": 14.0, "J_MN_L": 28.0, "J_BUS+": 42.5, "J_BUS-": 57.5, "J_MP_R": W - 28.0, "J_MN_R": W - 14.0}

placed = set()
R = lambda r: role[r]  # noqa: E731
FIXED = set()        # placed at a set position (not by the packer)


def fixed(ref, x, y, rot=0):
    place(ref, x, y, rot)
    FIXED.add(ref)


def pad_by_num(ref, num):
    for pd in fps[ref].Pads():
        if pd.GetNumber() == num:
            return pd
    raise KeyError((ref, num))


def pads_on(ref, netname):
    return [pd for pd in fps[ref].Pads() if short(pd.GetNetname()) == netname]


def pbox(pd):
    b = pd.GetBoundingBox()
    return (p.ToMM(b.GetLeft()), p.ToMM(b.GetTop()), p.ToMM(b.GetRight()), p.ToMM(b.GetBottom()))


def pxy(pd):
    return p.ToMM(pd.GetPosition().x), p.ToMM(pd.GetPosition().y)


def big_pad(ref, netname):
    return max(pads_on(ref, netname), key=lambda pd: pd.GetSize().x * pd.GetSize().y)


def pad_xy(ref, netname):
    return pxy(pads_on(ref, netname)[0])


# --- mechanical: 4 corner M3 (frame; H603/H604 also carry the terminal strip), 4 heatsink clamps inside the heatsink
for r, (x, y) in (("H_CORNER1", (4, 4)), ("H_CORNER2", (96, 4)), ("H_CORNER3", (4, 96)), ("H_CORNER4", (96, 96))):
    fixed(R(r), x, y)

# --- terminals along the bottom edge: L M+ | L M- | BUS+ (M6) | BUS- (M5) | R M+ | R M- (Layout2: the right wheel's
# M+ is the inner one, so its half-bridge 1 is its inner column; labelled on silk at stage 2)
for r, x in TERM_X.items():
    fixed(R(r), x, TERM_Y)

# --- port: top edge, centred, facing the main board
jp = fps[R("J_PORT")]
jp.SetOrientationDegrees(0)
jp.SetPosition(V(0, 0))
bb = jp.GetCourtyard(p.F_CrtYd).BBox()
fixed(R("J_PORT"), 50 - p.ToMM(bb.Centre().x), 0.6 - p.ToMM(bb.GetTop()))

HYB_X = (7.3, 20.7, 34.1)
HYB_Y = (31.1, 42.2, 53.3)
HYB_TOP = (20.7, 19.95)            # the hybrid displaced by the driver column
COLS = {}                          # wheel -> [(x, leg, hs refs, ls refs)]
LANE = {}                          # wheel -> (x0, x1)
GEOM = {}                          # wheel -> dict of y levels


def side_refs(kind, leg, X):
    base = "Q_%s%s_%s" % (kind, leg, X)
    refs = [R(base)]
    k = 2
    while (base + "_%d" % k) in role:
        refs.append(R(base + "_%d" % k))
        k += 1
    want = FET_CFG["hs" if kind == "HS" else "ls"]["per_switch"]
    if len(refs) != want:
        raise SystemExit("FET_CFG asks for %d parts per switch but design.py has %d for %s" % (want, len(refs), base))
    return refs


def court(ref):
    cy = fps[ref].GetCourtyard(p.F_CrtYd).BBox()
    return (p.ToMM(cy.GetLeft()), p.ToMM(cy.GetTop()), p.ToMM(cy.GetRight()), p.ToMM(cy.GetBottom()))


SON_GAP = 0.55       # courtyard gap to a QFN/DFN/SON (the rules' 0.50 mm assembly spacing, as spacing() below)


_RGW = []


def rg_width():
    """Width of a gate resistor standing vertically (rot 270) beside its FET's gate pin (measured once, before the
    resistors are placed)."""
    if not _RGW:
        f = fps[R("R_GH1_L")]
        f.SetOrientationDegrees(270)
        c = court(R("R_GH1_L"))
        _RGW.append(c[2] - c[0])
    return _RGW[0]


def switch_pitch(refs, rot):
    """Parallel parts sit side by side; between them a gap that holds the left part's own gate resistor (its gate pin
    is at its source row's right end: TDSON can't be mirrored)."""
    f = fps[refs[0]]
    f.SetOrientationDegrees(rot)
    f.SetPosition(V(0, 0))
    c = court(refs[0])
    w = c[2] - c[0]
    return w, (w + 0.3 if len(refs) == 1 else w + 2 * SON_GAP + rg_width())


def place_switch(refs, cx, y, rot):
    """One switch: its parts side by side along x, centred on cx."""
    w, pitch = switch_pitch(refs, rot)
    for i, ref in enumerate(refs):
        fixed(ref, cx + (i - (len(refs) - 1) / 2.0) * pitch, y, rot)


def auto_cols():
    """Column centres for parallel high sides (fit study). Left wheel: outer column, gate lane, inner column, and the
    inner column's last gate resistor in a notch on its right, against the centre column (x 38.4). Right wheel: NOT
    mirrored (the gate pins can't be): inner column from x 61.8 (clear of the bus shunts), its last gate resistor in
    the lane, then the outer column with its notch toward the board edge. Returns the cols dict and the outer copper
    margins (board-edge pour line to the outermost courtyard)."""
    hs = side_refs("HS", "1", "L")
    w, pitch = switch_pitch(hs, FET_CFG["hs"]["rot"])
    gw = w + (len(hs) - 1) * pitch
    notch = SON_GAP + rg_width()
    lane = FET_CFG["lane_gap"] + FET_CFG["lane_w"] + 0.6
    in_r = FET_CFG["centre"][0] - notch
    c_in = in_r - gw / 2
    c_out = in_r - gw - lane - gw / 2
    r_in = FET_CFG["centre"][1] + gw / 2
    r_out = FET_CFG["centre"][1] + gw + lane + gw / 2
    margins = {"L": c_out - gw / 2 - 0.5, "R": 99.5 - (r_out + gw / 2 + notch)}
    return {"L": ((c_out, "1"), (c_in, "2")), "R": ((r_in, "1"), (r_out, "2"))}, margins, gw


FIT_MARGIN = None
if FET_CFG["cols"] == "auto":
    FET_CFG["cols"], FIT_MARGIN, FIT_GW = auto_cols()
    print("FET block: high-side group %.2f mm wide; outer copper margin L %.2f mm, R %.2f mm; columns %s"
          % (FIT_GW, FIT_MARGIN["L"], FIT_MARGIN["R"], FET_CFG["cols"]))
for X, mx in (("L", lambda x: x), ("R", mirror)):
    left = X == "L"
    sheet = "p4" if left else "p5"
    COLS[X] = []
    hs_cfg, ls_cfg = FET_CFG["hs"], FET_CFG["ls"]
    for cx, leg in FET_CFG["cols"][X]:
        hs, ls = side_refs("HS", leg, X), side_refs("LS", leg, X)
        place_switch(hs, cx, FET_CFG["hs_y"], hs_cfg["rot"])
        # low side straight below: its drain pad starts FET_CFG["gap"] below the high side's source pins
        src_bot = max(pbox(pd)[3] for r in hs for pd in pads_on(r, "SH%s_%s" % (leg, X)))
        lcx = cx + (FET_CFG["ls_shift"] if cx > (min(c for c, _ in FET_CFG["cols"][X]) + 1.0) else -FET_CFG["ls_shift"])
        place_switch(ls, lcx, 0.0, ls_cfg["rot"])
        d_top = min(pbox(pd)[1] for r in ls for pd in [big_pad(r, "SH%s_%s" % (leg, X))])
        place_switch(ls, lcx, src_bot + FET_CFG["gap"] - d_top, ls_cfg["rot"])
        COLS[X].append((cx, leg, hs, ls))
    COLS[X].sort()
    hs0, ls0 = COLS[X][0][2][0], COLS[X][0][3][0]
    src_top = min(pbox(pd)[1] for (cx, leg, hs, ls) in COLS[X] for r in hs for pd in pads_on(r, "SH%s_%s" % (leg, X)))
    lss_top = min(pbox(pd)[1] for (cx, leg, hs, ls) in COLS[X] for r in ls for pd in pads_on(r, "LSS_" + X))
    lsc = [court(r) for (cx, leg, hs, ls) in COLS[X] for r in ls]
    GEOM[X] = dict(src_top=src_top, phase_top=src_top - 0.25, vb_bot=src_top - 0.1, lss_top=lss_top - 0.2,
                   lss_bot=84.6, ls_bot=max(c[3] for c in lsc),
                   chan=(lsc[0][2], lsc[-1][0]))
    hc = court(COLS[X][0][2][-1])                 # the left column's high side (its gate faces the lane)
    LANE[X] = (hc[2] + FET_CFG["lane_gap"], hc[2] + FET_CFG["lane_gap"] + FET_CFG["lane_w"])
    # heatsink clamp screw in the channel between the wheel's low sides, below the phase row, above the wheel shunt
    ld_top = min(pbox(big_pad(ls[0], "SH%s_%s" % (leg, X)))[1] for (cx, leg, hs, ls) in COLS[X])
    CLAMP["H_FET1" if left else "H_FET2"] = (round(sum(GEOM[X]["chan"]) / 2.0, 2), round(ld_top + 3.9, 2))
    # wheel shunt: in the channel between the low sides, LSS pad (pin 1) down on the LSS strip, GND pad up
    ch0, ch1 = sorted(GEOM[X]["chan"])
    fixed(R("RS_" + X), (ch0 + ch1) / 2.0, 0.0, 90)
    lb = pbox(pad_by_num(R("RS_" + X), "1"))
    # LSS pad at the bottom of the strip, so the GND pad clears the channel's clamp screw keep-out (Draft6)
    fixed(R("RS_" + X), (ch0 + ch1) / 2.0, GEOM[X]["lss_bot"] - 0.55 - (lb[1] + lb[3]) / 2.0, 90)
    # hybrids: 3 x 3 grid, the middle column's two lower slots are the driver column; that hybrid goes to the top band
    caps = [q["ref"] for q in design.PARTS if q["sheet"] == sheet and "hybrid" in q["value"]]
    slots = [(x, y) for y in HYB_Y for x in HYB_X if not (x == HYB_X[1] and y in HYB_Y[1:])] + [HYB_TOP]
    for ref, (x, y) in zip(caps, slots):
        fixed(ref, mx(x), y, 0 if left else 180)
    # driver: bottom of the driver column, gate pins down toward the FETs
    # left part of its column in both wheels (the chip can't be mirrored): VM and charge-pump parts get the right side,
    # the gate pins sit over the gate lane; a row below for SP/SN
    dcx0 = DRV_COL[0] if left else mirror(DRV_COL[2])
    fixed(R("U_DRV_" + X), dcx0 + 4.3, DRV_COL[3] - 7.7, DRV_ROT)

for r, (x, y) in CLAMP.items():   # H_FET1/2 come from the FET columns (channel clamps); H_FET3/4 fixed
    fixed(R(r), x, y)

# --- bus input: TVS at BUS+, three shunts above BUS-, INA240 and the regen comparator above them
fixed(R("TVS_BUS"), 44.0, 75.0, 90)
BUS_SHUNT_Y = 75.0
BUS_SHUNT_X0 = 49.4     # Draft6: 1 mm left of Layout1's 50.4, so the right wheel's paired high sides fit
for i in range(3):   # rot 270: GND pad up (toward the board), BUS_NEG pad down (toward the BUS- terminal)
    fixed(R("RS_BUS%d" % (i + 1)), BUS_SHUNT_X0 + 4.6 * i, BUS_SHUNT_Y, 270)
fixed(R("U_BUSI"), 50.4, 64.4, 0)       # INA240: IN+/IN- (pins 2/3) face the shunts' tie side, GND/VS at the bottom
# Layout3 (checker B2): the regen comparator moves up into the centre column, where there's room for it, its
# threshold divider and decoupler, with the bus OC comparator U204 right beside it, turned over so its RG_IN pin (4)
# faces U102's (3) across the RG_IN filter. The INA240's output runs up to them through R113 / C109.
fixed(R("U_REGEN"), 50.0, 41.6, 0)
fixed(R("U_BUSOC"), 54.4, 41.6, 180)

# ------------------------------------------------------------------ Kelvin net ties (checker S2)
# Each tie sits beside its shunt pad's INNER edge (the side toward the resistor body). Its power-side pad has no zone
# connection, a short track joins it to that inner corner, and a fill keep-out keeps the pour off the track, the tie and
# the inner edge, so the tap reads the pad, not the pour.
KTRACKS = []         # (net, (x0, y0), (x1, y1), width)
KKEEP = []           # (x0, y0, x1, y1) F.Cu fill keep-outs
TIE_CHECK = []       # (tie ref, shunt ref, power net)


def tie_at(tie, shunt, pnet, side, sense_dir):
    """side: +1 = right of the shunt pad, -1 = left. sense_dir: -1 = sense pad above, +1 = below (vertical shunts)."""
    sp = big_pad(shunt, pnet)
    other = [pd for pd in fps[shunt].Pads() if pd is not sp and pd.GetNumber()][0]
    x0, y0, x1, y1 = pbox(sp)
    oy = pxy(other)[1]
    inner_y = y1 if oy > y1 else y0               # the pad edge facing the other pad
    cx = (x1 + 0.5) if side > 0 else (x0 - 0.5)
    corner = ((x1 - 0.2) if side > 0 else (x0 + 0.2), inner_y + (-0.2 if oy > y1 else 0.2))
    # tie vertical: pad 1 (power) level with the inner edge, pad 2 (sense) 1 mm toward sense_dir
    py1 = inner_y + (-0.15 if oy > y1 else 0.15)
    fixed(tie, cx, py1 + 0.5 * sense_dir, 90 if sense_dir < 0 else 270)
    p1 = pad_by_num(tie, "1")
    p1.SetLocalZoneConnection(p.ZONE_CONNECTION_NONE)
    KTRACKS.append((pnet, corner, pxy(p1), 0.25))
    ax0, ax1 = sorted((corner[0], cx))
    ay = sorted((inner_y, py1 + 1.0 * sense_dir))
    KKEEP.append((ax0 - 0.55, min(ay[0], corner[1]) - 0.55, ax1 + 0.55, max(ay[1], corner[1]) + 0.55))
    TIE_CHECK.append((tie, shunt, pnet))


for i in range(3):
    s = R("RS_BUS%d" % (i + 1))
    tie_at(R("NT_KP%d" % (i + 1)), s, "GND", +1, -1)
    tie_at(R("NT_KN%d" % (i + 1)), s, "BUS_NEG", +1, +1)
for X in ("L", "R"):
    s = R("RS_" + X)
    sd = -1 if X == "L" else +1           # the free side of the channel: away from the gate lane's column
    tie_at(R("NT_SP_" + X), s, "LSS_" + X, sd, -1)
    tie_at(R("NT_SN_" + X), s, "GND", sd, +1)

# ------------------------------------------------------------------ occupancy grid (courtyards) for the small parts
GRID = 0.125
NX, NY = int(W / GRID), int(H / GRID)
occ = bytearray(NX * NY)
occ2 = bytearray(NX * NY)   # the same without RESERVED: for power parts allowed inside the FET block (place_near)
KEEP = {}   # hole keep-outs (no copper within 3 mm of an M3 hole, README layout rule 13)


def cy_box(ref, margin=0.0):
    f = fps[ref]
    cy = f.GetCourtyard(p.F_CrtYd)
    b = cy.BBox() if cy.OutlineCount() else f.GetBoundingBox(False)
    return (p.ToMM(b.GetLeft()) - margin, p.ToMM(b.GetTop()) - margin,
            p.ToMM(b.GetRight()) + margin, p.ToMM(b.GetBottom()) + margin)


def mark(box, both=True):
    x0, y0, x1, y1 = box
    for j in range(max(0, int(y0 / GRID)), min(NY, int(math.ceil(y1 / GRID)))):
        for i in range(max(0, int(x0 / GRID)), min(NX, int(math.ceil(x1 / GRID)))):
            occ[j * NX + i] = 1
            if both:
                occ2[j * NX + i] = 1


def free(box, grid=None):
    g_ = occ if grid is None else grid
    x0, y0, x1, y1 = box
    if x0 < 0.4 or y0 < 0.4 or x1 > W - 0.4 or y1 > H - 0.4:
        return False
    for j in range(int(y0 / GRID), int(math.ceil(y1 / GRID))):
        row = j * NX
        for i in range(int(x0 / GRID), int(math.ceil(x1 / GRID))):
            if g_[row + i]:
                return False
    return True


def spacing(ref):
    """Courtyard margin: 0.55 mm around QFN/DFN/SON/QFP (the rules' 0.50 mm assembly spacing, matched
    case-insensitively on the library link like KiCad does), else 0.05 mm."""
    return 0.55 if re.search("qfn|dfn|son|qfp", parts[ref]["fp"], re.I) else 0.05


for ref in placed:
    if not parts[ref]["fp"].startswith("NetTie"):
        mark(cy_box(ref, spacing(ref)))
for ref in parts:
    if parts[ref]["fp"].startswith("MountingHole:"):
        x, y = p.ToMM(fps[ref].GetPosition().x), p.ToMM(fps[ref].GetPosition().y)
        mark((x - 4.7, y - 4.7, x + 4.7, y + 4.7))
        KEEP[ref] = (x, y)
for k in KKEEP:
    mark(k)
# the FET block's power copper is reserved: no small part lands in it unless placed there on purpose below
RESERVED = []
for X, mx in (("L", lambda x: x), ("R", mirror)):
    g = GEOM[X]
    a, b = sorted((mx(0.5), mx(38.6)))
    RESERVED.append((a, 58.85, b, g["lss_bot"]))
for bx in RESERVED:
    mark(bx, both=False)
# power copper the FET-block parts must still avoid: pads of the FETs (their courtyards are marked) and the gate lanes
for X in ("L", "R"):
    mark((LANE[X][0], 58.85, LANE[X][1], GEOM[X]["phase_top"]))

# ------------------------------------------------------------------ parts placed at the FETs on purpose
DESIG = {}           # ref -> why (README / S6)
PAIR_NEAR = []       # paired high sides: parts placed by place_near inside the FET block (see NEAR)
for X, mx in (("L", lambda x: x), ("R", mirror)):
    left = X == "L"
    sheet = "p4" if left else "p5"
    for i, (cx, leg, hs, ls) in enumerate(COLS[X]):
        cs = [court(r) for r in hs]
        hsb = (min(c[0] for c in cs), min(c[1] for c in cs), max(c[2] for c in cs), max(c[3] for c in cs))
        outer = (i == 0) == left          # this column is next to the board edge
        # S3: one 4.7 uF straight across each half-bridge, VBUS pad up in the high side's field, GND pad down at the
        # phase row with its own GND vias (the GND patch below): the loop closes through In1 under the column
        c = [q["ref"] for q in design.PARTS if q["sheet"] == sheet and q["value"].startswith("4.7uF")
             and q["pins"]["1"] == "VBUS"][2 * (int(leg) - 1)]
        c1 = [q["ref"] for q in design.PARTS if q["sheet"] == sheet and q["value"].startswith("100nF")
              and q["pins"]["1"] == "VBUS"][int(leg) - 1]
        if len(hs) >= 2:
            # paired high sides: the 100 nF stands in the gap between the two dies, above the left die's gate resistor
            # (VBUS pad up, GND pad down, its GND via tented inside the bare VBUS pad); the 4.7 uF goes as near as the
            # block allows (place_near, below)
            a_, b_ = court(hs[0]), court(hs[1])
            c1f = fps[c1]
            c1f.SetOrientationDegrees(270)
            c1f.SetPosition(V(0, 0))
            ch = court(c1)
            fixed(c1, (a_[2] + b_[0]) / 2.0, a_[1] - 0.6 - ch[1], 270)
            DESIG[c1] = "S3 100 nF between the paired dies of Q_HS%s_%s" % (leg, X)
            qa = hs[0] if outer == left else hs[-1]     # the die on the free side (board edge or centre column)
            PAIR_NEAR.append((c, qa, big_pad(qa, "VBUS").GetNumber(), "VBUS", 8.0,
                              "S3 4.7 uF at the half-bridge Q_HS%s_%s" % (leg, X)))
        else:
            if outer:      # board-edge column: on its outer side, leaving room for the NTC next to the drain
                x = (hsb[0] - 4.1) if left else (hsb[2] + 4.1)
            else:          # inner column: on its left (the right wheel's lane is on this high side's right)
                x = hsb[0] - 2.2       # 0.5 mm courtyard gap to the SON (JLC assembly rule)
            fixed(c, x, GEOM[X]["vb_bot"] - 2.0, 270)
            DESIG[c] = "S3 half-bridge ceramic at Q_HS%s_%s" % (leg, X)
            # the leg's 100 nF beside it: outer column beyond the S3 cap; inner column just past the gate lane
            c1 = [q["ref"] for q in design.PARTS if q["sheet"] == sheet and q["value"].startswith("100nF")
                  and q["pins"]["1"] == "VBUS"][int(leg) - 1]
            if outer:
                x = (hsb[0] - 6.7) if left else (hsb[2] + 6.7)
            else:
                x = LANE[X][1] + 1.2
            fixed(c1, x, GEOM[X]["vb_bot"] - 1.5, 270)
            DESIG[c1] = "100 nF at the half-bridge Q_HS%s_%s" % (leg, X)
        # gate resistor at each high-side part's gate pin: in the lane (the lane column's last part), else standing
        # in the gap or notch at the pin's corner
        for k, q in enumerate(hs):
            sfx = "" if k == 0 else "_%d" % (k + 1)
            rg = R("R_GH%s_%s%s" % (leg, X, sfx))
            gnet = "GH%sG%s_%s" % (leg, "" if k == 0 else str(k + 1), X)
            gp = pxy(pads_on(q, gnet)[0])
            qc = court(q)
            if qc[2] < LANE[X][0] and k == len(hs) - 1:
                fixed(rg, (LANE[X][0] + LANE[X][1]) / 2.0, gp[1] - 1.9, 270)
            else:
                fixed(rg, qc[2] + SON_GAP + rg_width() / 2.0, gp[1] - 1.3, 270)
            DESIG[rg] = "gate resistor at %s's gate" % q
        # DNP gate-source cap under the low side's gate pad, its LSS pad on the LSS strip
        cg = R("C_GS%s_%s" % (leg, X))
        gl = pxy(pads_on(ls[0], "GL%s_%s" % (leg, X))[0])
        fixed(cg, gl[0] + 0.35, court(ls[0])[3] + 0.83, 0)
        DESIG[cg] = "gate-source cap at Q_LS%s_%s's gate" % (leg, X)
# NTC: on the board copper beside the hottest high side's drain (outer side), its GND pad toward the phase row
hq = R(NTC_AT)
hb = court(hq)
ntc_left = (hb[0] + hb[2]) / 2 < 50
# GND pad just above the phase row, so its vias land in the mask web between the bare VBUS and phase pads
fixed(R("TH_FET"), (hb[0] - 1.35) if ntc_left else (hb[2] + 1.35), GEOM["L" if ntc_left else "R"]["vb_bot"] - 2.1,
      270 if ntc_left else 90)
DESIG[R("TH_FET")] = "NTC beside %s (%s)" % (hq, NTC_AT)
for ref in DESIG:
    mark(cy_box(ref, spacing(ref)))


# ------------------------------------------------------------------ place-near: support parts at the pin they serve
def place_near(ref, anchor, net, maxr=6.0, region=None, rots=(0, 90, 180, 270), in_block=False, ring=0.0, step=None,
               also=None):
    """Put ref where its pad on `net` is nearest the anchor pad (ref, num), on a 0.25 mm grid, courtyard free.
    ring > 0 (Layout3, ICs): the courtyard plus that margin must be free (room for the IC's own support parts), but
    only the courtyard is marked. also = [(anchor, limit), ...] plus this anchor's own limit first (Layout3): a part
    that serves two pins goes where the worse of its distances / limits is least. Returns the distance (pad centre
    to the anchor pad's copper), or None."""
    apd = pad_by_num(*anchor)
    ab = pbox(apd)
    f = fps[ref]
    best = None
    offs = {}
    for rot in rots:
        f.SetOrientationDegrees(rot)
        f.SetPosition(V(0, 0))
        pd = pads_on(ref, net)
        if not pd:
            raise KeyError((ref, net))
        offs[rot] = (pxy(pd[0]), cy_box(ref, spacing(ref)))
    ax, ay = (ab[0] + ab[2]) / 2.0, (ab[1] + ab[3]) / 2.0
    st = step or GRID
    n = int(maxr / st) + 2
    cands = []
    for j in range(-n, n + 1):
        for i in range(-n, n + 1):
            x, y = ax + i * st, ay + j * st
            dx = max(ab[0] - x, 0, x - ab[2])
            dy = max(ab[1] - y, 0, y - ab[3])
            d = math.hypot(dx, dy)
            if d <= maxr:
                key = d
                if also:
                    key = d / also[0]
                    for (anc2, lim2) in also[1:]:
                        b2 = pbox(pad_by_num(*anc2))
                        key = max(key, math.hypot(max(b2[0] - x, 0, x - b2[2]), max(b2[1] - y, 0, y - b2[3])) / lim2)
                cands.append((key, math.hypot(x - ax, y - ay), x, y, d))
    cands.sort()
    for _, _, x, y, d in cands:
        ok = []
        for rot in rots:
            (px_, py_), (b0, b1, b2, b3) = offs[rot]
            ox, oy = x - px_, y - py_
            box_ = (b0 + ox, b1 + oy, b2 + ox, b3 + oy)
            if region and not (region[0] <= box_[0] and region[1] <= box_[1] and box_[2] <= region[2]
                               and box_[3] <= region[3]):
                continue
            rbox = (box_[0] - ring, box_[1] - ring, box_[2] + ring, box_[3] + ring)
            if free(rbox, occ2 if in_block else None):
                # the most compact orientation: its courtyard reaches least far from the pin (leaves room for others)
                far = max(math.hypot(cx_ - ax, cy_ - ay) for cx_ in (box_[0], box_[2]) for cy_ in (box_[1], box_[3]))
                ok.append((far, rot, ox, oy, box_))
        if ok:
            far, rot, ox, oy, box_ = min(ok)
            f.SetOrientationDegrees(rot)
            f.SetPosition(V(ox, oy))
            mark(box_)
            placed.add(ref)
            FIXED.add(ref)
            return d
    f.SetOrientationDegrees(0)
    return None


def pad_dist(ref, net, aref, anum):
    """Pad centre of ref (its pads on net, or any pad) to the nearest point of the anchor pad's copper."""
    ab = pbox(pad_by_num(aref, anum))
    best = 1e9
    for pd in pads_on(ref, net) if net else [q for q in fps[ref].Pads() if q.GetNumber()]:
        x, y = pxy(pd)
        best = min(best, math.hypot(max(ab[0] - x, 0, x - ab[2]), max(ab[1] - y, 0, y - ab[3])))
    return best


DEC_MAX = 2.0        # every-IC decoupler limit (Layout3, below)

NEAR = []        # (ref, anchor ref, anchor pad, net, max mm, what): the S6 table, also the placement order


def near(ref, aref, anum, net, maxd, what):
    NEAR.append((ref, aref, anum, net, maxd, what))


for X in ("L", "R"):
    sfx = "_" + X
    sheet = "p4" if X == "L" else "p5"
    u = R("U_DRV" + sfx)
    wp = [q for q in design.PARTS if q["sheet"] == sheet]

    def find_c(*nets, value=None):
        out = [q["ref"] for q in wp if q["ref"].rstrip("0123456789") in ("C", "R") and set(nets) <= set(q["pins"].values())
               and (value is None or q["value"].startswith(value)) and q["ref"] not in DESIG]
        return out
    vmc = find_c("VM" + sfx, "GND", value="4.7uF")      # the third (D2) is the checker's "VM filter" capacitor
    # Layout3: the driver's own supply caps first (VCP, VM, AVDD, DVDD), then the current-sense pair, so they get the
    # spots nearest their pins (every-IC rows: <= 2 mm for the supply caps)
    near(find_c("VCP" + sfx, "VM" + sfx)[0], u, "2", "VCP" + sfx, 5.0, "charge pump VCP-VM")
    near(find_c("VM" + sfx, "GND", value="100nF")[0], u, "1", "VM" + sfx, 5.0, "VM 100 nF at VM (p3)")
    near(find_c("AVDD" + sfx, "GND")[0], u, "7", "AVDD" + sfx, 5.0, "AVDD 1 uF")
    near(find_c("DVDD" + sfx, "GND")[0], u, "8", "DVDD" + sfx, 5.0, "DVDD 1 uF")
    near(find_c("SP" + sfx, "SN" + sfx)[0], u, "21", "SP" + sfx, 5.0, "SP-SN 1 nF")
    near(R("R_SN" + sfx), u, "20", "SN" + sfx, 5.0, "SN 0 ohm")
    near(R("R_SP" + sfx), u, "21", "SP" + sfx, 5.0, "SP 0 ohm")
    near(vmc[2], u, "1", "VM" + sfx, 5.0, "VM filter 4.7 uF (D2, the checker's C426)")
    near(R("R_VM" + sfx), u, "1", "VM" + sfx, 5.0, "VM filter 2.2 ohm")
    near(find_c("CPH" + sfx, "CPL" + sfx)[0], u, "3", "CPH" + sfx, 5.0, "charge pump flying cap")
    near(R("R_IDRIVE" + sfx), u, "12", "IDRIVE" + sfx, 5.0, "IDRIVE 68k")
    for k, c in enumerate(vmc[:2]):                      # VM bulk (>= 10 uF with the third): near, not at the pin
        near(c, u, "1", "VM" + sfx, 12.0, "VM bulk 4.7 uF (%d of 2)" % (k + 1))
    near(find_c("VREF_F" + sfx, "GND")[0], u, "6", "VREF_F" + sfx, 8.0, "VREF filter 1 uF (10 ms RC)")
# bus sense (checker B3)
for i in range(3):
    near(R("R_KP%d" % (i + 1)), R("NT_KP%d" % (i + 1)), "2", "KP%d_PAD" % (i + 1), 5.0, "Kelvin 10 ohm at its tie")
    near(R("R_KN%d" % (i + 1)), R("NT_KN%d" % (i + 1)), "2", "KN%d_PAD" % (i + 1), 5.0, "Kelvin 10 ohm at its tie")
# REF divider (lead, B3): R114 and R115 side by side under the INA240, 3V3 pad toward pin 5, GND pad toward pin 4,
# their REF_MID pads meeting in the middle
ux, uy = p.ToMM(fps[R("U_BUSI")].GetPosition().x), p.ToMM(fps[R("U_BUSI")].GetPosition().y)
ub = court(R("U_BUSI"))
fixed(R("R_REF_BOT"), ux - 1.6, ub[3] + 0.85, 180)
fixed(R("R_REF_TOP"), ux + 1.6, ub[3] + 0.85, 180)
for r_ in (R("R_REF_BOT"), R("R_REF_TOP")):
    mark(cy_box(r_, spacing(r_)))
near(R("R_REF_TOP"), R("U_BUSI"), "5", "3V3_PB", 5.0, "REF divider top at INA240 VS (pin 5)")
near(R("R_REF_BOT"), R("U_BUSI"), "4", "GND", 5.0, "REF divider bottom at INA240 GND (pin 4)")
near(R("R_REF_S"), R("R_REF_TOP"), "2", "REF_MID", 5.0, "REF_SENSE 5k at the divider")
near(R("R_RG_F"), R("U_REGEN"), [k for k, v in parts[R("U_REGEN")]["pins"].items() if v == "RG_IN"][0], "RG_IN",
     5.0, "regen RC 1k at the comparator input")
near([q["ref"] for q in design.PARTS if q["sheet"] == "p1" and q["ref"].startswith("C") and "RG_IN" in q["pins"].values()][0],
     R("U_BUSOC"), [k for k, v in parts[R("U_BUSOC")]["pins"].items() if v == "RG_IN"][0], "RG_IN", 5.0,
     "regen RC 10 nF at U204's RG_IN as well (B2)")
near([q["ref"] for q in design.PARTS if q["sheet"] == "p1" and q["ref"].startswith("C") and "RG_IN" in q["pins"].values()][0],
     R("U_REGEN"), [k for k, v in parts[R("U_REGEN")]["pins"].items() if v == "RG_IN"][0], "RG_IN", 5.0,
     "regen RC 10 nF at the comparator input")
# paired high sides (Draft6): the S3 4.7 uF per half-bridge, and the DNP RC snubber across each low side (checker S1),
# placed inside the FET block where courtyards allow
BLOCK = set()
for row in PAIR_NEAR:
    near(*row)
    BLOCK.add(row[0])
for X in ("L", "R"):
    for (cx, leg, hs, ls) in COLS[X]:
        q = ls[0]
        rs_, cs_ = R("R_SNB%s_%s" % (leg, X)), R("C_SNB%s_%s" % (leg, X))
        near(rs_, q, big_pad(q, "SH%s_%s" % (leg, X)).GetNumber(), "SH%s_%s" % (leg, X), 8.0,
             "DNP snubber R at Q_LS%s_%s's drain" % (leg, X))
        near(cs_, q, pads_on(q, "LSS_" + X)[0].GetNumber(), "LSS_" + X, 8.0,
             "DNP snubber C at Q_LS%s_%s's source" % (leg, X))
        BLOCK.update((rs_, cs_))
def place_rows(rows):
    for (ref, aref, anum, net, maxd, what) in rows:
        if ref in FIXED:
            continue
        others = [((r[1], r[2]), r[4]) for r in NEAR if r[0] == ref and (r[1], r[2]) != (aref, anum) and r[3] == net]
        d = place_near(ref, (aref, anum), net, maxr=max(maxd, 3.0) + 3.0, in_block=ref in BLOCK,
                       also=[maxd] + others if others else None)
        if d is None:
            print("place_near: no spot for", ref, "near", aref, anum)


def place_best_order(rows, limit):
    """Layout3: a few parts that compete for the same pins (the driver's supply caps) are tried in every order; the
    order whose worst distance / limit is smallest wins."""
    best = None
    for perm in itertools.permutations(rows):
        o1, o2, pl, fx = bytes(occ), bytes(occ2), set(placed), set(FIXED)
        place_rows(perm)
        score = max(pad_dist(r[0], r[3], r[1], r[2]) / limit for r in perm)
        if best is None or score < best[0]:
            best = (score, perm)
        occ[:], occ2[:] = o1, o2
        placed.clear()
        placed.update(pl)
        FIXED.clear()
        FIXED.update(fx)
    place_rows(best[1])


def place_drv_caps(grp):
    """Layout3: the driver's four supply caps, laid out by hand so each is <= 2 mm from its pin (every-IC rows).
    The VM cap lies flat beside pin 1, the VCP cap stands upright above it (VCP pad down, by pin 2); the AVDD and DVDD caps stand
    upright side by side over pins 7 and 8, centred on the pair. Falls back to place_best_order if a spot is taken."""
    by = {r[5].split(" ")[0]: r for r in grp}         # "charge", "VM", "AVDD", "DVDD"
    EPS = GRID                                         # one grid cell clear of the neighbour's marked box
    u = grp[0][1]
    ub = cy_box(u, spacing(u))
    p1, p2 = pxy(pad_by_num(u, "1")), pxy(pad_by_num(u, "2"))
    p7, p8 = pxy(pad_by_num(u, "7")), pxy(pad_by_num(u, "8"))
    plan = []
    # VM cap flat beside pin 1; VCP cap upright right above it, its VCP pad at the bottom (nearest pin 2). The pair
    # slides up or down together to where the worse of the two distances is least.
    rv, rc = by["VM"][0], by["charge"][0]
    fps[rv].SetOrientationDegrees(0)
    fps[rv].SetPosition(V(0, 0))
    bv = cy_box(rv, spacing(rv))
    fps[rc].SetOrientationDegrees(90)
    fps[rc].SetPosition(V(0, 0))
    bc_ = cy_box(rc, spacing(rc))
    if pxy(pads_on(rc, by["charge"][3])[0])[1] < (bc_[1] + bc_[3]) / 2:
        fps[rc].SetOrientationDegrees(270)
        bc_ = cy_box(rc, spacing(rc))
    rot_c = fps[rc].GetOrientationDegrees()
    best = None
    for k in range(-8, 17):
        fps[rv].SetPosition(V(0, 0))
        xv = ub[2] + EPS - bv[0]
        yv = p1[1] + k * GRID - pxy(pads_on(rv, by["VM"][3])[0])[1]
        fps[rv].SetPosition(V(xv, yv))
        boxv = (bv[0] + xv, bv[1] + yv, bv[2] + xv, bv[3] + yv)
        fps[rc].SetPosition(V(0, 0))
        xc, yc = ub[2] + EPS - bc_[0], boxv[1] - EPS - bc_[3]
        fps[rc].SetPosition(V(xc, yc))
        boxc = (bc_[0] + xc, bc_[1] + yc, bc_[2] + xc, bc_[3] + yc)
        sc = max(pad_dist(rv, by["VM"][3], u, "1"), pad_dist(rc, by["charge"][3], u, "2"))
        if best is None or sc < best[0]:
            best = (sc, (rv, xv, yv, 0, boxv), (rc, xc, yc, rot_c, boxc))
    plan += [best[1], best[2]]
    mid = (p7[0] + p8[0]) / 2.0
    for key, side in (("AVDD", 1 if p7[0] > p8[0] else -1), ("DVDD", -1 if p7[0] > p8[0] else 1)):
        ref = by[key][0]
        fps[ref].SetOrientationDegrees(90)
        fps[ref].SetPosition(V(0, 0))
        b = cy_box(ref, spacing(ref))
        pad = pxy(pads_on(ref, by[key][3])[0])
        if pad[1] < (b[1] + b[3]) / 2:                 # its supply pad must face the driver (down): turn it over
            fps[ref].SetOrientationDegrees(270)
            b = cy_box(ref, spacing(ref))
        w = b[2] - b[0]
        x = mid + side * w / 2.0 - (b[0] + b[2]) / 2.0
        y = ub[1] - EPS - b[3]
        plan.append((ref, x, y, fps[ref].GetOrientationDegrees(), (b[0] + x, b[1] + y, b[2] + x, b[3] + y)))
    if all(free(bx) for (_, _, _, _, bx) in plan):
        for (ref, x, y, rot, bx) in plan:
            fps[ref].SetOrientationDegrees(rot)
            fps[ref].SetPosition(V(x, y))
            mark(bx)
            placed.add(ref)
            FIXED.add(ref)
    else:
        print("place_drv_caps: a spot is taken, trying every order instead:",
              [(r_, [round(v, 2) for v in bx]) for (r_, _, _, _, bx) in plan if not free(bx)])
        place_best_order(grp, DEC_MAX)


done_rows = set()
for X in ("L", "R"):
    grp = [r for r in NEAR if r[1] == R("U_DRV_" + X) and r[5].startswith(("charge pump VCP", "VM 100 nF", "AVDD", "DVDD"))]
    place_drv_caps(grp)
    done_rows.update(r[0] for r in grp)
place_rows([r for r in NEAR if r[0] not in done_rows])
# REF_MID pair: R114 and R115 side by side (lead): checked below

# ------------------------------------------------------------------ packer for the rest of the small parts
def pack(refs, region, step=0.5):
    """First-fit, row by row, inside region (x0, y0, x1, y1). Returns refs that didn't fit."""
    left = []
    x0, y0, x1, y1 = region
    for ref in refs:
        f = fps[ref]
        f.SetOrientationDegrees(0)
        f.SetPosition(V(0, 0))
        bx0, by0, bx1, by1 = cy_box(ref, spacing(ref))
        w, h = bx1 - bx0, by1 - by0
        done = False
        y = y0
        while y + h <= y1 + 1e-6 and not done:
            x = x0
            while x + w <= x1 + 1e-6:
                if free((x, y, x + w, y + h)):
                    f.SetPosition(V(x - bx0, y - by0))
                    mark((x, y, x + w, y + h))
                    placed.add(ref)
                    done = True
                    break
                x += step
            y += step
        if not done:
            left.append(ref)
    return left


def size_key(ref):
    b = cy_box(ref)
    return -(b[2] - b[0]) * (b[3] - b[1])


DCL = DRV_COL
groups = {
    # wheel: the driver column first, then the slow-signal band beside the top hybrid
    "p4": [DCL, (0.6, 12.6, 14.0, 25.4), (27.4, 12.6, 40.8, 25.4)],
    "p5": [(mirror(DCL[2]), DCL[1], mirror(DCL[0]), DCL[3]), (mirror(14.0), 12.6, mirror(0.6), 25.4),
           (mirror(40.8), 12.6, mirror(27.4), 25.4)],
    "p1": [(38.6, 44.0, 61.4, 84.0)],
    "p2": [(8.8, 0.6, 29.2, 12.4), (41.0, 12.6, 59.0, 44.0)],
    "p3": [(70.8, 0.6, 91.2, 12.4), (41.0, 12.6, 59.0, 44.0)],
    "p6": [(70.8, 0.6, 91.2, 12.4), (41.0, 12.6, 59.0, 44.0)],
}
GROUPS = groups


# ------------------------------------------------------------------ every IC (Layout3, checker B2)
# Layout2's S6 table listed parts by hand, and the Draft6 ICs' parts slipped through it. These rows are built from the
# netlist for EVERY IC on the board (refs U<n>), so a new part is covered the moment it's in the schematic:
#   D (decoupling): every IC pin KiCad types power_in or power_out (not GND) has its own capacitor on that net within
#     DEC_MAX of the pin (each capacitor counts for one pin only; nearest first).
#   S (support): every R or C on an IC-local net (a net that reaches only IC pins, R, C and test points: no connector,
#     FET, diode or net tie) is within SUP_MAX of the nearest IC pin on that net.
# Two kinds of part are not given an S row, and LayoutChecks.txt lists each one with the reason:
#   - a part with a hand-table row (NEAR, gate, Kelvin): it's checked there, against its own anchor;
#   - a pull-up, pull-down or divider resistor to GND or 3V3_PB on a net shared by two or more ICs: there's one per
#     net, and at DC it makes no difference where it sits (its filter capacitor, if any, still gets a row).
# The same rows place the parts: each IC's capacitors, then its other support parts, go at its pins; an IC not placed
# yet goes next to a part or IC of its own sheet that it shares a local net with, else into its sheet's region, with
# a ring of free space for its parts. (U204 is placed by hand beside U102, above.)
# DEC_MAX = 2.0 (set above): checker B2 (TI places the 100 nF at the VCC pin, e.g. SCES586E sect. 8.2 / 10)
SUP_MAX = 5.0        # as Layout2's table for parts at a pin
RAILS = ("GND", "3V3_PB")
LOCAL_KINDS = {"U", "R", "C", "TP"}


def refkind(ref):
    return re.match(r"[A-Z]+", ref).group(0)


IC_REFS = [q["ref"] for q in design.PARTS if q["ref"] in fps and refkind(q["ref"]) == "U"]
ORDER = [q["ref"] for q in design.PARTS if q["ref"] in fps]
pins_on_net = {}
for (r_, pn), n in net_of.items():
    if r_ in fps:
        pins_on_net.setdefault(short(n), []).append((r_, pn))


def nets_of(ref):
    return sorted({short(n) for (r_, pn), n in net_of.items() if r_ == ref})


LOCAL = {}           # IC-local net -> its IC pins [(ref, pin)]
for n, lst in pins_on_net.items():
    if n in RAILS or n.startswith("unconnected"):
        continue
    ics = [(r_, pn) for (r_, pn) in lst if refkind(r_) == "U"]
    if ics and {refkind(r_) for r_, _ in lst} <= LOCAL_KINDS:
        LOCAL[n] = ics
# a "line": an IC-local net with a resistor in series to a net (not GND or 3V3_PB) that reaches a connector: the
# port's inputs and outputs, and the LDO's feed from VBUS. Its resistors may sit at the connector; its capacitors
# still get rows.
LINES = {}
for n in LOCAL:
    for (r_, pn) in pins_on_net[n]:
        if refkind(r_) != "R":
            continue
        for (a, b), v in net_of.items():
            if a == r_ and short(v) != n and short(v) not in RAILS:
                js = sorted({x for (x, _) in pins_on_net.get(short(v), []) if refkind(x) == "J"})
                if js:
                    LINES[n] = (r_, js[0])
HAND = {row[0] for row in NEAR} | set(DESIG) | {t[0] for t in TIE_CHECK}
POWER_PINS = sorted([(u, pn, short(n)) for (u, pn), n in net_of.items() if u in IC_REFS and short(n) != "GND"
                     and ptype_of.get((u, pn)) in ("power_in", "power_out")],
                    key=lambda t: (ORDER.index(t[0]), int(t[1]) if t[1].isdigit() else 0))
SUP_ROWS = []        # (ref, net, ic pins on the net, max, what)
SUP_INFO = []        # (ref, net, why no S row)
for n in sorted(LOCAL):
    ics = LOCAL[n]
    for (r_, pn) in pins_on_net[n]:
        if refkind(r_) not in ("R", "C"):
            continue
        other = [short(v) for (a, b), v in net_of.items() if a == r_ and short(v) != n]
        if r_ in HAND:
            SUP_INFO.append((r_, n, "checked by its hand-table row"))
        elif refkind(r_) == "R" and n in LINES:
            SUP_INFO.append((r_, n, "R on a line to connector %s (via %s): its series R and pull-down may sit at the "
                                    "connector" % (LINES[n][1], LINES[n][0])))
        elif refkind(r_) == "R" and len({u for u, _ in ics}) >= 2 and other and other[0] in RAILS:
            SUP_INFO.append((r_, n, "pull-up/down or divider R to %s on a net shared by %s" %
                             (other[0], ", ".join(sorted({u for u, _ in ics})))))
        else:
            # Draft8: on a net shared by ICs on several sheets, a part is checked (and placed) at the IC(s) of its
            # own sheet, e.g. the DNP SNSOUT filter cap at U205's A input, not at a driver's SNSOUT pin
            own = [(a, b) for a, b in ics if parts[a]["sheet"] == parts[r_]["sheet"]]
            SUP_ROWS.append((r_, n, own or ics, SUP_MAX, "%s on %s" % ("cap" if refkind(r_) == "C" else "R", n)))


def dec_caps(net):
    return [r_ for (r_, pn) in pins_on_net.get(net, []) if refkind(r_) == "C"]


# placement: which capacitor is each power pin's (the first free one after the IC in design.py order, as design.py
# writes each IC's 100 nF right after it); parts already placed by hand (the drivers' VM/VCP/AVDD/DVDD caps) count
DEC_PLAN = {}
taken = set()
for (u, pn, n) in POWER_PINS:
    cands = dec_caps(n)
    near_placed = [c for c in cands if c in placed and c not in taken and pad_dist(c, n, u, pn) <= DEC_MAX]
    if near_placed:
        DEC_PLAN[(u, pn)] = near_placed[0]
        taken.add(near_placed[0])
        continue
    i = ORDER.index(u)
    after = [c for c in ORDER[i + 1:] + ORDER[:i] if c in cands and c not in taken and c not in placed
             and c not in HAND and set(nets_of(c)) == {n, "GND"}]
    if after:
        DEC_PLAN[(u, pn)] = after[0]
        taken.add(after[0])


def place_ic_parts(u, dec=True, sup=True):
    for (u2, pn, n) in (POWER_PINS if dec else []):
        c = DEC_PLAN.get((u2, pn))
        if u2 == u and c and c not in placed:
            if place_near(c, (u, pn), n, maxr=DEC_MAX + 3.0) is None:
                print("every-IC: no spot for decoupler", c, "at", u, pn)
    rows = [r for r in SUP_ROWS if sup and any(a == u for a, _ in r[2]) and r[0] not in placed]
    rows.sort(key=lambda r: (refkind(r[0]) != "C", ORDER.index(r[0])))
    for (r_, n, ics, mx, what) in rows:
        if r_ in placed:
            continue
        pn = [b for a, b in ics if a == u][0]
        if place_near(r_, (u, pn), n, maxr=mx + 3.0) is None:
            print("every-IC: no spot for", r_, "at", u, pn)


def pack_ring(ref, regions, ring):
    f = fps[ref]
    f.SetOrientationDegrees(0)
    f.SetPosition(V(0, 0))
    bx0, by0, bx1, by1 = cy_box(ref, spacing(ref))
    w, h = bx1 - bx0, by1 - by0
    for (x0, y0, x1, y1) in regions:
        y = y0
        while y + h <= y1 + 1e-6:
            x = x0
            while x + w <= x1 + 1e-6:
                if free((x - ring, y - ring, x + w + ring, y + h + ring)):
                    f.SetPosition(V(x - bx0, y - by0))
                    mark((x, y, x + w, y + h))
                    placed.add(ref)
                    FIXED.add(ref)
                    return True
                x += 0.5
            y += 0.5
    return False


HAND_ICS = [u for u in IC_REFS if u in placed]
for u in HAND_ICS:                    # ICs placed by hand: their decouplers first, then their other parts
    place_ic_parts(u, sup=False)
for u in HAND_ICS:
    place_ic_parts(u, dec=False)
for u in IC_REFS:
    # then the rest: next to a part or IC of its own sheet that it shares a local net with, else in its sheet's region
    if u in placed:
        continue
    anchors = []
    for n in nets_of(u):
        if n not in LOCAL:
            continue
        for r_ in [r[0] for r in SUP_ROWS if r[1] == n] + [r[0] for r in NEAR if r[3] == n]:
            if r_ in placed and parts[r_]["sheet"] == parts[u]["sheet"]:
                anchors.append((0, (r_, pads_on(r_, n)[0].GetNumber()), n))
        if len(LOCAL[n]) == 2:        # point to point between two ICs
            for (a, b) in LOCAL[n]:
                if a != u and a in placed and parts[a]["sheet"] == parts[u]["sheet"]:
                    anchors.append((1, (a, b), n))
    done = False
    for ring in (1.5, 1.0, 0.0):
        for _, anc, n in sorted(anchors):
            if place_near(u, anc, n, maxr=10.0, ring=ring, step=0.25) is not None:
                done = True
                break
        if done:
            break
    if not done:
        for ring in (2.5, 1.5, 0.0):
            if pack_ring(u, GROUPS[parts[u]["sheet"]], ring):
                done = True
                break
    if not done:
        print("every-IC: no spot for", u)
        continue
    place_ic_parts(u)

rest = [r for r in parts if r not in placed]
leftover = []
for sheet, regions in groups.items():
    refs = sorted([r for r in rest if parts[r]["sheet"] == sheet], key=size_key)
    for region in regions:
        refs = pack(refs, region)
    leftover += refs
spill = pack(sorted(leftover, key=size_key), (0.6, 0.6, 99.4, 84.0))
if spill:
    print("DID NOT FIT:", spill)

# ------------------------------------------------------------------ zones
ZONES = []   # (layer, net, outline) of every pour, for the via check


def zone(layer, netname, pts, prio=0, clearance=0.4, minw=0.25, connect=p.ZONE_CONNECTION_FULL, name=""):
    z = p.ZONE(board)
    z.SetLayer(layer)
    if netname:
        z.SetNet(net_by_short(netname))
    ol = z.Outline()
    ol.NewOutline()
    for (x, y) in pts:
        ol.Append(mm(x), mm(y))
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(mm(clearance))
    z.SetMinThickness(mm(minw))
    z.SetPadConnection(connect)
    z.SetThermalReliefGap(mm(0.4))
    z.SetThermalReliefSpokeWidth(mm(0.6))
    z.SetIslandRemovalMode(p.ISLAND_REMOVAL_MODE_ALWAYS)
    if name:
        z.SetZoneName(name)
    board.Add(z)
    ZONES.append((layer, netname, list(pts)))
    return z


def box(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def rule_area(pts, layers, name, tracks=True, vias=True):
    z = p.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowTracks(tracks)
    z.SetDoNotAllowVias(vias)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    ls = p.LSET()
    for layer in layers:
        ls.AddLayer(layer)
    z.SetLayerSet(ls)
    ol = z.Outline()
    ol.NewOutline()
    for (x, y) in pts:
        ol.Append(mm(x), mm(y))
    z.SetZoneName(name)
    board.Add(z)


CU4 = (p.F_Cu, p.In1_Cu, p.In2_Cu, p.B_Cu)
for (x, y) in KEEP.values():          # no copper within 3 mm of an M3 hole
    rule_area([(x + 4.6 * math.cos(2 * math.pi * k / 24), y + 4.6 * math.sin(2 * math.pi * k / 24))
               for k in range(24)], CU4, "M3 keep-out")
for k in KKEEP:                       # Kelvin tie lanes: no pour (tracks allowed: the tie's own track runs here)
    rule_area(box(*k), (p.F_Cu,), "Kelvin tie: no pour", tracks=False, vias=True)
for X in ("L", "R"):                  # gate lane: no pour on top, between the high-side fields
    rule_area(box(LANE[X][0], 58.85, LANE[X][1], GEOM[X]["phase_top"]), (p.F_Cu,), "Gate lane " + X,
              tracks=False, vias=False)

E = 0.5                                 # pours stop 0.5 mm from the edge (JLC edge rule is 0.3 mm)
FULL = box(E, E, W - E, H - E)
GNDCON = p.ZONE_CONNECTION_THERMAL
BOTTOM_HS = FET_CFG["heatsink"] == "bottom"

# BUS- island (all layers): the BUS- pad up to the shunts' BUS_NEG pads, clear of the BUS+ pad
bn_top = max(pbox(big_pad(R("RS_BUS1"), "BUS_NEG"))[1] - 0.4, 0)
bx0 = BUS_SHUNT_X0 - 0.8
BUSNEG = [(bx0, bn_top), (61.4, bn_top), (61.4, H - E), (50.4, H - E), (50.4, 84.0), (bx0, 84.0)]
for layer in CU4:
    zone(layer, "BUS_NEG", BUSNEG, 6, name="BUS- to the shunts")

zone(p.In1_Cu, "GND", FULL, 0, connect=GNDCON, name="In1 GND plane")
zone(p.In2_Cu, "GND", FULL, 0, connect=GNDCON, name="In2 GND fill")
gL, gR = GEOM["L"], GEOM["R"]
zone(p.In2_Cu, "VBUS", box(E, 25.4, W - E, min(gL["phase_top"], gR["phase_top"])), 1, name="In2 VBUS plane")
zone(p.In2_Cu, "VBUS", box(38.8, 60.0, 49.2, H - E), 2, name="In2 VBUS to BUS+")
HS_PADS = []        # (x0, y0, x1, y1, net): bare heatsink pads on the bottom
BARE_EXTRA = []     # Layout3: more bare bottom VBUS (mask only, no field vias)
PHASE = {}
for X, mx in (("L", lambda x: x), ("R", mirror)):
    g = GEOM[X]
    left = X == "L"

    def mb(x0, y0, x1, y1):
        a, b = sorted((mx(x0), mx(x1)))
        return (a, y0, b, y1)

    def mp(pts):
        return [(mx(x), y) for (x, y) in pts]
    lss = "LSS_" + X
    # top VBUS: the hybrids' pour, down around every high side to its source row (copper on 3 sides of each drain)
    zone(p.F_Cu, "VBUS", mp([(E, 25.4), (14.0, 25.4), (14.0, 14.2), (27.4, 14.2), (27.4, 25.4), (40.9, 25.4),
                             (40.9, 58.9), (38.6, 58.9), (38.6, g["vb_bot"]), (E, g["vb_bot"])]), 1,
         name="Top VBUS " + X)
    zone(p.F_Cu, "GND", box(*mb(*DRV_COL)), 2, connect=GNDCON, name="Top GND, driver column " + X)
    # phase node per column: from the high side's source row over the low side's drain, down to the LSS strip
    for i, (cx, leg, hs, ls) in enumerate(COLS[X]):
        c = court(ls[0])
        outer = (i == 0) == left
        x0 = c[0] - (1.0 if (outer and left) else 0.0)
        x1 = c[2] + (1.0 if (outer and not left) else 0.0)
        if not outer:
            x0, x1 = (x0, min(x1 + 0.3, 38.3)) if left else (max(x0 - 0.3, W - 38.3), x1)
        sh = "SH%s_%s" % (leg, X)
        PHASE[sh] = (x0, g["phase_top"], x1, g["lss_top"] - 0.25)
        zone(p.F_Cu, sh, box(*PHASE[sh]), 3, name="Top phase " + sh)
        # In2 and bottom: the phase node continues straight down to its terminal under the LSS strip
        tx = p.ToMM(fps[R(("J_MP_" if leg == "1" else "J_MN_") + X)].GetPosition().x)
        bx0, bx1 = min(x0, tx - 6.4), max(x1, tx + 6.4)
        if left and not outer:
            bx1 = min(bx1, 38.3)
        if not left and not outer:
            bx0 = max(bx0, W - 38.3)
        zone(p.B_Cu, sh, [(x0, g["phase_top"]), (x1, g["phase_top"]), (x1, 84.8), (bx1, 84.8), (bx1, H - E),
                          (bx0, H - E), (bx0, 84.8), (x0, 84.8)], 4, name="Bottom phase and terminal " + sh)
        zone(p.In2_Cu, sh, [(x0, g["phase_top"]), (x1, g["phase_top"]), (x1, 84.8), (bx1, 84.8), (bx1, H - E),
                            (bx0, H - E), (bx0, 84.8), (x0, 84.8)], 4, name="In2 phase and terminal " + sh)
        zone(p.F_Cu, sh, box(bx0, 85.0, bx1, H - E), 3, name="Top terminal " + sh)
        if BOTTOM_HS:
            HS_PADS.append((x0, g["phase_top"] + 0.3, x1, 84.8, sh))
    # LSS strip across both low sides' sources, the wheel shunt's LSS pad on it
    c0, c1 = court(COLS[X][0][3][0]), court(COLS[X][-1][3][-1])
    zone(p.F_Cu, lss, box(c0[0], g["lss_top"], c1[2], g["lss_bot"]), 4, name="Top " + lss)
    # bottom VBUS under the hybrids and the high sides (the heat spreads in it); bare over the FETs only
    zone(p.B_Cu, "VBUS", mp([(E, 25.4), (40.9, 25.4), (40.9, 58.9), (38.6, 58.9), (38.6, g["phase_top"] - 0.5),
                             (E, g["phase_top"] - 0.5)]), 3, name="Bottom VBUS " + X)
    zone(p.B_Cu, "GND", box(*mb(*DRV_COL)), 4, connect=GNDCON, name="Bottom GND, driver column " + X)
    if BOTTOM_HS:
        HS_PADS.append(mb(E, 58.9, 38.6, g["phase_top"] - 0.5) + ("VBUS",))
        # Layout3 (checker B1): the rest of the bottom VBUS pour is bare too (mask open against the gap pad), as far
        # as the heatsink allows: the hybrids' area above the FET block, less the driver column's GND (0.3 mm back
        # from it, so no laminate shows at the pour gap). Mask only: no extra vias here.
        dx0, dy0, dx1, dy1 = DRV_COL
        for bx_ in ((E, 25.4, dx0 - 0.3, 59.5), (dx1 + 0.3, 25.4, 40.9, 59.5), (dx0 - 0.3, 25.4, dx1 + 0.3, dy0 - 0.3)):
            BARE_EXTRA.append(mb(*bx_) + ("VBUS",))

# top and bottom: GND fill everywhere else; VBUS to BUS+
zone(p.F_Cu, "GND", FULL, 0, connect=GNDCON, name="Top GND fill")
zone(p.F_Cu, "VBUS", box(38.8, 80.0, 49.2, H - E), 3, name="Top BUS+")
zone(p.B_Cu, "GND", FULL, 0, connect=GNDCON, name="Bottom GND fill")
zone(p.B_Cu, "VBUS", box(38.8, 60.9, 49.2, H - E), 3, name="Bottom BUS+")
zone(p.B_Cu, "VBUS", box(38.4, 60.9, 61.6, 65.3), 2, name="Bottom VBUS bridge, wheel to wheel")
# Routing (checker S5/S7, the bus necks): more VBUS copper up the BUS+ column, copper only (placement closed).
# F.Cu: a strip from the terminal's top pour (y 80) up to the top VBUS pour, around D101/C104/C416's GND pads.
# B.Cu and In2: VBUS over the empty band between the column and the BUS- island (it was an island-removed GND fill).
# priorities: distinct from the VBUS zones they overlap (KiCad flags same-priority overlaps); the GND patches (5)
# and BUS- (6) still win
zone(p.F_Cu, "VBUS", box(39.4, 58.5, 46.6, 80.2), 4, name="Top VBUS, BUS+ column (S5)")
zone(p.B_Cu, "VBUS", box(38.8, 60.9, 61.6, bn_top - 0.5), 1, name="Bottom VBUS, band above BUS- (S5)")
zone(p.In2_Cu, "VBUS", box(38.8, 60.0, 61.6, bn_top - 0.5), 3, name="In2 VBUS, band above BUS- (S5)")
# solder-mask openings: bare copper against the gap pad, >= 2 mm inside the heatsink edges (S1)
MASKS = []
for (x0, y0, x1, y1, nm) in HS_PADS + BARE_EXTRA:
    m = (max(x0 + 0.3, BARE[0]), max(y0 + 0.3, BARE[1]), min(x1 - 0.3, BARE[2]), min(y1 - 0.3, BARE[3]))
    if m[2] > m[0] and m[3] > m[1]:
        MASKS.append(m + (nm,))         # drawn after the vias: a foreign-net via inside gets a mask hole (tented)

# Kelvin tracks (S2)
for (nm, a, b, wd) in KTRACKS:
    t = p.PCB_TRACK(board)
    t.SetStart(V(*a))
    t.SetEnd(V(*b))
    t.SetWidth(mm(wd))
    t.SetLayer(p.F_Cu)
    t.SetNet(net_by_short(nm))
    board.Add(t)

# ------------------------------------------------------------------ vias
VIA_D, VIA_H = 0.6, 0.3          # JLCPCB standard via, the 2 oz floor in BoardSetup V2 (0.3 mm hole); tented on top
all_pads = [pd for f in fps.values() for pd in f.Pads()]


def inside(x, y, pts, m):
    """Point in polygon, at least m from every edge (ray casting plus edge distance)."""
    c = False
    n = len(pts)
    for k in range(n):
        (x1, y1), (x2, y2) = pts[k], pts[(k + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
        dx, dy = x2 - x1, y2 - y1
        t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
        if math.hypot(x - (x1 + t * dx), y - (y1 + t * dy)) < m:
            return False
    return c


def via_ok(x, y, netcode, need_top=True, skip=None):
    for pd in all_pads:
        if pd is skip or not pd.IsOnCopperLayer():
            continue
        b = pd.GetBoundingBox()
        m = 0.25 if (pd.GetNetCode() == netcode and pd.GetAttribute() == p.PAD_ATTRIB_SMD) else 0.45
        if (p.ToMM(b.GetLeft()) - m - VIA_D / 2 < x < p.ToMM(b.GetRight()) + m + VIA_D / 2 and
                p.ToMM(b.GetTop()) - m - VIA_D / 2 < y < p.ToMM(b.GetBottom()) + m + VIA_D / 2):
            return False
    for (hx, hy) in KEEP.values():
        if math.hypot(x - hx, y - hy) < 4.6 + VIA_D:
            return False
    for (a0, b0, a1, b1) in KKEEP:
        if a0 - 0.5 < x < a1 + 0.5 and b0 - 0.5 < y < b1 + 0.5:
            return False
    for X in ("L", "R"):
        if LANE[X][0] - 0.6 < x < LANE[X][1] + 0.6 and y < GEOM[X]["phase_top"] + 2.0 and y > 58.0:
            return False
    for (nm, a, b, wd) in KTRACKS:
        if min(a[0], b[0]) - 0.8 < x < max(a[0], b[0]) + 0.8 and min(a[1], b[1]) - 0.8 < y < max(a[1], b[1]) + 0.8:
            return False
    if not need_top:
        return True
    for (a0, b0, a1, b1) in PATCHES:
        if a0 - 0.5 < x < a1 + 0.5 and b0 - 0.5 < y < b1 + 0.5:
            return False
    netname = board.FindNet(netcode).GetNetname().split("/")[-1]
    on_top = any(lay == p.F_Cu and nm == netname and inside(x, y, pts, 0.8) for (lay, nm, pts) in ZONES)
    return on_top


VIAS = []


def add_via(x, y, net, d=VIA_D, h=VIA_H, filled=False):
    v = p.PCB_VIA(board)
    v.SetPosition(V(x, y))
    v.SetWidth(mm(d))
    v.SetDrill(mm(h))
    v.SetNet(net)
    if filled:                   # IPC-4761 type VII: filled and capped (JLCPCB "via-in-pad", paid option on 4 layers)
        v.SetFillingMode(p.FILLING_MODE_FILLED)
        v.SetCappingMode(p.CAPPING_MODE_CAPPED)
    board.Add(v)
    VIAS.append((x, y))


# GND patches: a GND pad that sits inside a VBUS, phase or LSS pour (hybrid, bridge-ceramic, shunt and NTC returns)
# gets its own small GND pour on top with up to 3 vias beside the pad (not in it) down to the In1 GND plane.
PATCHES = []
PATCHED = []         # GND pads given a patch: connected solid (a relief in a small patch starves, DRC)
gnd = net_by_short("GND")
gvias = []
patch_boxes = []
for ref in sorted(fps):
    for pd in fps[ref].Pads():
        if (short(pd.GetNetname()) != "GND" or pd.GetAttribute() != p.PAD_ATTRIB_SMD
                or not pd.IsOnLayer(p.F_Cu) or parts[ref]["fp"].startswith("NetTie")):
            continue
        cx, cy = pxy(pd)
        if not any(lay == p.F_Cu and nm != "GND" and inside(cx, cy, pts, 0.0) for (lay, nm, pts) in ZONES):
            continue
        if any(inside(cx, cy, box(*mb_), 0.0) for mb_ in (DRV_COL, (mirror(DRV_COL[2]), DRV_COL[1], mirror(DRV_COL[0]),
                                                                    DRV_COL[3]))):
            continue                    # the driver columns are GND on top (higher priority than the VBUS pour)
        x0, y0, x1, y1 = pbox(pd)
        off = 0.25 + VIA_D / 2 + 0.05
        cands = []
        for k in range(12):
            t = k / 11.0
            cands += [(x0 + t * (x1 - x0), y0 - off), (x0 + t * (x1 - x0), y1 + off),
                      (x0 - off, y0 + t * (y1 - y0)), (x1 + off, y0 + t * (y1 - y0))]
        chosen = []
        in_mask = lambda vx, vy: any(hx0 - 0.55 < vx < hx1 + 0.55 and hy0 - 0.55 < vy < hy1 + 0.55  # noqa: E731
                                     for (hx0, hy0, hx1, hy1, _) in MASKS)
        cands.sort(key=lambda c_: in_mask(*c_))       # prefer the mask web; inside a bare pad the via gets tented
        for (vx, vy) in cands:
            if any(math.hypot(vx - a, vy - c) < VIA_D + 0.35 for (a, c) in gvias + chosen):
                continue
            if via_ok(vx, vy, gnd.GetNetCode(), need_top=False):
                chosen.append((vx, vy))
            if len(chosen) == 3:
                break
        if not chosen:
            print("GND patch: no via spot beside", ref, pd.GetNumber())
            continue
        gvias += chosen
        PATCHED.append(pd)
        xs = [x0, x1] + [v[0] for v in chosen]
        ys = [y0, y1] + [v[1] for v in chosen]
        patch_boxes.append([min(xs) - 0.6, min(ys) - 0.6, max(xs) + 0.6, max(ys) + 0.6])
merged = True
while merged:                      # overlapping patches become one (same-net zones must not intersect)
    merged = False
    for i in range(len(patch_boxes)):
        for j in range(i + 1, len(patch_boxes)):
            a, c = patch_boxes[i], patch_boxes[j]
            if a[0] <= c[2] and c[0] <= a[2] and a[1] <= c[3] and c[1] <= a[3]:
                patch_boxes[i] = [min(a[0], c[0]), min(a[1], c[1]), max(a[2], c[2]), max(a[3], c[3])]
                del patch_boxes[j]
                merged = True
                break
        if merged:
            break
for bx in patch_boxes:
    zone(p.F_Cu, "GND", box(*bx), 5, name="GND patch")
    PATCHES.append(tuple(bx))
for (vx, vy) in gvias:
    add_via(vx, vy, gnd)
# starved GND thermals (Layout1 DRC: C201.2, U202.3): a GND via beside every small GND pad in the logic areas whose
# zone connection would otherwise rest on one spoke is added at stage 2 with routing; here only the two DRC named.

# via-in-pad: filled and capped vias inside every FET drain pad (lead, B1)
n_inpad = 0
INPAD = {}
if BOTTOM_HS:
    vd, vh = FET_CFG["inpad_via"]
    for X in ("L", "R"):
        for (cx, leg, hs, ls) in COLS[X]:
            for kind, refs, net in (("hs", hs, "VBUS"), ("ls", ls, "SH%s_%s" % (leg, X))):
                if not FET_CFG[kind]["inpad"]:
                    continue
                pitch = FET_CFG["inpad_pitch"][kind]
                for r in refs:
                    pd = big_pad(r, net)
                    x0, y0, x1, y1 = pbox(pd)
                    nxv = int((x1 - x0 - 2 * 0.45) / pitch) + 1
                    nyv = int((y1 - y0 - 2 * 0.45) / pitch) + 1
                    sx = (x1 - x0 - (nxv - 1) * pitch) / 2
                    sy = (y1 - y0 - (nyv - 1) * pitch) / 2
                    cnt = 0
                    for a in range(nxv):
                        for b_ in range(nyv):
                            x, y = x0 + sx + a * pitch, y0 + sy + b_ * pitch
                            if pd.HitTest(V(x, y)) and pd.HitTest(V(x - vd / 2 - 0.1, y)) and \
                                    pd.HitTest(V(x + vd / 2 + 0.1, y)) and pd.HitTest(V(x, y - vd / 2 - 0.1)) and \
                                    pd.HitTest(V(x, y + vd / 2 + 0.1)):
                                add_via(x, y, pd.GetNet(), vd, vh, filled=True)
                                cnt += 1
                    INPAD[r] = cnt
                    n_inpad += cnt

HS_REFS = {q for X in ("L", "R") for (_, _, hs, _) in COLS[X] for q in hs}
# beside the high-side drain pads (Layout3, checker B1): two rows of standard vias in the VBUS pour on every free side
# of each die's drain pad (top, left, right; the source row is below). Each via passes the same test as the field
# vias (clear of other pads, holes, lanes and Kelvin tracks, inside the top VBUS pour); the count per die is the fit
# check (LayoutStats.json "beside_per_fet").
BESIDE = {}
BESIDE_SIDES = {}
if BOTTOM_HS:
    bc = FET_CFG["beside"]
    vbus = net_by_short("VBUS")
    for X in ("L", "R"):
        for (cx, leg, hs, ls) in COLS[X]:
            for r in hs:
                bxs = [pbox(q) for q in pads_on(r, "VBUS")]      # the whole drain land, fingers included
                x0, y0 = min(b_[0] for b_ in bxs), min(b_[1] for b_ in bxs)
                x1, y1 = max(b_[2] for b_ in bxs), max(b_[3] for b_ in bxs)
                cnt = 0
                cand = []
                for k in range(bc["rows"]):
                    off = bc["first"] + k * bc["pitch"]
                    n_ = int((x1 - x0 + 2 * off) / bc["pitch"]) + 1      # top row, spanning the corners
                    sx = (x0 + x1) / 2 - (n_ - 1) * bc["pitch"] / 2
                    cand += [(sx + a * bc["pitch"], y0 - off, "top") for a in range(n_)]
                    m_ = int((y1 - y0) / bc["pitch"]) + 1                # left and right columns, down the pad
                    cand += [(xx, y0 + a * bc["pitch"], sd) for a in range(m_) for xx, sd in ((x0 - off, "left"),
                                                                                          (x1 + off, "right"))]
                sides = {"top": [0, 0], "left": [0, 0], "right": [0, 0]}     # placed, tried
                for (x, y, sd) in cand:
                    sides[sd][1] += 1
                    if all(math.hypot(x - a, y - c) >= bc["pitch"] - 1e-6 for (a, c) in VIAS[-600:]) and \
                            via_ok(x, y, vbus.GetNetCode()):
                        add_via(x, y, vbus)
                        cnt += 1
                        sides[sd][0] += 1
                BESIDE[r] = cnt
                BESIDE_SIDES[r] = {k_: "%d of %d" % tuple(v_) for k_, v_ in sides.items()}

# thermal vias (open-barrel, tented on top) through the field around the FETs into the bottom heatsink pads
n_vias = 0
VIA_COUNT = []      # per heatsink pad, for design_calcs.py section 9 (LayoutStats.json)
for (x0, y0, x1, y1, nm) in HS_PADS:
    n_before = n_vias
    net = net_by_short(nm)
    y = y0 + 0.9
    while y <= min(y1, BARE[3]) - 0.6:
        x = max(x0, BARE[0]) + 0.9
        while x <= min(x1, BARE[2]) - 0.6:
            if all(math.hypot(x - a, y - c) >= 1.0 for (a, c) in VIAS[-400:]) and via_ok(x, y, net.GetNetCode()):
                add_via(x, y, net)
                n_vias += 1
            x += 1.0
        y += 1.0
    VIA_COUNT.append(dict(net=nm, box=[round(v, 2) for v in (x0, y0, x1, y1)], vias=n_vias - n_before))
# bottom mask openings (bare heatsink pads), each with a tented hole around every via of another net inside it
n_mask_holes = 0
for (x0, y0, x1, y1, nm) in MASKS:
    ps = p.SHAPE_POLY_SET()
    ps.NewOutline()
    for (x, y) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        ps.Append(mm(x), mm(y))
    for v in board.GetTracks():
        if v.GetClass() != "PCB_VIA" or short(v.GetNetname()) == nm:
            continue
        vx, vy = p.ToMM(v.GetPosition().x), p.ToMM(v.GetPosition().y)
        if x0 - 0.6 < vx < x1 + 0.6 and y0 - 0.6 < vy < y1 + 0.6:
            r_ = p.ToMM(v.GetWidth(p.B_Cu)) / 2 + 0.3
            hs_ = p.SHAPE_POLY_SET()
            hs_.NewOutline()
            for k in range(12):
                a_ = 2 * math.pi * k / 12
                hs_.Append(mm(vx + r_ * math.cos(a_)), mm(vy + r_ * math.sin(a_)))
            # Layout3: subtract (not NewHole): a hole that crossed the opening's edge or touched another hole made
            # an invalid polygon, and KiCad dropped two of the right wheel's new openings (seen in the render)
            ps.BooleanSubtract(hs_)
            n_mask_holes += 1
    ps.Fracture()
    s_ = p.PCB_SHAPE(board)
    s_.SetShape(p.SHAPE_T_POLY)
    s_.SetLayer(p.B_Mask)
    s_.SetPolyShape(ps)
    s_.SetFilled(True)
    s_.SetWidth(0)
    board.Add(s_)
json.dump(dict(note="Written by Scripts/build_layout.py (Layout3); read by Scripts/design_calcs.py section 9.",
               via=dict(d=VIA_D, hole=VIA_H), inpad=dict(d=FET_CFG["inpad_via"][0], hole=FET_CFG["inpad_via"][1],
                                                         per_fet=INPAD),
               beside_per_fet=BESIDE, beside_sides=BESIDE_SIDES,
               heatsink_pads=VIA_COUNT, masks=[[round(v, 2) for v in m[:4]] + [m[4]] for m in MASKS]),
          open(os.path.join(DST, "LayoutStats.json"), "w"), indent=1)

# ------------------------------------------------------------------ S6: check what was placed (fail on any miss)
FAILS = []
CHECK_ROWS = []
# --break=REF[,REF...] (Layout3, proof that the every-IC rows catch a misplaced part): move those parts 30 mm away
# just before the checks. Only with --out (never the project board); the script must then exit 3.
if OPTS.get("break"):
    if DST == OUT:
        raise SystemExit("--break must write elsewhere: add --out=<dir>")
    for r_ in OPTS["break"].split(","):
        f_ = fps[r_]
        f_.SetPosition(V(p.ToMM(f_.GetPosition().x), (p.ToMM(f_.GetPosition().y) + 30.0) % 95.0))
        print("--break: moved", r_, "30 mm")



for (ref, aref, anum, net, maxd, what) in NEAR:
    d = pad_dist(ref, net, aref, anum)
    ok = d <= maxd
    CHECK_ROWS.append((ref, what, "%s pin %s (%s)" % (aref, anum, net), d, maxd, ok))
    if not ok:
        FAILS.append("%s %s: %.1f mm from %s pin %s (max %.1f)" % (ref, what, d, aref, anum, maxd))
# every IC (Layout3): its own capacitor at each power pin (one-to-one, nearest first), then its local support parts
pairs = sorted((pad_dist(c, n, u, pn), u, pn, n, c) for (u, pn, n) in POWER_PINS for c in dec_caps(n))
got, used_c = {}, set()
for d, u, pn, n, c in pairs:
    if (u, pn) not in got and c not in used_c:
        got[(u, pn)] = (c, d)
        used_c.add(c)
for (u, pn, n) in POWER_PINS:
    c, d = got.get((u, pn), ("-", 1e9))
    ok = d <= DEC_MAX
    CHECK_ROWS.append((c, "every IC: own capacitor at %s's power pin" % u, "%s pin %s (%s)" % (u, pn, n), min(d, 999.0),
                       DEC_MAX, ok))
    if not ok:
        FAILS.append("every IC: %s pin %s (%s) has no capacitor of its own within %.1f mm (nearest free: %s %.1f mm)"
                     % (u, pn, n, DEC_MAX, c, d))
for (r_, n, ics, mx, what) in SUP_ROWS:
    d, (u, pn) = min((pad_dist(r_, n, a, b), (a, b)) for (a, b) in ics)
    ok = d <= mx
    CHECK_ROWS.append((r_, "every IC: " + what, "%s pin %s (%s)" % (u, pn, n), d, mx, ok))
    if not ok:
        FAILS.append("every IC: %s (%s) %.1f mm from the nearest IC pin on %s, %s pin %s (max %.1f)"
                     % (r_, what, d, n, u, pn, mx))
for X in ("L", "R"):                  # gate parts at the FET pins
    for (cx, leg, hs, ls) in COLS[X]:
        gate_rows = [(R("R_GH%s_%s%s" % (leg, X, "" if k == 0 else "_%d" % (k + 1))), q,
                      "GH%sG%s_%s" % (leg, "" if k == 0 else str(k + 1), X), 5.0) for k, q in enumerate(hs)]
        for ref, aref, net, maxd in gate_rows + [(R("C_GS%s_%s" % (leg, X)), ls[0], "GL%s_%s" % (leg, X), 5.0)]:
            anum = pads_on(aref, net)[0].GetNumber()
            d = pad_dist(ref, net, aref, anum)
            CHECK_ROWS.append((ref, DESIG.get(ref, ""), "%s pin %s (%s)" % (aref, anum, net), d, maxd, d <= maxd))
            if d > maxd:
                FAILS.append("%s: %.1f mm from %s pin %s" % (ref, d, aref, anum))
for (tie, shunt, pnet) in TIE_CHECK:  # Kelvin ties at their shunt pads, power pad not joined to any pour
    sp = big_pad(shunt, pnet)
    tp = pad_by_num(tie, "1")
    b = pbox(sp)
    x, y = pxy(tp)
    d = math.hypot(max(b[0] - x, 0, x - b[2]), max(b[1] - y, 0, y - b[3]))
    ok = d <= 1.5 and tp.GetLocalZoneConnection() == p.ZONE_CONNECTION_NONE
    CHECK_ROWS.append((tie, "Kelvin tie at the pad, no zone connection", "%s %s pad" % (shunt, pnet), d, 1.5, ok))
    if not ok:
        FAILS.append("%s: %.1f mm from %s or joined to the pour" % (tie, d, shunt))
# R114 / R115 side by side (their REF_MID pads), and both at the INA240
a = pxy(pads_on(R("R_REF_TOP"), "REF_MID")[0])
b = pxy(pads_on(R("R_REF_BOT"), "REF_MID")[0])
d = math.hypot(a[0] - b[0], a[1] - b[1])
CHECK_ROWS.append((R("R_REF_BOT"), "REF divider halves side by side", R("R_REF_TOP") + " REF_MID pad", d, 3.0, d <= 3.0))
if d > 3.0:
    FAILS.append("REF divider halves %.1f mm apart" % d)
# NTC on the copper next to the hottest high side
d = pad_dist(R("TH_FET"), None, R(NTC_AT), big_pad(R(NTC_AT), "VBUS").GetNumber())
CHECK_ROWS.append((R("TH_FET"), "NTC beside the hottest high side", R(NTC_AT) + " drain pad", d, 3.0, d <= 3.0))
if d > 3.0:
    FAILS.append("NTC %.1f mm from %s" % (d, R(NTC_AT)))
# mechanical (S1): clamp holes inside the heatsink, the hottest FETs near a screw, nuts off the heatsink, bare copper
for r, (x, y) in CLAMP.items():
    e = min(x - HEATSINK[0], HEATSINK[2] - x, y - HEATSINK[1], HEATSINK[3] - y) - M3_HOLE_R
    CHECK_ROWS.append((R(r), "clamp hole edge inside the heatsink", "heatsink edge", e, CLAMP_EDGE, e >= CLAMP_EDGE))
    if e < CLAMP_EDGE:
        FAILS.append("%s only %.1f mm inside the heatsink" % (R(r), e))
for X in ("L", "R"):
    for (cx, leg, hs, ls) in COLS[X]:
        for q in hs:
            qx, qy = pxy(big_pad(q, "VBUS"))
            d = min(math.hypot(qx - x, qy - y) for (x, y) in CLAMP.values())
            CHECK_ROWS.append((q, "high side within 20 mm of a clamp screw", "nearest clamp", d, 20.0, d <= 20.0))
            if d > 20.0:
                FAILS.append("%s %.1f mm from the nearest clamp screw" % (q, d))
for r in TERM_X:
    bolt = "M6" if "BUS+" in r else "M5"
    e = (TERM_Y - NUT_R[bolt]) - HEATSINK[3]
    CHECK_ROWS.append((R(r), "nut/washer off the heatsink edge", "heatsink edge y %.1f" % HEATSINK[3], e, 3.0, e >= 3.0))
    if e < 3.0:
        FAILS.append("%s washer %.1f mm from the heatsink" % (R(r), e))
for m in MASKS:
    ok = m[0] >= BARE[0] - 1e-6 and m[1] >= BARE[1] - 1e-6 and m[2] <= BARE[2] + 1e-6 and m[3] <= BARE[3] + 1e-6
    if not ok:
        FAILS.append("bare copper %s closer than 2 mm to the heatsink edge" % (m,))
with open(os.path.join(DST, "LayoutChecks.txt"), "w") as fh:
    fh.write("Layout checks (build_layout.py, S6). Distance: the part's pad centre to the nearest point of the pin's pad.\n")
    for row in CHECK_ROWS:
        fh.write("%-6s %-46s %-36s %6.2f mm (max/min %4.1f) %s\n" % (row[0], row[1][:46], row[2][:36], row[3], row[4],
                                                                     "OK" if row[5] else "FAIL"))
    fh.write("%d checks, %d failed\n" % (len(CHECK_ROWS), len(FAILS)))
    fh.write("\nEvery-IC rows cover %d ICs (%s), %d power pins and %d support parts. Parts on IC-local nets with no "
             "every-IC row, and why:\n" % (len(IC_REFS), " ".join(IC_REFS), len(POWER_PINS), len(SUP_ROWS)))
    for (r_, n, why) in SUP_INFO:
        fh.write("  %-6s on %-14s %s\n" % (r_, n, why))
    for f_ in FAILS:
        fh.write("FAIL: %s\n" % f_)
print("S6 checks: %d, failed %d" % (len(CHECK_ROWS), len(FAILS)))
for f_ in FAILS:
    print("  FAIL:", f_)

# ------------------------------------------------------------------ fab notes
fab = [
    "ROBOT POWER BOARD V1 -- LAYOUT3b (placement, planes, holes, vias). NOT ROUTED. NOT FOR FAB.",
    "4 layers 1.6 mm: 2 oz outer, 1 oz INNER (order 1 oz inner: JLCPCB's 4-layer default is 0.5 oz; checker S4).",
    "  Rules: JLCPCB-2oz-2026-12-23-V3.kicad_dru.",
    "VIA-IN-PAD: every FET drain pad has 0.3/0.6 mm vias at 0.9 mm pitch (%d per high-side die, %d per TOLL tab)," %
    (min(v for r_, v in INPAD.items() if r_ in HS_REFS), min(v for r_, v in INPAD.items() if r_ not in HS_REFS)),
    "  EPOXY FILLED AND CAPPED (IPC-4761 type VII; JLCPCB 'via-in-pad' / POFV: a PAID option on 4 layers, price",
    "  not published). Other vias: standard 0.3/0.6, tented on top, incl. two rows beside each high-side drain pad.",
    "  Paste: window the stencil on the dual-land drain pads; ask JLCPCB's DFM about voiding over the filled vias.",
    "ASSUMED H1: 100 x 74 mm heatsink (2 C/W) under the board, y %.1f-%.1f mm (Fab rectangle)." % HEATSINK[1::2],
    "GAP PAD (Layout3 spec, checker B1): 0.5 mm thick, >= 5 W/m.K, electrically insulating, 100 x 74 mm.",
    "  Its part number is still to pick, before ordering.",
    "  4 x M3 clamp holes inside it, >= 4 mm from its edges. Bare copper >= 2 mm inside its edges.",
    "  Bottom heatsink pads are bare copper (mask open) at VBUS / phase potential: the gap pad must insulate.",
    "  Meter heatsink to VBUS and to each motor terminal after assembly.",
    "ASSUMED H2b: high side 2 x NTMFS5C628NL per switch on a dual SON 5x6 land (CSD18540Q5B fits as fallback),",
    "  each die with its own 2.2 ohm gate resistor; low side IPT007N06N (TOLL). Pending the Owner.",
    "A5 DECIDED (Owner, 2026-12-23): 30-35 A continuous per wheel (35 A at 95 % duty, 40 C air), 60 A peaks <= ~2 s.",
    "LEAD CHANGE (JLCPCB fit): bus and motor terminals are bolt-through plated holes. BUS+ M6 (6.4 mm ROUTED plated hole),",
    "  BUS- and motors M5 (5.3 mm). Bolt, ring lug, Nord-Lock or serrated washer, nut; torque stripe (B2). Second spanner.",
    "  Terminals at y %.0f: washers >= 3 mm off the heatsink edge. Strip supported by standoffs at H603/H604." % TERM_Y,
    "  Order: L M+ | L M- | BUS+ | BUS- | R M+ | R M-  (label the lugs; an M6 lug fits an M5 terminal).",
    "<- HEATSINK CONTACT AREA (ASSUMED H1): the Fab rectangle, y %.1f-%.1f mm." % HEATSINK[1::2],
]
for i, t in enumerate(fab):
    text(p.F_Fab, 103.0, 4.0 + 2.2 * i, t, size=1.2)
rect(p.F_Fab, HEATSINK[0], HEATSINK[1], HEATSINK[2], HEATSINK[3], w=0.3)

# ------------------------------------------------------------------ terminal legends (routing, lead)
# Which wheel each motor pair drives, so the harness can't be wired straight through by mistake: the rear board is
# mounted turned 180 degrees, so its L terminals sit on the robot's right and the harness crosses (README "Harness").
# JLCPCB silk minimums: text >= 1.0 mm high, stroke >= 0.15 mm (Tools/JlcpcbRules: the "JLC silkscreen text" rule).
def silk(x, y, t, size=1.0, thick=0.16, h=p.GR_TEXT_H_ALIGN_CENTER, v=p.GR_TEXT_V_ALIGN_CENTER):
    tx = p.PCB_TEXT(board)
    tx.SetText(t)
    tx.SetLayer(p.F_SilkS)
    tx.SetPosition(V(x, y))
    tx.SetTextSize(V(size, size))
    tx.SetTextThickness(mm(thick))
    tx.SetHorizJustify(h)
    tx.SetVertJustify(v)
    board.Add(tx)


tl = {k: p.ToMM(fps[R(k)].GetPosition().x) for k in TERM_X}
# The 1.3 mm band between the terminal rings and the parts above is too tight for 1.0 mm text, so the wheel legend
# sits beside each outer terminal, above the corner hole (x 0.9-7.5 / 92.5-99.1, y 85-91).
silk(0.9, 85.0, "L =\nROBOT'S\nLEFT\nMOTOR", h=p.GR_TEXT_H_ALIGN_LEFT, v=p.GR_TEXT_V_ALIGN_TOP)
silk(99.1, 86.1, "R =\nROBOT'S\nRIGHT", h=p.GR_TEXT_H_ALIGN_RIGHT, v=p.GR_TEXT_V_ALIGN_TOP)
silk(tl["J_BUS+"], 83.8, "BUS+")
silk(tl["J_BUS-"], 84.2, "BUS-")
for k, t in (("J_MP_L", "L M+"), ("J_MN_L", "L M-"), ("J_MP_R", "R M+"), ("J_MN_R", "R M-")):
    silk(tl[k], 99.05, t)                                                     # below the rings, 0.35 mm off the edge

# ------------------------------------------------------------------ DRC tidy-ups (checker N4)
# Starved thermals: these GND pads get only one relief spoke where they sit (neighbours block the others), so they
# connect solid. The VM 100 nF caps' GND pads sit at the driver; C201/U202 in the logic corner (Layout1's two).
STARVED = [(R("U_DRV_L"), None), (R("U_DRV_R"), None), ("C201", "2"), ("U202", "3"),
           (R("U_LIM_MONO"), "4")]     # Draft6: the AT_LIMIT_N monostable's GND pad in the logic corner
solid = []
for X in ("L", "R"):
    vm100 = [q["ref"] for q in design.PARTS if q["value"].startswith("100nF") and "VM_" + X in q["pins"].values()][0]
    solid.append((vm100, [k for k, v in parts[vm100]["pins"].items() if v == "GND"][0]))
solid.append((R("R_REF_BOT"), [k for k, v in parts[R("R_REF_BOT")]["pins"].items() if v == "GND"][0]))
for ref, num in solid + STARVED[2:]:
    pad_by_num(ref, num).SetLocalZoneConnection(p.ZONE_CONNECTION_FULL)
for pd in PATCHED:
    pd.SetLocalZoneConnection(p.ZONE_CONNECTION_FULL)
# Layout3: the every-IC clusters are packed tight, and a GND relief among them can end on one spoke (DRC starved
# thermal; Layout3's first build found U101.6, C108.2, C109.2). Their GND pads connect solid instead: the logic ICs'
# GND pins and the GND pads of every part the every-IC rows place or check (all 0603 or smaller, as before).
for ref in sorted({u for u in IC_REFS if u not in (R("U_DRV_L"), R("U_DRV_R"))} | set(DEC_PLAN.values())
                  | {r[0] for r in SUP_ROWS} | {r[0] for r in NEAR if r[1] in IC_REFS and r[1] not in
                                                (R("U_DRV_L"), R("U_DRV_R"))}):
    for pd in pads_on(ref, "GND"):
        pd.SetLocalZoneConnection(p.ZONE_CONNECTION_FULL)
for ref in [R("RS_L"), R("RS_R")] + [row[0] for row in PAIR_NEAR]:   # GND pads squeezed between keep-outs (DRC)
    for pd in pads_on(ref, "GND"):
        pd.SetLocalZoneConnection(p.ZONE_CONNECTION_FULL)
# Silk over copper (23 warnings): stock TOLL and test-point footprints draw silk 0.12 mm from their pads. Left for
# the silk pass at stage 2 (project copies of those footprints); the FET package may change first.

# ------------------------------------------------------------------ save, fill, board setup
pcb = os.path.join(DST, PROJECT + ".kicad_pcb")
board.BuildConnectivity()
filler = p.ZONE_FILLER(board)
filler.Fill(board.Zones())
p.SaveBoard(pcb, board)

# stackup and mask settings: written into the board file's (setup) block
t = open(pcb).read()
STACK = """(stackup
\t\t\t(layer "F.SilkS" (type "Top Silk Screen"))
\t\t\t(layer "F.Paste" (type "Top Solder Paste"))
\t\t\t(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
\t\t\t(layer "F.Cu" (type "copper") (thickness 0.07))
\t\t\t(layer "dielectric 1" (type "prepreg") (thickness 0.2104) (material "7628") (epsilon_r 4.4) (loss_tangent 0.02))
\t\t\t(layer "In1.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 2" (type "core") (thickness 0.9592) (material "FR4") (epsilon_r 4.6) (loss_tangent 0.02))
\t\t\t(layer "In2.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 3" (type "prepreg") (thickness 0.2104) (material "7628") (epsilon_r 4.4) (loss_tangent 0.02))
\t\t\t(layer "B.Cu" (type "copper") (thickness 0.07))
\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))
\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen"))
\t\t\t(copper_finish "HAL lead-free")
\t\t\t(dielectric_constraints no)
\t\t)"""
t = re.sub(r"\(setup\n", "(setup\n\t\t" + STACK + "\n", t, count=1) if "(stackup" not in t else t
t = re.sub(r"\(pad_to_mask_clearance [^)]*\)", "(pad_to_mask_clearance 0)", t)
if "(solder_mask_min_width" in t:
    t = re.sub(r"\(solder_mask_min_width [^)]*\)", "(solder_mask_min_width 0.2)", t)
else:
    t = t.replace("(pad_to_mask_clearance 0)", "(pad_to_mask_clearance 0)\n\t\t(solder_mask_min_width 0.2)", 1)
open(pcb, "w").write(t)

# project Board Setup values (BoardSetup-2026-12-23.md, 2 oz column)
pro = os.path.join(DST, PROJECT + ".kicad_pro")
d = json.load(open(pro))
bd = d.setdefault("board", {}).setdefault("design_settings", {})
r = bd.setdefault("rules", {})
# Board Setup per Tools/JlcpcbRules/BoardSetup-2026-12-23-V2.md, 2 oz outer column (sections A-C)
r.update(min_clearance=0.16, min_track_width=0.10, min_connection=0.0, min_copper_edge_clearance=0.30,
         min_hole_clearance=0.20, min_hole_to_hole=0.20, min_through_hole_diameter=0.30, min_via_diameter=0.60,
         min_via_annular_width=0.15, min_microvia_diameter=0.20, min_microvia_drill=0.10, min_silk_clearance=0.0,
         min_text_height=1.0, min_text_thickness=0.15, solder_mask_to_copper_clearance=0.09, min_groove_width=0.0,
         min_resolved_spokes=2)
bd.setdefault("rule_severities", {})["hole_to_hole"] = "error"
# "missing_courtyard" stays "ignore" (BoardSetup V2): only the stock NetTie footprints (NT101-106, NT401/402,
# NT501/502) lack a courtyard; every project footprint has one (checker N2)
bd["track_widths"] = [0.0, 0.25, 0.5, 1.0, 2.0]
bd["via_dimensions"] = [{"diameter": 0.0, "drill": 0.0}, {"diameter": 0.6, "drill": 0.3}, {"diameter": 0.8, "drill": 0.4}]
ns = d.setdefault("net_settings", {})
classes = ns.setdefault("classes", [])
dflt = next((c for c in classes if c.get("name") == "Default"), None)
if dflt is None:
    dflt = {"name": "Default"}
    classes.append(dflt)
dflt.update(clearance=0.20, track_width=0.25, via_diameter=0.60, via_drill=0.30, microvia_diameter=0.30,
            microvia_drill=0.10, diff_pair_width=0.25, diff_pair_gap=0.25)
# Power class: the bus, the phase nodes and the low-side returns, up to 48.4 V at the TVS clamp. BoardSetup V2
# section C: every other class sets its own clearance, >= 0.20 mm for 2 oz (V2's rules no longer override it, B1).
# 0.20 mm: V2's 2 oz working value; above IPC-2221 table 6-1 B4 (coated, 31-50 V: 0.13 mm; standard not in our
# set, TO CONFIRM). The DRV8701's SH pins sit 0.20 mm from its exposed pad, so more isn't possible there.
# Pours keep 0.40 mm (zone clearance).
pw = next((c for c in classes if c.get("name") == "Power"), None)
if pw is None:
    pw = {"name": "Power"}
    classes.append(pw)
pw.update(clearance=0.20, track_width=1.0, via_diameter=0.60, via_drill=0.30, microvia_diameter=0.30,
          microvia_drill=0.10, diff_pair_width=0.25, diff_pair_gap=0.25)
for k, v in dflt.items():
    pw.setdefault(k, v)
ns["netclass_patterns"] = [{"netclass": "Power", "pattern": pat} for pat in
                           ("VBUS", "*BUS_NEG", "*SH1_*", "*SH2_*", "*LSS_*")]
json.dump(d, open(pro, "w"), indent=2)

# the JLCPCB rules file: a byte-for-byte copy of the master (V3 rule 4: the canary fails on any difference, so the
# source and date are recorded here and in the README, not in the copy)
shutil.copyfile(RULES_SRC, os.path.join(DST, PROJECT + ".kicad_dru"))

print("footprints %d, placed %d, nets %d, zones %d, thermal vias %d, via-in-pad %d, GND vias %d" % (
    len(fps), len(placed), len(nets), len(board.Zones()), n_vias, n_inpad, len(gvias)))
if FAILS:
    sys.exit(3)
