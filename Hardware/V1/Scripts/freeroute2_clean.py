#!/usr/bin/env python3
"""MainBoardFreeroute2 (2027-01-01): clean Freerouting's new copper on a merged board. KiCad's bundled Python:

    freeroute2_clean.py <in.kicad_pcb> <base.kicad_pcb> <out.kicad_pcb> [--drc=<drc.json>] [--cr=<check_routing.txt>]
                        [--cut=NET@x:y:r;...] [--cutnet=NET,...] [--prev=<board>] [--report=<out.json>] [--debug=NET]

A track or via is NEW when <base> (d37f9de's board) has no item with the same net, layer, width and end points (or
position and size). Only new copper is ever deleted; old copper, pads, parts and zone outlines are never touched.
Deletion is by new component: a connected group of new items of one net (new-to-new contacts only). Two items
touch the way KiCad joins them: a track end, via centre or pad centre inside the other's copper.

0. Usefulness first (step 2 below), so a later round's copy of copper already there goes before any cut.
1. Cuts: --cutnet deletes every new item of those nets. A new component is also cut when
   - DRC (--drc, the JSON of `kicad-cli pcb drc --severity-all`) names one of its items in any violation but
     unconnected_items and lib_footprint_mismatch;
   - check_routing (--cr) flags it: R2 (a new B.Cu track of the net near the point, or any new via whose In2 antipad
     reaches the point), R5 (the aggressor's new copper near the point), RAILGAP NEW (the safety net's new copper
     near the spot);
   - its own checks find it: R3 (new copper of a high-Z net within 1.0 mm of Power-class copper on the same layer),
     VIP (a new via in or touching an SMD pad), a new via's hole under 0.45 mm from a pad's drill or under 0.2 mm
     from another via's (JLC hole to hole), or under 0.30 mm from another net's plated-pad copper (inner-layer PTH
     hole to copper);
   - --cut names its net and it has an item within r mm of (x, y) (board mm).
   With --prev=<board>, items on that board (an earlier round's cleaned and checked copper) are never cut; a clash
   with one cuts the other side.
2. Usefulness (duplicates and detours): per net, the old copper's islands are found, and each new component is
   kept only if it joins islands not joined already (shortest first). A new component that joins nothing, or joins
   only islands another kept component already joined, is deleted.
3. Dead ends: new tracks with a dangling end and new vias joined on fewer than two layers are deleted, again and
   again until none is left.
4. Duplicate copper: a new track lying wholly on old copper of its own net (same layer) is deleted, unless that
   splits the net again (then it is put back).
Then zones are refilled and <out> is saved. --report writes per-net numbers. --debug=NET prints that net's new
items, their contacts and whether step 2 kept them.
"""
import functools
import json
import math
import os
import re
import sys

import pcbnew as p

print = functools.partial(print, flush=True)
HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
OPTS = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
SRC, BASE, OUT = ARGS
sys.argv = [sys.argv[0], "--board=" + SRC, "--fanout", "--small"]
sys.path.insert(0, HERE)
import route_board as RB   # noqa: E402

OX, OY = RB.OX, RB.OY
short = RB.short


def key(t):
    if t.Type() == p.PCB_VIA_T:
        c = t.GetPosition()
        return ("v", t.GetNetname(), round(c.x / 1000), round(c.y / 1000), round(t.GetWidth(p.F_Cu) / 1000))
    s, e = t.GetStart(), t.GetEnd()
    a, c = (round(s.x / 1000), round(s.y / 1000)), (round(e.x / 1000), round(e.y / 1000))
    return ("t", t.GetNetname(), t.GetLayer(), round(t.GetWidth() / 1000), min(a, c), max(a, c))


def pt(x, y):
    return p.VECTOR2I(p.FromMM(float(x) + OX), p.FromMM(float(y) + OY))


def dist_to(t, c):
    if t.Type() == p.PCB_VIA_T:
        return (t.GetPosition() - c).EuclideanNorm() - t.GetWidth(p.F_Cu) / 2
    return p.SEG(t.GetStart(), t.GetEnd()).Distance(c) - t.GetWidth() / 2


