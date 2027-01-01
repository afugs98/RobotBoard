# rail_gap.py board [LIMIT] [--waive]: outer-layer copper of the safety nets (R5's 12 guarded nets, HOLD_IN, HOLD_CH) within
# LIMIT mm (edge to edge) of rail copper (3V3*, 5V*, MOD_VIN/MOD_3V3/MOD_FUSED, NUC_VIN, EXP_3V3, every Power-class
# and Field24 net): tracks, vias, pads and outer zone fills. Lists each spot (clustered) with its min gap and the
# length of safety track inside LIMIT. Measurement for the step 4 plan (MainBoardMerge5, 2027-01-01); inner layers are
# left out (sealed). --waive drops pin-pitch spots: the rail copper is a pad of a part that also has a pad on that
# safety net, and the safety copper is that pad or within 1.4 mm of it. KiCad's bundled Python; coordinates KiCad mm.
import sys, math, re
import pcbnew as p
B = sys.argv[1]
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
WAIVE = "--waive" in sys.argv
LIM = float(ARGS[1]) if len(ARGS) > 1 else 0.3
b = p.LoadBoard(B)
mm = p.ToMM
SAFE = {"M_HB", "H7_HB", "HEARTBEAT_SEL", "WDT_AC", "WDT_B", "M_NRST", "H7_NRST", "NRST_PULL", "M_K1_ALLOW", "K1A_H7",
        "K1_ALLOW", "K_BUF", "HOLD_IN", "HOLD_CH"}
RAIL_RE = re.compile(r"^(3V3(_BUCK|_MOTOR|_PERIPH|M_ESR)?|5V_(AUX|DISP|EXP|RLY)|EXP_3V3|MOD_(VIN|3V3|FUSED)|NUC_VIN)$")
short = lambda n: n.split("/")[-1]
rail = set()
for n, ni in b.GetNetsByName().items():
    n = str(n)
    if not n:
        continue
    c = str(ni.GetNetClassName())
    s = short(n)
    if RAIL_RE.match(s) or c in ("Power", "Field24"):
        rail.add(s)
LAYERS = {p.F_Cu: "F.Cu", p.B_Cu: "B.Cu"}

def segs_of_poly(ps):
    out = []
    for i in range(ps.OutlineCount()):
        for ch in [ps.Outline(i)] + [ps.Hole(i, h) for h in range(ps.HoleCount(i))]:
            n = ch.PointCount()
            for k in range(n):
                a = ch.CPoint(k); c = ch.CPoint((k + 1) % n)
                out.append((mm(a.x), mm(a.y), mm(c.x), mm(c.y), 0.0))
    return out

def items(netset, with_zones):
    """per layer: list of (net, kind, ref, [segments (x0,y0,x1,y1,r)])"""
    res = {l: [] for l in LAYERS}
    for t in b.GetTracks():
        n = short(t.GetNetname())
        if n not in netset:
            continue
        if t.Type() == p.PCB_VIA_T:
            q = t.GetPosition(); r = mm(t.GetWidth()) / 2
            for l in LAYERS:
                res[l].append((n, "via", "via (%.3f, %.3f)" % (mm(q.x), mm(q.y)), [(mm(q.x), mm(q.y), mm(q.x), mm(q.y), r)]))
        else:
            l = t.GetLayer()
            if l in LAYERS:
                s, e = t.GetStart(), t.GetEnd()
                res[l].append((n, "trk", "track", [(mm(s.x), mm(s.y), mm(e.x), mm(e.y), mm(t.GetWidth()) / 2)]))
    for f in b.GetFootprints():
        for pd in f.Pads():
            n = short(pd.GetNetname())
            if n not in netset:
                continue
            for l in LAYERS:
                if pd.IsOnLayer(l):
                    res[l].append((n, "pad", "%s.%s" % (f.GetReference(), pd.GetNumber()), segs_of_poly(pd.GetEffectivePolygon(l) if hasattr(pd, "GetEffectivePolygon") else None)))
    if with_zones:
        for z in b.Zones():
            n = short(z.GetNetname())
            if n not in netset:
                continue
            for l in LAYERS:
                if z.IsOnLayer(l):
                    res[l].append((n, "pour", "pour", segs_of_poly(z.GetFilledPolysList(l))))
    return res

def sd(ax, ay, bx, by, px, py):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(ax + t * dx - px, ay + t * dy - py)

