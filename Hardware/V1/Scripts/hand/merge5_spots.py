#!/usr/bin/env python3
"""MainBoardMerge5, read-only: spots for the parts the merge adds or re-places (MainBoardOptoInputs and
MainBoardChargerSW), on the routed board. KiCad's bundled Python; saves nothing:

    merge5_spots.py <board.kicad_pcb> [<json out>] [--redo=REF:x0,y0,x1,y1:tx,ty[:weight[:gap]]]

For each part in PLAN (in order), it tries every 0.25 mm grid point and rotation inside the part's search box and
keeps the best spot that:
- leaves 0.25 mm between its courtyard and every other courtyard (0.50 mm for JP801, which is bridged by hand), not
  counting the parts the merge removes (D720, D2102, D2103), the part's own old footprint, or the parts in MOVE that
  haven't been placed yet;
- stays 1.0 mm inside the board edge.
Among those it prefers, in order: no copper of a net that may not be ripped (wider than 0.20 mm track or 0.50 mm
via, or the Power, plane and hand-drawn nets) and no other pad closer than 0.25 mm; then the lowest score: the pieces
of other nets' copper near its pads (F.Cu tracks and pads, and vias, closer than 0.25 mm edge to edge, own nets
excepted), plus W mm-to-target (W: 1 for the parts on a cable net, 2 for the re-placed fuses, else 0.1).
Each spot found is an obstacle for the parts after it. Coordinates are KiCad's (board mm + 50), as in the briefs.
"""
import json
import math
import os
import sys

import pcbnew as p

HERE = os.path.dirname(os.path.abspath(__file__))
V1 = os.path.dirname(os.path.dirname(HERE))
FPLIB = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
OPTS = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
BOARD = ARGS[0]
OUT = ARGS[1] if len(ARGS) > 1 else None
mm, MM = p.ToMM, p.FromMM
GRID = 0.25
REMOVED = {"D720", "D2102", "D2103"}
PLANE = {"GND", "3V3", "3V3_PERIPH"}
NORIP = {l.split("#")[0].strip() for l in open(os.path.join(V1, "Scripts", "ripold_norip.txt"))
         if l.split("#")[0].strip()}
OPPS = {"MOTOR_BUS", "MOTOR_BUS_IN", "PACK_PROT", "SAFETY_24V", "CHAIN_K", "SW_24V", "BRAKE_PWR", "K_BUF"}

