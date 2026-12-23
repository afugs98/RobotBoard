#!/usr/bin/env python3
"""Robot power board V1, layout stage 1: outline, holes, placement, planes and pours (no signal routing).

Run with KiCad's bundled Python (pcbnew 10.0.6), headless:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
      Hardware/V1/PowerBoard/Scripts/build_layout.py <netlist.net>

Inputs: design.py (parts, footprints) and the schematic's kicadsexpr netlist (pad -> net), so the board's nets are
the schematic's. Writes PowerBoardV1.kicad_pcb, sets the project's Board Setup values for JLCPCB (4 layers, 2 oz outer;
Tools/JlcpcbRules/BoardSetup-2026-12-23-V2.md) and copies the 2 oz rules file (V3, unchanged) in as PowerBoardV1.kicad_dru.

Coordinates: mm, board origin at its top-left corner, y down. The board is 100 x 100 mm. The left wheel (sheet 4) is
on the left half; the right wheel (sheet 5) is its mirror image about x = 50. Port at the top edge (facing the main
board); bus and motor terminals along the bottom edge; each bridge's FET row (HS1 LS1 LS2 HS2) right above its
terminals, over the heatsink.
Every assumption is marked on the fab layer and in README "Layout stage 1".
"""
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


# ------------------------------------------------------------------ netlist
net_of = {}          # (ref, pad) -> net name
for net in findall(find(parse(open(sys.argv[1]).read())[0], "nets"), "net"):
    name = find(net, "name")[1]
    for node in findall(net, "node"):
        net_of[(find(node, "ref")[1], find(node, "pin")[1])] = name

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


placed = set()
R = lambda r: role[r]  # noqa: E731

# Bands, top to bottom (left wheel; the right wheel mirrors it about x = 50):
#   y  0.6-12.4  port (centre) and logic corners
#   y 12.6-25.3  wheel inputs, VREF RC, short comparator (slow signals)
#   y 25.5-58.9  8 hybrids in a 3 x 3 grid; the bottom-middle slot holds the driver, next to its 4 FETs
#   y 58.9-62.7  bridge ceramics and the wheel shunt, between the hybrids and the FETs
#   y 62.8-76.7  FETs: LS1 | HS1 | HS2 | LS2, each half-bridge straight above its motor terminal
#   y 81-95      bolt terminals
# Centre column x 41-59: local rail, buffers, test points (top) and the bus input and bus sense (bottom).

# --- mechanical: 4 corner M3; 4 heatsink clamp M3 around the FET fields (ASSUMED H1)
for r, (x, y) in (("H_CORNER1", (4, 4)), ("H_CORNER2", (96, 4)), ("H_CORNER3", (4, 96)), ("H_CORNER4", (96, 96)),
                  ("H_FET1", (4, 80.6)), ("H_FET2", (96, 80.6)), ("H_FET3", (41.5, 63.0)), ("H_FET4", (58.5, 63.0))):
    place(R(r), x, y)

# --- terminals along the bottom edge: L M+ | L M- | BUS+ (M6) | BUS- (M5) | R M- | R M+
TERM_Y = 88.0
for r, x in (("J_MP_L", 12.5), ("J_MN_L", 27.5), ("J_BUS+", 42.5), ("J_BUS-", 57.5), ("J_MN_R", 72.5), ("J_MP_R", 87.5)):
    place(R(r), x, TERM_Y)

# --- port: top edge, centred, facing the main board
jp = fps[R("J_PORT")]
jp.SetOrientationDegrees(0)
jp.SetPosition(V(0, 0))
bb = jp.GetCourtyard(p.F_CrtYd).BBox()
place(R("J_PORT"), 50 - p.ToMM(bb.Centre().x), 0.6 - p.ToMM(bb.GetTop()))

