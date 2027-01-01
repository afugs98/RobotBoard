#!/usr/bin/env python3
"""MainBoardMerge5 step 3, hand step: route_board.py on named nets only, with its fine A* search swapped for an
exact shortest-path search (Dial's bucket Dijkstra) over the same maps. KiCad's bundled Python, in place on the board:

    route_dial.py <board> NET[,NET...] [--lcost=F,B] [--via=MM] [route_board options, e.g. --small --fanout]

Why: the four BRAKEn_SNS nets run about 150 mm, and as analog nets they pay 4x for B.Cu; the A* (weighted, with a
1.5M budget) ran out of budget every time, even at 12M, though a flood fill of the router's own free map reached
the far pads. Dial's search has no budget and finds the cheapest path the router's maps allow, with the router's
own step costs (layer cost, pin, switch-node and analog costs, via cost), rounded to tenths.
--lcost=F,B sets the per-mm layer costs (route_board: 1.0,4.0 for analog nets, 1.0,1.3 for the rest); --via=MM the
cost of a via in mm of track (route_board: 4.0 analog, 1.6 the rest). With the analog costs BRAKE1_SNS went 238 mm
with 20 vias, hopping layers; with --lcost=1.0,1.3 --via=8, 251 mm with 14 vias. Both were held (Step3 report).
Only the search changes. The free map (clearances, R2, R3, R5, pours, holes), the via map, smoothing, widths and the
commit are route_board's own. No ripold, one pass. DRC and check_routing are the checks.
"""
import math
import os
import sys

import numpy as np

BOARD = os.path.abspath(sys.argv[1])
NETS = sys.argv[2]
OPTS = dict(a[2:].split("=", 1) for a in sys.argv[3:] if a.startswith("--") and "=" in a)
PASS = [a for a in sys.argv[3:] if a.startswith("--") and a[2:].split("=")[0] not in ("lcost", "via")]
sys.argv = [sys.argv[0], "--board=" + BOARD, "--passes=1", "--only=" + NETS] + PASS
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import route_board as RB  # noqa: E402

_search = RB.search


def dial(free, vf, tgt, vt, src, cheap, via_cost, cap, cost, lcost):
    if "lcost" in OPTS:
        lcost = [float(x) for x in OPTS["lcost"].split(",")]
    if "via" in OPTS:
        via_cost = float(OPTS["via"]) / RB.RES
    NL, h, w = free.shape
    N = h * w
    fr = free.reshape(NL * N)
    tg = (tgt & free).reshape(NL * N).copy()
    if vt is not None:                                   # a via target: any layer at a via-target cell
        for li in range(NL):
            tg[li * N:(li + 1) * N] |= (vt & free[li]).reshape(N)
    vfl = vf.reshape(N)
    costf = np.ones(NL * N, np.float32)
    if cost is not None:
        cf = np.array(RB.COSTF, np.float32)
        costf = cf[cost.reshape(NL * N)]
    if cheap is not None:
        costf = np.where(cheap.reshape(NL * N), costf * 0.55, costf)
    lay = np.repeat(np.arange(NL), N)
    lc = np.array(lcost, np.float32)[lay]
    par = np.full(NL * N, -2, np.int64)                   # -2 unseen; -1 a source
    done = np.zeros(NL * N, bool)
    vstep = max(1, int(round(via_cost * 10)))
    buckets = {}

    def push(d, st, pa):
        if len(st):
            b = buckets.setdefault(d, [[], []])
            b[0].append(st)
            b[1].append(pa)
    s0 = np.array([li * N + jj * w + ii for (li, jj, ii) in src if free[li, jj, ii]], np.int64)
    push(0, s0, np.full(len(s0), -1, np.int64))
    found = -1
    nset = 0
    while buckets:
        d = min(buckets)
        st, pa = buckets.pop(d)
        st = np.concatenate(st)
        pa = np.concatenate(pa)
        keep = ~done[st]
        st, pa = st[keep], pa[keep]
        if not len(st):
            continue
        st, ix = np.unique(st, return_index=True)
        pa = pa[ix]
        done[st] = True
        par[st] = pa
        nset += len(st)
        hit = st[tg[st]]
        if len(hit):
            found = int(hit[0])
            break
        li = st // N
        k = st % N
        jj = k // w
        ii = k % w
        for dj, di, sl in RB.DIRS:
            nj = jj + dj
            ni = ii + di
            ok = (nj >= 0) & (nj < h) & (ni >= 0) & (ni < w)
            ns = li * N + nj * w + ni
            ok[ok] &= fr[ns[ok]] & ~done[ns[ok]]
            if not ok.any():
                continue
            ns_, fs_ = ns[ok], st[ok]
            c = np.maximum(1, np.rint(10 * sl * lc[ns_] * costf[ns_])).astype(np.int64)
            for cv in np.unique(c):
                m = c == cv
                push(d + int(cv), ns_[m], fs_[m])
        v = vfl[k]
        if v.any():
            for l2 in range(NL):
                m = v & (li != l2)
                ns = l2 * N + k[m]
                ok = fr[ns] & ~done[ns]
                push(d + vstep, ns[ok], st[m][ok])
    RB.LAST_EXP[0] = nset
    if found < 0:
        return None
    path = []
    s = found
    while s >= 0:
        li, k = divmod(s, N)
        jj, ii = divmod(k, w)
        path.append((int(li), int(jj), int(ii)))
        s = int(par[s])
    path.reverse()
    return path


def search(free, vf, tgt, vt, src, cheap, via_cost, cap, cost, lcost):
    if cheap is not None or cost is not None or cap in (1500000, 4000000):   # the fine searches, not the coarse
        return dial(free, vf, tgt, vt, src, cheap, via_cost, cap, cost, lcost)
    return _search(free, vf, tgt, vt, src, cheap, via_cost, cap, cost, lcost)


RB.search = search
print("route_dial: %s; lcost %s; via %s mm; %s" % (NETS, OPTS.get("lcost", "router's"), OPTS.get("via", "router's"),
                                                  " ".join(PASS)), flush=True)
RB.main()
