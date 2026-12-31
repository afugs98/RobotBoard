#!/usr/bin/env python3
"""MainBoardSixLayerTrial (2026-12-31): measure the current paths of the power, motor and safety-current nets by
hand, not through WIDTH's per-segment cut.

    measure_paths.py <board> [--vias]        # KiCad's bundled Python, zones filled; reads only

For each named net, from its source pads (or pour) to each load: the copper is a graph (route_rules.net_graph:
items joined where their copper overlaps on a shared layer). Each track segment is rated by IPC-2221 at 20 C rise
for its width and layer (1 oz outer: route_width.ipc_amps; 0.5 oz inner: ipc_amps_inner), each via by
route_width.via_amps (EST), pads and pours unlimited. Printed per load:
- best path: the path whose weakest item carries the most (maximin), and that weakest item; its narrowest track;
- max flow: what all paths together carry (parallel tracks and vias add), against the load's demand.
With --vias, every layer change (each via, and each cluster of vias in parallel within 3 mm) on any net in the
list, with the current the max flow puts through it against its rating.
Demands are the design currents of route_width.NET_AMPS and the checker's notes (EST where marked).
"""
import collections
import heapq
import os
import sys

BOARD = sys.argv[1]
sys.argv = [sys.argv[0], "--board=" + BOARD] + [a for a in sys.argv[2:]]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pcbnew as p           # noqa: E402
import route_board as RB     # noqa: E402
import route_rules as RR     # noqa: E402
import route_width as W      # noqa: E402

VIAS = "--vias" in sys.argv
INF = 1e9
# net: (source pads ["REF.PAD"] or "ZONE:<layer>" for that net's pour, [(load pads, amps, note)])
NETS = {
    "PACK_PROT": (["Q101.3", "ZONE:F.Cu", "ZONE:B.Cu"],
                  [(["F102.1"], 2.0, "F102 2 A"), (["F1101.1"], 3.0, "F1101 3 A"), (["F1501.1"], 1.0, "F1501 1 A"),
                   (["F2001.1"], 1.1, "F2001 1.1 A"), (["F701.1"], 2.0, "F701 2 A"),
                   (["U201.2", "U201.3"], 1.0, "buck VIN, EST")]),
    "BRAKE_PWR": (["F901.2"], [(["J901.1"], 1.0, "brake 1 A"), (["J902.1"], 1.0, "brake 1 A"),
                               (["J903.1"], 1.0, "brake 1 A"), (["J904.1"], 1.0, "brake 1 A"),
                               (["J901.1", "J902.1", "J903.1", "J904.1"], 5.0, "all four, F901 5 A")]),
    "TRK_SW": (["U1101.8"], [(["L1101.1"], 2.5, "SW node, 2.5 A EST")]),
    "BUCK_SW": (["U201.8"], [(["L201.1"], 2.5, "SW node, 2.5 A EST")]),
    "NVB_SW": (["U2101.8"], [(["L2101.1"], 2.5, "SW node, 2.5 A EST")]),
    "AUX_SW": (["U2102.8"], [(["L2102.1"], 2.5, "SW node, 2.5 A EST")]),
    "3V3_BUCK": (["L201.2"], [(["U202.3", "U202.5"], 2.0, "LMR36520 2 A into the TPS2116")]),
    "3V3": (["U202.7", "U202.2"], [(["ZONE:PL2"], 2.0, "TPS2116 out to the 3V3 plane"),
                                    (["U203.1"], 1.0, "TPS22917 in, 3V3_PERIPH 1 A ASSUMED")]),
    "NUC_VIN": (["L2101.2"], [(["J1503.15"], 0.45, "Nucleo VIN 450 mA")]),
    "TRK_5V": (["L1101.2"], [(["J1101.1"], 2.0, "tracker 2 A budget"), (["U1102.3"], 0.6, "AP2112 600 mA")]),
    "TRK_VIN": (["Q1101.2"], [(["U1101.2", "U1101.3"], 3.0, "F1101 3 A")]),
    "5V_AUX": (["L2102.2"], [(["F2101.1"], 0.5, "PTC"), (["F2103.1"], 0.5, "PTC"), (["F2104.1"], 0.5, "PTC"),
                             (["U2107.3"], 0.6, "AP2112")]),
    "GATE_12V": (["R1004.2"], [(["U1001.1"], 0.025, "through R1004 680R, <= 25 mA (checker)")]),
    "USB_VBUS": (["J301.A4", "J301.B9", "J301.A9", "J301.B4"], [(["U302.3"], 0.5, "USB 500 mA")]),
    "3V3_PERIPH": (["U203.6"], [(["ZONE:PL2"], 1.0, "TPS22917 out to its plane, 1 A ASSUMED"), (["U1605.3"], 0.01, "logic pin")]),
}

