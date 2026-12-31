#!/usr/bin/env python3
"""MainBoardSixLayerTrial (2026-12-31): self-test for the six-layer parts of the checks, in memory.

    test_six_layer.py <six-layer routed board>        # KiCad's bundled Python, zones filled; nothing is saved

  1 must FAIL: WIDTH on a GATE_12V In2.Cu track cut to 0.40 mm. On 0.5 oz inner copper 0.40 mm carries 0.46 A
    (IPC-2221 internal), under the 0.5 A that cut carries; outer, 0.40 mm would pass (the base floor).
  2 control, must PASS: the same In2.Cu track at 0.50 mm, which carries 0.53 A inner.
  3 must FAIL: INNER, a PACK_PROT (Power class) track copied onto In2.Cu.
  4 control, must PASS: WIDTH on GATE_12V as routed.
Exit 1 if any case goes the wrong way.
"""
import os
import sys

BOARD = sys.argv[1]
sys.argv = [sys.argv[0], "--board=" + BOARD]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pcbnew as p           # noqa: E402
import route_board as RB     # noqa: E402
import route_rules as RR     # noqa: E402

b = p.LoadBoard(BOARD)
b.BuildConnectivity()
bad = 0


def width_fails(net):
    f, _, _ = RR.width_rule(b, {net})
    return bool(f), [ln for ln in RR.LAST_BAD]


def case(n, what, must_fail, failed, detail=""):
    global bad
    ok = failed == must_fail
    bad += not ok
    print("%2d %-4s %-70s %s %s" % (n, "ok" if ok else "BAD", what, "fails" if failed else "passes", detail))


f4, _ = width_fails("GATE_12V")
case(4, "WIDTH on GATE_12V as routed", False, f4)
segs = [t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and RB.short(t.GetNetname()) == "GATE_12V"
        and t.GetLayer() == p.In2_Cu and t.GetLength() > p.FromMM(3)]
if not segs:
    print("no GATE_12V In2.Cu segment longer than 3 mm on this board")
    sys.exit(1)
t = max(segs, key=lambda s: s.GetLength())
w0 = t.GetWidth()
t.SetWidth(p.FromMM(0.40))
f1, lb = width_fails("GATE_12V")
case(1, "GATE_12V In2.Cu segment at 0.40 mm (%.1f mm long)" % p.ToMM(t.GetLength()), True, f1,
     "; ".join("%.2f < %.2f" % (p.ToMM(x[1].GetWidth()), x[2]) for x in lb[:2]))
t.SetWidth(p.FromMM(0.50))
f2, _ = width_fails("GATE_12V")
case(2, "the same In2.Cu segment at 0.50 mm (0.53 A inner, IPC)", False, f2,
     "; ".join("%.2f < %.2f %s" % (p.ToMM(x[1].GetWidth()), x[2], x[1].GetLayerName()) for x in RR.LAST_BAD[:3]))
t.SetWidth(w0)
pp = [s for s in b.GetTracks() if s.Type() == p.PCB_TRACE_T and RB.short(s.GetNetname()) == "PACK_PROT"][0]
c = p.PCB_TRACK(b)
c.SetStart(pp.GetStart())
c.SetEnd(pp.GetEnd())
c.SetWidth(pp.GetWidth())
c.SetLayer(p.In2_Cu)
c.SetNetCode(pp.GetNetCode())
b.Add(c)
power = {n.GetNetCode() for n in b.GetNetsByNetcode().values() if RB.wclass(n.GetNetname()) in ("p10", "p20")}
inner = [s for s in b.GetTracks() if s.Type() == p.PCB_TRACE_T and s.GetLayer() in RR.inner_sig(b)
         and (RB.short(s.GetNetname()) in RB.GUARDED or s.GetNetCode() in power)]
case(3, "INNER: a PACK_PROT track copied onto In2.Cu", True, bool(inner), "%d found" % len(inner))
b.Remove(c)
print("six-layer self-test: %d of 4 as expected" % (4 - bad))
sys.exit(1 if bad else 0)