HYB_X = (7.3, 20.7, 34.1)
HYB_Y = (31.1, 42.2, 53.3)
for X, mx in (("L", lambda x: x), ("R", mirror)):
    left = X == "L"
    rr = (lambda a: a) if left else mrot
    # FETs: TOLL rot 270 puts its drain tab (the phase node) down toward the terminal; TDSON rot 90 puts its
    # source pins (the phase node) down and its drain (VBUS) up.
    # Order HS1 | LS1 | LS2 | HS2: each HS drain edge faces open VBUS copper (its thermal-via field, joined to
    # the hybrids' pour); the two LS source rows meet in the middle at the shunt.
    place(R("Q_HS1_" + X), mx(3.7), 70.2, rr(90))
    place(R("Q_LS1_" + X), mx(12.5), 69.75, rr(270))
    place(R("Q_LS2_" + X), mx(23.5), 69.75, rr(270))
    place(R("Q_HS2_" + X), mx(32.4), 70.2, rr(90))
    # ceramics band: 4 x 4.7 uF at the bridge, wheel shunt in the middle (LSS from both low sides)
    place(R("RS_" + X), mx(20.8), 60.85, rr(0))
    sheet = "p4" if left else "p5"
    bridge_c = [q["ref"] for q in design.PARTS if q["sheet"] == sheet and q["value"].startswith("4.7uF")
                and q["pins"]["1"] == "VBUS"]
    for ref, x in zip(bridge_c, (8.8, 13.7, 27.3, 32.2)):
        place(ref, mx(x), 60.85, 0)
    # hybrids: 3 x 3 grid, bottom-middle slot left for the driver
    caps = [q["ref"] for q in design.PARTS if q["sheet"] == sheet and "hybrid" in q["value"]]
    slots = [(x, y) for y in HYB_Y for x in HYB_X if not (x == HYB_X[1] and y == HYB_Y[2])]
    for ref, (x, y) in zip(caps, slots):
        place(ref, mx(x), y, 0 if left else 180)
    place(R("U_DRV_" + X), mx(20.7), 51.0, 0 if left else 180)

# --- bus input: TVS at BUS+, three shunts above BUS-, INA240 between them and the port side
place(R("TVS_BUS"), 44.0, 73.6, 90)
for i in range(3):   # rot 270: GND pad up (toward the board), BUS_NEG pad down (toward the BUS- terminal)
    place(R("RS_BUS%d" % (i + 1)), 50.4 + 4.6 * i, 73.0, 270)


def pad_xy(ref, netname):
    for pad in fps[ref].Pads():
        if short(pad.GetNetname()) == netname:
            c = pad.GetPosition()
            return p.ToMM(c.x), p.ToMM(c.y)
    raise KeyError((ref, netname))


# Kelvin net ties AT the shunt pads (checker R1 and S3): above the GND pads, below the BUS_NEG pads
for i in range(3):
    s = R("RS_BUS%d" % (i + 1))
    gx, gy = pad_xy(s, "GND")
    nx, ny = pad_xy(s, "BUS_NEG")
    place(R("NT_KP%d" % (i + 1)), gx, gy - 2.4, 90)
    place(R("NT_KN%d" % (i + 1)), nx, ny + 2.4, 90)
place(R("U_BUSI"), 50.0, 63.0, 90)   # INA240 just above the shunts, away from the phase nodes
for X in ("L", "R"):
    s = R("RS_" + X)
    lx, ly = pad_xy(s, "LSS_" + X)
    gx, gy = pad_xy(s, "GND")
    place(R("NT_SP_" + X), lx, ly - 2.3, 90)
    place(R("NT_SN_" + X), gx, gy - 2.3, 90)
place(R("TVS_LOW"), 45.2, 52.6, 90)   # DNP footprint, beside the bus

# ------------------------------------------------------------------ packer for the small parts
GRID = 0.25
NX, NY = int(W / GRID), int(H / GRID)
occ = bytearray(NX * NY)
KEEP = {}   # hole keep-outs (no copper within 3 mm of an M3 hole, README layout rule 13)


def cy_box(ref, margin=0.0):
    f = fps[ref]
    cy = f.GetCourtyard(p.F_CrtYd)
    b = cy.BBox() if cy.OutlineCount() else f.GetBoundingBox(False)
    return (p.ToMM(b.GetLeft()) - margin, p.ToMM(b.GetTop()) - margin,
            p.ToMM(b.GetRight()) + margin, p.ToMM(b.GetBottom()) + margin)


def mark(box):
    x0, y0, x1, y1 = box
    for j in range(max(0, int(y0 / GRID)), min(NY, int(math.ceil(y1 / GRID)))):
        for i in range(max(0, int(x0 / GRID)), min(NX, int(math.ceil(x1 / GRID)))):
            occ[j * NX + i] = 1


