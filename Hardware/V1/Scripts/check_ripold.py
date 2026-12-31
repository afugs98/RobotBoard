#!/usr/bin/env python3
"""MainBoardFinish4 (coordinator): the check on route_board.py --ripold. KiCad's bundled Python:

    check_ripold.py <board before the run> <board after> <router log> [--selftest]

Fails (exit 1) if any net ends with more open islands than it had before the run: above all a net whose old copper
ripold took out (the log's "ripold ripped nets" line) and left open or worse. Open islands are counted as the router
counts them (route_board.open_islands: zone fills included, deferred socket stubs left out). --selftest adds two
cases on the after board: it against itself must pass, and with one track of a ripped net taken out (in memory)
it must fail.
"""
import os
import re
import sys

BEFORE, AFTER, LOG = (os.path.abspath(a) for a in sys.argv[1:4])
SELF = "--selftest" in sys.argv
HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0], "--board=" + AFTER]
sys.path.insert(0, HERE)
import pcbnew as p  # noqa: E402

import route_board as RB  # noqa: E402


class Lite:
    """What open_islands needs of the router's model: the board and the net names (the plane nets are never ripped,
    and their islands are left out here)."""
    def __init__(self, b):
        self.b = b
        self.nets = {k: RB.short(v.GetNetname()) for k, v in b.GetNetsByNetcode().items() if k > 0}


def counts(b):
    p.ZONE_FILLER(b).Fill(b.Zones())
    b.BuildConnectivity()
    L = Lite(b)
    return {L.nets[c]: len(RB.open_islands(L, c)) for c in L.nets
            if L.nets[c] not in RB.PLANE_NETS and not L.nets[c].startswith("unconnected")}


def compare(c0, c1, ripped):
    worse = sorted(n for n in c1 if c1[n] > c0.get(n, 0))
    return worse, [n for n in worse if n in ripped]


txt = open(LOG).read()
m = re.findall(r"^ripold ripped nets \(kept units\): (.*)$", txt, re.M)
ripped = set(m[-1].split(",")) - {""} if m else set()
unstable = "RIPOLD UNSTABLE" in txt
b0, b1 = p.LoadBoard(BEFORE), p.LoadBoard(AFTER)
c0, c1 = counts(b0), counts(b1)
worse, wr = compare(c0, c1, ripped)
print("ripped nets in the log: %d (%s)" % (len(ripped), ",".join(sorted(ripped))))
print("open islands, ripped nets: before %d, after %d" % (sum(c0.get(n, 0) for n in ripped),
                                                          sum(c1.get(n, 0) for n in ripped)))
print("open islands, all nets: before %d, after %d" % (sum(c0.values()), sum(c1.values())))
print("nets worse than before: %d%s" % (len(worse), (": " + ", ".join(
    "%s %d -> %d%s" % (n, c0.get(n, 0), c1[n], " (ripped)" if n in ripped else "") for n in worse)) if worse else ""))
ok = not worse and not unstable
if unstable:
    print("the log says RIPOLD UNSTABLE")
res = []
if SELF:
    # must pass: the after board against itself
    w_, _ = compare(c1, c1, ripped)
    res.append(("after against itself passes", not w_))
    # must fail: one track of a ripped net (else of any joined net with tracks) taken out, in memory
    pick = sorted(ripped) or sorted(n for n in c1 if c1[n] == 0)
    hit = None
    L = Lite(b1)
    code = {v: k for k, v in L.nets.items()}
    for n in pick:
        if n not in code:
            continue
        for t in [t for t in b1.GetTracks() if t.GetNetCode() == code[n] and t.Type() == p.PCB_TRACE_T]:
            b1.Remove(t)
            b1.BuildConnectivity()
            if len(RB.open_islands(L, code[n])) > c1[n]:
                hit = n
                break
            b1.Add(t)
        if hit:
            break
    if hit:
        c2 = counts(b1)
        w2, _ = compare(c1, c2, ripped)
        res.append(("one track of %s taken out fails" % hit, hit in w2))
    else:
        res.append(("one track taken out fails (no net found to plant it on)", False))
    for name, good in res:
        print("selftest %-60s %s" % (name, "ok" if good else "BAD"))
print("check_ripold: %s" % ("PASS" if ok else "FAIL"))
sys.exit(0 if ok and all(g for _, g in res) else 1)
