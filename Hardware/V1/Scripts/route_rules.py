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
LAYERS6 = (p.F_Cu, p.B_Cu, p.In1_Cu, p.In2_Cu, p.In3_Cu, p.In4_Cu)
INNER_SIG6 = (p.In2_Cu, p.In3_Cu)   # MainBoardSixLayerTrial: the six-layer board's 0.5 oz inner signal layers


def cu_layers(b):
    """MainBoardSixLayerTrial: every copper layer of the board (4 or 6)."""
    return LAYERS6 if b.GetCopperLayerCount() == 6 else LAYERS4


def inner_sig(b):
    return INNER_SIG6 if b.GetCopperLayerCount() == 6 else ()


def sig_layers(b):
    """The routing layers: F.Cu, (In2.Cu, In3.Cu,) B.Cu."""
    return (p.F_Cu, p.In2_Cu, p.In3_Cu, p.B_Cu) if b.GetCopperLayerCount() == 6 else (p.F_Cu, p.B_Cu)


def split_plane(b):
    """The split 3V3 / 3V3_PERIPH plane layer (R2's reference) and the signal layers that return through it."""
    if b.GetCopperLayerCount() == 6:
        return p.In4_Cu, (p.In3_Cu, p.B_Cu)
    return p.In2_Cu, (p.B_Cu,)


def _items(b, net):
    """Every copper item of a net: [kind, item, {layer: shape}, bbox, (amps, light) or None]. kind is pad, via, trk
    or zone (one per fill island and layer)."""
    out = []
    LAYERS4 = cu_layers(b)                               # MainBoardSixLayerTrial: all of the board's copper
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
    """(need mm, amps, loop?) for copper whose removal leaves comps: the worst side of the cut."""
    pads = [x for x in range(len(J)) if J[x][0] == "pad"]
    if len(comps) < 2:                                   # a loop: the copper shares the current
        side = [J[x][4] for x in pads]
        need = W.LIGHT_FLOOR if all(lt for _, lt in side) else W.FIXED_W.get(name, W.BASE.get(name, W.LIGHT_FLOOR))
        return need, 0.0, True
    need, cur = 0.0, 0.0
    for comp in comps:
        A = [J[x][4] for x in pads if x in comp]
        B = [J[x][4] for x in pads if x not in comp]
        n_, c_ = W.need_width(name, A, B)
        if n_ > need or (n_ == need and c_ > cur):
            need, cur = n_, c_
    return need, cur, False


def is_neck(t, need, pads):
    """A track segment narrower than need is a neck, and passes, if it lies within NECK_LEN of the outline of a pad
    of its net that is itself narrower than need, and is at least route_width.neck_floor of the narrowest such pad of
    the net (MainBoardRouteSmall fixes: was LIGHT_FLOOR for any pad; route_board.neck_for draws the same)."""
    fine = [pd for pd in pads if min(p.ToMM(pd.GetSize().x), p.ToMM(pd.GetSize().y)) < need - 1e-6]
    if not fine:
        return False
    nf = W.neck_floor(min(min(p.ToMM(pd.GetSize().x), p.ToMM(pd.GetSize().y)) for pd in fine), need)
    if p.ToMM(t.GetWidth()) < nf - 1e-6:
        return False
    L = t.GetLayer()
    lim = p.FromMM(W.NECK_LEN + 0.05)
    for pd in fine:
        if not (pd.IsOnLayer(L) and pd.FlashLayer(L)):
            continue
        sh = pd.GetEffectiveShape(L)
        if sh.Collide(t.GetStart(), lim) and sh.Collide(t.GetEnd(), lim):
            return True
    return False


LAST_BAD = []      # (net name, track, width it needs) of the last width_rule run (route_widen.py)
LAST_VIAS = []     # (net name, [vias], amps needed, amps rated) of the last width_rule run (route_vias.py)
VIA_CLUSTER = 3.0  # mm: parallel vias of one net this close (centre to centre, chained) share a layer change and
                   # are rated together (via_clusters)