def bmm(v):
    return (round(p.ToMM(v.x) - OX, 2), round(p.ToMM(v.y) - OY, 2))


b = p.LoadBoard(SRC)
old = {key(t) for t in p.LoadBoard(BASE).GetTracks()}


def new_items():
    return [t for t in b.GetTracks() if key(t) not in old]


class UF:
    def __init__(self):
        self.p = {}

    def f(self, a):
        self.p.setdefault(a, a)
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def u(self, a, c):
        a, c = self.f(a), self.f(c)
        if a != c:
            self.p[a] = c


def net_items(nc):
    its = [pd for fp in b.GetFootprints() for pd in fp.Pads() if pd.GetNetCode() == nc]
    its += [t for t in b.GetTracks() if t.GetNetCode() == nc]
    its += [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetCode() == nc]
    return its


CU = (p.F_Cu, p.In1_Cu, p.In2_Cu, p.B_Cu)


def shapes_of(it):
    """{layer: shape} of an item's copper (pads on their flashed layers, vias on F.Cu and B.Cu, zones' fills)."""
    out = {}
    if it.Type() == p.PCB_ZONE_T:
        for L in CU:
            if it.IsOnLayer(L) and it.GetFilledPolysList(L).OutlineCount():
                out[L] = it.GetFilledPolysList(L)
    elif it.Type() == p.PCB_PAD_T:
        for L in CU:
            if it.IsOnLayer(L) and it.FlashLayer(L):
                out[L] = it.GetEffectiveShape(L)
    elif it.Type() == p.PCB_VIA_T:
        for L in CU:
            out[L] = it.GetEffectiveShape(L)
    else:
        out[it.GetLayer()] = it.GetEffectiveShape(it.GetLayer())
    return out


def anchors(it):
    """KiCad's connection points: a track's ends, a via's or pad's centre; a zone has none of its own."""
    if it.Type() in (p.PCB_TRACE_T, p.PCB_ARC_T):
        return [it.GetStart(), it.GetEnd()]
    if it.Type() in (p.PCB_VIA_T, p.PCB_PAD_T):
        return [it.GetPosition()]
    return []


def touching(a, sa, c, sc):
    """The layers on which a and c are joined the way KiCad joins them: an anchor of one inside the other's copper."""
    if not a.GetBoundingBox().Intersects(c.GetBoundingBox()):
        return set()
    out = set()
    for L in sa:
        if L not in sc:
            continue
        if any(sc[L].Collide(q, 0) for q in anchors(a)) or any(sa[L].Collide(q, 0) for q in anchors(c)):
            out.add(L)
    return out


# the old islands: KiCad's clusters on the base board (GetConnectedItems gives a whole cluster), keyed by item
bb0 = p.LoadBoard(BASE)
bb0.BuildConnectivity()
_c0 = bb0.GetConnectivity()
OLD_ISL = {}


def okey(it):
    if it.Type() == p.PCB_PAD_T:
        return ("p", it.GetParentFootprint().GetReference(), it.GetNumber(), it.GetNetname())
    if it.Type() == p.PCB_ZONE_T:
        return ("z", it.GetNetname(), it.GetZoneName(), tuple(it.GetLayerSet().CuStack()))
    return key(it)


def _old_islands():
    seen = {}
    k = 0
    items = [pd for fp in bb0.GetFootprints() for pd in fp.Pads() if pd.GetNetCode() > 0]
    items += [t for t in bb0.GetTracks() if t.GetNetCode() > 0]
    items += [z for z in bb0.Zones() if not z.GetIsRuleArea() and z.GetNetCode() > 0]
    for it in items:
        kk = okey(it)
        if kk in seen:
            continue
        k += 1
        seen[kk] = k
        for o in _c0.GetConnectedItems(it):
            o = o.Cast()
            if o.GetNetCode() == it.GetNetCode():
                seen.setdefault(okey(o), k)
    return seen