# ref: (fpid, search box x0, y0, x1, y1, target x, y, rotations, courtyard gap). Order matters: the moved
# neighbours of J701 first, so the opto's box is free.
PLAN = [
    # ESTOP_SENSE opto by J701-5 (brief: x 112.5..125.5, y 191.5..198.0 once D725, R701, R702 move)
    ("U723", "Package_DIP:SMDIP-4_W9.53mm", (110.0, 189.0, 130.0, 199.0), (119.0, 194.8), (0, 90, 180, 270), 0.25),
    ("C742", "Capacitor_SMD:C_0603_1608Metric", (124.0, 194.0, 133.0, 199.0), (128.0, 197.0), (0, 180), 0.25),
    ("D726", "Diode_SMD:D_SOD-323", (108.0, 184.0, 134.0, 199.0), (124.0, 192.0), (0, 90, 180, 270), 0.25),
    ("R713", "Resistor_SMD:R_0603_1608Metric", (108.0, 184.0, 134.0, 199.0), (130.78, 196.53), (0, 90, 180, 270), 0.25),
    # Start opto on the bottom edge (brief: x 51.5..64.5, y 191.5..198.0, free today)
    ("U724", "Package_DIP:SMDIP-4_W9.53mm", (51.0, 190.0, 66.0, 199.0), (58.0, 194.8), (0, 90, 180, 270), 0.25),
    ("D727", "Diode_SMD:D_SOD-323", (50.5, 184.0, 72.0, 199.0), (64.0, 192.0), (0, 90, 180, 270), 0.25),
    ("R701", "Resistor_SMD:R_0603_1608Metric", (50.5, 184.0, 72.0, 199.0), (64.0, 190.0), (0, 90, 180, 270), 0.25),
    ("R702", "Resistor_SMD:R_0603_1608Metric", (50.5, 184.0, 72.0, 199.0), (60.0, 190.0), (0, 90, 180, 270), 0.25),
    ("C743", "Capacitor_SMD:C_0603_1608Metric", (120.0, 192.0, 133.0, 199.0), (127.5, 195.0), (0, 180), 0.25),
    # D725 (D_RS, REMOTE_START -> START_RAW) out of U723's way
    ("D725", "Diode_SMD:D_SOD-323", (100.0, 180.0, 140.0, 199.0), (119.5, 190.0), (0, 90, 180, 270), 0.25),
    # Start sense opto by J402 (brief: x 244.5..259.5, y 184.5..194.5)
    ("U402", "Package_DIP:SMDIP-4_W9.53mm", (243.5, 183.5, 260.5, 199.0), (251.0, 190.8), (0, 90, 180, 270), 0.25),
    ("C406", "Capacitor_SMD:C_0603_1608Metric", (236.0, 184.0, 262.0, 199.0), (244.0, 193.0), (0, 90, 180, 270), 0.25),
    ("D404", "Diode_SMD:D_SOD-323", (236.0, 180.0, 264.0, 199.0), (252.0, 185.0), (0, 90, 180, 270), 0.25),
    ("R410", "Resistor_SMD:R_0603_1608Metric", (236.0, 180.0, 264.0, 199.0), (252.0, 183.0), (0, 90, 180, 270), 0.25),
    # bumper 1 by J2102 (brief: x 304.5..314.5, y 181.0..196.0)
    ("U2110", "Package_DIP:SMDIP-4_W9.53mm", (303.5, 180.0, 315.5, 197.0), (309.5, 188.5), (0, 90, 180, 270), 0.25),
    ("C2125", "Capacitor_SMD:C_0603_1608Metric", (300.0, 190.0, 316.0, 199.0), (309.5, 197.0), (0, 180), 0.25),
    ("D2132", "Diode_SMD:D_SOD-323", (298.0, 178.0, 318.0, 199.0), (314.0, 185.0), (0, 90, 180, 270), 0.25),
    # bumper 2 by J2103 (brief: x 329.5..344.5, y 197.0..207.0)
    ("U2111", "Package_DIP:SMDIP-4_W9.53mm", (327.5, 196.0, 346.0, 208.5), (336.0, 202.0), (0, 90, 180, 270), 0.25),
    ("C2126", "Capacitor_SMD:C_0603_1608Metric", (314.0, 190.0, 346.0, 199.0), (323.0, 197.0), (0, 180), 0.25),
    ("D2133", "Diode_SMD:D_SOD-323", (314.0, 190.0, 348.0, 208.5), (330.0, 199.0), (0, 90, 180, 270), 0.25),
    # the charger jumpers (MainBoardChargerSW report, section 4)
    ("JP701", "Jumper:SolderJumper-2_P1.3mm_Bridged_Pad1.0x1.5mm", (144.0, 124.0, 156.0, 137.0), (149.97, 131.50),
     (0, 90, 180, 270), 0.25),
    ("JP702", "Jumper:SolderJumper-3_P1.3mm_Bridged12_Pad1.0x1.5mm", (110.0, 115.0, 124.0, 127.0), (116.75, 121.34),
     (0, 90, 180, 270), 0.25),
    ("JP801", "Jumper:SolderJumper-3_P1.3mm_Open_Pad1.0x1.5mm", (209.0, 100.0, 222.0, 111.0), (215.78, 105.53),
     (0, 90, 180, 270), 0.50),
    # the new fuse footprints (brief), each in or near its own spot
    ("F102", "Fuse:Fuse_2512_6332Metric", (137.0, 191.0, 149.0, 198.0), (143.00, 195.25), (0, 180), 0.25),
    ("F103", "RobotBoardV1:Fuse_BelFuse_0679L_2410_6125Metric", (55.0, 131.0, 70.0, 141.0), (62.25, 136.0),
     (0, 90, 180, 270), 0.25),
    ("F1101", "Fuse:Fuse_2920_7451Metric", (200.0, 160.0, 226.0, 177.0), (221.75, 162.25), (0, 90, 180, 270), 0.25),
    # R772 at the MOTOR_BUS_IN copper by J102-1 (the end nearer U720)
    ("R772", "Resistor_SMD:R_0603_1608Metric", (94.0, 192.0, 106.0, 199.0), (100.0, 197.2), (0, 90, 180, 270), 0.25),
]
MOVE = {r for r, *_ in PLAN}
# how much a mm from the target counts against a piece of copper to rip: the parts on a cable net (24 V on a
# miswire: keep it short, brief) and the re-placed fuses (keep their power copper short) weigh distance more
W = {r: 1.0 for r in ("U723", "C742", "U724", "C743", "U402", "C406", "U2110", "C2125", "U2111", "C2126")}
W.update({"F102": 2.0, "F103": 2.0, "F1101": 2.0, "R772": 0.5})
# MainBoardMerge5 first try: U723's best scored spot sat on CHG_INH_RAW and CON_AUX_RAW (274 items to rip and route
# again), U402's on N_RELAY_EN, F1101's on ESTOP_SENSE and NFF_S; a few mm more beats ripping a long route
W.update({"U723": 0.2, "U402": 0.5, "F1101": 0.3})
# --redo=REF:x0,y0,x1,y1:tx,ty (MainBoardMerge5, after routing): look again for one part on the board as it is now,
# every other part where it stands (an obstacle), in a new box and toward a new target
if "redo" in OPTS:
    _r, _b, _t, *_w = OPTS["redo"].split(":")
    if _w:
        W[_r] = float(_w[0])             # an optional 4th field: the mm-to-target weight
    PLAN = [(r, f, tuple(float(v) for v in _b.split(",")), tuple(float(v) for v in _t.split(",")), ro,
             float(_w[1]) if len(_w) > 1 else g)          # an optional 5th: the courtyard gap
            for r, f, b, t, ro, g in PLAN if r == _r]
    MOVE = {_r}
