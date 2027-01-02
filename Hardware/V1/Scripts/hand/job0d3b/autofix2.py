# autofix2.py board SPEC ... [--save-every=N]     SPEC = SAFE/OTHER@LAYER@x,y        (KiCad Python, in memory)
# For each spot, tries moves until one clears the pair to >= 0.305 mm on that layer near the spot while no moved copper
# comes closer to any net than before (or than 0.32 mm where it was farther), holes kept 0.26 mm:
#   the OTHER side's via / track / free track end, then the SAFE side's, each in 5 directions x 4 sizes,
#   then a jog (a bump) in the SAFE track, then in the OTHER track.
# Pads never move. Saves the board at the end (and every N spots). One line per spot.
import sys, math
sys.path.insert(0, "/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardMerge5/Hardware/V1/Scripts")
import pcbnew as p, rail_rule as RG
args = [a for a in sys.argv[1:] if not a.startswith("--")]
SAVE_EVERY = int(([a for a in sys.argv if a.startswith("--save-every=")] or ["--save-every=10"])[0].split("=")[1])
B = args[0]; b = p.LoadBoard(B)
mm, FM = p.ToMM, p.FromMM
LAYS = {"F.Cu": p.F_Cu, "B.Cu": p.B_Cu}
WIN = 2.5
sh = RG.short
# static obstacles: pads, pours, NPTH holes (net "__HOLE")
STATIC = {p.F_Cu: [], p.B_Cu: []}
names = {sh(n.GetNetname()) for n in b.GetNetsByNetcode().values()}
for L in (p.F_Cu, p.B_Cu):
    for it in RG.items(b, names, L, True):
        if it.kind in ("pad", "pour"):
            STATIC[L].append((it.net, it.segs, it.bb, it.kind, it.ref))
    for f in b.GetFootprints():
        for pd in f.Pads():
            if pd.GetAttribute() == p.PAD_ATTRIB_NPTH:
                q = pd.GetPosition(); r = mm(pd.GetDrillSize().x) / 2
                x, y = mm(q.x), mm(q.y)
                STATIC[L].append(("__HOLE", [(x, y, x, y, r)], (x - r, y - r, x + r, y + r), "hole", f.GetReference()))
PADS_BY_NET = {}
for f in b.GetFootprints():
    for pd in f.Pads():
        PADS_BY_NET.setdefault(sh(pd.GetNetname()), []).append(pd)


def tgeom(t, L):
    if t.Type() == p.PCB_VIA_T:
        if t.IsOnLayer(L) and t.FlashLayer(L):
            q = t.GetPosition(); x, y = mm(q.x), mm(q.y)
            return [(x, y, x, y, mm(t.GetWidth(L)) / 2)]
        return []
    if t.GetLayer() != L:
        return []
    s, e = t.GetStart(), t.GetEnd()
    return [(mm(s.x), mm(s.y), mm(e.x), mm(e.y), mm(t.GetWidth()) / 2)]


def near_box(bb, x, y, r):
    return bb[0] - r <= x <= bb[2] + r and bb[1] - r <= y <= bb[3] + r


def tracks_near(x, y, r):
    out = []
    for t in b.GetTracks():
        if t.Type() == p.PCB_VIA_T:
            q = t.GetPosition()
            if abs(mm(q.x) - x) < r and abs(mm(q.y) - y) < r:
                out.append(t)
        else:
            s, e = t.GetStart(), t.GetEnd()
            x0, x1 = sorted((mm(s.x), mm(e.x))); y0, y1 = sorted((mm(s.y), mm(e.y)))
            if x0 - r < x < x1 + r and y0 - r < y < y1 + r:
                out.append(t)
    return out


