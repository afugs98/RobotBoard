#!/usr/bin/env python3
"""Self-test for RAILGAP (rail_rule.py, check_routing, route_board's band) and PROTECTED (protected_copper.py),
MainBoardMerge5 step 4 job 0 (CheckStep4Plan MUSTs 2-5). KiCad's bundled Python, from Hardware/V1:

    test_railgap.py <board with filled zones> <scratch dir> [--norouter]

Nothing is saved to the board; test copies go in <scratch dir>. --norouter skips part B (a route_board model build,
about 70 s and 1.5 GB). Exit 1 if any case goes the wrong way.

A, the check (rail_rule.spots and the count gate), test copper added in memory:
  1 the board as it is: every spot is in railgap_baseline.tsv and there are no more (the gate passes)
  2 a 3V3_PERIPH track 0.20 mm (edge) beside K_BUF's F.Cu run: a new spot, the gate fails
  3 control: the same at 0.35 mm: no new spot
  4 a MOD_VIN via (pack voltage) 0.25 mm from K_BUF's B.Cu run: fails; 5 control at 0.40 mm: passes
  6 stuck low: a GND track 0.20 mm beside K1_Q4's B.Cu run: a new spot; 7 control at 0.35 mm
  8 inner layers: a 3V3_PERIPH track on In1.Cu 0.20 mm from a K_BUF via's In1 pad: a new In1.Cu spot
  9 the waiver: U717.4 (K_BUF) against U717.5 (3V3), adjacent pins, is waived; 10 against U717.1 set to 3V3 (not
    adjacent) it isn't; 11 a K_BUF point 0.6 mm off U717.4 (past WAIVE_R) isn't
 12 the count gate: one baseline spot gone passes; one gone and one new (same count) fails
 13 K1_HOLD (K1's high side) against a logic rail isn't a spot; against PACK_PROT it is (RAILS_PP)
B, the router (route_board's model on the board, no routing): _rg_block round test tracks added with rail_add
 14 a 3V3_PERIPH track: closed to a K_BUF centre line at a 0.20 mm gap, open at 0.45 mm
 15 a K_BUF track: closed to a 3V3_PERIPH (0.2 mm) centre line at 0.20 mm, open at 0.45 mm; closed to a MOTOR_BUS
    (Power, 1.0 mm) centre line at 0.20 mm, open at 0.50 mm
 16 a K1_Q4 track: closed to GND at 0.20 mm; a signal net (N_SPI3_MISO) is held by WIDEGAP S's chain bit, not the stuck-low band
 17 --norailgap (RAILGAP off): the maps are empty, nothing is closed
C, PROTECTED: 18 the board passes; 19 a MOTOR_BUS segment 0.01 mm wider fails; 20 a TRK_FUSED via moved fails;
 21 control: another net's segment changed passes
D, the lists: 22 every supply net in the schematic's netlist (a power_in or power_out pin, or a pad of an F part) and
 every Power-class and Field24 net on the board is in RAILS, LOW_RAILS or EXEMPT; 23 every listed name is a net on
 the board, and no net is on two sides; 24 rail_rule's POWER_CLASS and FIELD24 match the board's net classes
E, WIDEGAP (job 0d.3, CheckJob0c0d MUST 2 and the lead's heartbeat and class G calls): 45 the board passes;
 46 a CON_DLY track beside K1_COIL_LO: an S spot at 0.20 mm, none at 0.35 mm; 47 OPT_B and GND give none;
 48 K1_Q2 beside K1_COIL_LO is a spot, K1_Q3/K1_Q4 (one node through JP701) isn't; 49 the data-line list;
 50 the router's S, D and G bits; 51 START_GATE beside WDT_OK is a G spot, TMR_HI isn't; 52 pushpull_nets.txt
 equals the netlist's push-pull outputs; 53 STR_OK and K1_ALLOW are held from CON_DLY, WDT_OK not from itself or GND
F, job 0d.3b (the single-short screen of fb4ab96): 54 LINKS is exactly the netlist's fitted links, and every list is
 closed over them (START_CHG_SEL a rail, STR_IN an N net); 55 START_CHG_SEL beside START_GATE is a RAILGAP spot;
 56 the exact gap: a PACK_PROT via 0.2998 mm from K1_HOLD, between two sample points, is a spot (and KiCad's own
 collide agrees), and the same with the exact pass taken out isn't (mutant); 57-63 each new class, planted at
 0.20 mm (a spot), 0.35 mm (none), an exempt or excluded neighbor (none), and with the class taken out (mutant: none):
 57 A (H7_HB, CANL beside K1A_H7), 58 P (CMP_ON beside K1_COIL_HI; CHAIN_K and PACK_PROT not P), 59 Q (GND beside
 QST_G; STOP_RET not), 60 T (BUS_GOOD_BRK and 3V3_MOTOR beside START_DB; 3V3 not), 61 R (GND beside WDT_RC, 3V3 beside
 STR_RC; 3V3 beside WDT_RC and WDT_CX beside WDT_RC not), 62 N (K_BUF beside H7_NRST; TMR_HI not), 63 G (BUS_GOOD_BRK
 beside START_PULSE); 64 the router's bits hold each new class both ways
"""
import math
import os
import re
import shutil
import subprocess
import sys

import pcbnew as p

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rail_rule as RG  # noqa: E402
import protected_copper as PC  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith("--")]
BOARD, SCR = os.path.abspath(args[0]), os.path.abspath(args[1])
NOROUTER = "--norouter" in sys.argv
os.makedirs(SCR, exist_ok=True)
KCLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
bad = []


RAN = []


def case(n, text, want_fail, failed, got=""):
    RAN.append(n)
    ok = failed == want_fail
    print("%-4s %2d %s: %s, expected %s%s" % ("ok" if ok else "BAD", n, text, "fails" if failed else "passes",
                                             "fail" if want_fail else "pass", (" (" + got + ")") if got else ""))
    if not ok:
        bad.append(n)


def sh(n):
    return n.split("/")[-1]


b = p.LoadBoard(BOARD)
nets = {sh(ni.GetNetname()): ni for ni in b.GetNetsByNetcode().values()}
fps = {f.GetReference(): f for f in b.GetFootprints()}
base = RG.read_tsv(RG.BASELINE)


def seg_of(net, layer):
    ts = [t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and sh(t.GetNetname()) == net and t.GetLayer() == layer]
    return max(ts, key=lambda t: t.GetLength())


def add_track(net, layer, x0, y0, x1, y1, w):
    t = p.PCB_TRACK(b)
    t.SetStart(p.VECTOR2I(p.FromMM(x0), p.FromMM(y0)))
    t.SetEnd(p.VECTOR2I(p.FromMM(x1), p.FromMM(y1)))
    t.SetWidth(p.FromMM(w))
    t.SetLayer(layer)
    t.SetNet(nets[net])
    b.Add(t)
    return t


def add_via(net, x, y, d, drill):
    v = p.PCB_VIA(b)
    v.SetPosition(p.VECTOR2I(p.FromMM(x), p.FromMM(y)))
    v.SetWidth(p.FromMM(d))
    v.SetDrill(p.FromMM(drill))
    v.SetLayerPair(p.F_Cu, p.B_Cu)
    v.SetNet(nets[net])
    b.Add(v)
    return v


def beside(t, gap, w_new, length=2.0):
    """A segment parallel to track t at its middle, edge gap `gap`, for a new track of width w_new."""
    s, e = t.GetStart(), t.GetEnd()
    x0, y0, x1, y1 = p.ToMM(s.x), p.ToMM(s.y), p.ToMM(e.x), p.ToMM(e.y)
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    nx, ny = -uy, ux
    off = p.ToMM(t.GetWidth()) / 2 + gap + w_new / 2
    mx, my = (x0 + x1) / 2 + nx * off, (y0 + y1) / 2 + ny * off
    return (mx - ux * length / 2, my - uy * length / 2, mx + ux * length / 2, my + uy * length / 2), (mx, my), (nx, ny)