# the nets each part's pads will carry (MainBoardMerge5 netlist), so its own nets' copper isn't counted against it
OWN = {
    "U723": {"ES_LED_A", "ESTOP_SNS_RAW", "GND", "ESTOP_SENSE"}, "C742": {"ESTOP_SNS_RAW", "GND"},
    "D726": {"ES_LED_A", "ES_LED_D"}, "R713": {"3V3_PERIPH", "ES_LED_D"},
    "U724": {"ST_LED_A", "START_SUP", "START_RAW", "3V3"}, "D727": {"ST_LED_A", "ST_LED_D"},
    "R701": {"3V3", "ST_LED_D"}, "R702": {"START_RAW", "GND"}, "C743": {"START_SUP", "GND"},
    "D725": {"RS_D", "START_RAW"},
    "U402": {"SS_LED_A", "START_SUP2", "START_RAW2", "3V3"}, "C406": {"START_SUP2", "GND"},
    "D404": {"SS_LED_A", "SS_LED_D"}, "R410": {"3V3", "SS_LED_D"},
    "U2110": {"BMP1_LED_A", "BUMP1_IN", "GND", "N_BUMP1"}, "C2125": {"BUMP1_IN", "GND"},
    "D2132": {"BMP1_LED_A", "BMP1_LED_D"},
    "U2111": {"BMP2_LED_A", "BUMP2_IN", "GND", "N_BUMP2"}, "C2126": {"BUMP2_IN", "GND"},
    "D2133": {"BMP2_LED_A", "BMP2_LED_D"},
    "JP701": {"K1_Q3", "K1_Q4"}, "JP702": {"3V3", "START_CHG_SEL", "CHG_OK_BUF"},
    "JP801": {"CHARGER_PRESENT", "GND", "CHG_OVR_N"},
    "F102": {"PACK_PROT", "SAFETY_24V"}, "F103": {"MOTOR_BUS_IN", "MOTOR_BUS"}, "F1101": {"PACK_PROT", "TRK_FUSED"},
    "R772": {"MOTOR_BUS_IN", "RDY_MB"},
}


def short(n):
    return n.split("/")[-1]


# each new part's pad nets, from the merged netlist (a pad's own net isn't in its way; the part's other nets are)
sys.path.insert(0, os.path.join(V1, "Scripts"))
import sexpr  # noqa: E402
_root = sexpr.parse(open(os.path.join(V1, "Exports", "RobotBoardV1-MainBoardMerge5-2026-12-31.net")).read())[0]
PADNET = {}
for _n in sexpr.findall(sexpr.find(_root, "nets"), "net"):
    for _nd in sexpr.findall(_n, "node"):
        PADNET[(sexpr.find(_nd, "ref")[1], sexpr.find(_nd, "pin")[1])] = short(sexpr.find(_n, "name")[1])


def load_fp(fpid):
    lib, name = fpid.split(":")
    d = os.path.join(FPLIB, lib + ".pretty")
    if not os.path.isdir(d):
        d = os.path.join(V1, lib + ".pretty")
    fp = p.PCB_IO_KICAD_SEXPR().FootprintLoad(d, name)
    if fp is None:
        raise SystemExit("footprint not found: " + fpid)
    return fp