def gaps(M, objs, x, y):
    """{(net, layer): min gap} from the copper of moved objects M to every other net's copper near M (whole board)."""
    mid = {id(m) for m in M}
    out = {}
    for L in (p.F_Cu, p.B_Cu):
        mine = [(sh(m.GetNetname()), g) for m in M for g in tgeom(m, L)]
        if not mine:
            continue
        bx0 = min(min(g[0], g[2]) - g[4] for _, g in mine) - 0.6; bx1 = max(max(g[0], g[2]) + g[4] for _, g in mine) + 0.6
        by0 = min(min(g[1], g[3]) - g[4] for _, g in mine) - 0.6; by1 = max(max(g[1], g[3]) + g[4] for _, g in mine) + 0.6
        others = []
        for t in b.GetTracks():
            if id(t) in mid:
                continue
            for g in tgeom(t, L):
                if max(g[0], g[2]) + g[4] < bx0 or min(g[0], g[2]) - g[4] > bx1 or max(g[1], g[3]) + g[4] < by0 or \
                        min(g[1], g[3]) - g[4] > by1:
                    continue
                others.append((sh(t.GetNetname()), g))
        for n, segs, bb, k, ref in STATIC[L]:
            if bb[2] < bx0 or bb[0] > bx1 or bb[3] < by0 or bb[1] > by1:
                continue
            others += [(n, g) for g in segs]
        for mn, mg in mine:
            gx0, gx1 = min(mg[0], mg[2]) - mg[4] - 0.6, max(mg[0], mg[2]) + mg[4] + 0.6
            gy0, gy1 = min(mg[1], mg[3]) - mg[4] - 0.6, max(mg[1], mg[3]) + mg[4] + 0.6
            for on, og in others:
                if on == mn or max(og[0], og[2]) + og[4] < gx0 or min(og[0], og[2]) - og[4] > gx1 or \
                        max(og[1], og[3]) + og[4] < gy0 or min(og[1], og[3]) - og[4] > gy1:
                    continue
                d = RG._closest(mg, og)[0]
                k = (on, L)
                if d < out.get(k, 9):
                    out[k] = d
    return out


def pair_gap(s, o, L, x, y, objs):
    best = 9
    S = [g for t in objs if sh(t.GetNetname()) == s for g in tgeom(t, L)] + \
        [g for n, segs, bb, k, ref in STATIC[L] if n == s and near_box(bb, x, y, 2) for g in segs]
    O = [g for t in objs if sh(t.GetNetname()) == o for g in tgeom(t, L)] + \
        [g for n, segs, bb, k, ref in STATIC[L] if n == o and near_box(bb, x, y, 2) for g in segs]
    for a in S:
        for c in O:
            d, pa, pc = RG._closest(a, c)
            if d < best and min(math.hypot(pa[0] - x, pa[1] - y), math.hypot(pc[0] - x, pc[1] - y)) < 1.3:
                best = d
    return best


def on_pad(net, v):
    return any(pd.HitTest(v) for pd in PADS_BY_NET.get(net, []))


def attached(t, v, objs):
    """Same-net tracks (and a via) with an end at point v, other than t."""
    net = t.GetNetCode(); out = []
    for u in objs:
        if u is t or u.GetNetCode() != net:
            continue
        if u.Type() == p.PCB_VIA_T:
            if (u.GetPosition() - v).EuclideanNorm() < 1000:
                out.append((u, "pos"))
        else:
            if (u.GetStart() - v).EuclideanNorm() < 1000:
                out.append((u, "s"))
            if (u.GetEnd() - v).EuclideanNorm() < 1000:
                out.append((u, "e"))
    return out


def cp(v):
    return p.VECTOR2I(int(v.x), int(v.y))


