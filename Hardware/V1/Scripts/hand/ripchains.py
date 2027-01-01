#!/usr/bin/env python3
"""MainBoardMerge5 1b, hand step: clear a corridor for a floored net that route_board's --ripold won't help (it
never routes floored nets). Takes out, in place, every whole signal chain (route_board.old_chains: pad or junction
to pad or junction) that touches the box, of any net ripold itself may rip: not R5's guarded or one-layer nets, not
Power-class, plane, switch-node, floored or hand-drawn nets, and only if every item is signal copper (tracks up to
0.20 mm, vias up to 0.50 mm). The nets it took copper from go on the next route_board --only list. KiCad mm:

    ripchains.py <board> x0,y0,x1,y1[;x0,y0,x1,y1...] [--keep=A,B]
    ripchains.py <board> --along=NET@<ref board>:D [--keep=A,B]

--along: the boxes are NET's tracks and vias on the ref board (its old route), each grown by D mm: the chains in the
way of a route along the old line at a wider clearance.

Used for TRK_FUSED (F1101.2 to the Q1101 side, 1.4 mm at F1101's 4 A trip) and for CON_AUX_RAW (Field24, 0.25 mm
clearance, 163 mm from J702.4 to R749.1): see run_merge5_1b.sh.
"""
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOARD = os.path.abspath(sys.argv[1])
SPEC = sys.argv[2]
keep = set()
for a in sys.argv[3:]:
    if a.startswith("--keep="):
        keep |= set(a[7:].split(","))
sys.argv = [sys.argv[0], "--board=" + BOARD]
sys.path.insert(0, HERE)
import pcbnew as p  # noqa: E402

import route_board as RB  # noqa: E402
import route_width as W  # noqa: E402

b = p.LoadBoard(BOARD)
nets = {c: RB.short(n.GetNetname()) for c, n in b.GetNetsByNetcode().items() if c > 0}
full = {c: n.GetNetname() for c, n in b.GetNetsByNetcode().items() if c > 0}
hand = RB.norip_nets()
guard = set(RB.GUARDED) | set(getattr(RB, "GUARDED_2L", ()))


def kept_out(c):
    s = nets[c]
    return (s in guard or s in keep or s in hand or s in RB.PLANE_NETS or s in RB.SW_NETS or W.has_floor(s)
            or RB.wclass(full[c]) in ("p10", "p20") or (s.startswith("WS") and s.endswith("_PWR")))


def mkbox(x0, y0, x1, y1):
    return p.BOX2I(p.VECTOR2I(p.FromMM(x0), p.FromMM(y0)), p.VECTOR2I(p.FromMM(x1 - x0), p.FromMM(y1 - y0)))


if SPEC.startswith("--along="):
    nn, _, rest = SPEC[8:].partition("@")
    refb, _, dd = rest.rpartition(":")
    D = float(dd)
    rb = p.LoadBoard(refb)
    boxes = []
    for t in rb.GetTracks():
        if t.GetNetname().split("/")[-1] == nn:
            bb = t.GetBoundingBox()
            boxes.append(mkbox(p.ToMM(bb.GetX()) - D, p.ToMM(bb.GetY()) - D, p.ToMM(bb.GetRight()) + D,
                               p.ToMM(bb.GetBottom()) + D))
    print("%d boxes along %s's copper on %s, grown %.2f mm" % (len(boxes), nn, refb, D))
else:
    boxes = [mkbox(*(float(v) for v in q.split(","))) for q in SPEC.split(";")]


class _Any:
    def Intersects(self, bb):
        return any(bx.Intersects(bb) for bx in boxes)


box = _Any()
cand = sorted({t.GetNetCode() for t in b.GetTracks() if t.GetNetCode() > 0 and box.Intersects(t.GetBoundingBox())
               and not kept_out(t.GetNetCode())}, key=lambda c: nets[c])
pads_of = {}
for fp in b.GetFootprints():
    for pd in fp.Pads():
        pads_of.setdefault(pd.GetNetCode(), []).append(pd)
trash, out, skipped = [], {}, {}
for c in cand:
    for items, bb in RB.old_chains(b, c, pads_of.get(c, [])):
        if not any(box.Intersects(it.GetBoundingBox()) for it in items):
            continue
        wide = [it for it in items if (it.Type() == p.PCB_VIA_T and p.ToMM(it.GetWidth(p.F_Cu)) > 0.50 + 1e-6) or
                (it.Type() == p.PCB_TRACE_T and p.ToMM(it.GetWidth()) > 0.20 + 1e-6)]
        if wide:
            skipped[nets[c]] = skipped.get(nets[c], 0) + 1
            continue
        for it in items:
            if all(it is not x for x in trash):
                b.Remove(it)
                trash.append(it)
                out[nets[c]] = out.get(nets[c], 0) + 1
hard = sorted({nets[t.GetNetCode()] for t in b.GetTracks() if t.GetNetCode() > 0 and
               box.Intersects(t.GetBoundingBox()) and kept_out(t.GetNetCode())})
print("took out %d items of %d nets: %s" % (len(trash), len(out), ", ".join("%s %d" % kv for kv in sorted(out.items()))))
print("chains left (not all signal copper): %s" % (", ".join("%s %d" % kv for kv in sorted(skipped.items())) or "none"))
print("kept-out nets with copper in the box: %s" % ", ".join(hard))
print("ONLY " + ",".join(sorted(out)))
b.Save(BOARD)