def new_spots(pair, xy, r=3.0):
    sp, _ = RG.spots(b)
    new, _n = RG.gate(sp, base)
    hit = [s for s in new if (s["safe"], s["rail"]) == pair[:2] and (len(pair) < 3 or s["layer"] == pair[2])
           and math.hypot(s["x"] - xy[0], s["y"] - xy[1]) < r]
    return hit, new, sp


# ---------------- A
sp0, w0 = RG.spots(b)
new0, n0 = RG.gate(sp0, base)
new0, n0 = RG.gate(sp0 + w0, base)
case(1, "the board against railgap_baseline.tsv", False, bool(new0) or n0 is None or len(sp0) + len(w0) > n0,
     "%d spots + %d waived, baseline %s, new or worse %d" % (len(sp0), len(w0), n0, len(new0)))

kf = seg_of("K_BUF", p.F_Cu)
for n, gap, want in ((2, 0.20, True), (3, 0.35, False)):
    (ax, ay, bx, by), mid, _ = beside(kf, gap, 0.2)
    t = add_track("3V3_PERIPH", p.F_Cu, ax, ay, bx, by, 0.2)
    h, new, _ = new_spots(("K_BUF", "3V3_PERIPH", "F.Cu"), mid)
    case(n, "3V3_PERIPH track %.2f mm beside K_BUF (F.Cu)" % gap, want, bool(h),
         RG.fmt(h[0]) if h else "%d new elsewhere" % len(new))
    b.Remove(t)

kb = seg_of("K_BUF", p.B_Cu)
for n, gap, want in ((4, 0.25, True), (5, 0.40, False)):
    _, mid, (nx, ny) = beside(kb, gap, 0.6)
    v = add_via("MOD_VIN", mid[0], mid[1], 0.6, 0.3)
    h, new, _ = new_spots(("K_BUF", "MOD_VIN"), mid)
    case(n, "MOD_VIN via %.2f mm from K_BUF (B.Cu)" % gap, want, bool(h), RG.fmt(h[0]) if h else "")
    b.Remove(v)

q4 = seg_of("K1_Q4", p.B_Cu)
for n, gap, want in ((6, 0.20, True), (7, 0.35, False)):
    (ax, ay, bx, by), mid, _ = beside(q4, gap, 0.2, 1.5)
    t = add_track("GND", p.B_Cu, ax, ay, bx, by, 0.2)
    h, new, _ = new_spots(("K1_Q4", "GND", "B.Cu"), mid)
    case(n, "GND track %.2f mm beside K1_Q4 (B.Cu)" % gap, want, bool(h), RG.fmt(h[0]) if h else "")
    b.Remove(t)

kv = [t for t in b.GetTracks() if t.Type() == p.PCB_VIA_T and sh(t.GetNetname()) == "K_BUF"]
kv = [v for v in kv if v.FlashLayer(p.In1_Cu)]
if kv:
    v = kv[0]
    x, y, r_ = p.ToMM(v.GetPosition().x), p.ToMM(v.GetPosition().y), p.ToMM(v.GetWidth(p.In1_Cu)) / 2
    t = add_track("3V3_PERIPH", p.In1_Cu, x - 1.0, y + r_ + 0.2 + 0.1, x + 1.0, y + r_ + 0.2 + 0.1, 0.2)
    h, new, _ = new_spots(("K_BUF", "3V3_PERIPH", "In1.Cu"), (x, y))
    case(8, "3V3_PERIPH track on In1.Cu 0.20 mm from K_BUF's via at (%.2f, %.2f)" % (x, y), True, bool(h),
         RG.fmt(h[0]) if h else "")
    b.Remove(t)
else:
    case(8, "a K_BUF via flashed on In1.Cu", True, False, "none found")

# the waiver (job 0b, CheckStep4V2 MUST 3): U601 (VSSOP-8, pads 0.15 mm apart) has one; U717 (SOT-23-6, 0.35 mm) none
WP = RG.waiver_pairs(b)
u601 = {pd.GetNumber(): pd for pd in fps["U601"].Pads()}


def c(pd):
    return p.ToMM(pd.GetPosition().x), p.ToMM(pd.GetPosition().y)


p2, p3 = c(u601["2"]), c(u601["3"])
top3 = p.ToMM(u601["3"].GetBoundingBox().GetTop())          # pad 3's edge toward pad 2 (the row runs along +y)
w9 = RG._waive_at(WP, p.F_Cu, "WDT_B", "3V3", (p2[0], top3 - 0.16), (p3[0], top3), 0.16)
case(9, "U601.2 WDT_B against U601.3 3V3 (adjacent, 0.16 mm, pads 0.15 apart) waived", False, not w9, str(w9))
p8 = c(u601["8"])                                          # 3V3 too, across the body: not adjacent to pin 2
w10 = RG._waive_at(WP, p.F_Cu, "WDT_B", "3V3", (p2[0] + 0.625, p2[1]), (p8[0] - 0.625, p8[1]), 0.2)
w10b = any(r == "U601" and {a_, c_} == {"2", "8"} for r, _, _, _, _, _, a_, c_ in WP.get(p.F_Cu, []))
case(10, "no waiver for U601.2 (WDT_B) against U601.8 (3V3, not adjacent)", True, not w10 and not w10b,
     "%s %s" % (w10, w10b))
w11 = RG._waive_at(WP, p.F_Cu, "WDT_B", "3V3", (p2[0] - 0.6 - 0.625, p2[1]), (p3[0], top3), 0.16)
case(11, "a WDT_B point 0.6 mm past U601.2's outer end against U601.3", True, not w11, str(w11))
w27 = [x for x in WP.get(p.F_Cu, []) if x[0] == "U717"]
case(27, "U717 (pads 0.35 mm apart, over GAP) has no waiver", False, bool(w27), str([x[3] for x in w27]))
ws0 = RG.spots(b)[1]
allbase = sp0 + ws0


def new_near(xy, r=0.8, waived=None):
    sp, ws = RG.spots(b)
    new, _ = RG.gate(sp + ws, allbase)
    return [s_ for s_ in new if (s_["safe"], s_["rail"]) == ("WDT_B", "3V3") and (waived is None or s_["waived"] == waived)
            and s_["box"][0] - r <= xy[0] <= s_["box"][2] + r and s_["box"][1] - r <= xy[1] <= s_["box"][3] + r]


t = add_track("WDT_B", p.F_Cu, p2[0] - 0.3, top3 - 0.10 - 0.075, p2[0] + 0.3, top3 - 0.10 - 0.075, 0.15)
h28 = new_near((p2[0], top3))
case(28, "a WDT_B run hugging U601.3 at 0.10 mm (under the pads' 0.15 mm) is a spot", True,
     any(not x["waived"] for x in h28), "; ".join(RG.fmt(x) for x in h28))
b.Remove(t)
t = add_track("WDT_B", p.F_Cu, p2[0] - 0.3, top3 - 0.16 - 0.075, p2[0] + 0.3, top3 - 0.16 - 0.075, 0.15)
h28b = new_near((p2[0], top3))
case(28, "control: the same at 0.16 mm is waived, not a spot", False, any(not x["waived"] for x in h28b),
     "; ".join(RG.fmt(x) for x in h28b))
