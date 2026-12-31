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
- WIDTH (necks: a segment within route_width.NECK_LEN of a same-net pad narrower than the need may be as narrow
  as route_width.neck_floor allows for the net's narrowest such pad; counted per net): every track of a net with a
  floor (route_width.NET_AMPS) is at least as wide as the current it can carry needs: route_width.need_width over
  the sides the track segment joins (net_graph: cut the segment, see which pads end up on each side; the worst side
  at a T). A segment with copper both ways round (a loop) shares the current and is held to the net's base floor
  (light floor if only light pads are on the net). Vias: each layer change's vias, rated together
  (route_width.via_amps), carry the current through them; PACK_PROT's at least 4.3 A.
  MainBoardRouteSmall fixes (checker on 03c9070, finding 4): net_graph joins copper the way KiCad does, by overlap,
  so T-joins and overlapping corners no longer split a net.
- FLOOR, CLASS (findings 1-3, 6; Wags's case c): every current-carrying net has a floor and a class that isn't the
  signal one; R5's guarded nets keep 0.2 mm and 0.6/0.3 mm vias.
- VIP (finding 9): vias in or touching an SMD pad, thermal pads aside.
MainBoardRouteSmall fixes 2 (checker on 81924ee, findings 1-5, 10, 16), replacing the matching parts above:
- WIDTH cuts whole units (a segment and the same-layer segments lying along it), so an overlapping copy no longer
  makes a "loop"; loop copper is held to route_width.loop_floor (a 1 A+ net's IPC width); a neck is judged by the
  fine pad it touches (route_width.is_fine: clearly narrower than the need), and never on a trunk; vias are rated
  by every via-only cut of the net (via_cuts), however far apart; a buck's SW pin carries the net's current.
- FLOOR also covers the Power netclass, relay contacts, power connector pins, LMR36520 VCC, TPS22917 ON, GND.
- JOINED: no net joined on the base board (joined_base.txt) left with a stuck island. PUMPG: the pump gates short.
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


def _items(b, net):
    """Every copper item of a net: [kind, item, {layer: shape}, bbox, (amps, light) or None]. kind is pad, via, trk
    or zone (one per fill island and layer)."""
    out = []
    for fp in b.GetFootprints():
        for pd in fp.Pads():
            if pd.GetNetCode() != net:
                continue
            sh = {L: pd.GetEffectiveShape(L) for L in LAYERS4 if pd.IsOnLayer(L) and pd.FlashLayer(L)}
            dnp = fp.IsDNP() if hasattr(fp, "IsDNP") else False
            out.append(["pad", pd, sh, pd.GetBoundingBox(), W.pad_amps(fp.GetReference(), fp.GetValue(),
                                                                       RB.short(pd.GetNetname()), dnp)])
    for t in b.GetTracks():
        if t.GetNetCode() != net:
            continue
        if t.Type() == p.PCB_VIA_T:
            out.append(["via", t, {L: t.GetEffectiveShape(L) for L in LAYERS4}, t.GetBoundingBox(), None])
        elif t.Type() in (p.PCB_TRACE_T, p.PCB_ARC_T):
            L = t.GetLayer()
            out.append(["trk", t, {L: t.GetEffectiveShape(L)}, t.GetBoundingBox(), None])
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetCode() != net:
            continue
        for L in LAYERS4:
            if z.IsOnLayer(L):
                fp_ = z.GetFilledPolysList(L)
                for k in range(fp_.OutlineCount()):
                    u = fp_.UnitSet(k)
                    out.append(["zone", z, {L: u}, u.BBox(), None])
    return out


def _hash(boxes, G=1000000):
    cells = collections.defaultdict(list)
    for k, bb in enumerate(boxes):
        for gx in range(bb.GetLeft() // G, bb.GetRight() // G + 1):
            for gy in range(bb.GetTop() // G, bb.GetBottom() // G + 1):
                cells[(gx, gy)].append(k)
    return cells


def net_graph(b, net):
    """The net as KiCad's connectivity sees it (MainBoardRouteSmall fixes, checker on 03c9070, finding 4): every
    copper item (pad, via, track segment, fill island) is a vertex, and two items are joined where their copper
    overlaps on a layer they share. So a T-join (a track ending mid-segment) and an overlapping corner join, as they do
    on the board. (The old graph joined track ends only at an exact shared end point or inside a pad, via or fill,
    and split 31 of the 48 floored nets on 03c9070.) Fill islands of one net don't join each other directly.
    Returns (items, adjacency {k: set}), items as in _items."""
    J = _items(b, net)
    cells = _hash([j[3] for j in J])
    adj = collections.defaultdict(set)
    seen = set()
    for ks in cells.values():
        for i in range(len(ks)):
            for k in range(i + 1, len(ks)):
                a, c = ks[i], ks[k]
                if (a, c) in seen:
                    continue
                seen.add((a, c))
                if J[a][0] == "zone" and J[c][0] == "zone":
                    continue
                if not J[a][3].Intersects(J[c][3]):
                    continue
                for L in J[a][2]:
                    if L in J[c][2] and J[a][2][L].Collide(J[c][2][L], 0):
                        adj[a].add(c)
                        adj[c].add(a)
                        break
    return J, adj


def _cut(adj, gone, n):
    """Components of the graph without the vertices in gone, among gone's neighbours: [set of vertices]."""
    comps, done = [], set()
    nb = {y for x in gone for y in adj[x]} - gone
    for s0 in nb:
        if s0 in done:
            continue
        comp = {s0}
        st = [s0]
        while st:
            x = st.pop()
            for y in adj[x]:
                if y not in gone and y not in comp:
                    comp.add(y)
                    st.append(y)
        done |= comp
        comps.append(comp)
    return comps


def _cut_need(name, J, comps):
    """(need mm, amps, loop?) for copper whose removal leaves comps: the worst side of the cut. A loop is held to
    route_width.loop_floor (MainBoardRouteSmall fixes 2: at least the IPC width of a 1 A+ net's current)."""
    pads = [x for x in range(len(J)) if J[x][0] == "pad"]
    if len(comps) < 2:                                   # a loop: the copper shares the current
        side = [J[x][4] for x in pads]
        need = W.LIGHT_FLOOR if all(lt for _, lt in side) else W.loop_floor(name)
        return need, 0.0, True
    need, cur = 0.0, 0.0
    for comp in comps:
        A = [J[x][4] for x in pads if x in comp]
        B = [J[x][4] for x in pads if x not in comp]
        n_, c_ = W.need_width(name, A, B)
        if n_ > need or (n_ == need and c_ > cur):
            need, cur = n_, c_
    return need, cur, False


def _pad_narrow(pd):
    return min(p.ToMM(pd.GetSize().x), p.ToMM(pd.GetSize().y))


def _seg_dist(a, b, q):
    """Distance (nm) from point q to segment a-b."""
    ax, ay, bx, by, qx, qy = a.x, a.y, b.x, b.y, q.x, q.y
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((qx - ax) * dx + (qy - ay) * dy) / L2))
    return ((qx - ax - t * dx) ** 2 + (qy - ay - t * dy) ** 2) ** 0.5


def _near(t, u):
    """Track u's centre line lies within track t's copper (both its ends within t's half width of t's centre line):
    the two are cut together (_units)."""
    r = t.GetWidth() / 2 + 1000
    return _seg_dist(t.GetStart(), t.GetEnd(), u.GetStart()) <= r and _seg_dist(t.GetStart(), t.GetEnd(), u.GetEnd()) <= r


def _inside(t, u):
    """Track u's copper lies within track t's copper: both of u's centre-line ends within (w_t - w_u) / 2 of t's
    centre line (MainBoardRouteSmall 23, checker on 377dc68, finding 1: the centre line alone let a 1.0 mm segment
    count as "within" a 2.0 mm stair-step piece and take its width). 1 um of slack, so exact copies merge."""
    r = (t.GetWidth() - u.GetWidth()) / 2 + 1000
    if r < 0:
        return False
    return _seg_dist(t.GetStart(), t.GetEnd(), u.GetStart()) <= r and _seg_dist(t.GetStart(), t.GetEnd(), u.GetEnd()) <= r


def _unit_width(J, adj, unit, sect=None):
    """The width (mm) a unit is judged at (MainBoardRouteSmall 23, checker on 377dc68, finding 1: it was the widest
    member's, so a 1.0 mm joint cut together with a 2.0 mm stair-step piece counted as 2.0 mm): the narrowest
    member that adds copper of its own. A member adds none when its copper lies inside another member's (_inside:
    a copy, or a piece inside a wider track) or inside the copper round it (_redundant). sect: {k: mm}, a member's
    width with a same-net pour round it (_pour_section)."""
    return _unit_width2(J, adj, unit, sect)[0]


def _unit_width2(J, adj, unit, sect=None):
    """(_unit_width, [the members at that width]): the members that set it, which is_neck judges."""
    ws = []
    for k in unit:
        t = J[k][1]
        if any(m != k and _inside(J[m][1], t) and not _inside(t, J[m][1]) for m in unit):
            continue
        if len(unit) > 1 and sect is None and _redundant(J, adj, k):
            continue
        ws.append((sect[k] if sect and k in sect else p.ToMM(t.GetWidth()), k))
    if not ws:
        ws = [(sect[k] if sect and k in sect else p.ToMM(J[k][1].GetWidth()), k) for k in unit]
    w = min(x for x, _ in ws)
    return w, [k for x, k in ws if x < w + 1e-6]


def _units(J, adj):
    """MainBoardRouteSmall fixes 2 (checker on 81924ee, finding 3): the track segments cut together. A segment and
    every same-layer segment that lies within it, or that it lies within (an overlapping copy, a stair-step corner
    piece), are one unit: cutting one of them alone leaves the other and calls it a loop. MainBoardRouteSmall 23
    (checker on 377dc68, finding 1): segments of one width join by the centre line (_near), segments of different
    widths only when one's copper lies inside the other's (_inside), so a narrow joint is never cut together with
    the wider copper it merely touches. The unit's width is _unit_width's."""
    out, seen = [], set()
    for k in range(len(J)):
        if J[k][0] != "trk" or k in seen:
            continue
        t = J[k][1]
        u = {k}
        st = [k]
        while st:
            x = st.pop()
            tx = J[x][1]
            for m in adj[x]:
                if m in u or J[m][0] != "trk" or J[m][1].GetLayer() != tx.GetLayer():
                    continue
                tm = J[m][1]
                if (abs(tx.GetWidth() - tm.GetWidth()) <= 1000 and (_near(tx, tm) or _near(tm, tx))) \
                        or _inside(tx, tm) or _inside(tm, tx):
                    u.add(m)
                    st.append(m)
        seen |= u
        out.append(sorted(u))
    return out


def _in_zone(J, adj, k):
    """The same-net fill islands on the segment's layer that hold its start, end and middle: [vertex]."""
    t = J[k][1]
    L = t.GetLayer()
    a, c = t.GetStart(), t.GetEnd()
    mid = p.VECTOR2I((a.x + c.x) // 2, (a.y + c.y) // 2)
    out = []
    for m in adj[k]:
        if J[m][0] == "zone" and L in J[m][2]:
            u = J[m][2][L]
            if u.Contains(a) and u.Contains(c) and u.Contains(mid):
                out.append(m)
    return out


def _poly(J, x, L):
    """Item x's copper on layer L as a SHAPE_POLY_SET (5 um error, inside)."""
    if J[x][0] == "zone":
        return J[x][2][L]
    ps = p.SHAPE_POLY_SET()
    J[x][1].TransformShapeToPolygon(ps, L, 0, p.FromMM(0.005), p.ERROR_INSIDE)
    return ps


REDUNDANT_MM2 = 0.002   # a segment with less copper than this outside the rest of the net's copper adds nothing


def _redundant(J, adj, k):
    """MainBoardRouteSmall 23: the segment's copper lies (but for REDUNDANT_MM2) inside its same-net neighbours'
    copper on its layer (a short stair-step piece at a corner of wider track). Taking it out changes no copper, so
    as a 'loop' it carries nothing of its own. Used only for loop members: a real cut never has this. Never for a
    unit under a same-net pour: the pour is cut with the unit there, and counting it as the copper round the tracks
    let a narrow pour in a loop escape its loop floor (checker's re-check of cff772c)."""
    L = J[k][1].GetLayer()
    rest = p.SHAPE_POLY_SET()
    for m in adj[k]:
        if L in J[m][2] and J[m][0] in ("trk", "pad", "via", "zone"):
            rest.BooleanAdd(_poly(J, m, L))
    out = _poly(J, k, L)
    out.BooleanSubtract(rest)
    return out.Area() < REDUNDANT_MM2 * 1e12


SECT_STEP = 0.05    # mm between sample points along a segment under a pour
SECT_RAY = 0.01     # mm steps of the ray across it
SECT_MAX = 3.0      # mm: a pour wider than this on a side counts as this
SECT_TOL = 0.01     # mm: a pour section this much under the need passes (the fill's 5 um arc error on each edge)


def _pour_section(J, k, zs):
    """MainBoardRouteSmall 23 (checker on 377dc68, finding 3): the narrowest cross-section (mm) of the copper at a
    segment under a same-net pour: at points SECT_STEP apart along it (not inside a same-net pad, which carries the
    current there), rays both ways square to the segment, each side the larger of the track's half width and the
    distance the fill reaches before its first gap."""
    t = J[k][1]
    L = t.GetLayer()
    a, c = t.GetStart(), t.GetEnd()
    dx, dy = c.x - a.x, c.y - a.y
    Ln = (dx * dx + dy * dy) ** 0.5
    if Ln == 0:
        return p.ToMM(t.GetWidth())
    nx, ny = -dy / Ln, dx / Ln
    hw = t.GetWidth() / 2
    fills = [J[m][2][L] for m in zs]
    pads = [J[x][2][L] for x in range(len(J)) if J[x][0] == "pad" and L in J[x][2]]
    n = max(1, int(p.ToMM(int(Ln)) / SECT_STEP))
    best = None
    for i in range(n + 1):
        q = p.VECTOR2I(int(a.x + dx * i / n), int(a.y + dy * i / n))
        if any(sh.Collide(q, 0) for sh in pads):
            continue
        w = 0.0
        for sg in (1, -1):
            d, st = 0, p.FromMM(SECT_RAY)
            while d + st <= p.FromMM(SECT_MAX):
                r = p.VECTOR2I(int(q.x + sg * nx * (d + st)), int(q.y + sg * ny * (d + st)))
                if not any(f.Contains(r) for f in fills):
                    break
                d += st
            h = st
            while h > 1000:                              # the gap edge to 1 um
                h //= 2
                r = p.VECTOR2I(int(q.x + sg * nx * (d + h)), int(q.y + sg * ny * (d + h)))
                if any(f.Contains(r) for f in fills):
                    d += h
            w += max(d, hw)
        best = w if best is None else min(best, w)
    return p.ToMM(int(best)) if best is not None else p.ToMM(t.GetWidth())


POUR_NECK_OK = {
    # Until 2027-01-31: the accepted pour necks, listed and not failed. (net, box x0, y0, x1, y1 in board mm):
    # (the narrowest section accepted, mm; why). Every segment of the unit must lie in the box, and a section under
    # the minimum fails as usual (checker's re-check of cff772c).
    ("3V3", 47.8, 18.9, 48.4, 19.2): (0.30, "U202 pin 7's exit (0.5 mm pitch): the 3V3 pour is 0.33 mm wide for the "
    "0.36 mm from the pad's end to x 48.28, between pin 8's and pin 6's clearances (it was 0.26-0.38 mm for about "
    "1 mm before USB_3V3's via moved to (48.43, 19.85)); a trunk neck, accepted for now (checker on 377dc68, "
    "finding 3)"),
}


def _pour_ok(name, J, unit, wmm):
    """The POUR_NECK_OK reason for a pour unit at wmm mm, or None: same net, every member's ends in the box, and
    wmm at least the entry's minimum."""
    for (n_, x0, y0, x1, y1), (wmin, why) in POUR_NECK_OK.items():
        if n_ != name or wmm < wmin - 1e-6:
            continue
        if all(x0 <= p.ToMM(q.x) - RB.OX <= x1 and y0 <= p.ToMM(q.y) - RB.OY <= y1
               for k in unit for q in (J[k][1].GetStart(), J[k][1].GetEnd())):
            return why
    return None


def is_neck(J, unit, need, comps, adj=None, w=None):
    """A unit narrower than need is a neck, and passes, only if (MainBoardRouteSmall fixes 2, checker on 81924ee,
    finding 2):
    - it lies within NECK_LEN of a same-net pad that is clearly narrower than the need (route_width.is_fine);
    - it is at least route_width.neck_floor of the pad it touches (the nearest such pad), not of the net's narrowest;
    - it is a leg, not a trunk: where the cut splits the net, the side holding that pad holds no pad of another part.
    Returns (neck?, why not)."""
    if w is None:
        w = _unit_width(J, adj, unit) if adj is not None else min(p.ToMM(J[k][1].GetWidth()) for k in unit)
    lim = p.FromMM(W.NECK_LEN + 0.05)
    best = None
    for x in range(len(J)):
        if J[x][0] != "pad":
            continue
        pd = J[x][1]
        if not W.is_fine(_pad_narrow(pd), need):
            continue
        ok = True
        dmin = None
        for k in unit:
            t = J[k][1]
            L = t.GetLayer()
            if not (pd.IsOnLayer(L) and pd.FlashLayer(L)):
                ok = False
                break
            sh = pd.GetEffectiveShape(L)
            if not (sh.Collide(t.GetStart(), lim) and sh.Collide(t.GetEnd(), lim)):
                ok = False
                break
            d = _seg_dist(t.GetStart(), t.GetEnd(), pd.GetPosition())
            dmin = d if dmin is None else min(dmin, d)
        if ok and (best is None or dmin < best[0]):
            best = (dmin, x)
    if best is None:
        return False, "no fine-pitch pad"
    pd = J[best[1]][1]
    if w < W.neck_floor(_pad_narrow(pd), need) - 1e-6:
        return False, "under the neck floor of %s.%s" % (pd.GetParentFootprint().GetReference(), pd.GetNumber())
    if len(comps) >= 2:
        ref = pd.GetParentFootprint().GetReference()
        for comp in comps:
            if best[1] in comp:
                others = {J[x][1].GetParentFootprint().GetReference() for x in comp if J[x][0] == "pad"} - {ref}
                if others:
                    return False, "a trunk (%s side also feeds %s)" % (ref, ",".join(sorted(others)[:3]))
    return True, ""


LAST_BAD = []      # (net name, track, width it needs) of the last width_rule run (route_widen.py)
LAST_VIAS = []     # (net name, [vias], amps needed, amps rated) of the last width_rule run (route_vias.py)
POUR_EXCEPTED = []      # pour necks under POUR_NECK_OK in the last width_rule run: listed, not failed
LAST_NECKPADS = set()   # (ref, pad) of fine pads that a failing trunk neck touched (route_board: no neck there)
VIA_ENUM_MAX = 12  # layer islands: up to this many, every bipartition is tried; more, the pairwise cuts only


def via_cuts(J, adj):
    """MainBoardRouteSmall fixes 2 (checker on 81924ee, finding 4: no 3 mm VIA_CLUSTER limit): the via-only cuts
    of a net. The copper without its vias falls into layer islands (a TH pad or a fill joins its layers); each via
    joins the islands it touches. For a side S (a connected set of islands), the vias leaving S are a cut that
    carries S's current. With up to VIA_ENUM_MAX islands every connected side is tried; with more (the plane
    nets), the sides left by every single via and by every set of vias joining one island to one other.
    Returns [([via indices], [copper index sets of the sides])]."""
    vias = [k for k in range(len(J)) if J[k][0] == "via"]
    if not vias:
        return []
    isl, comp_of = [], {}
    for s0 in range(len(J)):
        if J[s0][0] == "via" or s0 in comp_of:
            continue
        c = {s0}
        st = [s0]
        while st:
            x = st.pop()
            for y in adj[x]:
                if J[y][0] != "via" and y not in c:
                    c.add(y)
                    st.append(y)
        for x in c:
            comp_of[x] = len(isl)
        isl.append(c)
    vt = {v: {comp_of[y] for y in adj[v] if J[y][0] != "via"} for v in vias}
    vt = {v: s_ for v, s_ in vt.items() if len(s_) >= 2}
    n = len(isl)
    vadj = collections.defaultdict(list)
    for v, s_ in vt.items():
        for a in s_:
            vadj[a].append(v)

    def connected(S, cut):
        S = set(S)
        if not S:
            return False
        s0 = next(iter(S))
        seen = {s0}
        st = [s0]
        while st:
            a = st.pop()
            for v in vadj[a]:
                if v in cut:
                    continue
                for c in vt[v]:
                    if c in S and c not in seen:
                        seen.add(c)
                        st.append(c)
        return seen == S

    # A side S (a connected set of islands, not all of them): the vias leaving it carry S's current. The far side
    # may fall apart (a via joining three islands); its current is still the one crossing S's edge.
    sides = set()
    if n <= VIA_ENUM_MAX:
        for mask in range(1, (1 << n) - 1):
            S = frozenset(i for i in range(n) if mask >> i & 1)
            cut = {v for v, s_ in vt.items() if s_ & S and s_ - S}
            if cut and connected(S, cut):
                sides.add(S)
    else:
        cand = set(frozenset([v]) for v in vt)
        pairs = collections.defaultdict(set)
        for v, s_ in vt.items():
            for a in s_:
                for c in s_:
                    if a < c:
                        pairs[(a, c)].add(v)
        cand |= {frozenset(vs) for vs in pairs.values()}
        for cut in cand:
            for a0 in set().union(*[vt[v] for v in cut]):
                seen = {a0}
                st = [a0]
                while st:
                    a = st.pop()
                    for v in vadj[a]:
                        if v in cut:
                            continue
                        for c in vt[v]:
                            if c not in seen:
                                seen.add(c)
                                st.append(c)
                if len(seen) < n:
                    sides.add(frozenset(seen))
    out = collections.defaultdict(list)
    for S in sides:
        cut = frozenset(v for v, s_ in vt.items() if s_ & S and s_ - S)
        if cut:
            out[cut].append(set().union(*[isl[i] for i in S]))
    return sorted(((sorted(c), As) for c, As in out.items()), key=lambda ca: (len(ca[0]), ca[0]))


def width_rule(b, only=None):
    """WIDTH over every net with a floor: tracks and vias. Returns (fails, lines, table); the failing segments go to
    LAST_BAD, the vias rated below their current to LAST_VIAS.
    - Tracks (MainBoardRouteSmall fixes 2): each unit (_units: a segment with the same-layer segments overlapping
      it lengthwise) is cut out of the net's copper graph; the current is route_width.need_width over the sides it
      leaves (the worst one at a T). Copper that still joins round it (a loop) is held to route_width.loop_floor.
      A unit inside a same-net fill is cut together with the fill, and judged at the copper's narrowest
      cross-section there (_pour_section); POUR_NECK_OK lists the accepted pour necks. A neck at a fine pad passes
      (is_neck: by the pad it touches, on a leg only).
    - Vias: every via-only cut (via_cuts, any distance apart); their EST ratings (route_width.via_amps) summed must
      carry the cut's current, and for PACK_PROT at least route_width.VIA_GROUP_AMPS (4.3 A) wherever the current
      is real."""
    fails, lines, table = [], [], []
    del LAST_BAD[:]
    del LAST_VIAS[:]
    del POUR_EXCEPTED[:]
    LAST_NECKPADS.clear()
    for nc, ni in sorted(b.GetNetsByNetcode().items(), key=lambda kv: RB.short(kv[1].GetNetname())):
        name = RB.short(ni.GetNetname())
        if nc <= 0 or not W.has_floor(name) or (only and name not in only):
            continue
        J, adj = net_graph(b, nc)
        segs = [k for k in range(len(J)) if J[k][0] == "trk"]
        pads_ = [x for x in range(len(J)) if J[x][0] == "pad"]
        bad, vbad = [], []
        narrow = None
        necks = 0
        for unit in _units(J, adj):
            zs = [_in_zone(J, adj, k) for k in unit]
            gone = set(unit)
            sect = None
            if all(zs):                                  # under a same-net pour: the pour and the tracks together
                zall = sorted({m for z in zs for m in z})
                sect = {k: _pour_section(J, k, zall) for k in unit}
                gone |= set(zall)
            wmm, thin = _unit_width2(J, adj, unit, sect)
            comps = _cut(adj, gone, len(J))
            need, cur, loop = _cut_need(name, J, comps)
            neck, why = (False, "")
            short_ = wmm < need - 1e-6 - (SECT_TOL if sect is not None else 0.0)
            if short_ and loop and sect is None and all(_redundant(J, adj, k) for k in unit):
                continue                                 # stair-step pieces wholly inside the copper round them
            if short_:
                neck, why = is_neck(J, thin, need, comps, adj, wmm)
            if neck:
                necks += 1
            elif narrow is None or wmm < narrow[0] - 1e-9 or (abs(wmm - narrow[0]) < 1e-9 and need > narrow[1]):
                narrow = (wmm, need)
            if short_ and not neck and sect is not None:
                why_ok = _pour_ok(name, J, unit, wmm)
                if why_ok:
                    t = J[unit[0]][1]
                    POUR_EXCEPTED.append("%s pour %.2f mm < %.2f mm at (%.1f, %.1f): %s" % (
                        name, wmm, need, p.ToMM(t.GetStart().x) - RB.OX, p.ToMM(t.GetStart().y) - RB.OY, why_ok))
                    continue
            if short_ and not neck:
                for k in unit:
                    LAST_BAD.append((name, J[k][1], need))
                if why.startswith("a trunk") or why.startswith("under"):
                    for x in pads_:
                        pd = J[x][1]
                        if W.is_fine(_pad_narrow(pd), need):
                            t0 = J[unit[0]][1]
                            if pd.GetEffectiveShape(t0.GetLayer()).Collide(t0.GetStart(), p.FromMM(W.NECK_LEN)) \
                                    if pd.IsOnLayer(t0.GetLayer()) else False:
                                LAST_NECKPADS.add((pd.GetParentFootprint().GetReference(), pd.GetNumber()))
                t = J[unit[0]][1]
                s_, e_ = t.GetStart(), t.GetEnd()
                bad.append("%s %s%.2f mm < %.2f mm (%s)%s %s (%.1f, %.1f)-(%.1f, %.1f)%s" % (
                    name, "pour " if sect is not None else "", wmm, need, "in a loop" if loop else "%.2f A" % cur,
                    " x%d" % len(unit) if len(unit) > 1 else "", t.GetLayerName(),
                    p.ToMM(s_.x) - RB.OX, p.ToMM(s_.y) - RB.OY, p.ToMM(e_.x) - RB.OX, p.ToMM(e_.y) - RB.OY,
                    "; not a neck: " + why if why and why != "no fine-pitch pad" else ""))
        for cl, As in via_cuts(J, adj):
            want = 0.0
            for A in As:
                Ap = [J[x][4] for x in pads_ if x in A]
                Bp = [J[x][4] for x in pads_ if x not in A]
                _, cur = W.need_width(name, Ap, Bp)
                small = Ap if sum(a for a, _ in Ap) <= sum(a for a, _ in Bp) else Bp
                light = not small or all(lt for _, lt in small)
                want = max(want, max(cur, W.VIA_GROUP_AMPS.get(name, 0.0)) if not light else cur)
            rated = sum(W.via_amps(p.ToMM(J[x][1].GetBoundingBox().GetWidth())) for x in cl)
            if rated < want - 1e-6:
                LAST_VIAS.append((name, [J[x][1] for x in cl], want, rated))
                pos = J[cl[0]][1].GetPosition()
                vbad.append("%s via%s %s at (%.2f, %.2f): rated %.1f A < %.2f A" % (
                    name, "s" if len(cl) > 1 else "", "+".join("%.2f" % p.ToMM(J[x][1].GetBoundingBox().GetWidth())
                                                              for x in cl),
                    p.ToMM(pos.x) - RB.OX, p.ToMM(pos.y) - RB.OY, rated, want))
        if not segs:
            table.append((name, None, None, 0, 0, len(vbad)))
        else:
            if narrow is None:
                narrow = (min(p.ToMM(J[k][1].GetWidth()) for k in segs), 0.0)
            table.append((name, narrow[0], narrow[1], len(bad), necks, len(vbad)))
        if bad:
            fails.append("WIDTH: %s %d" % (name, len(bad)))
            lines += ["   " + s_ for s_ in bad[:12]]
        if vbad:
            fails.append("WIDTH: %s vias %d" % (name, len(vbad)))
            lines += ["   " + s_ for s_ in vbad[:12]]
    hdr = ["WIDTH: nets with a floor %d; nets with a track below the width its current needs: %d; with vias rated "
           "below their current: %d" % (len(table), len([r for r in table if r[3]]), len([r for r in table if r[5]]))]
    hdr += ["   excepted (POUR_NECK_OK): " + x for x in POUR_EXCEPTED]
    for name, nw, need, nbad, nnk, nvb in table:
        base = W.FIXED_W.get(name, W.BASE.get(name, W.LIGHT_FLOOR))
        lf = W.loop_floor(name)
        extra = ("; %d necks at fine-pitch pads (legs)" % nnk if nnk else "") + ("; %d tracks below" % nbad if nbad else "") \
            + ("; %d via groups under-rated" % nvb if nvb else "")
        if nw is None:
            hdr.append("   %-14s no tracks (pours and pads only); %s A (%s)%s" % (
                name, W.NET_AMPS[name][0], W.NET_AMPS[name][1], extra))
        else:
            hdr.append("   %-14s narrowest %.2f mm (needs %.2f there); base floor %.2f; loop floor %.2f; %s A (%s)%s" % (
                name, nw, need, base, lf, W.NET_AMPS[name][0], W.NET_AMPS[name][1], extra))
    return fails, hdr + lines, table


# ------------------------------------------------------------------ FLOOR and CLASS (checker on 03c9070, findings 1-3, 6)
# FLOOR: every net on an inductor, a fuse, a regulator's or gate driver's power pin, a rated FET's channel or a rated
# diode has a floor in route_width.NET_AMPS. CLASS: every net that carries current by that table, every switch node,
# fused feed and rail, and every R5 guarded net gets a track class that isn't the signal one (wclass "sig" or "hz",
# 0.15 mm under --small); a guarded net also keeps 0.2 mm tracks and 0.6/0.3 mm vias. Both work from design.py, so
# they fail before a route, not after one.
import os as _os
import re as _re

POWER_PINS = {"VIN", "VIN1", "VIN2", "VOUT", "VI", "VO", "OUT", "IN", "SW", "V_{DD}", "VCC"}
# MainBoardRouteSmall fixes 2 (checker on 81924ee, finding 10): FLOOR also covers the Power netclass, the relay
# contacts, the power connector pins, a load switch's ON line and the plane nets. VCC above is a regulator's own
# bias pin (LMR36520 VCC: BUCK_VCC, TRK_VCC, NVB_VCC, AUX_VCC).
POWER_PINS_BY_IC = {"TPS22917": {"ON"}}       # the load switch's ON line also drives Q402 / Q2002 (PERIPH_EN)
RELAY_COIL_PINS = {"G5V-2": {"1", "16"}}      # every other pin of these relays is a contact
CONN_PIN_NAMES = {"VBUS", "VIN", "VCC", "5V", "3V3", "+5V", "+3V3", "+24V", "V+"}
POWER_CONN_PINS = {                           # connector pins that carry a supply or load current (Pin_N names)
    "J101": {"1"}, "J102": {"1"}, "J701": {"1", "3"}, "J702": {"1", "2"}, "J703": {"1", "2", "3", "4"},
    "J901": {"1", "2"}, "J902": {"1", "2"}, "J903": {"1", "2"}, "J904": {"1", "2"}, "J1001": {"1", "2"},
    "J1101": {"1"}, "J1503": {"7", "15"}, "J1901": {"1"}, "J2001": {"1"}, "J2002": {"1"}, "J2003": {"1"},
    "J2004": {"1"}, "J2104": {"1", "2"}, "J2105": {"1"}, "J2106": {"1", "2"}, "J502": {"1"},
}
POWER_ICS = _re.compile(r"^(LMR36520|AP2112|LM2936|TPS7A4|TPS22917|TPS2116|UCC27511)")
RATED_FET = _re.compile(r"(?<![A-Za-z0-9.])(\d+(\.\d+)?)\s*A\b|^(BUK9M|HYG|DMN10H)")   # not "AO3401A"
RATED_DIODE = _re.compile(r"\(\s*\d+(\.\d+)?\s*A\b")


def _pin_names(q):
    import libquery as LQ
    lib, name = q["lib"].split(":", 1)
    path = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "RobotBoardV1.kicad_sym") \
        if lib == "RobotBoardV1" else None
    try:
        return {a: b for a, b, *_ in LQ.pins(LQ.get_symbol(lib, name, path), lib, path)}
    except Exception:
        return {}


def floor_needed():
    """{net: [reasons]} for every net the FLOOR rule says must have a floor (GND and NC aside)."""
    out = {}
    for q in RB.design.PARTS:
        ref, v = q["ref"], str(q.get("value", ""))
        k = _re.match(r"^[A-Z]+", ref).group(0)
        names = None
        for pin, n in q["pins"].items():
            if n == "NC":
                continue
            why = None
            if k in ("L", "F"):
                why = "%s.%s (%s)" % (ref, pin, k == "L" and "inductor" or "fuse")
            elif k == "U" and POWER_ICS.match(v):
                names = names if names is not None else _pin_names(q)
                if names.get(pin) in POWER_PINS:
                    why = "%s.%s %s (%s)" % (ref, pin, names.get(pin), v[:12])
            elif k == "Q" and RATED_FET.search(v):
                names = names if names is not None else _pin_names(q)
                if names.get(pin) in ("D", "S"):
                    why = "%s.%s %s (rated FET)" % (ref, pin, names.get(pin))
            elif k == "D" and RATED_DIODE.search(v):
                why = "%s.%s (rated diode %s)" % (ref, pin, v[:8])
            elif k == "K" and any(v.startswith(x) for x in RELAY_COIL_PINS) and \
                    pin not in [c for x, cs in RELAY_COIL_PINS.items() if v.startswith(x) for c in cs]:
                why = "%s.%s (relay contact)" % (ref, pin)
            elif k == "J" and (pin in POWER_CONN_PINS.get(ref, ()) or
                               _pin_names_safe(q).get(pin) in CONN_PIN_NAMES):
                why = "%s.%s (power connector pin)" % (ref, pin)
            if k == "U" and not why:
                for ic, pins in POWER_PINS_BY_IC.items():
                    if v.startswith(ic):
                        names = names if names is not None else _pin_names(q)
                        if names.get(pin) in pins:
                            why = "%s.%s %s (%s)" % (ref, pin, names.get(pin), ic)
            if why:
                out.setdefault(n, []).append(why)
    for full in RB.POWER_FULL:
        out.setdefault(RB.short(full), []).append("Power netclass")
    for n in RB.PLANE_NETS:
        out.setdefault(n, []).append("plane net")
    return out


_PN_CACHE = {}


def _pin_names_safe(q):
    if q["ref"] not in _PN_CACHE:
        try:
            _PN_CACHE[q["ref"]] = _pin_names(q)
        except Exception:
            _PN_CACHE[q["ref"]] = {}
    return _PN_CACHE[q["ref"]]


def floor_rule():
    """(fails, lines): FLOOR."""
    need = floor_needed()
    miss = sorted(n for n in need if not W.has_floor(n))
    lines = ["FLOOR: %d nets on an inductor, fuse, regulator power pin, rated FET channel, rated diode, relay contact, "
             "power connector pin, the Power netclass or a plane; %d with no floor" % (len(need), len(miss))]
    lines += ["   %s: %s" % (n, "; ".join(need[n][:4])) for n in miss]
    return (["FLOOR: %d" % len(miss)] if miss else []), lines


def class_audit_set():
    """{net: why} of the nets CLASS checks."""
    out = {}
    for n in W.NET_AMPS:
        out[n] = "current table (route_width.NET_AMPS)"
    for n in floor_needed():
        out.setdefault(n, "FLOOR (inductor, fuse, regulator, rated FET or diode)")
    for n in RB.SW_NETS:
        out.setdefault(n, "switch node")
    for n in set(RB.SUPPLY) | set(RB.PLANE_NETS):
        out.setdefault(n, "rail")
    for n in RB.GUARDED:
        out[n] = "R5 guarded net"
    return out


def class_rule(nets_on_board=None):
    """(fails, lines): CLASS. nets_on_board: {short: full name} (the board's names; else the short names)."""
    bad = []
    for n, why in sorted(class_audit_set().items()):
        full = (nets_on_board or {}).get(n, n)
        c = RB.wclass(full)
        tw = RB.CLASSES[c][0]
        if c in ("sig", "hz"):
            bad.append("%s (%s): class %s, %.2f mm" % (n, why, c, tw))
        elif n in RB.GUARDED:
            vw = RB.CLASSES[RB.via_class_of(full)][0]
            if tw < 0.2 - 1e-6 or vw < 0.6 - 1e-6:
                bad.append("%s (%s): class %s %.2f mm, via %.2f mm (needs 0.2 mm and 0.6/0.3 mm)" % (n, why, c, tw, vw))
    lines = ["CLASS: %d nets with current, switch nodes, fused feeds, rails or R5 guarded; %d on the signal or high-Z "
             "class" % (len(class_audit_set()), len(bad))] + ["   " + s for s in bad]
    return (["CLASS: %d" % len(bad)] if bad else []), lines


# ------------------------------------------------------------------ VIP (checker on 03c9070, finding 9)
def thermal_pads(b):
    """{(ref, pad number)} of thermal / exposed pads, where vias are meant to be: a pad with no number (the
    library's thermal-via spots, made real vias by build_layout.py), a footprint's largest pad when it is at least
    3x its median pad (QFN / SOIC-PowerPAD exposed pads), or a number shared by 4 or more pads (a split exposed
    pad)."""
    out = set()
    for fp in b.GetFootprints():
        pads = list(fp.Pads())
        if not pads:
            continue
        areas = sorted(p.ToMM(pd.GetSize().x) * p.ToMM(pd.GetSize().y) for pd in pads)
        med = areas[len(areas) // 2]
        cnt = collections.Counter(pd.GetNumber() for pd in pads)
        for pd in pads:
            a = p.ToMM(pd.GetSize().x) * p.ToMM(pd.GetSize().y)
            if pd.GetNumber() == "" or (len(pads) >= 4 and a >= 3 * med and a >= areas[-1] - 1e-6) or \
                    cnt[pd.GetNumber()] >= 4:            # a split exposed pad (ESP32-WROOM pad 39: 9 squares)
                out.add((fp.GetReference(), pd.GetNumber()))
    return out


def vip_rule(b, G=1000000):
    """(fails, lines, counts): vias with their centre in an SMD pad, or whose barrel touches one, not counting
    thermal pads (thermal_pads). Via-in-pad needs paid via covering on 4 layers (the Owner's money), so the router
    keeps vias beside pads; this counts what's left."""
    therm = thermal_pads(b)
    smd = [(fp, pd) for fp in b.GetFootprints() for pd in fp.Pads() if pd.GetAttribute() == p.PAD_ATTRIB_SMD]
    cells = _hash([pd.GetBoundingBox() for _, pd in smd], G)
    cen, edge, th, ex = 0, 0, 0, []
    for v in b.GetTracks():
        if v.Type() != p.PCB_VIA_T:
            continue
        c = v.GetPosition()
        r = p.FromMM(p.ToMM(v.GetBoundingBox().GetWidth()) / 2)
        kind = None
        # MainBoardRouteSmall fixes 2 (checker on 81924ee, finding 16): every hash cell the via's disc covers
        # (diagonals too), and a non-thermal pad's hit (centre, then edge) wins over a thermal pad's
        ks = sorted({k for gx in range((c.x - r) // G, (c.x + r) // G + 1)
                     for gy in range((c.y - r) // G, (c.y + r) // G + 1) for k in cells.get((gx, gy), [])})
        rank = {"c": 3, "e": 2, "t": 1}
        for k in ks:
            fp, pd = smd[k]
            L = p.F_Cu if pd.IsOnLayer(p.F_Cu) else p.B_Cu
            sh = pd.GetEffectiveShape(L)
            hit = None
            if sh.Collide(c, r):
                if (fp.GetReference(), pd.GetNumber()) in therm:
                    hit = "t"
                else:
                    hit = "c" if sh.Collide(c, 0) else "e"
            if hit and (kind is None or rank[hit] > rank[kind[0]]):
                kind = (hit, fp, pd)
        if not kind:
            continue
        if kind[0] == "t":
            th += 1
            continue
        if kind[0] == "c":
            cen += 1
        else:
            edge += 1
        if len(ex) < 12:
            ex.append("%s via %.2f at (%.2f, %.2f) %s %s.%s" % (
                RB.short(v.GetNetname()), p.ToMM(v.GetBoundingBox().GetWidth()), p.ToMM(c.x) - RB.OX,
                p.ToMM(c.y) - RB.OY, "in" if kind[0] == "c" else "touching", kind[1].GetReference(),
                kind[2].GetNumber()))
    lines = ["VIP: vias in an SMD pad %d, touching one %d (thermal-pad vias, allowed: %d)" % (cen, edge, th)]
    lines += ["   " + s for s in ex]
    return (["VIP: %d" % (cen + edge)] if cen + edge else []), lines, (cen, edge, th)


# MainBoardRouteSmall fixes 2 (checker on 81924ee, finding 5: WS1-4_FB and BRAKE2/3_G were joined on 03c9070 and
# lost on 81924ee, with nothing to say so). JOINED: every net listed in joined_base.txt (the nets with no stuck
# island on the base board, 03c9070) must still have none, unless JOINED_EXCEPT lists it with a reason.
JOINED_FILE = "joined_base.txt"
JOINED_EXCEPT = {
}


def joined_base():
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), JOINED_FILE)
    out = []
    for ln in open(path):
        ln = ln.split("#")[0].strip()
        if ln:
            out.append(ln)
    return out


def joined_rule(M, isl):
    base = set(joined_base())
    lost = []
    for net, groups in isl.items():
        name = M.nets[net]
        if name in base and name not in JOINED_EXCEPT and stuck_of(M, net, groups)[0]:
            lost.append(name)
    lines = ["JOINED: nets joined on the base board (03c9070, %s: %d) now with a stuck island: %d%s" % (
        JOINED_FILE, len(base), len(lost), (" (excepted: %s)" % ", ".join(
            "%s: %s" % kv for kv in sorted(JOINED_EXCEPT.items()))) if JOINED_EXCEPT else "")]
    lines += ["   " + n for n in sorted(lost)]
    # MainBoardChargerSW (checker on 4be9720, finding 4): a net that's in joined_base.txt but not on the board (renamed,
    # like EXP3_P14 -> CHG_OVR_N, or removed) used to drop out of JOINED with no message. Now it fails, by name.
    gone = sorted(base - set(M.nets.values()))
    if gone:
        lines += ["JOINED: %d net(s) in %s are not on this board (renamed or removed? fix the file or the board): %s"
                  % (len(gone), JOINED_FILE, ", ".join(gone))]
    fails = (["JOINED: %s" % ", ".join(sorted(lost))] if lost else []) + (
        ["JOINED missing nets: %s" % ", ".join(gone)] if gone else [])
    return fails, lines


# MainBoardRouteSmall fixes 2 (the lead, on the checker's finding 9): the pump gate nets stay short and on one layer
# change at most (hygiene: the UCC27511's ~1 A gate peaks and Q1001's Miller current; the driver sits by Q1001).
PUMPG_NETS = ("PUMP_G", "PUMP_GH", "PUMP_GL")
PUMPG_MAX_MM = 15.0
PUMPG_MAX_VIAS = 1


def pumpg_rule(b):
    fails, lines = [], ["PUMPG: %s each <= %.0f mm of track, <= %d via" % ("/".join(PUMPG_NETS), PUMPG_MAX_MM,
                                                                              PUMPG_MAX_VIAS)]
    for name in PUMPG_NETS:
        L, nv = 0.0, 0
        for t in b.GetTracks():
            if RB.short(t.GetNetname()) != name:
                continue
            if t.Type() == p.PCB_VIA_T:
                nv += 1
            else:
                L += p.ToMM(t.GetLength())
        bad = L > PUMPG_MAX_MM + 1e-6 or nv > PUMPG_MAX_VIAS
        lines.append("   %-8s %.1f mm, %d vias%s" % (name, L, nv, "  FAIL" if bad else ""))
        if bad:
            fails.append("PUMPG: %s %.1f mm %d vias" % (name, L, nv))
    return fails, lines
