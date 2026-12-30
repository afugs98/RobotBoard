"""MainBoardRouteSmall (2026-12-30): the island and width rules the checker asked for after d18acdb.
check_routing.py runs them; test_route_rules.py tests them. KiCad's bundled Python.

- ISLANDS: every island of every net is joined, except the deferred Zio socket stubs (a group of socket pads
  only). A plane net's island counts as joined when it reaches the main fill island of its plane. Counted the
  corrected way: islands come from tracks and vias as well as pads, and a zone counts only with the fill islands an
  island touches (route_board.islands_of, ZonePart).
- PADLESS: any island with no pad (an anchor via joined to nothing) is listed, and fails.
- ONE: each of R5's guarded nets and each WSn_PWR net is one island, socket stubs excepted.
- R4I: each wheel LDO's OUT pad and its PTC's LDO-side pad are on one island.
- FANOUT_END: each deferred stub's end point is on its net's main island (a lone anchor via doesn't count).
- WIDTH (necks: a segment within route_width.NECK_LEN of a same-net pad narrower than the need may be
  LIGHT_FLOOR wide; counted per net): every track of a net with a floor (route_width.NET_AMPS) is at least as wide as the current it can carry
  needs: route_width.need_width over the two sides the track segment joins (net_graph: cut the segment, see which
  pads end up on each side). A segment with copper both ways round (a loop) shares the current and is held to the
  net's base floor (light floor if only light pads are on the net).
"""
import collections

import pcbnew as p

import route_board as RB
import route_width as W


class Shim:
    pass


def model(b):
    b.BuildConnectivity()
    M = Shim()
    M.b = b
    M.nets = {nc: RB.short(ni.GetNetname()) for nc, ni in b.GetNetsByNetcode().items() if nc > 0}
    M.full = {nc: ni.GetNetname() for nc, ni in b.GetNetsByNetcode().items() if nc > 0}
    return M


def pad_name(it):
    return "%s.%s" % (it.GetParentFootprint().GetReference(), it.GetNumber())


def socket_only(g):
    return RB.n_pads(g) > 0 and all(RB.is_socket_pad(it) for it in g)


def all_islands(M, nets=None):
    """{net: [groups]} for every named net (or the given net codes)."""
    out = {}
    for net, name in sorted(M.nets.items(), key=lambda kv: kv[1]):
        if name.startswith("unconnected-") or (nets is not None and net not in nets):
            continue
        out[net] = RB.islands_of(M, net)
    return out


def stuck_of(M, net, groups):
    """(open islands, deferred socket groups) of one net."""
    keep, deferred = [], []
    for g in groups:
        (deferred if socket_only(g) else keep).append(g)
    if M.nets[net] in RB.PLANE_NETS:
        return [g for g in keep if not RB.on_plane(M, net, g)], deferred
    keep.sort(key=lambda g: (-RB.n_pads(g), -len(g)))
    return keep[1:], deferred


def where(g):
    return RB.fmt_bbox(g) if any(it.Type() != p.PCB_ZONE_T for it in g) else "(zone fill only)"


def islands_rules(M, isl):
    fails, lines = [], []
    stuck, deferred, padless, one = [], [], [], []
    for net, groups in isl.items():
        name = M.nets[net]
        st, de = stuck_of(M, net, groups)
        deferred += [(name, g) for g in de]
        stuck += [(name, g) for g in st]
        padless += [(name, g) for g in groups if RB.n_pads(g) == 0]
        if name in RB.GUARDED or (name.startswith("WS") and name.endswith("_PWR")):
            n = len([g for g in groups if not socket_only(g)])
            if n > 1:
                one.append("%s: %d islands" % (name, n))
    lines.append("ISLANDS: stuck connections %d on %d nets (deferred socket stubs %d)" % (
        len(stuck), len({s for s, _ in stuck}), len(deferred)))
    lines += ["   %-16s %s" % (name, where(g)) for name, g in stuck[:80]]
    if stuck:
        fails.append("ISLANDS: %d" % len(stuck))
    lines.append("PADLESS: islands with no pad %d" % len(padless))
    lines += ["   %-16s %s" % (name, where(g)) for name, g in padless[:40]]
    if padless:
        fails.append("PADLESS: %d" % len(padless))
    lines.append("ONE (guarded and WSn_PWR nets one island, stubs excepted): problems %d" % len(one))
    lines += ["   " + s for s in one]
    if one:
        fails.append("ONE: %s" % ", ".join(one))
    return fails, lines, stuck, deferred