def free(box):
    x0, y0, x1, y1 = box
    if x0 < 0.4 or y0 < 0.4 or x1 > W - 0.4 or y1 > H - 0.4:
        return False
    for j in range(int(y0 / GRID), int(math.ceil(y1 / GRID))):
        row = j * NX
        for i in range(int(x0 / GRID), int(math.ceil(x1 / GRID))):
            if occ[row + i]:
                return False
    return True


def spacing(ref):
    """Courtyard margin for the packer: 0.55 mm around QFN/DFN/SON/QFP (the V2 rules' assembly spacing, 0.50 mm
    courtyard gap, matched case-insensitively on the library link like KiCad does), else 0.05 mm."""
    return 0.55 if re.search("qfn|dfn|son|qfp", parts[ref]["fp"], re.I) else 0.05


for ref in placed:
    mark(cy_box(ref, spacing(ref)))
for ref in parts:
    if parts[ref]["fp"].startswith("MountingHole:"):
        x, y = p.ToMM(fps[ref].GetPosition().x), p.ToMM(fps[ref].GetPosition().y)
        mark((x - 4.7, y - 4.7, x + 4.7, y + 4.7))
        KEEP[ref] = (x, y)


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


rest = [r for r in parts if r not in placed]
groups = {
    # driver's own parts in its slot first, then the wheel's slow-signal parts in the band above the hybrids
    "p4": [(14.4, 47.8, 27.0, 58.8), (0.6, 12.6, 40.8, 25.4)],
    "p5": [(mirror(27.0), 47.8, mirror(14.4), 58.8), (mirror(40.8), 12.6, mirror(0.6), 25.4)],
    "p1": [(38.6, 44.0, 61.4, 80.6)],
    "p2": [(8.8, 0.6, 29.2, 12.4), (41.0, 12.6, 59.0, 44.0)],
    "p3": [(70.8, 0.6, 91.2, 12.4), (41.0, 12.6, 59.0, 44.0)],
    "p6": [(70.8, 0.6, 91.2, 12.4), (41.0, 12.6, 59.0, 44.0)],
}
DRV_NEAR = ("VM_", "VCP_", "CPH_", "AVDD_", "DVDD_", "IDRIVE_", "GH", "GL", "SP_", "SN_", "SPK_", "SNK_")
leftover = []
for sheet, regions in groups.items():
    refs = sorted([r for r in rest if parts[r]["sheet"] == sheet], key=size_key)
    if sheet in ("p4", "p5"):
        near = [r for r in refs if any(str(v).startswith(DRV_NEAR) for v in parts[r]["pins"].values())]
        refs = near + [r for r in refs if r not in near]
    for region in regions:
        refs = pack(refs, region)
    leftover += refs
# anything that didn't fit its own area goes anywhere free between the hybrids and the terminals
spill = pack(sorted(leftover, key=size_key), (0.6, 0.6, 99.4, 81.0))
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


def keepout(x, y, r):
    z = p.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    ls = p.LSET()
    for layer in (p.F_Cu, p.In1_Cu, p.In2_Cu, p.B_Cu):
        ls.AddLayer(layer)
    z.SetLayerSet(ls)
    ol = z.Outline()
    ol.NewOutline()
    for k in range(24):
        a = 2 * math.pi * k / 24
        ol.Append(mm(x + r * math.cos(a)), mm(y + r * math.sin(a)))
    z.SetZoneName("M3 keep-out")
    board.Add(z)


for (x, y) in KEEP.values():
    keepout(x, y, 1.6 + 3.0)            # no copper within 3 mm of an M3 hole

E = 0.5                                 # pours stop 0.5 mm from the edge (JLC edge rule is 0.3 mm)
FULL = box(E, E, W - E, H - E)
GNDCON = p.ZONE_CONNECTION_THERMAL

# BUS- island (all layers): the BUS- pad up to the shunts' BUS_NEG pads, clear of the BUS+ pad
BUSNEG = [(50.0, 74.6), (60.8, 74.6), (60.8, 77.0), (61.6, 77.0), (61.6, H - E), (50.6, H - E), (50.6, 77.4),
          (50.0, 77.4)]
for layer in (p.F_Cu, p.In1_Cu, p.In2_Cu, p.B_Cu):
    zone(layer, "BUS_NEG", BUSNEG, 6, name="BUS- to the shunts")