b = p.LoadBoard(BOARD)
b.BuildConnectivity()
code = {RB.short(n.GetNetname()): nc for nc, n in b.GetNetsByNetcode().items() if nc > 0}
inner = RR.inner_sig(b)
pl2 = RR.split_plane(b)[0]


def rating(J, k):
    kind, it = J[k][0], J[k][1]
    if kind == "trk":
        w = p.ToMM(it.GetWidth())
        return W.ipc_amps_inner(w) if it.GetLayer() in inner else W.ipc_amps(w)
    if kind == "via":
        return W.via_amps(p.ToMM(it.GetBoundingBox().GetWidth()))
    return INF


def pick(J, names, netname):
    out = []
    for k, j in enumerate(J):
        if j[0] == "pad" and "%s.%s" % (j[1].GetParentFootprint().GetReference(), j[1].GetNumber()) in names:
            out.append(k)
        if j[0] == "zone":
            L = list(j[2].keys())[0]
            for nm in names:
                if nm.startswith("ZONE:"):
                    want = pl2 if nm == "ZONE:PL2" else b.GetLayerID(nm[5:])
                    if L == want:
                        out.append(k)
    return out


def maximin(J, adj, cap, src, dst):
    best = {s: INF for s in src}
    par = {s: None for s in src}
    pq = [(-INF, s) for s in src]
    dset = set(dst)
    while pq:
        c, x = heapq.heappop(pq)
        c = -c
        if c < best.get(x, -1):
            continue
        if x in dset:
            path = []
            while x is not None:
                path.append(x)
                x = par[x]
            return c, path[::-1]
        for y in adj[x]:
            cy = min(c, cap[y])
            if cy > best.get(y, -1):
                best[y] = cy
                par[y] = x
                heapq.heappush(pq, (-cy, y))
    return 0.0, None


def maxflow(J, adj, cap, src, dst, want):
    """Vertex-capacity max flow (each item split in/out), Edmonds-Karp; returns (flow, {item: flow through})."""
    n = len(J)
    S, T = 2 * n, 2 * n + 1
    g = collections.defaultdict(dict)

    def add(u, v, c):
        g[u][v] = g[u].get(v, 0) + c
        g[v].setdefault(u, 0)
    for k in range(n):
        add(2 * k, 2 * k + 1, cap[k])
        for y in adj[k]:
            add(2 * k + 1, 2 * y, INF)
    for s in src:
        add(S, 2 * s, INF)
    for d in dst:
        add(2 * d + 1, T, INF)
    flow = 0.0
    while flow < want - 1e-9:
        par = {S: None}
        q = collections.deque([S])
        while q and T not in par:
            u = q.popleft()
            for v, c in g[u].items():
                if c > 1e-12 and v not in par:
                    par[v] = u
                    q.append(v)
        if T not in par:
            break
        f, v = want - flow, T
        while par[v] is not None:
            f = min(f, g[par[v]][v])
            v = par[v]
        v = T
        while par[v] is not None:
            u = par[v]
            g[u][v] -= f
            g[v][u] += f
            v = u
        flow += f
    through = {}
    for k in range(n):
        c0 = cap[k]
        left = g[2 * k][2 * k + 1]
        if c0 < INF and c0 - left > 1e-9:
            through[k] = c0 - left
    return flow, through