b.Remove(t)
t1 = add_track("WDT_B", p.F_Cu, p2[0], p2[1], p2[0] - 1.5, p2[1], 0.15)
t2 = add_track("3V3", p.F_Cu, p3[0], top3 + 0.05, p3[0] - 1.5, top3 + 0.05, 0.15)
gap29 = (top3 + 0.05 - 0.075) - (p2[1] + 0.075)
h29 = new_near((p2[0] - 1.8, p2[1]), r=0.5, waived=False)
case(29, "parallel WDT_B and 3V3 runs from U601.2/3, %.3f mm apart: the part past the waiver zone is a spot" % gap29,
     True, any(x["box"][0] < p2[0] - 0.625 - RG.WAIVE_R for x in h29), "; ".join(RG.fmt(x) for x in h29))
b.Remove(t1)
b.Remove(t2)
# JP801: its pads are 0.30 mm apart (not under GAP), so CHARGER_PRESENT/GND hits at 0.195 mm beside JP801.1 are spots.
# Job 0d.3b cleared the board's own (JP801.2's GND via moved), so a GND track is planted 0.195 mm over JP801.1.
jp1 = b.FindFootprintByReference("JP801").FindPadByNumber("1")
q1, s1 = jp1.GetPosition(), jp1.GetSize()
x30, top30 = p.ToMM(q1.x), p.ToMM(q1.y) - p.ToMM(max(s1.x, s1.y)) / 2
t = add_track("GND", p.F_Cu, x30 - 0.35, top30 - 0.195 - 0.075, x30 + 0.05, top30 - 0.195 - 0.075, 0.15)
sp30, ws30 = RG.spots(b)
jp = [s_ for s_ in RG.gate(sp30 + ws30, allbase)[0] if (s_["safe"], s_["rail"]) == ("CHARGER_PRESENT", "GND")
      and any(r_.startswith("JP801") for r_ in s_["refs"])]
case(30, "a GND track 0.195 mm over JP801.1 (CHARGER_PRESENT) is a counted spot, not waived", True,
     bool(jp) and not any(s_["waived"] for s_ in jp) and min(s_["gap"] for s_ in jp) < 0.2,
     "; ".join(RG.fmt(x) for x in jp))
b.Remove(t)

g_a, _ = RG.gate(sp0[1:], allbase)
moved = dict(sp0[0])
moved["box"] = (moved["box"][0] + 20, moved["box"][1] + 20, moved["box"][2] + 20, moved["box"][3] + 20)
g_b, _ = RG.gate([moved] + sp0[1:], allbase)
case(12, "count gate: one spot gone passes; one gone and one new fails", True, not g_a and len(g_b) == 1,
     "gone: new %d; swapped: new %d" % (len(g_a), len(g_b)))

# the count gate on matched spots (job 0b, CheckStep4V2 MUST 4)
def tweak(**kw):
    t_ = dict(sp0[0])
    t_.update(kw)
    t_.pop("why", None)
    g_, _ = RG.gate([t_] + sp0[1:] + w0, allbase)
    return [x.get("why", "") for x in g_]


b0 = sp0[0]["box"]
r33 = tweak(gap=sp0[0]["gap"] - 0.006), tweak(gap=sp0[0]["gap"] - 0.004)
case(33, "count gate: a matched spot 0.006 mm closer fails; 0.004 mm passes", True, len(r33[0]) == 1 and not r33[1],
     str(r33))
r34 = tweak(n=sp0[0]["n"] + 1), tweak(n=sp0[0]["n"])
case(34, "count gate: a matched spot with one more hit fails; the same count passes", True,
     len(r34[0]) == 1 and not r34[1], str(r34))
r35 = tweak(box=(b0[0], b0[1], b0[2] + 1.2, b0[3])), tweak(box=(b0[0] - 0.8, b0[1], b0[2], b0[3]))
case(35, "count gate: a matched spot's box 1.2 mm longer fails; 0.8 mm passes", True,
     len(r35[0]) == 1 and not r35[1], str(r35))
ww = dict(w0[0])
ww.pop("why", None)
ww["gap"] -= 0.02
g36, _ = RG.gate(sp0 + [ww] + w0[1:], allbase)
case(36, "count gate: a waived spot 0.02 mm closer fails", True, len(g36) == 1, "; ".join(RG.fmt(x) for x in g36))
ww = dict(w0[0])
ww.pop("why", None)
ww["waived"] = False
g37, _ = RG.gate(sp0 + [ww] + w0[1:], allbase)
case(37, "count gate: a waived spot that loses its waiver fails (new, or worse than a nearby spot)", True, len(g37) == 1,
     "; ".join(RG.fmt(x) for x in g37))

# job 0c (CheckJob0b MUST A2): one-to-one. One spot cleared and a second, separate spot of another pair added
# within 1 mm of an existing spot's box must fail, though the count is unchanged.
def S_(safe, rail, x0, y0, x1, y1, gap, n=1):
    return {"safe": safe, "rail": rail, "layer": "F.Cu", "kind": "H", "gap": gap, "x": x0, "y": y0,
            "box": (x0, y0, x1, y1), "n": n, "waived": False, "refs": [], "what": ["trk-trk"]}


b39 = [S_("K_BUF", "MOD_VIN", 196.0, 141.8, 196.6, 142.0, 0.183, 2),
       S_("HOLD_IN", "MOD_VIN", 204.5, 143.0, 204.8, 143.2, 0.155, 1)]
a39 = [S_("K_BUF", "MOD_VIN", 196.0, 141.8, 196.6, 142.0, 0.183, 2),
       S_("K_BUF", "MOD_VIN", 197.5, 141.8, 197.6, 141.9, 0.190, 1)]
g39, n39 = RG.gate(a39, b39)
case(39, "count gate: HOLD_IN's spot cleared and a second K_BUF/MOD_VIN spot 0.9 mm from the first (2 against 2)",
     True, len(g39) == 1 and g39[0]["box"][0] == 197.5, "; ".join(RG.fmt(x) for x in g39))
g39b, _ = RG.gate(b39[:1], b39)
case(39, "control: only HOLD_IN's spot cleared passes", False, bool(g39b), str(len(g39b)))

# job 0d.3 cleared the board's own K1.8-PACK_PROT spot, so case 13 plants one: a 0.2 mm track 0.2 mm under K1.8
# (B.Cu), once on PACK_PROT (a spot) and once on 3V3 (none: K1's high side is held from RAILS_PP only)
def _k1hold(rail):
    t_ = add_track(rail, p.B_Cu, 117.2, 170.325, 117.85, 170.325, 0.2)
    sp_, _ = RG.spots(b)
    b.Remove(t_)
    return [s_ for s_ in sp_ if s_["safe"] == "K1_HOLD" and s_["rail"] == rail and abs(s_["y"] - 170.0) < 1.0]


h13p, h13l = _k1hold("PACK_PROT"), _k1hold("3V3")
case(13, "K1_HOLD against 3V3 isn't held; against PACK_PROT it is (a planted track under K1.8)", False,
     RG.pair_kind("K1_HOLD", "3V3") is not None or RG.pair_kind("K1_HOLD", "PACK_PROT") != "H"
     or not h13p or bool(h13l), "PACK_PROT %d, 3V3 %d" % (len(h13p), len(h13l)))