# In1: solid GND (board ground)
zone(p.In1_Cu, "GND", FULL, 0, connect=GNDCON, name="In1 GND plane")

# In2: VBUS plane from the hybrids through the FET field to BUS+; GND under the logic strip; motor phases at
# the terminal strip
zone(p.In2_Cu, "GND", FULL, 0, connect=GNDCON, name="In2 GND fill")
zone(p.In2_Cu, "VBUS", box(E, 25.4, W - E, 80.4), 1, name="In2 VBUS plane")
zone(p.In2_Cu, "VBUS", box(35.4, 74.0, 49.6, H - E), 2, name="In2 VBUS to BUS+")

HS_PADS = []        # (x0, y0, x1, y1, net): bare heatsink pads on the bottom
for X, mx in (("L", lambda x: x), ("R", mirror)):
    def mb(x0, y0, x1, y1):
        a, b = sorted((mx(x0), mx(x1)))
        return (a, y0, b, y1)

    def mp(pts):
        return [(mx(x), y) for (x, y) in pts]
    sh1, sh2, lss = "SH1_" + X, "SH2_" + X, "LSS_" + X
    # top: one VBUS pour from the hybrids (around the driver slot) down both HS drain columns; LSS across the LS
    # sources to the shunt; each phase node from its HS source pins and LS tab straight down to its terminal
    zone(p.F_Cu, "VBUS", mp([(E, 25.4), (40.9, 25.4), (40.9, 72.0), (29.1, 72.0), (29.1, 62.7), (25.0, 62.7),
                             (25.0, 58.8), (27.2, 58.8), (27.2, 47.6), (14.2, 47.6), (14.2, 58.8), (16.6, 58.8),
                             (16.6, 62.7), (7.0, 62.7), (7.0, 72.0), (E, 72.0)]), 1, name="Top VBUS " + X)
    zone(p.F_Cu, lss, mp([(7.3, 62.9), (16.8, 62.9), (16.8, 59.4), (19.6, 59.4), (19.6, 62.9), (28.7, 62.9),
                          (28.7, 66.1), (7.3, 66.1)]), 3, name="Top " + lss)
    SH1P = [(E, 72.2), (7.0, 72.2), (7.0, 66.4), (17.8, 66.4), (17.8, 81.0), (19.8, 81.0), (19.8, H - E), (E, H - E)]
    SH2P = [(18.2, 66.4), (28.9, 66.4), (28.9, 72.2), (35.2, 72.2), (35.2, H - E), (20.2, H - E), (20.2, 81.0),
            (18.2, 81.0)]
    zone(p.F_Cu, sh1, mp(SH1P), 3, name="Top " + sh1)
    zone(p.F_Cu, sh2, mp(SH2P), 3, name="Top " + sh2)
    # In2: the phase nodes under the terminals
    zone(p.In2_Cu, sh1, box(*mb(E, 80.6, 19.8, H - E)), 3, name="In2 " + sh1)
    zone(p.In2_Cu, sh2, box(*mb(20.2, 80.6, 35.0, H - E)), 3, name="In2 " + sh2)
    # bottom: bare heatsink pads under the FETs and their via fields; the phase pads continue to the terminals
    hs = ((mb(E, 58.9, 6.9, 72.0), "VBUS"), (mb(29.1, 62.9, 38.8, 72.0), "VBUS"),
          (mb(7.1, 62.6, 17.8, 81.0), sh1), (mb(E, 72.3, 6.9, 81.0), sh1),
          (mb(18.2, 62.6, 28.9, 81.0), sh2), (mb(29.1, 72.3, 35.2, 81.0), sh2))
    for r, nm in hs:
        HS_PADS.append(r + (nm,))
    zone(p.B_Cu, "VBUS", box(*hs[0][0]), 3, name="Heatsink pad VBUS, HS1 " + X)
    zone(p.B_Cu, "VBUS", box(*hs[1][0]), 3, name="Heatsink pad VBUS, HS2 " + X)
    zone(p.B_Cu, sh1, mp([(E, 72.3), (7.1, 72.3), (7.1, 62.6), (17.8, 62.6), (17.8, 81.0), (19.8, 81.0),
                          (19.8, H - E), (E, H - E)]), 3, name="Heatsink pad and terminal " + sh1)
    zone(p.B_Cu, sh2, mp([(18.2, 62.6), (28.9, 62.6), (28.9, 72.3), (35.2, 72.3), (35.2, H - E), (20.2, H - E),
                          (20.2, 81.0), (18.2, 81.0)]), 3, name="Heatsink pad and terminal " + sh2)

