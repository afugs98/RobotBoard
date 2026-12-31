#!/usr/bin/env python3
"""Self-test for rule R5 (r5_rule.py), fix pass 2 (checker must-fix 1). KiCad's bundled Python:

    test_r5.py [board]          # default: the repo board; nothing is saved

Adds test tracks to the board in memory: a guarded H7_HB track from R1506's H7_HB pad, straight up (-y), and an
aggressor beside it, then runs r5_check and looks only at the problems that name the test aggressor. The aggressor is
on PUMP_GH (an aggressor net whose real copper is ~200 mm away), so the board's own parts near R1506 don't mix in; the
checker used SCK_E, the rule is the same for any aggressor. The checker's cases: one 40 mm segment from the pad with the aggressor parallel at 0.2 mm edge
gap, 15-35 mm out (before fix pass 2 the whole segment was waived: 0 problems), and the same split at 1 mm and at 3 mm.
Plus: an aggressor via; (fix pass 3) an SCK_E track 0.3 mm beside R1506's pad 2, with no H7_HB track, which only the
guarded-pad check catches; controls that must pass (aggressor 1.0 mm away; a guarded track that stops short; at R602,
a HEARTBEAT_SEL track that passes ESP4's pad only inside its own pad waiver). Routing stage (checker carry-overs):
GUARD_ESC's size (an aggressor meeting the guarded track 0.6 mm past the pad outline fails, at 0.3 mm it's waived) and
the aggressor-track own-pad waiver (an ESP4 track ending 0.35 mm past its own pad is waived, 0.65 mm fails). 12 cases. Exit 1 if any case goes the wrong way.
MainBoardRouteSmall fixes: works on a routed board too (the test nets' real copper near the test pads is taken out
first, in memory).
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


# fix pass 3: two more nets' own pads. R602 is a 3-pad link with HEARTBEAT_SEL (guarded) on pad 2 and ESP4
# (aggressor) on pad 1, 1.25 mm apart: a guarded track that leaves pad 2 along its ESP4 side meets pad 1's band only
# inside its own pad waiver. SCK_E for the pad case, as the checker asked; its real pads are far from R1506.
SN = "SCK_E"
S_ = [n for n in b.GetNetsByNetcode().values() if n.GetNetname().split("/")[-1] == SN][0].GetNetCode()
pd2 = [q for q in fps["R602"].Pads() if q.GetNumber() == "2"][0]
H = pd2.GetNetCode()
Q0 = pd2.GetPosition()
sg = 1 if [q for q in fps["R602"].Pads() if q.GetNumber() == "1"][0].GetPosition().y > Q0.y else -1


def r602(x, y):                                # mm from R602 pad 2's centre, y towards pad 1
    return (Q0.x + mm(x), Q0.y + sg * mm(y))


hw_ = pad.GetBoundingBox().GetWidth() / 2      # R1506 pad 2's half-width (nm)
hh_ = p.ToMM(pad.GetBoundingBox().GetHeight()) / 2   # its half-height (mm), along the test track
pd1 = [q for q in fps["R602"].Pads() if q.GetNumber() == "1"][0]
E_ = pd1.GetNetCode()                            # ESP4
P1 = pd1.GetPosition()
w1 = p.ToMM(pd1.GetBoundingBox().GetWidth()) / 2  # pad 1's half-width (mm)


def esc_case(gap_from_outline):
    """Routing stage (checker carry-over): GUARD_ESC's size. An aggressor stub just inside the band (0.842 mm
    centre to centre, so it meets the guarded track over +-0.06 mm), level with a point gap_from_outline mm past
    the pad's outline on the guarded track."""
    a = hh_ + gap_from_outline
    return [trk(G, at(0, 0), at(40, 0)), trk(A, at(a - 0.01, 0.842), at(a + 0.01, 0.842))]


def own_pad_case(x_end):
    """The aggressor-track own-pad waiver, at R602: an ESP4 track from its pad 1 out to x_end mm (from the pad's
    centre), and a HEARTBEAT_SEL track 1.3 mm out, which clears pad 1 itself by 0.85 mm."""
    return [trk(E_, (P1.x, P1.y), (P1.x + mm(x_end), P1.y)),
            trk(H, (P1.x + mm(1.3), P1.y - mm(1.0)), (P1.x + mm(1.3), P1.y + mm(1.0)))]