# ---------------- B
if not NOROUTER:
    sys.argv = [sys.argv[0], "--board=" + BOARD]
    import route_board as RB  # noqa: E402
    bb = p.LoadBoard(BOARD)
    M = RB.Model(bb)
    nb = {sh(ni.GetNetname()): ni for ni in bb.GetNetsByNetcode().values()}
    X0, Y0 = 60.0 + RB.OX, 150.0 + RB.OY     # a test spot on the board (300 x 160); only the test track counts

    def mk(net, x0, y0, x1, y1, w, layer=p.F_Cu):
        t = p.PCB_TRACK(bb)
        t.SetStart(p.VECTOR2I(p.FromMM(x0), p.FromMM(y0)))
        t.SetEnd(p.VECTOR2I(p.FromMM(x1), p.FromMM(y1)))
        t.SetWidth(p.FromMM(w))
        t.SetLayer(layer)
        t.SetNet(nb[net])
        return t

    def closed(net, cls, x, y, li=0, bits=None, own=None):
        """Is the cell at KiCad (x, y) closed by RAILGAP to a centre line of `net` of class cls (only the test
        track's bit counts: own is its bit)?"""
        j, i = int((y - RB.OY) / RB.RES), int((x - RB.OX) / RB.RES)
        code = nb[net].GetNetCode()
        av = M.rg_avoid.get(code, 0) if bits is None else bits
        if own is not None:
            av &= own
        return bool(RB._rg_block(M, li, (j, j + 1, i, i + 1), av, RB.rg_k(RB.CLASSES[cls][0] / 2))[0, 0]) if av else False

    saved = [m.copy() for m in M.rg]

    def fresh():
        for li in range(len(M.rg)):
            M.rg[li][...] = saved[li]
            # clear a 12 mm square round the test spot, so only the test track counts there
            j, i = int((Y0 - RB.OY) / RB.RES), int((X0 - RB.OX) / RB.RES)
            M.rg[li][j - 120:j + 120, i - 120:i + 120] = 0

    def at(gap, w_t, half):
        return X0 + 1.5, Y0 + w_t / 2 + gap + half

    fresh()
    t = mk("3V3_PERIPH", X0, Y0, X0 + 3, Y0, 0.2)
    M.rail_add(t, t.GetNetCode())
    a = closed("K_BUF", "sig", *at(0.20, 0.2, 0.1))
    o = closed("K_BUF", "sig", *at(0.45, 0.2, 0.1))
    case(14, "router: 3V3_PERIPH track closes K_BUF at 0.20 mm, open at 0.45 mm", False, not a or o,
         "0.20: %s, 0.45: %s" % (a, o))
    fresh()
    t = mk("K_BUF", X0, Y0, X0 + 3, Y0, 0.2)
    M.rail_add(t, t.GetNetCode())
    r1 = closed("3V3_PERIPH", "sig", *at(0.20, 0.2, 0.1))
    r2 = closed("3V3_PERIPH", "sig", *at(0.45, 0.2, 0.1))
    r3 = closed("MOTOR_BUS", "p10", *at(0.20, 0.2, 0.5))
    r4 = closed("MOTOR_BUS", "p10", *at(0.50, 0.2, 0.5))
    case(15, "router: K_BUF track closes 3V3_PERIPH (0.2 mm) and MOTOR_BUS (1.0 mm) at 0.20 mm, open past", False,
         not (r1 and r3) or r2 or r4, "3V3_PERIPH %s/%s, MOTOR_BUS %s/%s" % (r1, r2, r3, r4))
    fresh()
    t = mk("K1_Q4", X0, Y0, X0 + 3, Y0, 0.15)
    M.rail_add(t, t.GetNetCode())
    g1 = closed("GND", "sig", *at(0.20, 0.15, 0.1))
    # job 0d.3: since WIDEGAP S every non-exempt net keeps clear of the coil chain, so N_SPI3_MISO avoids RG_CH (and,
    # as an SPI line, the heartbeat's RG_HB), but never the stuck-low band's bits (RG_LO, RG_GND)
    sb = M.rg_avoid.get(nb["N_SPI3_MISO"].GetNetCode(), 0) if "N_SPI3_MISO" in nb else -1
    s1 = sb < 0 or not (sb & RB.RG_CH) or bool(sb & (RB.RG_LO | RB.RG_GND))
    case(16, "router: K1_Q4 track closes GND at 0.20 mm; N_SPI3_MISO held by the coil-chain bit, not stuck-low",
         False, not g1 or s1, "GND %s, SPI bits %s" % (g1, sb))
    # NIT 2: the via side of the band (a K_BUF via, 0.6 mm, the "via" class)
    fresh()
    t = mk("3V3_PERIPH", X0, Y0, X0 + 3, Y0, 0.2)
    M.rail_add(t, t.GetNetCode())
    v1 = closed("K_BUF", "via", *at(0.20, 0.2, 0.3))
    v2 = closed("K_BUF", "via", *at(0.45, 0.2, 0.3))
    case(31, "router: a K_BUF via centre closed at a 0.20 mm gap, open at 0.45 mm", False, not v1 or v2,
         "0.20: %s, 0.45: %s" % (v1, v2))
    # job 0b: the router's pad allowance is the check's: U601's pads (0.15 mm apart) have one, U717's don't, and in
    # the zone the band shrinks only to the pads' own gap
    g601 = M.rg_padw.get(("U601", "2")), M.rg_padw.get(("U601", "3"))
    g717 = [k for k in M.rg_padw if k[0] == "U717"]
    j_, i_ = int((Y0 + 0.1 + 0.29 + 0.1 - RB.OY) / RB.RES), int((X0 + 1.5 - RB.OX) / RB.RES)
    code = nb["K_BUF"].GetNetCode()
    full = RB._rg_block(M, 0, (j_, j_ + 1, i_, i_ + 1), M.rg_avoid[code], RB.rg_k(0.1))[0, 0]
    small = RB._rg_block(M, 0, (j_, j_ + 1, i_, i_ + 1), M.rg_avoid[code], RB.rg_k(0.1, 0.15 - 0.005))[0, 0]
    case(32, "router: pad allowance for U601 (0.15 mm) only, not U717; 0.29 mm closed outside the zone, open inside",
         False, None in g601 or abs(min(g601) - 0.15) > 0.01 or bool(g717) or not full or small,
         "U601 %s, U717 %s, full %s, in-zone %s" % (g601, g717, full, small))
    RB.RAILGAP = False
    M._railgap()
    off = closed("K_BUF", "sig", *at(0.20, 0.2, 0.1), bits=RB.RG_RL | RB.RG_RP)
    case(17, "router with --norailgap: nothing closed", False, off or bool(M.rg_avoid) or any(m.any() for m in M.rg),
         "closed %s, nets held %d" % (off, len(M.rg_avoid)))
    RB.RAILGAP = True
    del M

# ---------------- C
f, _ = PC.check(BOARD)
case(18, "PROTECTED: the board", False, bool(f), "; ".join(f))
txt = open(BOARD).read()


def variant(n, what, want, fn):
    path = os.path.join(SCR, "prot_%d.kicad_pcb" % n)
    open(path, "w").write(fn(txt))
    f, _ = PC.check(path)
    case(n, "PROTECTED: " + what, want, bool(f), "; ".join(f))
    os.remove(path)


def edit_item(t, kind, net, sub_re, repl):
    """Edit the first top-level `kind` block of `net` in the file text."""
    pat = re.compile(r"\n\t\(%s\n(?:\t\t[^\n]*\n)*?\t\t\(net \"(?:[^\"]*/)?%s\"\)\n(?:\t\t[^\n]*\n)*?\t\)" % (kind, re.escape(net)))
    m = pat.search(t)
    blk = m.group(0)
    blk2 = re.sub(sub_re, repl, blk, count=1)
    assert blk2 != blk
    return t[:m.start()] + blk2 + t[m.end():]


variant(19, "a MOTOR_BUS segment 0.01 mm wider", True,
        lambda t: edit_item(t, "segment", "MOTOR_BUS", r"\(width ([0-9.]+)\)",
                            lambda m: "(width %s)" % round(float(m.group(1)) + 0.01, 3)))