# top: GND fill everywhere else; VBUS to BUS+
zone(p.F_Cu, "GND", FULL, 0, connect=GNDCON, name="Top GND fill")
zone(p.F_Cu, "VBUS", box(39.0, 77.4, 49.6, H - E), 3, name="Top BUS+")
zone(p.F_Cu, "VBUS", box(35.4, 80.2, 39.0, H - E), 4, name="Top BUS+ (left)")
zone(p.B_Cu, "GND", FULL, 0, connect=GNDCON, name="Bottom GND fill")
zone(p.B_Cu, "VBUS", box(35.4, 77.0, 49.6, H - E), 3, name="Bottom BUS+")
# solder-mask openings: bare copper against the gap pad, inside the heatsink contact area only (ASSUMED H1)
for (x0, y0, x1, y1, nm) in HS_PADS:
    rect(p.B_Mask, x0 + 0.3, y0 + 0.3, x1 - 0.3, min(y1, 80.0) - 0.3, w=0.0, fill=True)

# ------------------------------------------------------------------ thermal vias beside each FET's drain pad
VIA_D, VIA_H = 0.6, 0.3          # JLCPCB standard via, the 2 oz floor in BoardSetup V2 (0.3 mm hole); tented on top
all_pads = [pd for f in fps.values() for pd in f.Pads()]


def via_ok(x, y, netcode, need_top=True):
    for pd in all_pads:
        if not pd.IsOnCopperLayer():
            continue
        b = pd.GetBoundingBox()
        if pd.GetNetCode() == netcode and pd.GetAttribute() == p.PAD_ATTRIB_SMD:
            m = 0.25                       # keep vias out of same-net SMD pads too (no via-in-pad: solder wicking)
        else:
            m = 0.45
        if (p.ToMM(b.GetLeft()) - m - VIA_D / 2 < x < p.ToMM(b.GetRight()) + m + VIA_D / 2 and
                p.ToMM(b.GetTop()) - m - VIA_D / 2 < y < p.ToMM(b.GetBottom()) + m + VIA_D / 2):
            return False
    for (hx, hy) in KEEP.values():
        if math.hypot(x - hx, y - hy) < 4.6 + VIA_D:
            return False
    if not need_top:
        return True
    for (a0, b0, a1, b1) in PATCHES:
        if a0 - 0.5 < x < a1 + 0.5 and b0 - 0.5 < y < b1 + 0.5:
            return False
    netname = board.FindNet(netcode).GetNetname().split("/")[-1]
    on_top = any(lay == p.F_Cu and nm == netname and inside(x, y, pts, 0.8) for (lay, nm, pts) in ZONES)
    return on_top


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


def add_via(x, y, net):
    v = p.PCB_VIA(board)
    v.SetPosition(V(x, y))
    v.SetWidth(mm(VIA_D))
    v.SetDrill(mm(VIA_H))
    v.SetNet(net)
    board.Add(v)


# GND patches: a GND pad that sits inside a VBUS or LSS pour (hybrid and bridge-ceramic returns) gets its own small
# GND pour on top with up to 3 vias beside the pad (not in it) down to the In1 GND plane. Kept off the bare heatsink
# pads, so no GND copper is exposed next to VBUS there.
PATCHES = []
gnd = net_by_short("GND")
gvias = []
patch_boxes = []
for ref in sorted(fps):
    for pd in fps[ref].Pads():
        if (short(pd.GetNetname()) != "GND" or pd.GetAttribute() != p.PAD_ATTRIB_SMD
                or not pd.IsOnLayer(p.F_Cu)):
            continue
        cx, cy = p.ToMM(pd.GetPosition().x), p.ToMM(pd.GetPosition().y)
        if not any(lay == p.F_Cu and nm != "GND" and inside(cx, cy, pts, 0.0) for (lay, nm, pts) in ZONES):
            continue
        b = pd.GetBoundingBox()
        x0, y0, x1, y1 = (p.ToMM(v) for v in (b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom()))
        off = 0.25 + VIA_D / 2 + 0.05
        cands = []
        for k in range(12):
            t = k / 11.0
            cands += [(x0 + t * (x1 - x0), y0 - off), (x0 + t * (x1 - x0), y1 + off),
                      (x0 - off, y0 + t * (y1 - y0)), (x1 + off, y0 + t * (y1 - y0))]
        chosen = []
        for (vx, vy) in cands:
            if any(hx0 - 0.3 < vx < hx1 + 0.3 and hy0 - 0.3 < vy < hy1 + 0.3 for (hx0, hy0, hx1, hy1, _) in HS_PADS):
                continue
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

