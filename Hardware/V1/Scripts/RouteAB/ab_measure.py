#!/usr/bin/env python3
"""RouteAB (2026-12-31): the numbers for one routed board, measured the same way for every run.

    ab_measure.py <scripts dir> <board.kicad_pcb> <out.json>      (KiCad's bundled Python)

<scripts dir> is the Scripts folder whose route_rules / route_board count the islands. Every run is measured with
4082091's (the overlap net graph), whatever code routed it. The board's .kicad_pro must sit beside it.
Reads only; never saves the board.

Counts: stuck islands and their nets (route_rules.stuck_of, as check_routing's ISLANDS and route_stuck.py), the
deferred socket stubs, track length (all, and wide: >= 0.4 mm), vias by size, and one line per stuck island.
"""
import collections
import json
import os
import sys

SCRIPTS, BOARD, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
sys.argv = [sys.argv[0], "--board=" + BOARD]
sys.path.insert(0, SCRIPTS)
import pcbnew as p          # noqa: E402
import route_board as RB    # noqa: E402
import route_rules as RR    # noqa: E402

b = p.LoadBoard(BOARD)
p.ZONE_FILLER(b).Fill(b.Zones())
b.BuildConnectivity()
M = RR.model(b)
stuck, deferred = [], 0
for net, groups in RR.all_islands(M).items():
    name = M.nets[net]
    st, de = RR.stuck_of(M, net, groups)
    deferred += len(de)
    for g in st:
        pads = sorted(RR.pad_name(it) for it in g if it.Type() == p.PCB_PAD_T)
        stuck.append({"net": name, "group": RB.group(M.full[net]), "pads": pads or ["(no pad)"]})

tl, wl, wa, vias = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
wide_net = collections.Counter()
for t in b.GetTracks():
    if t.Type() == p.PCB_VIA_T:
        vias["%.2f/%.2f" % (p.ToMM(t.GetWidth(p.F_Cu)), p.ToMM(t.GetDrillValue()))] += 1
        continue
    if t.Type() != p.PCB_TRACE_T:
        continue                                    # arcs: the router draws none
    L = b.GetLayerName(t.GetLayer())
    ln = p.ToMM(t.GetLength())
    tl[L] += ln
    if p.ToMM(t.GetWidth()) >= 0.4 - 1e-6:
        wl[L] += ln
        wa[L] += ln * p.ToMM(t.GetWidth())
        wide_net[RB.short(t.GetNetname())] += ln
res = {
    "board": BOARD,
    "islands": len(stuck), "nets": len({s["net"] for s in stuck}), "deferred": deferred,
    "by_group": dict(collections.Counter(str(s["group"]) for s in stuck)),
    "track_mm": dict(tl), "wide_mm": dict(wl), "wide_total_mm": sum(wl.values()), "wide_area_mm2": sum(wa.values()), "track_total_mm": sum(tl.values()),
    "vias": sum(vias.values()), "vias_by_size": dict(vias),
    "wide_by_net": dict(wide_net),
    "stuck": stuck,
}
json.dump(res, open(OUT, "w"), indent=1)
print("%s: %d islands on %d nets, %d deferred; wide %.0f mm of %.0f mm; vias %d" % (
    os.path.basename(os.path.dirname(BOARD)), res["islands"], res["nets"], deferred, res["wide_total_mm"],
    res["track_total_mm"], res["vias"]))