# MainBoardRouteSmall fixes (checker on 03c9070, finding 12): on a routed board the test nets' own real copper near
# the test spots (R1506's H7_HB track, PUMP_GH, SCK_E, HEARTBEAT_SEL, ESP4) mixed into the cases: the GUARD_ESC 0.3 mm
# case met the real H7_HB track at (242.45, 48.88). So their real tracks and vias within FIX_R of the test pads are
# taken out first, in memory (nothing is saved); on the placed board there are none.
FIX_R = mm(45)
TEST_NETS = {G, A, S_, H, E_}
_cleared = [t for t in b.GetTracks() if t.GetNetCode() in TEST_NETS and any(
    (t.GetPosition() - c).EuclideanNorm() < FIX_R or (t.GetStart() - c).EuclideanNorm() < FIX_R
    or (t.GetEnd() - c).EuclideanNorm() < FIX_R for c in (P0, Q0, P1))]
for _t in _cleared:
    b.Remove(_t)
print("fixture: %d real tracks and vias of the test nets near the test pads taken out (in memory)" % len(_cleared))

CASES = [
    # name, builder, aggressor net, expect a problem naming its track / via, none, or only waived points
    ("one 40 mm segment, aggressor at 0.2 mm gap 15-35 mm out", lambda: [trk(G, at(0, 0), at(40, 0)),
                                                                     trk(A, at(15, 0.4), at(35, 0.4))], AN, "track"),
    ("split at 1 mm", lambda: [trk(G, at(0, 0), at(1, 0)), trk(G, at(1, 0), at(40, 0)),
                               trk(A, at(15, 0.4), at(35, 0.4))], AN, "track"),
    ("split at 3 mm", lambda: [trk(G, at(0, 0), at(3, 0)), trk(G, at(3, 0), at(40, 0)),
                               trk(A, at(15, 0.4), at(35, 0.4))], AN, "track"),
    ("aggressor via 0.2 mm off the track, 20 mm out", lambda: [trk(G, at(0, 0), at(40, 0)), via(A, at(20, 0.6))],
     AN, "via"),
    ("SCK_E track 0.3 mm beside R1506 pad 2, no SCK_E pad near", lambda: [
        trk(S_, (P0.x + hw_ + mm(0.3 + 0.1), P0.y - mm(1.0)), (P0.x + hw_ + mm(0.3 + 0.1), P0.y + mm(1.0)))],
     SN, "track"),
    ("control: aggressor 1.0 mm away (edge to edge)", lambda: [trk(G, at(0, 0), at(40, 0)),
                                                              trk(A, at(15, 1.2), at(35, 1.2))], AN, None),
    ("control: guarded track stops 5 mm short", lambda: [trk(G, at(0, 0), at(10, 0)),
                                                        trk(A, at(15, 0.4), at(35, 0.4))], AN, None),
    ("control: R602, near ESP4's pad only inside the own-pad waiver", lambda: [
        trk(H, r602(0, 0.3), r602(0.4, 0.3)), trk(H, r602(0.4, 0.3), r602(0.4, -2.0))], "ESP4", "waived"),
]
# routing stage (checker carry-overs); "trackonly": only the guarded TRACK's problems count (the stub is also inside
# R1506's own pad band, which the pad check rightly flags; that isn't what these cases test)
CASES += [
    ("GUARD_ESC: aggressor meets the track 0.6 mm past the pad outline", lambda: esc_case(0.6), AN, "track@"),
    ("GUARD_ESC: aggressor meets the track 0.3 mm past the pad outline", lambda: esc_case(0.3), AN, "waived@"),
    ("aggressor own-pad waiver: ESP4 track ends 0.35 mm past its pad", lambda: own_pad_case(w1 + 0.35), "ESP4",
     "waived"),
    ("aggressor own-pad waiver: ESP4 track ends 0.65 mm past its pad", lambda: own_pad_case(w1 + 0.65), "ESP4",
     "track"),
]
bad = 0
for name, build, an, want in CASES:
    probs, waived, _, _ = run(build())
    mine = [s for s in probs if " of %s " % an in s]
    if want.endswith("@") if want else False:
        mine = [s for s in mine if " track within " in s and " pad " not in s.split(" of ")[0]]
        want = want[:-1]
    if want == "waived":
        ok = not mine and waived > 0
    elif want:
        ok = any(" of %s %s " % (an, want) in s for s in mine)
    else:
        ok = not mine
    bad += not ok
    print("%-4s %-62s problems %d, waived points %d%s" % ("ok" if ok else "FAIL", name, len(mine), waived,
                                                          ("  e.g. " + mine[0]) if mine else ""))
print("R5 self-test: %d of %d as expected" % (len(CASES) - bad, len(CASES)))
sys.exit(1 if bad else 0)