def segdist(s1, s2):
    a = s1; c = s2
    d = min(sd(a[0], a[1], a[2], a[3], c[0], c[1]), sd(a[0], a[1], a[2], a[3], c[2], c[3]),
            sd(c[0], c[1], c[2], c[3], a[0], a[1]), sd(c[0], c[1], c[2], c[3], a[2], a[3]))
    # crossing
    def ccw(A, Bq, C): return (C[1] - A[1]) * (Bq[0] - A[0]) > (Bq[1] - A[1]) * (C[0] - A[0])
    A, Bq, C, D = (a[0], a[1]), (a[2], a[3]), (c[0], c[1]), (c[2], c[3])
    if ccw(A, C, D) != ccw(Bq, C, D) and ccw(A, Bq, C) != ccw(A, Bq, D):
        d = 0
    return d - a[4] - c[4]

def bbox(sg, m):
    xs = [v for s in sg for v in (s[0], s[2])]; ys = [v for s in sg for v in (s[1], s[3])]
    r = max(s[4] for s in sg)
    return (min(xs) - r - m, min(ys) - r - m, max(xs) + r + m, max(ys) + r + m)

S = items(SAFE, False)
Rl = items(rail, True)
hits = []
for l in LAYERS:
    rb = []
    for it in Rl[l]:
        for sg in it[3]:
            rb.append((bbox([sg], 0), sg, it))
    for sn, sk, sref, ssegs in S[l]:
        if not ssegs:
            continue
        for sg in ssegs:
            x0, y0, x1, y1 = bbox([sg], LIM)
            best = {}
            for (bx0, by0, bx1, by1), rs, it in rb:
                if bx1 < x0 or bx0 > x1 or by1 < y0 or by0 > y1:
                    continue
                d = segdist(sg, rs)
                if d < LIM:
                    k = (it[0], it[1], it[2])
                    if k not in best or d < best[k]:
                        best[k] = d
            for (rn, rk, rref), d in best.items():
                near = 0.0
                if sk == "trk":
                    L = math.hypot(sg[2] - sg[0], sg[3] - sg[1]); n = max(1, int(L / 0.05))
                    for i in range(n):
                        t = (i + 0.5) / n
                        px, py = sg[0] + t * (sg[2] - sg[0]), sg[1] + t * (sg[3] - sg[1])
                        dd = min(segdist((px, py, px, py, sg[4]), rs) for _, rs, it2 in rb if it2[0] == rn and it2[2] == rref and it2[1] == rk and abs(rs[0] - px) < 30)
                        if dd < LIM:
                            near += L / n
                hits.append((sn, rn, LAYERS[l], d, near, sk, sref, rk, rref, (sg[0] + sg[2]) / 2, (sg[1] + sg[3]) / 2))
own = {}
for f in b.GetFootprints():
    for pd in f.Pads():
        if short(pd.GetNetname()) in SAFE:
            q = pd.GetPosition()
            own.setdefault(f.GetReference(), []).append((short(pd.GetNetname()), mm(q.x), mm(q.y), max(mm(pd.GetSize().x), mm(pd.GetSize().y)) / 2))

def waived(h):
    sn, rn, lay, d, near, sk, sref, rk, rref, x, y = h
    if rk != "pad" or rref.split(".")[0] not in own:
        return False
    fp = rref.split(".")[0]
    if sk == "pad" and sref.split(".")[0] == fp:
        return True
    return any(n == sn and math.hypot(px - x, py - y) < r + 1.4 for (n, px, py, r) in own[fp])
if WAIVE:
    nw = len(hits)
    hits = [h for h in hits if not waived(h)]
    print("pin-pitch waiver: %d segment hits waived" % (nw - len(hits)))
# cluster by (safety net, rail net, layer) and 2 mm distance
cl = []
for h in sorted(hits, key=lambda h: h[3]):
    for c in cl:
        if c[0][:3] == h[:3] and math.hypot(c[0][9] - h[9], c[0][10] - h[10]) < 2.0:
            c.append(h); break
    else:
        cl.append([h])
print("rail copper within %.2f mm of the safety nets, outer layers: %d spots" % (LIM, len(cl)))
tot = {}
for c in sorted(cl, key=lambda c: c[0][3]):
    h = c[0]
    near = sum(x[4] for x in c)
    tot[(h[0], h[1])] = tot.get((h[0], h[1]), 0) + near
    kinds = sorted(set("%s-%s" % (x[5], x[7]) for x in c))
    refs = sorted(set(x[6] for x in c if x[5] == "pad") | set(x[8] for x in c if x[7] == "pad"))
    print("  %-10s %-11s %s min %.3f mm at (%.2f, %.2f); track inside %.2f mm; %s %s" % (h[0], h[1], h[2], h[3], h[9], h[10], near, ",".join(kinds), " ".join(refs)))
print("track length inside, by pair:")
for k, v in sorted(tot.items(), key=lambda kv: -kv[1]):
    print("  %-10s %-11s %.2f mm" % (k[0], k[1], v))