OLD_ISL = _old_islands()


def components(nc):
    """[(new component items, {item index: set of old island ids it touches}, {item index: set of item indices})]:
    the net's new copper in connected components. Contacts by copper overlap (same net, a shared layer); the old
    islands are the base board's KiCad clusters."""
    its = net_items(nc)
    new_ = [it for it in its if it.Type() in (p.PCB_TRACE_T, p.PCB_VIA_T, p.PCB_ARC_T) and key(it) not in old]
    old_ = [it for it in its if not (it.Type() in (p.PCB_TRACE_T, p.PCB_VIA_T, p.PCB_ARC_T) and key(it) not in old)]
    sh = {id(it): shapes_of(it) for it in its}
    un = UF()
    adj = {i: set() for i in range(len(new_))}
    for i, a in enumerate(new_):
        un.f(i)
        for j in range(i + 1, len(new_)):
            if touching(a, sh[id(a)], new_[j], sh[id(new_[j])]):
                un.u(i, j)
                adj[i].add(j)
                adj[j].add(i)
    touch = {i: set() for i in range(len(new_))}
    for i, a in enumerate(new_):
        for o in old_:
            if touching(a, sh[id(a)], o, sh[id(o)]):
                isl = OLD_ISL.get(okey(o))
                if isl is not None:
                    touch[i].add(isl)
    comps = {}
    for i in range(len(new_)):
        comps.setdefault(un.f(i), []).append(i)
    out = []
    for r, idx in comps.items():
        loc = {g: k for k, g in enumerate(idx)}
        out.append(([new_[g] for g in idx], {loc[g]: touch[g] for g in idx},
                    {loc[g]: {loc[h] for h in adj[g]} for g in idx}))
    return out


def joined_all(n, tch, adj, gone, need):
    """Do the component's items (less `gone`) still join every old island in `need`?"""
    uf = UF()
    for i in range(n):
        if i in gone:
            continue
        uf.f(("n", i))
        for j in adj[i]:
            if j not in gone:
                uf.u(("n", i), ("n", j))
        for isl in tch[i]:
            uf.u(("n", i), ("o", isl))
    return len({uf.f(("o", x)) for x in need}) <= 1


def comp_len(items):
    return sum(p.ToMM(t.GetLength()) for t in items if t.Type() != p.PCB_VIA_T)


def delete(items, why, log):
    log.append((why, short(items[0].GetNetname()), len(items), round(comp_len(items), 2),
                bmm(items[0].GetPosition() if items[0].Type() == p.PCB_VIA_T else items[0].GetStart())))
    for t in items:
        b.Delete(t)


# ---------------------------------------------------------------- 2. usefulness, 3. dead ends
use_log = []


def steiner_keep(items, tch, adj, need):
    """The items of a component that join every island in `need` the short way: grow a tree from one island, each
    time adding the cheapest path (items' track length, 1 mm a via; old islands free) to an island not yet in it."""
    import heapq
    cost = [p.ToMM(t.GetLength()) if t.Type() != p.PCB_VIA_T else 1.0 for t in items]
    by_isl = {}
    for i, ts in tch.items():
        for x in ts:
            by_isl.setdefault(x, set()).add(i)
    need = sorted(need)
    tree_isl, keep = {need[0]}, set()
    while not set(need) <= tree_isl:
        dist, prev, pq = {}, {}, []
        for x in tree_isl:
            for i in by_isl.get(x, ()):
                c = 0.0 if i in keep else cost[i]
                if c < dist.get(i, 1e18):
                    dist[i] = c
                    prev[i] = None
                    heapq.heappush(pq, (c, i))
        for i in keep:
            if dist.get(i, 1e18) > 0:
                dist[i] = 0.0
                prev[i] = None
                heapq.heappush(pq, (0.0, i))
        hit = None
        while pq:
            d, i = heapq.heappop(pq)
            if d > dist.get(i, 1e18):
                continue
            if any(x not in tree_isl for x in tch[i] if x in need):
                hit = i
                break
            nb = set(adj[i])
            for x in tch[i]:                       # through an old island's copper, for free
                nb |= by_isl.get(x, set())
            for j in nb:
                nd = d + (0.0 if j in keep else cost[j])
                if nd < dist.get(j, 1e18):
                    dist[j] = nd
                    prev[j] = i
                    heapq.heappush(pq, (nd, j))
        if hit is None:
            break                                   # can't happen: the component touches every island in need
        i = hit
        while i is not None:
            keep.add(i)
            tree_isl |= {x for x in tch[i] if x in need}
            i = prev[i]
        tree_isl |= {x for x in tch[hit] if x in need}
    return keep


