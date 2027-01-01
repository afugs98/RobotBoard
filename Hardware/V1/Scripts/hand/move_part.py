#!/usr/bin/env python3
"""MainBoardMerge5, hand step: move one part and take out the copper chains that ended on its pads (route_board
.old_chains), so route_board.py --only can join it again. KiCad's bundled Python, in place on the board:

    move_part.py <board> REF X Y ROT [--check=NET:MM,...]

X, Y in KiCad mm (board mm + 50). --check prints, for the pads of the moved part, the nearest copper of each listed
net (edge to edge), e.g. --check=CON_LO:1.0 to confirm a high-Z pad keeps R3's 1 mm from a Power net. Saves the
board and prints the nets touched.
"""
import math
import os
import sys

BOARD = os.path.abspath(sys.argv[1])
REF, X, Y, ROT = sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
OPTS = dict(a[2:].split("=", 1) for a in sys.argv[6:] if a.startswith("--") and "=" in a)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0], "--board=" + BOARD]
sys.path.insert(0, os.path.dirname(HERE))
import pcbnew as p  # noqa: E402

import route_board as RB  # noqa: E402

mm, MM = p.ToMM, p.FromMM
b = p.LoadBoard(BOARD)
fp = [f for f in b.GetFootprints() if f.GetReference() == REF][0]
pads = [pd for f in b.GetFootprints() for pd in f.Pads()]
take = {}
for pd in fp.Pads():
    code = pd.GetNetCode()
    if code <= 0:
        continue
    for items, _ in RB.old_chains(b, code, [q for q in pads if q.GetNetCode() == code]):
        for it in items:
            pts = [it.GetPosition()] if it.Type() == p.PCB_VIA_T else [it.GetStart(), it.GetEnd()]
            acc = (it.GetWidth(p.F_Cu) if it.Type() == p.PCB_VIA_T else it.GetWidth()) // 2
            if any(pd.HitTest(v, acc) for v in pts):     # a track end inside the pad's copper, by its own width
                for it2 in items:
                    take[it2.m_Uuid.AsString()] = it2
                break
nets = sorted({it.GetNetname().split("/")[-1] for it in take.values()})
for it in take.values():
    b.Remove(it)
q0, r0 = fp.GetPosition(), fp.GetOrientationDegrees()
fp.SetOrientationDegrees(ROT)
fp.SetPosition(p.VECTOR2I(MM(X), MM(Y)))
print("%s: (%.2f, %.2f) rot %.0f -> (%.2f, %.2f) rot %.0f; took out %d items on %s" % (
    REF, mm(q0.x), mm(q0.y), r0, X, Y, ROT, len(take), ", ".join(nets) or "nothing"))
for spec in [s for s in OPTS.get("check", "").split(",") if s]:
    net, _, need = spec.partition(":")
    need = float(need or 0)
    for pd in fp.Pads():
        bb = pd.GetBoundingBox()
        r = (mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetRight()), mm(bb.GetBottom()))
        best = 99.0
        for t in b.GetTracks():
            if t.GetNetname().split("/")[-1] != net:
                continue
            s = RB._seg(t)
            # distance from the segment to the pad's box, sampled along the segment (fine for a check)
            for k in range(21):
                x = s[0] + (s[2] - s[0]) * k / 20
                y = s[1] + (s[3] - s[1]) * k / 20
                dx = max(r[0] - x, 0, x - r[2])
                dy = max(r[1] - y, 0, y - r[3])
                best = min(best, math.hypot(dx, dy) - s[4])
        print("  %s.%s (%s): nearest %s copper %.2f mm%s" % (REF, pd.GetNumber(), pd.GetNetname().split("/")[-1], net,
                                                             best, "" if best >= need else "  < %.2f" % need))
p.ZONE_FILLER(b).Fill(b.Zones())
p.SaveBoard(BOARD, b)
print("saved %s" % BOARD)