def court(fp):
    c = fp.GetCourtyard(p.F_CrtYd)
    bb = c.BBox() if c.OutlineCount() else fp.GetBoundingBox(False)
    return (mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom()))


def rgap(a, c):
    dx = max(c[0] - a[2], a[0] - c[2], 0)
    dy = max(c[1] - a[3], a[1] - c[3], 0)
    return math.hypot(dx, dy) if dx > 0 and dy > 0 else max(dx, dy) if (dx or dy) else -1.0


def inside(x, y, c):
    return c[0] <= x <= c[2] and c[1] <= y <= c[3]


def pt_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def seg_rect(ax, ay, bx, by, r):
    """Distance from segment ab to rectangle r (0 if they touch)."""
    x0, y0, x1, y1 = r
    if (x0 <= ax <= x1 and y0 <= ay <= y1) or (x0 <= bx <= x1 and y0 <= by <= y1):
        return 0.0
    # crossing an edge
    def cross(p1, p2, p3, p4):
        def s(a, b, c):
            return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        return s(p1, p2, p3) * s(p1, p2, p4) < 0 and s(p3, p4, p1) * s(p3, p4, p2) < 0
    cs = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        if cross((ax, ay), (bx, by), cs[i], cs[(i + 1) % 4]):
            return 0.0
    d = min(pt_seg(cx, cy, ax, ay, bx, by) for cx, cy in cs)
    dx = max(x0 - ax, 0, ax - x1); dy = max(y0 - ay, 0, ay - y1)
    d = min(d, math.hypot(dx, dy))
    dx = max(x0 - bx, 0, bx - x1); dy = max(y0 - by, 0, by - y1)
    return min(d, math.hypot(dx, dy))


b = p.LoadBoard(BOARD)
fps = {f.GetReference(): f for f in b.GetFootprints()}
ebb = b.GetBoardEdgesBoundingBox()
EDGE = (mm(ebb.GetX()) + 1.0, mm(ebb.GetY()) + 1.0, mm(ebb.GetRight()) - 1.0, mm(ebb.GetBottom()) - 1.0)
# obstacles: courtyards of every part that stays where it is
obst = {r: court(f) for r, f in fps.items() if r not in REMOVED and r not in MOVE}
# copper: F.Cu tracks, all vias, F.Cu / THT pads of the parts that stay
tracks, vias, pads = [], [], []
for t in b.GetTracks():
    n = short(t.GetNetname())
    if t.Type() == p.PCB_VIA_T:
        q = t.GetPosition()
        vias.append((mm(q.x), mm(q.y), mm(t.GetWidth(p.F_Cu)) / 2, n))
    elif t.GetLayer() == p.F_Cu:
        s, e = t.GetStart(), t.GetEnd()
        tracks.append((mm(s.x), mm(s.y), mm(e.x), mm(e.y), mm(t.GetWidth()) / 2, n))
for r, f in fps.items():
    if r in REMOVED or r in MOVE:
        continue
    for pd in f.Pads():
        if pd.IsOnLayer(p.F_Cu):
            bb = pd.GetBoundingBox()
            pads.append(((mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom())),
                         short(pd.GetNetname()), "%s.%s" % (r, pd.GetNumber())))


def nonrip(n, w):
    return n in PLANE or n in NORIP or n in OPPS or w > 0.20 + 1e-6


def place(fp, x, y, rot):
    fp.SetOrientationDegrees(rot)
    fp.SetPosition(p.VECTOR2I(MM(x), MM(y)))