variant(20, "a TRK_FUSED via moved 0.05 mm", True,
        lambda t: edit_item(t, "via", "TRK_FUSED", r"\(at ([0-9.]+) ",
                            lambda m: "(at %s " % round(float(m.group(1)) + 0.05, 3)))
variant(21, "another net's segment (K_BUF) wider", False,
        lambda t: edit_item(t, "segment", "K_BUF", r"\(width ([0-9.]+)\)",
                            lambda m: "(width %s)" % round(float(m.group(1)) + 0.01, 3)))

# ---------------- D
sch = os.path.join(os.path.dirname(BOARD), "RobotBoardV1.kicad_sch")
if not os.path.exists(sch):
    sch = os.path.join(HERE, "..", "RobotBoardV1.kicad_sch")
netf = os.path.join(SCR, "railgap_test.net")
subprocess.run([KCLI, "sch", "export", "netlist", "-o", netf, sch], check=True, capture_output=True)
found, missing, logic_pull = RG.netlist_check(netf)
cls = {}
for nm, ni in nets.items():
    cls[nm] = ni.GetNetClassName() if hasattr(ni, "GetNetClassName") else ni.GetNetClass().GetName()
pwr_b = {n for n, c_ in cls.items() if "Power" in c_}
f24_b = {n for n, c_ in cls.items() if "Field24" in c_}
supply = found
known = RG.RAILS | RG.LOW_RAILS | set(RG.EXEMPT)
miss = sorted(set(missing) | ((pwr_b | f24_b) - known))
case(22, "every net the netlist flags (%d: supply pins, fuses, SW/BOOT pins, a zener or <= 100k to a rail) and every "
     "Power/Field24 net is listed or exempt" % len(found), False, bool(miss),
     ", ".join(miss) or "%d nets checked; %d exempt as logic-rail pull-ups" % (len(set(found) | pwr_b | f24_b),
                                                                             len(logic_pull)))
allnames = RG.SAFE_HIGH | RG.SAFE_LOW | RG.RAILS | RG.LOW_RAILS
gone = sorted(allnames - set(nets))
two = sorted(((RG.SAFE_HIGH | RG.SAFE_LOW) & (RG.RAILS | RG.LOW_RAILS)) | (RG.SAFE_HIGH & RG.SAFE_LOW))
case(23, "every listed name is a board net; none on two sides", False, bool(gone or two),
     "not on the board: %s; on two sides: %s" % (gone, two))
d24 = sorted((RG.POWER_CLASS ^ pwr_b) | (RG.FIELD24 ^ f24_b))
case(24, "POWER_CLASS and FIELD24 match the board's classes", False, bool(d24), ", ".join(d24))

# job 0b (CheckStep4V2 MUST 2): the widened list test names what it misses
_, m25, _ = RG.netlist_check(netf, rails=RG.RAILS - {"MOD_PG", "TRK_SW", "TRK_BOOT", "ARM_A"})
case(25, "list test with MOD_PG, TRK_SW, TRK_BOOT and ARM_A taken off RAILS names all four", True,
     {"MOD_PG", "TRK_SW", "TRK_BOOT", "ARM_A"} <= set(m25), ", ".join(m25))
_, m26, _ = RG.netlist_check(netf, exempt={k: v for k, v in RG.EXEMPT.items() if k != "NVB_FB"})
noreason = sorted(k for k, v in RG.EXEMPT.items() if not v.strip())
case(26, "list test with NVB_FB's exemption taken out names it; every exemption has a reason", True,
     "NVB_FB" in m26 and not noreason, "missing %s; no reason: %s" % (m26, noreason))
# job 0c (CheckJob0b MUST A1): the links the list test follows now: a FET channel (CON_GH, PS_TOP), an LED
# (TRIP_K), a 24 V guarded net (QST_DRV from QST_G, OPT_A from K1_COIL_HI), <= 1k from a logic rail (PERIPH_QOD);
# then one at a time, the second steps: an opto LED (OPT_B from OPT_A) and 10k from a FET drain (CON_G from CON_GH)
T38 = {"CON_GH", "PS_TOP", "TRIP_K", "QST_DRV", "OPT_A", "PERIPH_QOD"}
_, m38, l38 = RG.netlist_check(netf, rails=RG.RAILS - T38)
case(38, "list test with %s taken off RAILS names every one, none as a pull-up" % ", ".join(sorted(T38)), True,
     T38 <= set(m38) and not (T38 & set(l38)), "missing %s; as pull-ups %s" % (sorted(set(m38) & T38),
                                                                           sorted(T38 & set(l38))))
got = []
for n_ in ("OPT_B", "CON_G"):
    _, m_, _ = RG.netlist_check(netf, rails=RG.RAILS - {n_})
    got.append(n_ in m_)
case(38, "list test with OPT_B, then CON_G, taken off RAILS names each", True, all(got), str(got))
# job 0c (CheckJob0b NIT 5): the pull-held nets are held against the logic-rail pull-ups, named in rail_rule
_lp = set(logic_pull)
RG._close(_lp)      # job 0d.3b: rail_rule's lists are closed over LINKS
# job 0d.3b: a pull-up that is also a safety net by LINKS (CHG_E, CHARGER_PRESENT's node through R1552) is on
# SAFE_LOW, so the list test calls it classified, not a pull-up; rail_rule keeps it on both lists (held both ways)
_lp_x = set(RG.LOGIC_PULLS) - _lp
case(40, "rail_rule.LOGIC_PULLS is exactly the list test's logic-rail pull-ups (%d), closed over LINKS, plus "
     "safety nets only" % len(_lp), False,
     bool(_lp - set(RG.LOGIC_PULLS)) or not _lp_x <= (RG.SAFE_HIGH | RG.SAFE_LOW),
     "only in rail_rule %s; only in the netlist %s" % (sorted(_lp_x), sorted(_lp - set(RG.LOGIC_PULLS))))
case(40, "K1_ALLOW against MDDS_OE_N (a 100k pull-up) is held; K_BUF (push-pull) against it isn't", False,
     RG.pair_kind("K1_ALLOW", "MDDS_OE_N") != "H" or RG.pair_kind("K_BUF", "MDDS_OE_N") is not None,
     "%s / %s" % (RG.pair_kind("K1_ALLOW", "MDDS_OE_N"), RG.pair_kind("K_BUF", "MDDS_OE_N")))

# ---------------- WIDEGAP (job 0d.3: CheckJob0c0d MUST 2; the lead's heartbeat decision)
def wide_near(pair, xy, r=1.5):
    sp_, ws_ = RG.wide_spots(b)
    return [s_ for s_ in sp_ + ws_ if (s_["safe"], s_["rail"]) == pair and math.hypot(s_["x"] - xy[0], s_["y"] - xy[1]) < r]


wsp0, wws0 = RG.wide_spots(b)
wf0 = RG.wide_gate(wsp0, wws0)
case(45, "the board passes WIDEGAP (no coil-sink or heartbeat-data spot; waived only as listed)", False, bool(wf0),
     "%d spots, %d waived; %s" % (len(wsp0), len(wws0), "; ".join(RG.fmt(x) for x in wf0[:3])))
klo = seg_of("K1_COIL_LO", p.F_Cu)
hb = seg_of("H7_HB", p.F_Cu)


def plant(victim_t, net, gap, pair):
    (ax, ay, bx, by), mid, _ = beside(victim_t, gap, 0.2)
    t_ = add_track(net, victim_t.GetLayer(), ax, ay, bx, by, 0.2)
    h_ = wide_near(pair, mid)
    b.Remove(t_)
    return h_


