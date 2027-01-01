#!/usr/bin/env python3
"""MainBoardMerge5 step 4 job 1, hand step: N_UARTA_RX's spare anchor via, in place. KiCad's bundled Python:

    merge5_step4_uarta.py <board>

The via at KiCad (327.825, 119.575) meets copper on F.Cu only (DRC via_dangling). Its F.Cu track,
(328.025, 119.475)-(332.625, 119.025), runs through J1504.4's pad on the way, and that pad joins the net through it.
prune_dangling.py can't do this one: once the via is gone it sees the track's end dangling and takes out the whole
35 mm branch, J1504.4's only link (tried in scratch: N_UARTA_RX 1 of 2 pads joined). So: take out the via, and move
the track's west end to the point on it nearest J1504.4's pad centre, which is inside the pad. The copper left is a
subset of the copper there before, so no clearance changes. Then refill the zones and save.
"""
import math
import sys

import pcbnew as p

B = sys.argv[1]
b = p.LoadBoard(B)
mm = p.FromMM


def short(n):
    return n.split("/")[-1]


def at(q, x, y, tol=0.002):
    return abs(p.ToMM(q.x) - x) < tol and abs(p.ToMM(q.y) - y) < tol


vias = [t for t in b.GetTracks() if t.Type() == p.PCB_VIA_T and short(t.GetNetname()) == "N_UARTA_RX"
        and at(t.GetPosition(), 327.825, 119.575)]
segs = [t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and short(t.GetNetname()) == "N_UARTA_RX"
        and at(t.GetStart(), 328.025, 119.475) and at(t.GetEnd(), 332.625, 119.025)]
pad = [pd for f in b.GetFootprints() if f.GetReference() == "J1504" for pd in f.Pads() if pd.GetNumber() == "4"][0]
assert len(vias) == 1 and len(segs) == 1 and short(pad.GetNetname()) == "N_UARTA_RX", (len(vias), len(segs))
mine = {segs[0].m_Uuid.AsString(), vias[0].m_Uuid.AsString()}     # (SWIG proxies: compare uuids, not objects)
others = [t for t in b.GetTracks() if short(t.GetNetname()) == "N_UARTA_RX" and t.m_Uuid.AsString() not in mine
          and (t.Type() == p.PCB_VIA_T and (t.GetPosition() - segs[0].GetStart()).EuclideanNorm() < mm(0.05)
               or t.Type() == p.PCB_TRACE_T and any((e - segs[0].GetStart()).EuclideanNorm() < mm(0.05)
                                                    for e in (t.GetStart(), t.GetEnd())))]
assert not others, "something else meets the track's west end"
t = segs[0]
s, e, c = t.GetStart(), t.GetEnd(), pad.GetPosition()
vx, vy = e.x - s.x, e.y - s.y
k = max(0.0, min(1.0, ((c.x - s.x) * vx + (c.y - s.y) * vy) / float(vx * vx + vy * vy)))
q = p.VECTOR2I(int(round(s.x + k * vx)), int(round(s.y + k * vy)))
q = p.VECTOR2I(int(round(p.ToMM(q.x) / 0.005)) * mm(0.005), int(round(p.ToMM(q.y) / 0.005)) * mm(0.005))
assert pad.HitTest(q), "the new end isn't inside J1504.4"
print("N_UARTA_RX: via (327.825, 119.575) out; track start (328.025, 119.475) -> (%.3f, %.3f), %.2f mm shorter, "
      "inside J1504.4" % (p.ToMM(q.x), p.ToMM(q.y), p.ToMM((q - s).EuclideanNorm())))
t.SetStart(q)
b.Remove(vias[0])
p.ZONE_FILLER(b).Fill(b.Zones())
b.Save(B)