def usefulness():
    """Per net: keep a new component only if it joins old islands not joined yet (shortest first), then take out of
    it every item not on the short tree joining the islands it touches (detours, loops, stubs): steiner_keep."""
    n_pruned = 0
    for nc in sorted({t.GetNetCode() for t in new_items()}):
        comps = components(nc)
        comps.sort(key=lambda ct: comp_len(ct[0]))
        g = UF()
        for items, tch, adj in comps:
            touch = set().union(*tch.values()) if tch else set()
            roots = {g.f(r) for r in touch}
            if len(roots) < 2:
                delete(items, "joins nothing new" if len(touch) >= 2 else "joins nothing", use_log)
                continue
            rl = sorted(roots)
            for r in rl[1:]:
                g.u(rl[0], r)
            keep = steiner_keep(items, tch, adj, touch)
            gone = set(range(len(items))) - keep
            if OPTS.get("debug") == short(items[0].GetNetname()):
                for i, t in enumerate(items):
                    print("  DBG %2d %s %s-%s L%s touch %s adj %s %s" % (
                        i, t.GetClass()[4:], bmm(t.GetStart() if t.Type() != p.PCB_VIA_T else t.GetPosition()),
                        bmm(t.GetEnd() if t.Type() != p.PCB_VIA_T else t.GetPosition()), t.GetLayer(),
                        sorted(tch[i]), sorted(adj[i]), "KEEP" if i in keep else "gone"))
            if gone:
                n_pruned += len(gone)
                for i in sorted(gone):
                    b.Delete(items[i])
    return n_pruned


def via_layers(conn, v):
    """The layers on which a via touches other copper of its net (by overlap)."""
    sv = shapes_of(v)
    out = set()
    for o in net_items(v.GetNetCode()):
        if o.m_Uuid.AsString() != v.m_Uuid.AsString():
            out |= touching(v, sv, o, shapes_of(o))
    return out


def dead_ends():
    """New tracks with an end touching no other copper of the net, and new vias touching it on fewer than two layers
    (by overlap), again and again until none is left."""
    n = 0
    while True:
        dead = []
        for t in new_items():
            if t.Type() == p.PCB_VIA_T:
                if len(via_layers(None, t)) < 2:
                    dead.append(t)
                continue
            L = t.GetLayer()
            others = [(o, shapes_of(o)) for o in net_items(t.GetNetCode()) if o.m_Uuid.AsString() != t.m_Uuid.AsString()]
            for q in (t.GetStart(), t.GetEnd()):
                if not any(L in so and so[L].Collide(q, 0) for o, so in others):
                    dead.append(t)
                    break
        if not dead:
            return n
        for t in dead:
            DEAD_LOG.append((short(t.GetNetname()), "via" if t.Type() == p.PCB_VIA_T else "track",
                             round(p.ToMM(t.GetLength()), 2) if t.Type() != p.PCB_VIA_T else 0.0,
                             bmm(t.GetPosition() if t.Type() == p.PCB_VIA_T else t.GetStart())))
            b.Delete(t)
        n += len(dead)


DEAD_LOG = []
n_pruned0 = usefulness()       # first: a later round's copy of copper already there goes before any cut