for n_, net_, gap_, want_ in ((46, "CON_DLY", 0.20, True), (46, "CON_DLY", 0.35, False), (47, "OPT_B", 0.20, False),
                              (47, "GND", 0.20, False), (48, "K1_Q2", 0.20, True)):
    h_ = plant(klo, net_, gap_, ("K1_COIL_LO", net_))
    case(n_, "%s (%s) %.2f mm beside K1_COIL_LO is a coil-sink spot" % (
        net_, {"CON_DLY": "push-pull", "OPT_B": "exempt: U715's LED", "GND": "RAILGAP's row",
               "K1_Q2": "the next chain node"}[net_], gap_), want_, bool(h_), "; ".join(RG.fmt(x) for x in h_))
case(48, "K1_Q3 against K1_Q4 (one node, JP701) isn't an S pair (job 0d.3b: X holds it, case 72); K1_COIL_LO "
     "against K1_Q4 is", False,
     RG.wide_kind("K1_Q3", "K1_Q4") not in (None, "X") or RG.wide_kind("K1_COIL_LO", "K1_Q4") != "S")
for n_, net_, gap_, want_ in ((49, "TFT_SCK", 0.20, True), (49, "TFT_SCK", 0.35, False), (49, "TMR_RC", 0.20, False),
                              (49, "EXP_UARTA_TX", 0.20, True)):
    h_ = plant(hb, net_, gap_, ("H7_HB", net_))
    case(n_, "%s %.2f mm beside H7_HB is a heartbeat-data spot" % (net_, gap_), want_, bool(h_),
         "; ".join(RG.fmt(x) for x in h_))
miss = [n_ for n_ in ("N_UARTA_TX", "SCL", "N_SPI3_MISO", "TFT_CS_E", "GPS_RX_I", "CANH", "N_PWM1", "WS1_SIG")
        if not RG.is_data(n_)]
case(49, "the data-line list names UART, I2C, SPI, CS, CAN, PWM and wheel-pulse nets, not SS_LED_A", False,
     bool(miss) or RG.is_data("SS_LED_A") or RG.is_data("WDT_B"), "missed %s" % miss)
wok = seg_of("WDT_OK", p.F_Cu)
for n_, net_, gap_, want_ in ((51, "START_GATE", 0.20, True), (51, "START_GATE", 0.35, False), (51, "TMR_HI", 0.20, False)):
    h_ = plant(wok, net_, gap_, ("WDT_OK", net_))
    case(n_, "%s (%s) %.2f mm beside WDT_OK is a gate-hold spot" % (
        net_, "U702's push-pull output" if net_ == "START_GATE" else "an RC node, not push-pull", gap_), want_, bool(h_),
        "; ".join(RG.fmt(x) for x in h_))
pp_ = set(RG.pushpull_from_netlist(netf))
ppf = RG.read_pushpull()
case(52, "pushpull_nets.txt is exactly the netlist's push-pull output nets (%d)" % len(pp_), False,
     pp_ != ppf or not {"CON_DLY", "START_GATE", "K_BUF", "STR_Q"} <= pp_ or "TMR_HI" in pp_,
     "only in the file %s; only in the netlist %s" % (sorted(ppf - pp_)[:5], sorted(pp_ - ppf)[:5]))
case(53, "STR_OK is held from CON_DLY (G), K1_ALLOW too (A); WDT_OK isn't held from itself or from GND here", False,
     RG.wide_kind("STR_OK", "CON_DLY") != "G" or RG.wide_kind("K1_ALLOW", "CON_DLY") != "A"
     or RG.wide_kind("WDT_OK", "WDT_OK") is not None or RG.wide_kind("WDT_OK", "GND") is not None)
if not NOROUTER:
    o1, o2, o3 = RB.rg_bits("K1_COIL_LO"), RB.rg_bits("CON_DLY"), RB.rg_bits("H7_HB")
    o4 = RB.rg_bits("TFT_SCK")
    o5, o6 = RB.rg_bits("STR_OK"), RB.rg_bits("START_GATE")
    case(50, "the router's band holds STR_OK from START_GATE (push-pull), both ways", False,
         not (o5[1] & o6[0] and o6[1] & o5[0]), "%s %s" % (o5, o6))
    case(50, "the router's band holds the coil chain from CON_DLY and H7_HB from TFT_SCK, both ways", False,
         not (o1[1] & o2[0] and o2[1] & o1[0] and o3[1] & o4[0] and o4[1] & o3[0]) or (RB.rg_bits("OPT_B") or (0, 0))[0] & RB.RG_AN,
         "%s %s %s %s" % (o1, o2, o3, o4))

# ---------------- F: job 0d.3b (the lead, from the single-short screen of fb4ab96)
lk = set(RG.links_from_netlist(netf))
have = {tuple(sorted(x[:2])) + (x[2],) for x in RG.LINKS}
unclosed = [n_ for n_ in ("START_CHG_SEL",) if n_ not in RG.RAILS] + [n_ for n_ in ("STR_IN",) if n_ not in RG.N_NETS]
case(54, "LINKS is exactly the netlist's fitted links (%d: 0R, bridged jumpers, fitted 0R mode links), and the lists "
     "are closed over them" % len(lk), False, lk != have or bool(unclosed),
     "only in rail_rule %s; only in the netlist %s; not closed %s" % (sorted(have - lk), sorted(lk - have), unclosed))
sg_ = seg_of("START_GATE", p.F_Cu)
(ax, ay, bx, by), mid, _ = beside(sg_, 0.20, 0.2)
t_ = add_track("START_CHG_SEL", p.F_Cu, ax, ay, bx, by, 0.2)
h_, _, _ = new_spots(("START_GATE", "START_CHG_SEL"), mid)
b.Remove(t_)
case(55, "START_CHG_SEL (3V3 through JP702) 0.20 mm beside START_GATE is a RAILGAP spot", True, bool(h_),
     "; ".join(RG.fmt(x) for x in h_))


def via_off(t, gap, d, frac):
    """A via of diameter d beside track t at fraction frac along it, edge gap `gap`."""
    s, e = t.GetStart(), t.GetEnd()
    x0, y0, x1, y1 = p.ToMM(s.x), p.ToMM(s.y), p.ToMM(e.x), p.ToMM(e.y)
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    off = p.ToMM(t.GetWidth()) / 2 + gap + d / 2
    return x0 + ux * L * frac - uy * off, y0 + uy * L * frac + ux * off


kh = seg_of("K1_HOLD", p.F_Cu) if any(t.Type() == p.PCB_TRACE_T and sh(t.GetNetname()) == "K1_HOLD" and
                                      t.GetLayer() == p.F_Cu for t in b.GetTracks()) else seg_of("K1_HOLD", p.B_Cu)
s_, e_ = kh.GetStart(), kh.GetEnd()
Lk = p.ToMM(math.hypot(e_.x - s_.x, e_.y - s_.y))
n_s = max(1, int(math.ceil(Lk / RG.STEP)))
frac = (math.floor(n_s / 2) + 0.5) / n_s          # half way between two sample points
# job 0d.3b: the via goes where it meets no other K1_HOLD copper under 0.3 mm (either side, three places along)
for side_, fr_ in [(sd, f) for sd in (1, -1) for f in (frac, (math.floor(n_s / 3) + 0.5) / n_s,
                                                       (math.floor(2 * n_s / 3) + 0.5) / n_s)]:
    vx, vy = via_off(kh, 0.2998 if side_ > 0 else -(0.2998 + 1.2 + p.ToMM(kh.GetWidth())), 1.2, fr_)
    v_ = add_via("PACK_PROT", vx, vy, 1.2, 0.6)
    h1 = [x for x in RG.spots(b)[0] if (x["safe"], x["rail"]) == ("K1_HOLD", "PACK_PROT") and
          math.hypot(x["x"] - vx, x["y"] - vy) < 2]
    if h1 and min(x["gap"] for x in h1) > 0.29:
        break
    b.Remove(v_)