result = {}
placed_pads = []         # pads of the parts placed so far: (rect, ref)
for ref, fpid, box, tgt, rots, cgap in PLAN:
    fp = load_fp(fpid)
    best = None
    x0, y0, x1, y1 = box
    nx, ny = int((x1 - x0) / GRID) + 1, int((y1 - y0) / GRID) + 1
    oldc = court(fps[ref]) if ref in fps else None   # its own old copper (taken out by the update) isn't in the way
    M_ = 12.0                                   # the largest part's reach from its origin, and then some
    near_t = [t for t in tracks if max(t[0], t[2]) >= x0 - M_ and min(t[0], t[2]) <= x1 + M_ and
              max(t[1], t[3]) >= y0 - M_ and min(t[1], t[3]) <= y1 + M_]
    near_v = [v for v in vias if x0 - M_ <= v[0] <= x1 + M_ and y0 - M_ <= v[1] <= y1 + M_]
    near_p = [q for q in pads if q[0][2] >= x0 - M_ and q[0][0] <= x1 + M_ and q[0][3] >= y0 - M_ and
              q[0][1] <= y1 + M_]
    near_o = [o for o in obst.values() if o[2] >= x0 - M_ and o[0] <= x1 + M_ and o[3] >= y0 - M_ and
              o[1] <= y1 + M_]
    for rot in rots:
        place(fp, 0, 0, rot)
        c0 = court(fp)
        prs, pnet = [], []
        for pd in fp.Pads():
            bb = pd.GetBoundingBox()
            prs.append((mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom())))
            pnet.append(PADNET.get((ref, pd.GetNumber()), ""))
        for i in range(nx):
            for j in range(ny):
                x, y = x0 + i * GRID, y0 + j * GRID
                c = (c0[0] + x, c0[1] + y, c0[2] + x, c0[3] + y)
                if c[0] < EDGE[0] or c[1] < EDGE[1] or c[2] > EDGE[2] or c[3] > EDGE[3]:
                    continue
                if any(rgap(c, o) < cgap for o in near_o):
                    continue
                pr = [(a + x, b_ + y, cc + x, d + y) for a, b_, cc, d in prs]
                hits, bad = set(), set()
                lo = (c[0] - 3, c[1] - 3, c[2] + 3, c[3] + 3)
                for t in near_t:
                    if max(t[0], t[2]) < lo[0] or min(t[0], t[2]) > lo[2] or max(t[1], t[3]) < lo[1] or \
                            min(t[1], t[3]) > lo[3] or (t[5] in OWN[ref] and oldc and
                                                         (inside(t[0], t[1], oldc) or inside(t[2], t[3], oldc))):
                        continue
                    if any(seg_rect(t[0], t[1], t[2], t[3], q) - t[4] < 0.25 for q, pn in zip(pr, pnet)
                           if pn != t[5]):
                        hits.add(("trk", t[5], round(t[4] * 2, 2)))
                        if nonrip(t[5], t[4] * 2):
                            bad.add(t[5])
                for v in near_v:
                    if not (lo[0] <= v[0] <= lo[2] and lo[1] <= v[1] <= lo[3]):
                        continue
                    if any(seg_rect(v[0], v[1], v[0], v[1], q) - v[2] < 0.25 for q, pn in zip(pr, pnet)
                           if pn != v[3]):
                        hits.add(("via", v[3], round(v[2] * 2, 2)))
                        if nonrip(v[3], 0.0) or v[2] * 2 > 0.50 + 1e-6:
                            bad.add(v[3])
                for q2, n, nm in near_p:
                    if q2[2] < lo[0] or q2[0] > lo[2] or q2[3] < lo[1] or q2[1] > lo[3]:
                        continue
                    if any(rgap(q, q2) < 0.25 for q in pr):
                        hits.add(("pad", nm, n))
                        bad.add(nm)
                for q2, nm in placed_pads:
                    if any(rgap(q, q2) < 0.25 for q in pr):
                        bad.add(nm)
                d = math.hypot(x - tgt[0], y - tgt[1])
                key = (len(bad), round(len(hits) + W.get(ref, 0.1) * d, 2), round(d, 2))
                if best is None or key < best[0]:
                    best = (key, x, y, rot, c, sorted(hits), sorted(bad), pr)
    if best is None:
        print("%-6s NO SPOT in %s" % (ref, box))
        continue
    key, x, y, rot, c, hits, bad, pr = best
    obst[ref] = c
    placed_pads += [(q, ref) for q in pr]
    old = fps.get(ref)
    oldtxt = ""
    if old is not None:
        q = old.GetPosition()
        oldtxt = " (was at (%.2f, %.2f) rot %.0f, %.1f mm away)" % (mm(q.x), mm(q.y), old.GetOrientationDegrees(),
                                                                    math.hypot(mm(q.x) - x, mm(q.y) - y))
    print("%-6s at (%.2f, %.2f) rot %3d%s, %.1f mm from its target; courtyard (%.2f, %.2f)-(%.2f, %.2f)" % (
        ref, x, y, rot, oldtxt, key[2], *c))
    print("       copper in the way: %d (%s); may not rip: %s" % (
        len(hits), ", ".join("%s %s %s" % h for h in hits) or "none", ", ".join(bad) or "none"))
    result[ref] = dict(fpid=fpid, x=x, y=y, rot=rot, hits=[list(h) for h in hits], bad=bad)
if OUT:
    json.dump(result, open(OUT, "w"), indent=1)
    print("wrote", OUT)