n_vias = 0
VIA_COUNT = []      # per heatsink pad, for design_calcs.py section 9 (LayoutStats.json)
for (x0, y0, x1, y1, nm) in HS_PADS:
    n_before = n_vias
    net = net_by_short(nm)
    y = y0 + 1.0
    while y <= min(y1, 79.0) - 0.9:
        x = x0 + 1.0
        while x <= x1 - 0.9:
            if via_ok(x, y, net.GetNetCode()):
                v = p.PCB_VIA(board)
                v.SetPosition(V(x, y))
                v.SetWidth(mm(VIA_D))
                v.SetDrill(mm(VIA_H))
                v.SetNet(net)
                board.Add(v)
                n_vias += 1
            x += 1.0
        y += 1.0
    VIA_COUNT.append(dict(net=nm, box=[round(v, 2) for v in (x0, y0, x1, y1)], vias=n_vias - n_before,
                          bare_mm2=round((x1 - x0 - 0.6) * (min(y1, 80.0) - y0 - 0.6), 1)))
json.dump(dict(note="Written by Scripts/build_layout.py; read by Scripts/design_calcs.py section 9.",
               via=dict(d=VIA_D, hole=VIA_H), heatsink_pads=VIA_COUNT),
          open(os.path.join(OUT, "LayoutStats.json"), "w"), indent=1)

# ------------------------------------------------------------------ fab notes
fab = [
    "ROBOT POWER BOARD V1 -- LAYOUT STAGE 1 (placement, planes, holes). NOT ROUTED. NOT FOR FAB.",
    "4 layers 1.6 mm: 2 oz outer, 1 oz inner (JLCPCB 2 oz stackup UNVERIFIED). Rules: JLCPCB-2oz-2026-12-23-V3.kicad_dru.",
    "ASSUMED H1: 2 C/W heatsink + 1 mm gap pad under the board; contact area = Fab rectangle (y 8-82 mm).",
    "  Bottom heatsink pads are bare copper (mask open) at VBUS / phase potential: the gap pad must insulate.",
    "  Meter heatsink to VBUS and to each motor terminal after assembly. 4 x M3 clamp holes beside the FET fields.",
    "ASSUMED H2: mixed FETs, CSD18540Q5B (TDSON-8) high side, IPT007N06N (TOLL) low side: two packages.",
    "ASSUMED A5: 40 A continuous, 60 A limit per wheel; pours and terminals sized for it (design_calcs.py section 9).",
    "LEAD CHANGE (JLCPCB fit): bus and motor terminals are bolt-through plated holes. BUS+ M6 (6.4 mm ROUTED plated hole),",
    "  BUS- and motors M5 (5.3 mm). Bolt, ring lug, Nord-Lock or serrated washer, nut; torque stripe (B2).",
    "  No heatsink or gap pad under the terminal strip (y > 82 mm): nuts and washers there are live.",
    "Thermal vias 0.3/0.6 mm beside each FET drain pad: tented on top, open on the bottom heatsink pad. Standard price.",
    "<- HEATSINK CONTACT AREA (ASSUMED H1): the Fab rectangle, y 8-82 mm.",
]
for i, t in enumerate(fab):
    text(p.F_Fab, 103.0, 4.0 + 2.2 * i, t, size=1.2)
rect(p.F_Fab, 0.0, 8.0, W, 82.0, w=0.3)

# ------------------------------------------------------------------ save, fill, board setup
pcb = os.path.join(OUT, PROJECT + ".kicad_pcb")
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
pro = os.path.join(OUT, PROJECT + ".kicad_pro")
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
shutil.copyfile(RULES_SRC, os.path.join(OUT, PROJECT + ".kicad_dru"))

print("footprints %d, placed %d, nets %d, zones %d, thermal vias %d" % (
    len(fps), len(placed), len(nets), len(board.Zones()), n_vias))