else:
    v_ = add_via("PACK_PROT", vx, vy, 1.2, 0.6)     # no clean place: the case fails on h1 below
kc = kh.GetEffectiveShape(kh.GetLayer()).Collide(v_.GetEffectiveShape(kh.GetLayer()), p.FromMM(0.3) - 1)
RG.EXACT = False
h2 = [x for x in RG.spots(b)[0] if (x["safe"], x["rail"]) == ("K1_HOLD", "PACK_PROT") and
      math.hypot(x["x"] - vx, x["y"] - vy) < 2]
RG.EXACT = True
b.Remove(v_)
case(56, "a PACK_PROT via 0.2998 mm from K1_HOLD, between sample points, is a spot; KiCad's collide agrees; without "
     "the exact pass (mutant) it isn't", False, not h1 or not kc or bool(h2),
     "exact %s; KiCad collide under 0.3 mm %s; sampled only %s" % (
         ["%.4f" % x["gap"] for x in h1], kc, ["%.4f" % x["gap"] for x in h2]))


def wide_at(victim_t, net, gap):
    """WIDEGAP spots of a `net` track planted `gap` beside victim_t. Job 0d.3b: the plant goes where it meets nothing
    of the victim's closer than `gap` (either side of the track, 2.0, 1.0 or 0.6 mm long), so a spot is the planted
    gap's own, not the plant running into the victim's pads or vias."""
    vn = sh(victim_t.GetNetname())
    last = []
    for side in (1, -1):
        for ln in (2.0, 1.0, 0.6):
            (ax, ay, bx, by), mid, (nx, ny) = beside(victim_t, gap, 0.2, ln)
            if side < 0:
                off = p.ToMM(victim_t.GetWidth()) + 2 * gap + 0.2
                ax, ay, bx, by = ax - nx * off, ay - ny * off, bx - nx * off, by - ny * off
                mid = (mid[0] - nx * off, mid[1] - ny * off)
            t_ = add_track(net, victim_t.GetLayer(), ax, ay, bx, by, 0.2)
            sp_, ws_ = RG.wide_spots(b)
            b.Remove(t_)
            h_ = [x for x in sp_ + ws_ if x["rail"] == net and x["safe"] == vn
                  and math.hypot(x["x"] - mid[0], x["y"] - mid[1]) < 1.5]
            if not any(x["gap"] < gap - 0.03 for x in h_):
                return h_
            last = [x for x in h_ if x["gap"] >= gap - 0.03]
    return last


def klass(n, k, victim, plants, gone):
    """Case n for class k: victim net's longest F.Cu (else B.Cu) track, each (net, gap, want spot) planted beside it;
    then the mutant: with `gone` (a set of rail_rule) emptied, the first planted spot isn't found."""
    ts_ = [t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and sh(t.GetNetname()) == victim
           and t.GetLayer() in (p.F_Cu, p.B_Cu)]
    vt = max(ts_, key=lambda t: t.GetLength())      # job 0d.3b: the longest on either layer (room for the plant)
    for net_, gap_, want_ in plants:
        h_ = wide_at(vt, net_, gap_)
        h_ = [x for x in h_ if x["kind"] == k]
        case(n, "%s %.2f mm beside %s is a %s spot" % (net_, gap_, victim, k), want_, bool(h_),
             "; ".join(RG.fmt(x) for x in h_))
    keep = list(gone)
    gone.clear()
    h_ = [x for x in wide_at(vt, plants[0][0], plants[0][1]) if x["kind"] == k]
    if isinstance(gone, list):
        gone.extend(keep)
    else:
        gone |= set(keep)
    case(n, "mutant: class %s taken out, %s beside %s isn't found" % (k, plants[0][0], victim), False, bool(h_))


klass(57, "A", "K1A_H7", [("H7_HB", 0.20, True), ("H7_HB", 0.35, False), ("CANL", 0.20, True), ("GND", 0.20, False)],
      RG.A_NETS)
klass(58, "P", "K1_COIL_HI", [("CMP_ON", 0.20, True), ("CMP_ON", 0.35, False), ("CHAIN_K", 0.20, False),
                              ("PACK_PROT", 0.20, False)], RG.P_NETS)
klass(59, "Q", "QST_DRV", [("GND", 0.20, True), ("GND", 0.35, False), ("STOP_RET", 0.20, False)], RG.Q_NETS)
klass(60, "T", "START_DB", [("BUS_GOOD_BRK", 0.20, True), ("3V3_MOTOR", 0.20, True), ("BUS_GOOD_BRK", 0.35, False),
                            ("3V3", 0.20, False)], RG.T_NETS)
klass(61, "R", "WDT_RC", [("GND", 0.20, True), ("GND", 0.35, False), ("3V3", 0.20, False), ("WDT_CX", 0.20, False)],
      RG.R_LO_NETS)
klass(61, "R", "STR_RC", [("3V3", 0.20, True), ("3V3", 0.35, False), ("GND", 0.20, False)], RG.R_HI_NETS)
klass(62, "N", "H7_NRST", [("K_BUF", 0.20, True), ("K_BUF", 0.35, False), ("TMR_HI", 0.20, False)], RG.N_NETS)
_g = list(RG.G_NETS)
klass(63, "G", "START_PULSE", [("BUS_GOOD_BRK", 0.20, True), ("BUS_GOOD_BRK", 0.35, False)], RG.G_NETS)
case(63, "G_NETS holds the Start gate (START_GATE, START_PULSE) and STR_IN is H7_NRST's node", False,
     not {"START_GATE", "START_PULSE"} <= set(_g) or "STR_IN" not in RG.node("H7_NRST"))
if not NOROUTER:
    pairs_ = [("K1A_H7", "H7_HB"), ("K1_COIL_HI", "CMP_ON"), ("QST_G", "GND"), ("START_DB", "BUS_GOOD_BRK"),
              ("WDT_RC", "GND"), ("STR_RC", "3V3"), ("H7_NRST", "K_BUF"), ("START_PULSE", "BUS_GOOD_BRK")]
    miss_ = []
    for a_, c_ in pairs_:
        oa, oc = RB.rg_bits(a_), RB.rg_bits(c_)
        if not (oa and oc and oa[1] & oc[0] and oc[1] & oa[0]):
            miss_.append("%s/%s" % (a_, c_))
    oa, oc = RB.rg_bits("WDT_RC"), RB.rg_bits("3V3")
    case(64, "the router's bits hold each new class both ways (and WDT_RC not from 3V3)", False,
         bool(miss_) or bool(oa[1] & oc[0] & sum(v for v in RB.RG_VS["RL"])), "missing %s" % miss_)

# ---------------- G: job 0d.3b, from CheckJob0d3 (the checker's mutants m4, m7, m8, m10, m11; SHOULD 2; class X)
_pp0 = set(RG.read_pushpull())
RG._close(_pp0)         # job 0d.3b: a net linked to a push-pull net (H7_MISO by R1546) is push-pull already
ser = set(RG.series_from_netlist(netf, _pp0))
have_s = set(RG.SERIES)
case(65, "SERIES is exactly the netlist's push-pull nets driven through a series resistor up to 1k (%d), and "
     "H7_HB, K1A_H7 and SW_RST are push-pull" % len(ser), False,
     ser != have_s or not {"H7_HB", "K1A_H7", "SW_RST"} <= RG.PUSH_PULL or "H7_NRST" in RG.PUSH_PULL,
     "only in rail_rule %s; only in the netlist %s" % (sorted(have_s - ser)[:4], sorted(ser - have_s)[:4]))
