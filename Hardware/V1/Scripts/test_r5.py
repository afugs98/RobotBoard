#!/usr/bin/env python3
"""Self-test for rule R5 (r5_rule.py), fix pass 2 (checker must-fix 1). KiCad's bundled Python:

    test_r5.py [board]          # default: the repo board; nothing is saved

Adds test tracks to the board in memory: a guarded H7_HB track from R1506's H7_HB pad, straight up (-y), and an
aggressor beside it, then runs r5_check and looks only at the problems that name the test aggressor. The aggressor is
on PUMP_GH (an aggressor net whose real copper is ~200 mm away), so the board's own parts near R1506 don't mix in; the
checker used SCK_E, the rule is the same for any aggressor. The checker's cases: one 40 mm segment from the pad with the aggressor parallel at 0.2 mm edge
gap, 15-35 mm out (before fix pass 2 the whole segment was waived: 0 problems), and the same split at 1 mm and at 3 mm.
Plus: an aggressor via; controls that must pass (aggressor 1.0 mm away; a guarded track that stops short; an
aggressor that only meets the guarded track within the pad waiver). Exit 1 if any case goes the wrong way.
"""
import os
import sys

import pcbnew as p

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import r5_rule  # noqa: E402

BOARD = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "RobotBoardV1.kicad_pcb")
b = p.LoadBoard(BOARD)
fps = {f.GetReference(): f for f in b.GetFootprints()}
pad = [pd for pd in fps["R1506"].Pads() if pd.GetNetname().split("/")[-1] == "H7_HB"][0]
G = pad.GetNetCode()
AN = "PUMP_GH"
A = [n for n in b.GetNetsByNetcode().values() if n.GetNetname().split("/")[-1] == AN][0].GetNetCode()
P0 = pad.GetPosition()
mm = p.FromMM


def trk(net, a, c, w=0.2):
    t = p.PCB_TRACK(b)
    t.SetStart(p.VECTOR2I(int(a[0]), int(a[1]))); t.SetEnd(p.VECTOR2I(int(c[0]), int(c[1])))
    t.SetWidth(mm(w)); t.SetLayer(p.F_Cu); t.SetNetCode(net); b.Add(t)
    return t


def via(net, c):
    v = p.PCB_VIA(b)
    v.SetPosition(p.VECTOR2I(int(c[0]), int(c[1]))); v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3))
    v.SetLayerPair(p.F_Cu, p.B_Cu); v.SetNetCode(net); b.Add(v)
    return v


def run(items):
    try:
        return r5_rule.r5_check(b)
    finally:
        for it in items:
            b.Remove(it)


dx, dy = 0, -1                                 # up, as the checker's test


def at(along, side):                           # mm along the track from the pad, mm to its side
    return (P0.x + mm(along) * dx - mm(side) * dy, P0.y + mm(along) * dy + mm(side) * dx)


CASES = [
    # name, builder, expect a problem naming the test aggressor's track / via, none, or only waived points
    ("one 40 mm segment, aggressor at 0.2 mm gap 15-35 mm out", lambda: [trk(G, at(0, 0), at(40, 0)),
                                                                     trk(A, at(15, 0.4), at(35, 0.4))], "track"),
    ("split at 1 mm", lambda: [trk(G, at(0, 0), at(1, 0)), trk(G, at(1, 0), at(40, 0)),
                               trk(A, at(15, 0.4), at(35, 0.4))], "track"),
    ("split at 3 mm", lambda: [trk(G, at(0, 0), at(3, 0)), trk(G, at(3, 0), at(40, 0)),
                               trk(A, at(15, 0.4), at(35, 0.4))], "track"),
    ("aggressor via 0.2 mm off the track, 20 mm out", lambda: [trk(G, at(0, 0), at(40, 0)), via(A, at(20, 0.6))],
     "via"),
    ("control: aggressor 1.0 mm away (edge to edge)", lambda: [trk(G, at(0, 0), at(40, 0)),
                                                              trk(A, at(15, 1.2), at(35, 1.2))], None),
    ("control: guarded track stops 5 mm short", lambda: [trk(G, at(0, 0), at(10, 0)),
                                                        trk(A, at(15, 0.4), at(35, 0.4))], None),
    ("control: aggressor meets it only inside the pad waiver", lambda: [trk(G, at(0, 0), at(40, 0)),
                                                                       trk(A, at(0.05, 0.5), at(0.15, 0.5))], "waived"),
]
bad = 0
for name, build, want in CASES:
    probs, waived, _, _ = run(build())
    mine = [s for s in probs if " of %s " % AN in s]
    if want == "waived":
        ok = not mine and waived > 0
    elif want:
        ok = any(" of %s %s " % (AN, want) in s for s in mine)
    else:
        ok = not mine
    bad += not ok
    print("%-4s %-58s problems %d, waived points %d%s" % ("ok" if ok else "FAIL", name, len(mine), waived,
                                                          ("  e.g. " + mine[0]) if mine else ""))
print("R5 self-test: %d of %d as expected" % (len(CASES) - bad, len(CASES)))
sys.exit(1 if bad else 0)