def move_plan(t, objs, vx, vy):
    """[(obj, which, old VECTOR2I)] to move t by (vx, vy) mm, or None if it can't move (pads)."""
    net = sh(t.GetNetname()); d = p.VECTOR2I(FM(vx), FM(vy)); plan = []
    if t.Type() == p.PCB_VIA_T:
        v = cp(t.GetPosition())
        if on_pad(net, v):
            return None
        plan.append((t, "pos", v))
        for u, w in attached(t, v, objs):
            if u.Type() != p.PCB_VIA_T:
                plan.append((u, w, cp(u.GetStart() if w == "s" else u.GetEnd())))
        return plan, d
    if mm((t.GetEnd() - t.GetStart()).EuclideanNorm()) > 3.0:
        return None          # long tracks get a jog instead
    ends = []
    for w, v in (("s", cp(t.GetStart())), ("e", cp(t.GetEnd()))):
        att = attached(t, v, objs)
        if on_pad(net, v) or any(u.Type() == p.PCB_VIA_T for u, _ in att):
            continue
        ends.append((w, v, att))
    if not ends:
        return None
    for w, v, att in ends:
        plan.append((t, w, v))
        for u, w2 in att:
            plan.append((u, w2, cp(u.GetStart() if w2 == "s" else u.GetEnd())))
    return plan, d


def apply(plan, d, undo=False):
    for o, w, old in plan:
        nv = old if undo else old + d
        if w == "pos":
            o.SetPosition(nv)
        elif w == "s":
            o.SetStart(nv)
        else:
            o.SetEnd(nv)


def closest_objs(s, o, L, x, y, objs):
    """(s object or None, o object or None, away unit vector from o to s) at the pair's closest approach near the spot."""
    best = None
    S = [(t, g) for t in objs if sh(t.GetNetname()) == s for g in tgeom(t, L)] + \
        [(None, g) for n, segs, bb, k, ref in STATIC[L] if n == s and near_box(bb, x, y, 2) for g in segs]
    O = [(t, g) for t in objs if sh(t.GetNetname()) == o for g in tgeom(t, L)] + \
        [(None, g) for n, segs, bb, k, ref in STATIC[L] if n == o and near_box(bb, x, y, 2) for g in segs]
    for ts, a in S:
        for to, c in O:
            d, pa, pc = RG._closest(a, c)
            if min(math.hypot(pa[0] - x, pa[1] - y), math.hypot(pc[0] - x, pc[1] - y)) > 1.3:
                continue
            if best is None or d < best[0]:
                best = (d, ts, to, pa, pc)
    if best is None:
        return None
    d, ts, to, pa, pc = best
    ux, uy = pa[0] - pc[0], pa[1] - pc[1]; n = math.hypot(ux, uy)
    if n < 1e-6:
        return None
    return d, ts, to, (ux / n, uy / n), pa, pc


def ok_after(M, objs, x, y, before, s, o, L):
    aft = gaps(M, objs, x, y)
    for k, v in aft.items():
        if k[0] == "__HOLE":
            if v < 0.26:
                return False
            continue
        if k[0] in (s, o) and k[1] == L:
            continue
        if v < min(before.get(k, 9), 0.32) - 0.002:
            return False
    return pair_gap(s, o, L, x, y, objs) >= 0.305


def try_move(t, s, o, L, x, y, objs, away, need):
    for mag in (need + 0.01, need + 0.04, need + 0.08, need + 0.15):
        for ang in (0, 35, -35, 70, -70):
            a = math.radians(ang)
            vx = (away[0] * math.cos(a) - away[1] * math.sin(a)) * mag
            vy = (away[0] * math.sin(a) + away[1] * math.cos(a)) * mag
            mp = move_plan(t, objs, vx, vy)
            if mp is None:
                return None
            plan, d = mp
            M = list({id(q[0]): q[0] for q in plan}.values())
            before = gaps(M, objs, x, y)
            apply(plan, d)
            if ok_after(M, objs, x, y, before, s, o, L):
                return "moved %s %s by (%.3f, %.3f)" % (sh(t.GetNetname()), "via" if t.Type() == p.PCB_VIA_T else "track",
                                                       vx, vy)
            apply(plan, d, undo=True)
    return None