def desc(J, k):
    kind, it = J[k][0], J[k][1]
    if kind == "trk":
        s, e = it.GetStart(), it.GetEnd()
        return "%.2f mm %s (%.1f, %.1f)-(%.1f, %.1f)" % (p.ToMM(it.GetWidth()), it.GetLayerName(),
                                                         p.ToMM(s.x) - RB.OX, p.ToMM(s.y) - RB.OY,
                                                         p.ToMM(e.x) - RB.OX, p.ToMM(e.y) - RB.OY)
    if kind == "via":
        c = it.GetPosition()
        return "via %.2f/%.2f at (%.2f, %.2f)" % (p.ToMM(it.GetBoundingBox().GetWidth()), p.ToMM(it.GetDrillValue()),
                                                p.ToMM(c.x) - RB.OX, p.ToMM(c.y) - RB.OY)
    return kind


via_lines = []
for name, (srcs, loads) in NETS.items():
    if name not in code:
        continue
    J, adj = RR.net_graph(b, code[name])
    cap = [rating(J, k) for k in range(len(J))]
    src = pick(J, srcs, name)
    print("%s (%d items)" % (name, len(J)))
    if not src:
        print("   source %s not found" % srcs)
        continue
    for names, amps, note in loads:
        dst = pick(J, names, name)
        if not dst:
            print("   -> %-26s load not found" % "+".join(names))
            continue
        bc, path = maximin(J, adj, cap, src, dst)
        if path is None:
            print("   -> %-26s NOT CONNECTED (needs %.2f A, %s)" % ("+".join(names), amps, note))
            continue
        trks = [k for k in path if J[k][0] == "trk"]
        weak = min(path, key=lambda k: cap[k])
        narrow = min(trks, key=lambda k: p.ToMM(J[k][1].GetWidth())) if trks else None
        fl, thr = maxflow(J, adj, cap, src, dst, max(amps * 4, 1.0))
        vcap = [c if J[k][0] == "via" else INF for k, c in enumerate(cap)]
        flv, _ = maxflow(J, adj, vcap, src, dst, max(amps * 4, 1.0))
        ok = "ok" if fl >= amps - 1e-6 else "SHORT"
        vok = "no via on any path" if flv >= max(amps * 4, 1.0) - 1e-6 else (
            "vias alone %.2f A %s" % (flv, "ok" if flv >= amps - 1e-6 else "SHORT"))
        print("   -> %-26s needs %.2f A (%s): max flow %.2f A %s (%s); best path %.2f A, weakest %s; narrowest "
              "track on it %s" % ("+".join(names), amps, note, fl, ok, vok, min(bc, 99), desc(J, weak)
                                  if cap[weak] < INF else "none (pads and pours)",
                                  desc(J, narrow) if narrow is not None else "none"))
        if VIAS:
            fl2, thr2 = maxflow(J, adj, cap, src, dst, amps)
            for k, f in thr2.items():
                if J[k][0] == "via":
                    via_lines.append((name, "+".join(names), desc(J, k), f, cap[k]))
if VIAS:
    print("\nLayer changes carrying load current (max flow at the demand; a via may share a layer change with parallel "
          "copper):")
    agg = collections.defaultdict(lambda: [0.0, 0.0, []])
    for name, load, d, f, c in via_lines:
        key = (name, d)
        agg[key][0] = max(agg[key][0], f)
        agg[key][1] = c
        agg[key][2].append(load)
    for (name, d), (f, c, ls) in sorted(agg.items()):
        print("   %-10s %-34s carries %.2f A of rating %.1f A %s  (to %s)" % (name, d, f, c,
                                                                           "ok" if f <= c + 1e-6 else "OVER",
                                                                           ", ".join(sorted(set(ls)))))
