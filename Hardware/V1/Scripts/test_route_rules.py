#!/usr/bin/env python3
"""Self-test for route_rules.py and route_repair.py's protected nets (MainBoardRouteSmall, checker on d18acdb).
KiCad's bundled Python, run from Hardware/V1:

    test_route_rules.py <d18acdb board> <scratch dir>

The board must be the routed board of d18acdb (git show d18acdb:Hardware/V1/RobotBoardV1.kicad_pcb), where the
checker found each problem by hand. Nothing is saved to it; route_repair runs on a copy in <scratch dir>.

Cases that must FAIL on d18acdb (the checker's findings):
  1 ISLANDS counts 247 stuck connections (pads-only islands_of gave 230; the 17 anchor vias were invisible)
  2 PADLESS lists the 17 anchor vias joined to nothing (MOD_3V3, NUC_VIN, N_BUMP1 among them)
  3 R4I fails on all four WSn_LDO (LDO OUT and PTC on different islands; R4 passed)
  4 WIDTH fails on PACK_PROT (the 0.4 mm run to F1101, 3 A needs 0.90 mm)
  5 WIDTH fails on USB_3V3 (the 0.2 mm neck U302 -> U202, base floor 0.40 mm)
  6 FANOUT_END: N_BUMP1's anchor via isn't on an island with a pad
Synthetic cases:
  7 ONE fails when one H7_HB segment is taken out (in memory)
  8 route_repair: a violation between an H7_HB segment and another net's segment takes the other one only
  9 route_repair: a violation between two protected segments (H7_HB, WS1_PWR) removes nothing and exits 1
Controls that must PASS:
 10 ONE passes for H7_HB and WS1_PWR on the board as it is
 11 WIDTH passes SW_24V's 0.2 mm link to R910 (a light pad: the 12 A net's only failure is elsewhere)
 12 FANOUT_END: N_UARTA_RX's 330R pad is on an island with a pad
Exit 1 if any case goes the wrong way.
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD, SCR = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.argv = [sys.argv[0], "--board=" + BOARD]           # route_board reads its options at import
sys.path.insert(0, HERE)
import pcbnew as p  # noqa: E402

import route_board as RB  # noqa: E402
import route_rules as RR  # noqa: E402

b = p.LoadBoard(BOARD)
M = RR.model(b)
code = {v: k for k, v in M.nets.items()}
res = []


def case(n, text, want_fail, failed, got=""):
    ok = failed == want_fail
    res.append(ok)
    print("%2d %-4s %-72s %s%s" % (n, "ok" if ok else "BAD", text, "fails" if failed else "passes",
                                   " (%s)" % got if got else ""))


ISL = RR.all_islands(M)
fails, lines, stuck, deferred = RR.islands_rules(M, ISL)
case(1, "ISLANDS: 247 stuck on d18acdb", True, len(stuck) == 247, "%d stuck, %d deferred" % (len(stuck), len(deferred)))
padless = [(M.nets[n], g) for n, gs in ISL.items() for g in gs if RB.n_pads(g) == 0]
names = {n for n, _ in padless}
case(2, "PADLESS: 17 anchor vias joined to nothing", True,
     len(padless) == 17 and {"MOD_3V3", "NUC_VIN", "N_BUMP1"} <= names, "%d" % len(padless))
f4, _ = RR.r4_islands(M, ISL)
case(3, "R4I: all four WSn_LDO", True, len(f4) == 4, ", ".join(f4))
wf, wl, _ = RR.width_rule(b, {"PACK_PROT", "USB_3V3", "SW_24V"})
case(4, "WIDTH: PACK_PROT", True, any(s.startswith("WIDTH: PACK_PROT") for s in wf), ", ".join(wf))
case(5, "WIDTH: USB_3V3", True, any(s.startswith("WIDTH: USB_3V3") for s in wf))
bump = code["N_BUMP1"]
anchor = [it for g in ISL[bump] if RB.n_pads(g) == 0 for it in g if it.Type() == p.PCB_VIA_T]
case(6, "FANOUT_END: N_BUMP1's anchor via", True, bool(anchor) and not RR.fanout_end_ok(ISL, bump, anchor[0]))

# 7: take one H7_HB segment out, in memory
hb = code["H7_HB"]
segs = sorted([t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and t.GetNetCode() == hb],
              key=lambda t: -t.GetLength())
n0 = len(RR.all_islands(M, {hb})[hb])
cut, f7 = None, []
for t in segs[:20]:                               # the longest segment whose removal splits the net (an overlapped
    b.Remove(t)                                   # one doesn't)
    b.BuildConnectivity()
    if len(RR.all_islands(M, {hb})[hb]) > n0:
        cut = t
        f7, _, _, _ = RR.islands_rules(M, RR.all_islands(M, {hb}))
    b.Add(t)
    b.BuildConnectivity()
    if cut:
        break
case(7, "ONE: H7_HB with one segment taken out", True, any(s.startswith("ONE") and "H7_HB" in s for s in f7),
     "segment %.1f mm" % p.ToMM(cut.GetLength()) if cut else "no splitting segment found")
f10, _, _, _ = RR.islands_rules(M, RR.all_islands(M, {hb, code["WS1_PWR"]}))
case(10, "ONE: H7_HB and WS1_PWR as routed", False, any(s.startswith("ONE") for s in f10), ", ".join(f10))

# 8, 9: route_repair on a copy, with a made-up DRC report
os.makedirs(SCR, exist_ok=True)
cp = os.path.join(SCR, "repair_test.kicad_pcb")
shutil.copy(BOARD, cp)
pro = os.path.splitext(BOARD)[0] + ".kicad_pro"
if os.path.exists(pro):
    shutil.copy(pro, os.path.join(SCR, "RobotBoardV1.kicad_pro"))   # route_board reads the project by this name
g_seg = segs[0]
other = [t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and RB.short(t.GetNetname()) == "SCK_E"]
other = other or [t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and RB.group(t.GetNetname()) == 4]
o_seg = other[0]
w1 = [t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and RB.short(t.GetNetname()) == "WS1_PWR"][0]
U = lambda t: t.m_Uuid.AsString()  # noqa: E731


def drc(pairs):
    return {"violations": [{"type": "clearance", "items": [{"uuid": U(a), "description": RB.short(a.GetNetname())},
                                                           {"uuid": U(c), "description": RB.short(c.GetNetname())}]}
                           for a, c in pairs]}


def repair(pairs):
    js = os.path.join(SCR, "repair_test.json")
    json.dump(drc(pairs), open(js, "w"))
    shutil.copy(BOARD, cp)
    r = subprocess.run([sys.executable, os.path.join(HERE, "route_repair.py"), cp, js], capture_output=True, text=True)
    left = {U(t) for t in p.LoadBoard(cp).GetTracks()}
    return r.returncode, r.stdout, left


rc, out, left = repair([(g_seg, o_seg)])
case(8, "route_repair: H7_HB kept, %s taken" % RB.short(o_seg.GetNetname()), False,
     not (rc == 0 and U(g_seg) in left and U(o_seg) not in left), "exit %d" % rc)
rc, out, left = repair([(g_seg, w1)])
case(9, "route_repair: H7_HB against WS1_PWR, nothing taken, exit 1", True,
     rc == 1 and U(g_seg) in left and U(w1) in left and "NOT REPAIRED" in out, "exit %d" % rc)

# 11: SW_24V's light link to R910
r910 = [pd for fp in b.GetFootprints() if fp.GetReference() == "R910" for pd in fp.Pads()
        if RB.short(pd.GetNetname()) == "SW_24V"]
thin = [t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and RB.short(t.GetNetname()) == "SW_24V"
        and p.ToMM(t.GetWidth()) <= 0.2 + 1e-6]
near = [t for t in thin if r910 and (r910[0].HitTest(t.GetStart()) or r910[0].HitTest(t.GetEnd()))]
sw_bad = [s for s in wl if s.strip().startswith("SW_24V ") and "0.20 mm <" in s]
case(11, "WIDTH: SW_24V 0.2 mm link to R910", False, not near or bool(sw_bad),
     "%d thin segments at R910, %d flagged" % (len(near), len(sw_bad)))

can = code["N_UARTA_RX"]
rpad = [pd for fp in b.GetFootprints() if fp.GetReference().startswith("R") and fp.GetValue() == "330R"
        for pd in fp.Pads() if pd.GetNetCode() == can]
case(12, "FANOUT_END: N_UARTA_RX's 330R pad", False, not (rpad and RR.fanout_end_ok(ISL, can, rpad[0])))

print("%d of %d as expected" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)