# ---------------------------------------------------------------- 1. cuts
b.BuildConnectivity()
cut_log = []
mark = {}                       # uuid of a new item -> reason
NEW = new_items()
by_uuid = {t.m_Uuid.AsString(): t for t in NEW}
for n in filter(None, OPTS.get("cutnet", "").split(",")):
    for t in NEW:
        if short(t.GetNetname()) == n:
            mark[t.m_Uuid.AsString()] = "cutnet"
if OPTS.get("drc"):
    dj = json.load(open(OPTS["drc"]))
    for v in dj.get("violations", []):
        if v["type"] in ("unconnected_items", "lib_footprint_mismatch"):
            continue
        for it in v.get("items", []):
            u = it.get("uuid")
            if u in by_uuid:
                mark[u] = "DRC " + v["type"]


def mark_near(net, c, r, why, kinds=("t", "v"), layer=None):
    for t in NEW:
        k = "v" if t.Type() == p.PCB_VIA_T else "t"
        if k not in kinds or (net is not None and short(t.GetNetname()) != net):
            continue
        if layer is not None and k == "t" and t.GetLayer() != layer:
            continue
        if dist_to(t, c) <= p.FromMM(r):
            mark[t.m_Uuid.AsString()] = why


if OPTS.get("cr"):
    sect = None
    for ln in open(OPTS["cr"]).read().splitlines():
        if not ln.startswith("   "):
            sect = ln.split(":")[0].split(" ")[0]
            continue
        m = re.search(r"\((-?[\d.]+), (-?[\d.]+)\)", ln)
        if not m:
            continue
        c = pt(m.group(1), m.group(2))
        f = ln.split()
        if sect == "R2":
            mark_near(f[0], c, 0.6, "R2", kinds=("t",), layer=p.B_Cu)
            mark_near(None, c, RB.IN2_CLR + RB.SPLIT_GUARD + 0.35, "R2 (via antipad)", kinds=("v",))
        elif sect == "R5":
            m5 = re.match(r"\s*(\S+) (?:track|pad \S+) within [\d.]+ mm of (\S+) ", ln)
            if m5:
                mark_near(m5.group(2), c, 1.0, "R5")
                mark_near(m5.group(1), c, 1.0, "R5")
        elif sect == "RAILGAP" and ln.strip().startswith("NEW"):
            mark_near(f[1], c, 2.5, "RAILGAP")
for spec in filter(None, OPTS.get("cut", "").split(";")):
    net, xyr = spec.split("@")
    x, y, r = xyr.split(":")
    mark_near(net, pt(x, y), float(r), "--cut")