def r4_islands(M, isl):
    fails, lines = [], []
    code = {v: k for k, v in M.nets.items()}
    for n in (1, 2, 3, 4):
        w = "WS%d_LDO" % n
        groups = isl.get(code.get(w), [])
        at = {}
        for k, g in enumerate(groups):
            for it in g:
                if it.Type() == p.PCB_PAD_T:
                    at[pad_name(it)] = (k, it)
        ldo = [pn for pn, (k, it) in at.items() if it.GetParentFootprint().GetValue().startswith("TPS7A4001")]
        ptc = [pn for pn in at if pn.startswith("F")]
        ok = bool(ldo and ptc) and len({at[x][0] for x in ldo + ptc}) == 1
        lines.append("R4I %s: LDO OUT %s and PTC %s on one island: %s" % (w, ",".join(ldo), ",".join(ptc),
                                                                         "yes" if ok else "NO"))
        if not ok:
            fails.append("R4I: %s" % w)
    return fails, lines


def fanout_end_ok(isl, net, item):
    """True if item (an end point) is on an island of its net that holds a pad other than a socket pad."""
    u = item.m_Uuid.AsString()
    for g in isl.get(net, []):
        if any(it.Type() != p.PCB_ZONE_T and it.m_Uuid.AsString() == u for it in g):
            return any(it.Type() == p.PCB_PAD_T and not RB.is_socket_pad(it) for it in g)
    return False


# ------------------------------------------------------------------ WIDTH
LAYERS4 = (p.F_Cu, p.B_Cu, p.In1_Cu, p.In2_Cu)


def _junctions(b, net):
    """Pads, vias and zone fill islands of a net: (item, {layer: shape}, bbox, (amps, light) or None)."""
    out = []
    for fp in b.GetFootprints():
        for pd in fp.Pads():
            if pd.GetNetCode() != net:
                continue
            sh = {L: pd.GetEffectiveShape(L) for L in LAYERS4 if pd.IsOnLayer(L) and pd.FlashLayer(L)}
            dnp = fp.IsDNP() if hasattr(fp, "IsDNP") else False
            out.append((pd, sh, pd.GetBoundingBox(), W.pad_amps(fp.GetReference(), fp.GetValue(),
                                                               RB.short(pd.GetNetname()), dnp)))
    for t in b.GetTracks():
        if t.GetNetCode() == net and t.Type() == p.PCB_VIA_T:
            out.append((t, {L: t.GetEffectiveShape(L) for L in LAYERS4}, t.GetBoundingBox(), None))
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetCode() != net:
            continue
        for L in LAYERS4:
            if z.IsOnLayer(L):
                fp_ = z.GetFilledPolysList(L)
                for k in range(fp_.OutlineCount()):
                    u = fp_.UnitSet(k)
                    out.append((z, {L: u}, u.BBox(), None))
    return out


