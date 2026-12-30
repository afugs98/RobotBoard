#!/usr/bin/env python3
"""MainBoardFreeroute (2026-12-30): the guarded nets (R5) and WSn_PWR each one connected island (KiCad connectivity,
zone fills included, socket pads left out: their stubs wait on purpose), and the placement against a reference
board (every footprint's position, angle and side).

    freeroute_islands.py <board.kicad_pcb> [<reference.kicad_pcb>]      (KiCad's bundled Python; reads only)
"""
import os
import re
import sys

BOARD = sys.argv[1]
REF = sys.argv[2] if len(sys.argv) > 2 else None
sys.argv = [sys.argv[0], "--board=" + BOARD]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew as p          # noqa: E402
import route_board as RB    # noqa: E402

b = p.LoadBoard(BOARD)
p.ZONE_FILLER(b).Fill(b.Zones())
b.BuildConnectivity()
conn = b.GetConnectivity()
fails = 0
want = sorted(RB.GUARDED) + ["WS%d_PWR" % n for n in (1, 2, 3, 4)]
for name in want:
    pads = [pd for fp in b.GetFootprints() if fp.GetReference() not in RB.FANOUT_SOCKETS for pd in fp.Pads()
            if RB.short(pd.GetNetname()) == name]
    ids = {pd.m_Uuid.AsString(): k for k, pd in enumerate(pads)}
    par = list(range(len(pads)))

    def f(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    for k, pd in enumerate(pads):
        for o in conn.GetConnectedItems(pd):
            j = ids.get(o.m_Uuid.AsString())
            if j is not None:
                par[f(k)] = f(j)
    n = len({f(k) for k in range(len(pads))})
    ok = n <= 1
    fails += not ok
    print("%-14s %2d pads (socket pads left out): %d island%s%s" % (name, len(pads), n, "" if n == 1 else "s",
                                                                  "" if ok else "  FAIL"))
if REF:
    r = p.LoadBoard(REF)
    a = {fp.GetReference(): fp for fp in b.GetFootprints()}
    moved = []
    for fp in r.GetFootprints():
        q = a.get(fp.GetReference())
        if q is None or q.GetPosition() != fp.GetPosition() or q.GetOrientationDegrees() != fp.GetOrientationDegrees() \
                or q.GetLayer() != fp.GetLayer():
            moved.append(fp.GetReference())
    extra = set(a) - {fp.GetReference() for fp in r.GetFootprints()}
    print("placement vs %s: %d footprints, %d moved or missing, %d extra%s" % (
        os.path.basename(REF), len(a), len(moved), len(extra), (": " + " ".join(moved[:10])) if moved else ""))
    fails += bool(moved or extra)
if REF:
    def gset(bd):
        out = set()
        for t in bd.GetTracks():
            if RB.short(t.GetNetname()) in RB.GUARDED:
                if t.Type() == p.PCB_VIA_T:
                    out.add(("via", RB.short(t.GetNetname()), t.GetPosition().x, t.GetPosition().y, t.GetWidth(p.F_Cu)))
                else:
                    a_, c_ = (t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)
                    out.add((t.GetLayer(), RB.short(t.GetNetname()), t.GetWidth(), min(a_, c_), max(a_, c_)))
        return out
    if len(sys.argv) > 3 or os.environ.get("GUARD_REF"):
        g0 = gset(p.LoadBoard(os.environ.get("GUARD_REF")))
        g1 = gset(b)
        print("guarded-net copper vs %s: %d items there, %d here, %d missing, %d new" % (
            os.path.basename(os.environ.get("GUARD_REF")), len(g0), len(g1), len(g0 - g1), len(g1 - g0)))
        fails += bool(g0 ^ g1)
print("islands/placement FAILS: %d" % fails)
sys.exit(1 if fails else 0)