try:
    RG.read_pushpull(os.path.join(SCR, "no_such_pushpull.txt"))
    raised = False
except FileNotFoundError:
    raised = True
case(66, "read_pushpull fails loudly when its file is missing", False, not raised)
try:
    _k2 = seg_of("K1_Q2", p.F_Cu)
except ValueError:
    _k2 = seg_of("K1_Q2", p.B_Cu)
for net_ in ("3V3", "MOD_3V3"):     # m4: a logic rail beside the coil chain (CheckJob0c0d MUST 2's own class)
    h_ = [x for x in wide_at(_k2, net_, 0.20) if x["kind"] == "S"]
    case(67, "%s 0.20 mm beside K1_Q2 is an S spot (SINK_EXEMPT holds no logic rail)" % net_, True, bool(h_))
h_ = [x for x in wide_at(_k2, "CON_DLY", 0.28) if x["kind"] == "S"]     # m8: the gap itself
case(67, "CON_DLY 0.28 mm beside K1_Q2 is an S spot (the gap is 0.3 mm)", True, bool(h_))
_dn = []
HB5 = ("H7_HB", "HEARTBEAT_SEL", "WDT_B", "WDT_AC", "M_HB")    # job 0d.3c: fixed, so m10 (a net dropped from
for hb_ in HB5:                     # HB_NETS) can't drop it from the test too (CheckJob0d3b SHOULD 1)
    try:
        t_ = seg_of(hb_, p.F_Cu)
    except ValueError:
        try:
            t_ = seg_of(hb_, p.B_Cu)
        except ValueError:
            _dn.append(hb_ + " (no track)")
            continue
    if not [x for x in wide_at(t_, "CANL", 0.20) if x["kind"] == "D"]:
        _dn.append(hb_)
case(68, "CANL 0.20 mm beside each heartbeat net's copper (%s) is a D spot" % ", ".join(HB5), False,
     bool(_dn), "not found beside %s" % _dn)
(ax, ay, bx, by), mid, _ = beside(_k2, 0.20, 0.2)      # m7: the gate itself fails a planted spot
t_ = add_track("CON_DLY", _k2.GetLayer(), ax, ay, bx, by, 0.2)
sp_, ws_ = RG.wide_spots(b)
b.Remove(t_)
fail_ = [x for x in RG.wide_gate(sp_, ws_) if x["rail"] == "CON_DLY" and x["safe"] == "K1_Q2"]
cr_src = open(os.path.join(HERE, "check_routing.py")).read()
case(69, "wide_gate fails a planted S spot, and check_routing's WIDEGAP row counts wide_gate's list", False,
     not fail_ or "RG.wide_gate(" not in cr_src)
fake = {"safe": "K1_ON", "rail": "ARMED_L", "kind": "G", "layer": "F.Cu", "gap": 0.15, "x": 0, "y": 0, "n": 1,
        "refs": [], "box": (0, 0, 0, 0), "what": [], "waived": True, "at": ["U9999"]}
ok_ = dict(fake, safe="K1_Q3", rail="K1_Q4", kind="X", at=["JP701"])
case(70, "a waived spot not in WIDE_WAIVED_OK fails the gate (m11); one that is listed doesn't", False,
     len(RG.wide_gate([], [fake])) != 1 or len(RG.wide_gate([], [ok_])) != 0)
klass(71, "X", "STOP_RET", [("CON_LSG", 0.20, True), ("CON_LSG", 0.35, False), ("GND", 0.20, False),
                            ("QST_G", 0.20, False)], RG.X_STOP)
klass(71, "X", "CHARGER_PRESENT", [("GND", 0.20, True), ("GND", 0.35, False), ("3V3", 0.20, False)], RG.X_CHG)
klass(71, "X", "KB_S", [("3V3", 0.20, True), ("RDY_OR", 0.20, True), ("3V3", 0.35, False), ("GND", 0.20, False)],
      RG.X_KBS)
try:
    _q3 = seg_of("K1_Q3", p.F_Cu)
except ValueError:
    _q3 = seg_of("K1_Q3", p.B_Cu)
h_ = [x for x in wide_at(_q3, "K1_Q4", 0.20) if x["kind"] == "X"]
case(72, "K1_Q4 0.20 mm beside K1_Q3 is an X spot (the fallback build), though JP701 makes them one node", True,
     bool(h_))
case(72, "CHG_E is CHARGER_PRESENT's node (R1552), and K1_Q3/K1_Q4 stay one node elsewhere", False,
     "CHG_E" not in RG.X_CHG or not RG.same_node("K1_Q3", "K1_Q4") or RG.pair_kind("K1_Q3", "K1_Q4") is not None)
# job 0d.3c (the screen of dde0e62): class C, the charger line against a driven net
klass(73, "C", "CHG_INH_RAW", [("ES_LED_D", 0.20, True), ("PF_VREF_R", 0.20, True), ("ES_LED_D", 0.35, False),
                                ("GND", 0.20, False), ("3V3", 0.20, False), ("CHG_INH_N", 0.20, False)], RG.C_ANALOG)
klass(74, "C", "CHG_OK", [("K_BUF", 0.20, True), ("3V3", 0.20, True), ("MOD_3V3", 0.20, True), ("K_BUF", 0.35, False),
                          ("GND", 0.20, False), ("TMR_RC", 0.20, False)], RG.C_LOGIC)
case(75, "CHG_E and CHG_INH_N are charger nets (R1552 links CHG_E; CHG_INH_N is listed), and 3V3 is exempt only "
     "on the nodes where high reads 'charger'", False,
     "CHG_E" not in RG.C_LOGIC or "CHG_INH_N" not in RG.C_ANALOG or RG.wide_kind("CHG_INV", "3V3") is not None
     or RG.wide_kind("CHG_OK", "3V3") != "C" or RG.wide_kind("CHG_NOT_IN", "3V3") != "C")
# CheckJob0d3b MUST 4: the nodes a low fools, against every net (a divider, an open-drain pull, GND), not GND alone
klass(76, "C", "CHARGER_PRESENT", [("MB5_DIV", 0.20, True), ("MODEM_PWRKEY", 0.20, True), ("TRK_3V3", 0.20, True),
                                   ("TCA_INT", 0.20, True), ("3V3", 0.20, False), ("CHG_INV", 0.20, False),
                                   ("MB5_DIV", 0.35, False)], RG.C_LOW_NODE)
klass(77, "C", "CHG_INV", [("GND", 0.20, True), ("TCA_INT", 0.20, True), ("3V3", 0.20, False),
                           ("CHARGER_PRESENT", 0.20, False), ("GND", 0.35, False)], RG.C_LOW_NODE)
klass(78, "C", "CHG_VLO", [("GND", 0.20, True), ("MB5_DIV", 0.20, True), ("3V3", 0.20, False),
                           ("CHG_VHI", 0.20, False), ("GND", 0.35, False)], RG.C_VLO)
case(79, "CHG_E is on CHARGER_PRESENT's node (R1552), CHARGER_PRESENT-GND stays class X, and a low on CHG_OK or "
     "CHG_NOT_IN (reads 'charger') isn't held", False,
     "CHG_E" not in RG.C_LOW_NODE or RG.wide_kind("CHARGER_PRESENT", "GND") != "X"
     or RG.wide_kind("CHG_E", "MB5_DIV") != "C" or RG.wide_kind("CHG_OK", "GND") is not None
     or RG.wide_kind("CHG_NOT_IN", "TCA_INT") is not None)

print("\n%d cases, %d wrong: %s" % (len(RAN), len(bad), bad or "none"))
sys.exit(1 if bad else 0)