def via_clusters(J, adj):
    """The layer changes of a net: a via whose removal splits the net stands alone; vias that don't (each in parallel
    with copper round it) and lie within VIA_CLUSTER of each other (chained) are one group, cut together."""
    vs, out1 = [], []
    for k in range(len(J)):
        if J[k][0] != "via":
            continue
        if len(_cut(adj, {k}, len(J))) >= 2:
            out1.append([k])
        else:
            vs.append(k)
    par = {k: k for k in vs}

    def f(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    lim = p.FromMM(VIA_CLUSTER)
    for i in range(len(vs)):
        pi = J[vs[i]][1].GetPosition()
        for k in range(i + 1, len(vs)):
            pk = J[vs[k]][1].GetPosition()
            if abs(pi.x - pk.x) <= lim and abs(pi.y - pk.y) <= lim and (pi - pk).EuclideanNorm() <= lim:
                par[f(vs[i])] = f(vs[k])
    out = collections.defaultdict(list)
    for k in vs:
        out[f(k)].append(k)
    return out1 + [g for g in out.values() if len(g) > 1]


def width_rule(b, only=None):
    """WIDTH over every net with a floor: tracks and vias. Returns (fails, lines, table); the failing segments go to
    LAST_BAD, the vias rated below their current to LAST_VIAS.
    - A track segment: cut it out of the net's copper graph (net_graph); the current is route_width.need_width over
      the sides it leaves (the worst one at a T); copper that still joins round it (a loop) is held to the net's base
      floor. A neck at a fine pad passes (is_neck).
    - Vias: each cluster of one net's vias within VIA_CLUSTER of each other is cut together; their EST ratings
      (route_width.via_amps) summed must carry the cut's current, and for PACK_PROT at least
      route_width.VIA_GROUP_AMPS (4.3 A) wherever the current is real."""
    fails, lines, table = [], [], []
    del LAST_BAD[:]
    del LAST_VIAS[:]
    for nc, ni in sorted(b.GetNetsByNetcode().items(), key=lambda kv: RB.short(kv[1].GetNetname())):
        name = RB.short(ni.GetNetname())
        if nc <= 0 or not W.has_floor(name) or (only and name not in only):
            continue
        J, adj = net_graph(b, nc)
        segs = [k for k in range(len(J)) if J[k][0] == "trk"]
        pads = [J[k][1] for k in range(len(J)) if J[k][0] == "pad"]
        bad, vbad = [], []
        narrow = None
        necks = 0
        isig = inner_sig(b)
        for k in segs:
            t = J[k][1]
            wmm = p.ToMM(t.GetWidth())
            need, cur, loop = _cut_need(name, J, _cut(adj, {k}, len(J)))
            inner = t.GetLayer() in isig
            if inner and not loop and need > W.LIGHT_FLOOR + 1e-6:
                # MainBoardSixLayerTrial: 0.5 oz inner copper, IPC-2221's internal formula; no necks there
                need = max(need, W.ipc_w_inner(cur))
            neck = wmm < need - 1e-6 and not inner and is_neck(t, need, pads)
            if neck:
                necks += 1
            elif narrow is None or wmm < narrow[0] - 1e-9 or (abs(wmm - narrow[0]) < 1e-9 and need > narrow[1]):
                narrow = (wmm, need)
            if wmm < need - 1e-6 and not neck:
                LAST_BAD.append((name, t, need))
                s_, e_ = t.GetStart(), t.GetEnd()
                bad.append("%s %.2f mm < %.2f mm (%s) %s (%.1f, %.1f)-(%.1f, %.1f)" % (
                    name, wmm, need, "in a loop" if loop else "%.2f A" % cur, t.GetLayerName(),
                    p.ToMM(s_.x) - RB.OX, p.ToMM(s_.y) - RB.OY, p.ToMM(e_.x) - RB.OX, p.ToMM(e_.y) - RB.OY))
        for cl in via_clusters(J, adj):
            comps = _cut(adj, set(cl), len(J))
            if len(comps) < 2:
                continue
            pads_ = [x for x in range(len(J)) if J[x][0] == "pad"]
            cur, light = 0.0, True
            for comp in comps:
                A = [J[x][4] for x in pads_ if x in comp]
                B = [J[x][4] for x in pads_ if x not in comp]
                _, c_ = W.need_width(name, A, B)
                small = A if sum(a for a, _ in A) <= sum(a for a, _ in B) else B
                if small and not all(lt for _, lt in small):
                    light = False
                cur = max(cur, c_)
            want = max(cur, W.VIA_GROUP_AMPS.get(name, 0.0)) if not light else cur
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
    for name, nw, need, nbad, nnk, nvb in table:
        base = W.FIXED_W.get(name, W.BASE.get(name, W.LIGHT_FLOOR))
        extra = ("; %d necks at fine-pitch pads" % nnk if nnk else "") + ("; %d tracks below" % nbad if nbad else "") \
            + ("; %d via groups under-rated" % nvb if nvb else "")
        if nw is None:
            hdr.append("   %-14s no tracks (pours and pads only); %s A (%s)%s" % (
                name, W.NET_AMPS[name][0], W.NET_AMPS[name][1], extra))
        else:
            hdr.append("   %-14s narrowest %.2f mm (needs %.2f there); base floor %.2f; %s A (%s)%s" % (
                name, nw, need, base, W.NET_AMPS[name][0], W.NET_AMPS[name][1], extra))
    return fails, hdr + lines, table


# ------------------------------------------------------------------ FLOOR and CLASS (checker on 03c9070, findings 1-3, 6)
# FLOOR: every net on an inductor, a fuse, a regulator's or gate driver's power pin, a rated FET's channel or a rated
# diode has a floor in route_width.NET_AMPS. CLASS: every net that carries current by that table, every switch node,
# fused feed and rail, and every R5 guarded net gets a track class that isn't the signal one (wclass "sig" or "hz",
# 0.15 mm under --small); a guarded net also keeps 0.2 mm tracks and 0.6/0.3 mm vias. Both work from design.py, so
# they fail before a route, not after one.
import os as _os
import re as _re

POWER_PINS = {"VIN", "VIN1", "VIN2", "VOUT", "VI", "VO", "OUT", "IN", "SW", "V_{DD}"}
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
            if n in ("GND", "NC"):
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
            if why:
                out.setdefault(n, []).append(why)
    return out


def floor_rule():
    """(fails, lines): FLOOR."""
    need = floor_needed()
    miss = sorted(n for n in need if not W.has_floor(n))
    lines = ["FLOOR: %d nets on an inductor, fuse, regulator power pin, rated FET channel or rated diode; %d with no "
             "floor" % (len(need), len(miss))]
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


def vip_rule(b):
    """(fails, lines, counts): vias with their centre in an SMD pad, or whose barrel touches one, not counting
    thermal pads (thermal_pads). Via-in-pad needs paid via covering on 4 layers (the Owner's money), so the router
    keeps vias beside pads; this counts what's left."""
    therm = thermal_pads(b)
    smd = [(fp, pd) for fp in b.GetFootprints() for pd in fp.Pads() if pd.GetAttribute() == p.PAD_ATTRIB_SMD]
    cells = _hash([pd.GetBoundingBox() for _, pd in smd])
    G = 1000000
    cen, edge, th, ex = 0, 0, 0, []
    for v in b.GetTracks():
        if v.Type() != p.PCB_VIA_T:
            continue
        c = v.GetPosition()
        r = p.FromMM(p.ToMM(v.GetBoundingBox().GetWidth()) / 2)
        kind = None
        for k in cells.get((c.x // G, c.y // G), []) + cells.get(((c.x + r) // G, c.y // G), []) + \
                cells.get(((c.x - r) // G, c.y // G), []) + cells.get((c.x // G, (c.y + r) // G), []) + \
                cells.get((c.x // G, (c.y - r) // G), []):
            fp, pd = smd[k]
            L = p.F_Cu if pd.IsOnLayer(p.F_Cu) else p.B_Cu
            sh = pd.GetEffectiveShape(L)
            if sh.Collide(c, 0):
                kind = ("t" if (fp.GetReference(), pd.GetNumber()) in therm else "c", fp, pd)
                break
            if sh.Collide(c, r):
                kind = kind or ("t" if (fp.GetReference(), pd.GetNumber()) in therm else "e", fp, pd)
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
