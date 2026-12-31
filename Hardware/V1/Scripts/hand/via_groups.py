#!/usr/bin/env python3
"""MainBoardRouteSmall hand step (2026-12-30), KiCad's bundled Python: per net: track length by width, and via groups (inspection).
usage: via_groups.py <scripts dir> <board> NET,NET
Keep the right .kicad_pro next to any board copy: a board loaded without it gets default netclasses."""
import sys, collections
scripts, src, nets = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
sys.path.insert(0, scripts); sys.argv = [sys.argv[0], "--board=" + src, "--small"]
import pcbnew as p, route_rules as RR, route_board as RB, route_width as W
b = p.LoadBoard(src); b.BuildConnectivity()
for name in nets:
    nc = [k for k, v in b.GetNetsByNetcode().items() if RB.short(v.GetNetname()) == name][0]
    J, adj = RR.net_graph(b, nc)
    trk = [J[k][1] for k in range(len(J)) if J[k][0] == "trk"]
    vias = [J[k][1] for k in range(len(J)) if J[k][0] == "via"]
    byw = collections.Counter()
    for t in trk: byw[round(p.ToMM(t.GetWidth()), 2)] += p.ToMM(t.GetLength())
    vs = collections.Counter(round(p.ToMM(v.GetBoundingBox().GetWidth()), 2) for v in vias)
    print(name, "tracks by width (mm: length mm):", {k: round(v, 1) for k, v in sorted(byw.items())}, "vias:", dict(vs))
    pads_ = [x for x in range(len(J)) if J[x][0] == "pad"]
    for cl in [c for c, _ in RR.via_cuts(J, adj)]:
        comps = RR._cut(adj, set(cl), len(J))
        if len(comps) < 2: continue
        cur, light = 0.0, True
        for comp in comps:
            A = [J[x][4] for x in pads_ if x in comp]; B = [J[x][4] for x in pads_ if x not in comp]
            _, c_ = W.need_width(name, A, B)
            small = A if sum(a for a, _ in A) <= sum(a for a, _ in B) else B
            if small and not all(lt for _, lt in small): light = False
            cur = max(cur, c_)
        want = max(cur, W.VIA_GROUP_AMPS.get(name, 0.0)) if not light else cur
        rated = sum(W.via_amps(p.ToMM(J[x][1].GetBoundingBox().GetWidth())) for x in cl)
        pos = J[cl[0]][1].GetPosition()
        print("   group of %d (%s) at (%.2f, %.2f): rated %.1f A, needs %.2f A%s" % (len(cl), "+".join("%.1f" % p.ToMM(J[x][1].GetBoundingBox().GetWidth()) for x in cl), p.ToMM(pos.x) - 50, p.ToMM(pos.y) - 50, rated, want, "" if rated >= want - 1e-6 else "  SHORT"))
