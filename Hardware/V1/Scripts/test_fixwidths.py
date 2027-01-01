#!/usr/bin/env python3
"""MainBoardMerge5 1b (the coordinator, on CheckMerge5's finding 9): self-test for route_board.fix_widths when its
re-route fails. KiCad's bundled Python; nothing is saved, and nothing is routed:

    test_fixwidths.py <board> [NET] [--scripts=DIR]

NET (default SENS_VIN) is a net with a width floor. The test narrows the net's longest track to 0.15 mm, so
route_rules.width_rule finds it below its need, and stubs two things in route_board: _cell_ok says no cell is free
(so the track can't be widened in place and is taken out), and route_net adds one track of the net and reports one
island failed. Then fix_widths runs once.

  1 the width check found the narrowed track and took it out (the stub re-route ran)
  2 after fix_widths, the net's copper is exactly what it was before: the narrowed track is back, and the stub's new
    track is gone (the Merge5 fix: before it, the failed re-route's copper stayed beside the put-back copper, and
    3V3 kept ~430 overlapping items in the first Merge5 run)
  3 fix_widths still reports the narrowed track as a WIDTH failure left

--scripts=DIR imports route_board and its modules from another Scripts folder, such as 8e4ecd2's (git archive), to
show the test fails on the code before the fix. Exit 1 if any case goes the wrong way.
"""
import os
import sys

args = [a for a in sys.argv[1:] if not a.startswith("--")]
opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
BOARD = os.path.abspath(args[0])
NET = args[1] if len(args) > 1 else "SENS_VIN"
HERE = os.path.abspath(opts.get("scripts", os.path.dirname(os.path.abspath(__file__))))
sys.argv = [sys.argv[0], "--board=" + BOARD, "--only=" + NET]
sys.path.insert(0, HERE)
import pcbnew as p  # noqa: E402

import route_board as RB  # noqa: E402

print("route_board from %s" % os.path.dirname(os.path.abspath(RB.__file__)))
res = []


def case(n, text, got, note=""):
    res.append(bool(got))
    print("%2d %-4s %-84s%s" % (n, "ok" if got else "BAD", text, " (%s)" % note if note else ""))


def copper(b, code):
    out = []
    for t in b.GetTracks():
        if t.GetNetCode() != code:
            continue
        if t.Type() == p.PCB_VIA_T:
            q = t.GetPosition()
            out.append((-1, q.x, q.y, t.GetWidth(p.F_Cu)))   # -1: a via (sorts with the layer ids)
        else:
            out.append((t.GetLayer(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y, t.GetWidth()))
    return sorted(out)


b = p.LoadBoard(BOARD)
p.ZONE_FILLER(b).Fill(b.Zones())
b.BuildConnectivity()
code = [c for c, n in b.GetNetsByNetcode().items() if n.GetNetname().split("/")[-1] == NET][0]
tr = [t for t in b.GetTracks() if t.GetNetCode() == code and t.Type() == p.PCB_TRACE_T]
if not tr:
    raise SystemExit("%s has no tracks on this board" % NET)
victim = max(tr, key=lambda t: t.GetLength())
victim.SetWidth(p.FromMM(0.15))
print("%s: narrowed its longest track, %s (%.2f,%.2f)-(%.2f,%.2f), %.1f mm, to 0.15 mm" % (
    NET, b.GetLayerName(victim.GetLayer()), p.ToMM(victim.GetStart().x), p.ToMM(victim.GetStart().y),
    p.ToMM(victim.GetEnd().x), p.ToMM(victim.GetEnd().y), p.ToMM(victim.GetLength())))
b.BuildConnectivity()
M = RB.Model(b)
before = copper(b, code)
calls = []


def stub_route_net(M_, net, log):
    """One new track of the net beside the victim, then report one island failed."""
    t = p.PCB_TRACK(M_.b)
    s = victim.GetStart()
    t.SetStart(p.VECTOR2I(s.x + p.FromMM(0.5), s.y + p.FromMM(0.5)))
    t.SetEnd(p.VECTOR2I(s.x + p.FromMM(2.5), s.y + p.FromMM(0.5)))
    t.SetWidth(p.FromMM(0.40))
    t.SetLayer(victim.GetLayer())
    t.SetNetCode(net)
    M_.b.Add(t)
    calls.append(net)
    return 0, 1


RB._cell_ok = lambda *a, **k: False
RB.route_net = stub_route_net
log = []
left = RB.fix_widths(M, code, log, rounds=1)
after = copper(b, code)
case(1, "the narrowed track was taken out and the (stub) re-route ran", bool(calls), "%d call(s)" % len(calls))
extra = [x for x in after if x not in before]
missing = [x for x in before if x not in after]
case(2, "after the failed re-route, the net's copper is exactly what it was", not extra and not missing and
     len(after) == len(before), "%d items before, %d after: %d extra, %d missing" % (len(before), len(after), len(extra),
                                                                              len(missing)))
case(3, "the narrowed track is still reported as a WIDTH failure left", any("0.15 mm" in s_ for s_ in left),
     "; ".join(left[:2]))
for l_ in log:
    print("   log: " + l_)
print("%d of %d cases ok" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)