def try_jog(t, s, o, L, x, y, objs, away, need, pnear):
    if t is None or t.Type() == p.PCB_VIA_T:
        return None
    S, E = cp(t.GetStart()), cp(t.GetEnd())
    ax, ay, bx, by = mm(S.x), mm(S.y), mm(E.x), mm(E.y)
    Lt = math.hypot(bx - ax, by - ay)
    if Lt < 0.6:
        return None
    ux, uy = (bx - ax) / Lt, (by - ay) / Lt
    nx, ny = -uy, ux
    if nx * away[0] + ny * away[1] < 0:
        nx, ny = -nx, -ny
    tc = max(0.0, min(Lt, (pnear[0] - ax) * ux + (pnear[1] - ay) * uy))
    net = t.GetNet(); w = t.GetWidth(); lay = t.GetLayer()
    for h in (need + 0.01, need + 0.04, need + 0.08):
        for half in (0.45, 0.8, 1.3):
            t1, t2 = tc - half - h, tc + half + h
            if t1 < 0.05:
                t1 = 0.0
            if t2 > Lt - 0.05:
                t2 = Lt
            P1 = (ax + ux * t1, ay + uy * t1); P2 = (ax + ux * t2, ay + uy * t2)
            r1 = h if t1 > 0 else 0.0; r2 = h if t2 < Lt else 0.0
            Q1 = (P1[0] + ux * r1 + nx * h, P1[1] + uy * r1 + ny * h)
            Q2 = (P2[0] - ux * r2 + nx * h, P2[1] - uy * r2 + ny * h)
            if (t1 == 0 and (on_pad(sh(t.GetNetname()), S))) or (t2 == Lt and on_pad(sh(t.GetNetname()), E)):
                continue
            pts = [(ax, ay)] + ([P1] if t1 > 0 else []) + [Q1, Q2] + ([P2] if t2 < Lt else []) + [(bx, by)]
            if t1 == 0 or t2 == Lt:
                continue        # an end jog would move a junction: skip (keeps it simple)
            new = []
            for i in range(1, len(pts) - 1):
                u = p.PCB_TRACK(b); u.SetStart(p.VECTOR2I(FM(pts[i][0]), FM(pts[i][1])))
                u.SetEnd(p.VECTOR2I(FM(pts[i + 1][0]), FM(pts[i + 1][1]))); u.SetWidth(w); u.SetLayer(lay); u.SetNet(net)
                new.append(u)
            before = gaps([t], objs, x, y)
            t.SetEnd(p.VECTOR2I(FM(pts[1][0]), FM(pts[1][1])))
            for u in new:
                b.Add(u)
            objs2 = objs + new
            if ok_after([t] + new, objs2, x, y, before, s, o, L):
                objs[:] = objs2
                return "jogged %s by %.3f over %.2f mm" % (sh(t.GetNetname()), h, t2 - t1)
            for u in new:
                b.Remove(u)
            KEEP.extend(new)
            t.SetEnd(E)
    return None


KEEP = []
done = 0
for spec in args[1:]:
    pair, lay, xy = spec.split("@")[:3]
    s, o = pair.split("/"); x, y = map(float, xy.split(",")); L = LAYS[lay]
    objs = tracks_near(x, y, WIN + 1.5)
    g0 = pair_gap(s, o, L, x, y, objs)
    if g0 >= 0.3:
        print("%-46s clear already (%.3f)" % (spec, g0), flush=True)
        continue
    c = closest_objs(s, o, L, x, y, objs)
    if c is None:
        print("%-46s no pair found" % spec, flush=True)
        continue
    d, ts, to, away, pa, pc = c
    need = 0.3 - d
    res = None
    for t, av in ((to, (-away[0], -away[1])), (ts, away)):
        if t is not None:
            res = try_move(t, s, o, L, x, y, objs, av, need)
            if res:
                break
    if not res:
        res = try_jog(ts, s, o, L, x, y, objs, away, need, pa) or try_jog(to, s, o, L, x, y, objs, (-away[0], -away[1]),
                                                                          need, pc)
    g1 = pair_gap(s, o, L, x, y, tracks_near(x, y, WIN + 1.5))
    print("%-46s %.3f -> %.3f %s" % (spec, g0, g1, res or "FAILED"), flush=True)
    done += 1
    if done % SAVE_EVERY == 0:
        b.Save(B)
b.Save(B)