# own checks: R3, VIP, hole spacing
power = {n.GetNetCode() for n in b.GetNetsByNetcode().values() if RB.wclass(n.GetNetname()) in ("p10", "p20")}
therm = set()
import route_rules as RR  # noqa: E402
therm = RR.thermal_pads(b)
pads = [(fp, pd) for fp in b.GetFootprints() for pd in fp.Pads()]
pw_pads = [pd for fp, pd in pads if pd.GetNetCode() in power]
pw_tracks = [o for o in b.GetTracks() if o.GetNetCode() in power]
all_vias = [o for o in b.GetTracks() if o.Type() == p.PCB_VIA_T]
for t in NEW:
    u = t.m_Uuid.AsString()
    if RB.wclass(t.GetNetname()) in ("hz", "hzg"):
        for L in (p.F_Cu, p.B_Cu):
            if not t.IsOnLayer(L):
                continue
            sh = t.GetEffectiveShape(L)
            bb = t.GetBoundingBox()
            bb.Inflate(p.FromMM(1.5))
            for pd in pw_pads:
                if bb.Intersects(pd.GetBoundingBox()) and pd.IsOnLayer(L) and pd.FlashLayer(L) and \
                        pd.GetEffectiveShape(L).Collide(sh, p.FromMM(0.995)):
                    mark[u] = "R3"
            for o in pw_tracks:
                if bb.Intersects(o.GetBoundingBox()) and o.IsOnLayer(L) and \
                        o.GetEffectiveShape(L).Collide(sh, p.FromMM(0.995)):
                    mark[u] = "R3"
            for z in b.Zones():
                if not z.GetIsRuleArea() and z.GetNetCode() in power and z.IsOnLayer(L):
                    if z.GetFilledPolysList(L).Collide(sh, p.FromMM(0.995)):
                        mark[u] = "R3"
    if t.Type() == p.PCB_VIA_T:
        c = t.GetPosition()
        r = int(t.GetWidth(p.F_Cu) // 2)
        rh = t.GetDrill() / 2
        for fp, pd in pads:
            if (pd.GetPosition() - c).EuclideanNorm() > p.FromMM(8):
                continue
            if pd.GetAttribute() == p.PAD_ATTRIB_SMD:
                L = p.F_Cu if pd.IsOnLayer(p.F_Cu) else p.B_Cu
                if pd.GetEffectiveShape(L).Collide(c, r) and (fp.GetReference(), pd.GetNumber()) not in therm:
                    mark[u] = "VIP %s.%s" % (fp.GetReference(), pd.GetNumber())
            dr = pd.GetDrillSize()
            if dr.x > 0:
                if (pd.GetPosition() - c).EuclideanNorm() - max(dr.x, dr.y) / 2 - rh < p.FromMM(0.45):
                    mark[u] = "hole to hole %s.%s" % (fp.GetReference(), pd.GetNumber())
                elif pd.GetAttribute() != p.PAD_ATTRIB_NPTH and pd.GetNetCode() != t.GetNetCode() and \
                        pd.GetEffectiveShape(p.In1_Cu).Collide(c, int(rh + p.FromMM(0.30))):
                    mark[u] = "via hole to PTH copper %s.%s" % (fp.GetReference(), pd.GetNumber())
        for o in all_vias:
            if o.m_Uuid.AsString() != u and abs(o.GetPosition().x - c.x) < p.FromMM(2) and \
                    abs(o.GetPosition().y - c.y) < p.FromMM(2):
                if (o.GetPosition() - c).EuclideanNorm() - o.GetDrill() / 2 - rh < p.FromMM(0.20):
                    mark[u] = "via hole to hole"
# --prev: copper of an earlier round that passed the gates is never cut; a clash with it cuts the newer copper
kept_prev = 0
if OPTS.get("prev"):
    prev_keys = {key(t) for t in p.LoadBoard(OPTS["prev"]).GetTracks()}
    for u in list(mark):
        if key(by_uuid[u]) in prev_keys:
            del mark[u]
            kept_prev += 1
else:
    prev_keys = set()
# delete every new component with a marked item (its --prev items excepted)
ncs = sorted({by_uuid[u].GetNetCode() for u in mark})
for nc in ncs:
    comps = components(nc)
    for items, _t, _a in comps:
        why = sorted({mark[t.m_Uuid.AsString()] for t in items if t.m_Uuid.AsString() in mark})
        if why:
            dead = [t for t in items if key(t) not in prev_keys]
            if dead:
                delete(dead, "cut: " + ", ".join(why), cut_log)
    b.BuildConnectivity()
if kept_prev:
    print("cuts: %d flagged items are earlier rounds' checked copper (--prev), kept" % kept_prev)
print("cuts: %d new components deleted" % len(cut_log))
for w in cut_log:
    print("   %-40s %-16s %3d items %6.1f mm at (%.2f, %.2f)" % (w[0][:40], w[1], w[2], w[3], w[4][0], w[4][1]))

n_pruned = n_pruned0 + usefulness()
n_dead = dead_ends()
print("usefulness: %d new components deleted (joined nothing, or only what another one joined); %d items taken out "
      "of kept ones (detours, loops, stubs); dead ends left after: %d items" % (len(use_log), n_pruned, n_dead))
for w in DEAD_LOG:
    print("   dead end %-16s %-5s %5.2f mm at (%.2f, %.2f)" % (w[0], w[1], w[2], w[3][0], w[3][1]))
for w in use_log:
    print("   %-20s %-16s %3d items %6.1f mm at (%.2f, %.2f)" % (w[0], w[1], w[2], w[3], w[4][0], w[4][1]))

# ---------------------------------------------------------------- 4. duplicate copper
b.BuildConnectivity()


def covered(t):
    L = t.GetLayer()
    nc = t.GetNetCode()
    shapes = [o.GetEffectiveShape(L) for o in b.GetTracks() if o.GetNetCode() == nc and key(o) in old and o.IsOnLayer(L)]
    shapes += [pd.GetEffectiveShape(L) for fp in b.GetFootprints() for pd in fp.Pads()
               if pd.GetNetCode() == nc and pd.IsOnLayer(L) and pd.FlashLayer(L)]
    s, e = t.GetStart(), t.GetEnd()
    Ln = max(1, int((e - s).EuclideanNorm() / p.FromMM(0.05)))
    dx, dy = e.x - s.x, e.y - s.y
    d = math.hypot(dx, dy) or 1
    nx, ny = -dy / d, dx / d
    hw = t.GetWidth() / 2 * 0.98
    for k in range(Ln + 1):
        x = s.x + dx * k / Ln
        y = s.y + dy * k / Ln
        for o in (0, 1, -1):
            q = p.VECTOR2I(int(x + o * nx * hw), int(y + o * ny * hw))
            if not any(sh.Collide(q, 0) for sh in shapes):
                return False
    return True


def groups_of(nc):
    conn = b.GetConnectivity()
    its = net_items(nc)
    uid = {it.m_Uuid.AsString() for it in its}
    g = UF()
    for it in its:
        g.f(it.m_Uuid.AsString())
        for o in conn.GetConnectedItems(it):
            if o.m_Uuid.AsString() in uid:
                g.u(it.m_Uuid.AsString(), o.m_Uuid.AsString())
    return len({g.f(it.m_Uuid.AsString()) for it in its if it.Type() == p.PCB_PAD_T})


dup = 0
for nc in sorted({t.GetNetCode() for t in new_items()}):
    cand = [t for t in new_items() if t.GetNetCode() == nc and t.Type() != p.PCB_VIA_T and covered(t)]
    if not cand:
        continue
    before = groups_of(nc)
    saved = [(t.GetStart(), t.GetEnd(), t.GetWidth(), t.GetLayer()) for t in cand]
    for t in cand:
        b.Delete(t)
    b.BuildConnectivity()
    if groups_of(nc) > before:
        for s, e, w, L in saved:
            n = p.PCB_TRACK(b)
            n.SetStart(s)
            n.SetEnd(e)
            n.SetWidth(w)
            n.SetLayer(L)
            n.SetNetCode(nc)
            b.Add(n)
        b.BuildConnectivity()
    else:
        dup += len(cand)
n_dead2 = dead_ends()
print("duplicate copper: %d new tracks wholly on old copper of their net deleted; dead ends after: %d" % (dup, n_dead2))

# ---------------------------------------------------------------- report and save
rep = {}
for t in new_items():
    d = rep.setdefault(short(t.GetNetname()), {"tracks": 0, "mm": 0.0, "vias": 0, "layers": []})
    if t.Type() == p.PCB_VIA_T:
        d["vias"] += 1
    else:
        d["tracks"] += 1
        d["mm"] = round(d["mm"] + p.ToMM(t.GetLength()), 2)
        ln = b.GetLayerName(t.GetLayer())
        if ln not in d["layers"]:
            d["layers"].append(ln)
print("new copper kept: %d nets, %d tracks, %.1f mm, %d vias" % (
    len(rep), sum(d["tracks"] for d in rep.values()), sum(d["mm"] for d in rep.values()),
    sum(d["vias"] for d in rep.values())))
if OPTS.get("report"):
    json.dump({"nets": rep, "cuts": cut_log, "useless": use_log, "pruned": n_pruned, "dead_ends": DEAD_LOG, "duplicates": dup},
              open(OPTS["report"], "w"), indent=1, sort_keys=True)
p.ZONE_FILLER(b).Fill(b.Zones())
p.SaveBoard(OUT, b)
print("wrote %s" % OUT)