def _hash(boxes, G=1000000):
    cells = collections.defaultdict(list)
    for k, bb in enumerate(boxes):
        for gx in range(bb.GetLeft() // G, bb.GetRight() // G + 1):
            for gy in range(bb.GetTop() // G, bb.GetBottom() // G + 1):
                cells[(gx, gy)].append(k)
    return cells


def net_graph(b, net):
    """The net as a graph: vertices are its junctions (pads, vias, fill islands) and the free ends and corners of
    its tracks; each track segment is an edge between its two end vertices. A track end inside a junction's copper
    on its layer is that junction. Junctions whose copper overlaps are joined by fixed (uncuttable) edges.
    Returns (n vertices, amps per vertex, fixed adjacency, segment edges [(track, u, v)])."""
    J = _junctions(b, net)
    cells = _hash([j[2] for j in J])
    fixed = collections.defaultdict(set)
    seen = set()
    for ks in cells.values():
        for i in range(len(ks)):
            for k in range(i + 1, len(ks)):
                a, c = ks[i], ks[k]
                if (a, c) in seen:
                    continue
                seen.add((a, c))
                for L in J[a][1]:
                    if L in J[c][1] and J[a][1][L].Collide(J[c][1][L], 0):
                        fixed[a].add(c)
                        fixed[c].add(a)
                        break
    amps = [j[3] for j in J]
    ends = {}
    segs = []
    G = 1000000

    def vertex(L, pt):
        key = (L, pt.x, pt.y)
        if key in ends:
            return ends[key]
        hit = None
        for k in cells.get((pt.x // G, pt.y // G), []):
            sh = J[k][1].get(L)
            if sh is not None and sh.Collide(pt, 0):
                hit = k
                break
        if hit is None:
            hit = len(amps)
            amps.append(None)
        ends[key] = hit
        return hit
    for t in b.GetTracks():
        if t.GetNetCode() == net and t.Type() == p.PCB_TRACE_T:
            L = t.GetLayer()
            segs.append((t, vertex(L, t.GetStart()), vertex(L, t.GetEnd())))
    return len(amps), amps, fixed, segs, [j[0] for j in J if j[0].Type() == p.PCB_PAD_T]


def is_neck(t, need, pads):
    """A track segment narrower than need is a neck, and passes, if it is at least LIGHT_FLOOR wide and lies within
    NECK_LEN of the outline of one pad of its net that is itself narrower than need (route_board.neck_for)."""
    if p.ToMM(t.GetWidth()) < W.LIGHT_FLOOR - 1e-6:
        return False
    L = t.GetLayer()
    lim = p.FromMM(W.NECK_LEN + 0.05)
    for pd in pads:
        if min(p.ToMM(pd.GetSize().x), p.ToMM(pd.GetSize().y)) >= need - 1e-6:
            continue
        if not (pd.IsOnLayer(L) and pd.FlashLayer(L)):
            continue
        sh = pd.GetEffectiveShape(L)
        if sh.Collide(t.GetStart(), lim) and sh.Collide(t.GetEnd(), lim):
            return True
    return False


LAST_BAD = []      # (net name, track, width it needs) of the last width_rule run (route_widen.py)


def width_rule(b, only=None):
    """WIDTH over every net with a floor. Returns (fails, lines, table); the failing segments go to LAST_BAD."""
    fails, lines, table = [], [], []
    del LAST_BAD[:]
    for nc, ni in sorted(b.GetNetsByNetcode().items(), key=lambda kv: RB.short(kv[1].GetNetname())):
        name = RB.short(ni.GetNetname())
        if nc <= 0 or not W.has_floor(name) or (only and name not in only):
            continue
        n, amps, fixed, segs, pads = net_graph(b, nc)
        if not segs:
            table.append((name, None, None, 0, 0))
            continue
        adj = collections.defaultdict(list)
        for a, cs in fixed.items():
            for c in cs:
                adj[a].append((c, -1))
        for k, (_, u, v) in enumerate(segs):
            adj[u].append((v, k))
            adj[v].append((u, k))
        bad = []
        narrow = None
        necks = 0
        for k, (t, u, v) in enumerate(segs):
            wmm = p.ToMM(t.GetWidth())
            if u == v:
                continue
            comp = {u: 0}
            st = [u]
            while st:                                   # everything reachable from u without this segment
                x = st.pop()
                for y, e in adj[x]:
                    if e != k and y not in comp:
                        comp[y] = 0
                        st.append(y)
            if v in comp:                               # a loop: the segment shares the current
                side_a = [amps[x] for x in comp if amps[x] is not None]
                need = W.LIGHT_FLOOR if all(lt for _, lt in side_a) else W.BASE.get(name, W.LIGHT_FLOOR)
                cur, loop = 0.0, True
            else:
                side_a = [amps[x] for x in comp if amps[x] is not None]
                side_b = [amps[x] for x in range(n) if x not in comp and amps[x] is not None]
                need, cur = W.need_width(name, side_a, side_b)
                loop = False
            neck = wmm < need - 1e-6 and is_neck(t, need, pads)
            if neck:
                necks += 1
            elif narrow is None or wmm < narrow[0] - 1e-9 or (abs(wmm - narrow[0]) < 1e-9 and need > narrow[1]):
                narrow = (wmm, need)
            if wmm < need - 1e-6 and not neck:
                LAST_BAD.append((name, t, need))
                s, e = t.GetStart(), t.GetEnd()
                bad.append("%s %.2f mm < %.2f mm (%s) %s (%.1f, %.1f)-(%.1f, %.1f)" % (
                    name, wmm, need, "in a loop" if loop else "%.2f A" % cur, t.GetLayerName(),
                    p.ToMM(s.x) - RB.OX, p.ToMM(s.y) - RB.OY, p.ToMM(e.x) - RB.OX, p.ToMM(e.y) - RB.OY))
        if narrow is None:
            narrow = (min(p.ToMM(t.GetWidth()) for t, _, _ in segs), 0.0)
        table.append((name, narrow[0], narrow[1], len(bad), necks))
        if bad:
            fails.append("WIDTH: %s %d" % (name, len(bad)))
            lines += ["   " + s for s in bad[:12]]
    hdr = ["WIDTH: nets with a floor %d; nets with a track below the width its current needs: %d" % (
        len(table), len([r for r in table if r[3]]))]
    for name, nw, need, nbad, nnk in table:
        base = W.BASE.get(name, W.LIGHT_FLOOR)
        if nw is None:
            hdr.append("   %-14s no tracks (pours and pads only); %s A (%s)" % (name, W.NET_AMPS[name][0],
                                                                            W.NET_AMPS[name][1]))
        else:
            hdr.append("   %-14s narrowest %.2f mm (needs %.2f there); base floor %.2f; %s A (%s)%s%s" % (
                name, nw, need, base, W.NET_AMPS[name][0], W.NET_AMPS[name][1],
                "; %d necks at fine-pitch pads" % nnk if nnk else "", "; %d tracks below" % nbad if nbad else ""))
    return fails, hdr + lines, table
