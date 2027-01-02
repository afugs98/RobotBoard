import sys, math
sys.path.insert(0, "/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardMerge5/Hardware/V1/Scripts")
import pcbnew as p, rail_rule as RG
args = [a for a in sys.argv[1:] if not a.startswith("--")]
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



# nudge.py board OP ... [--save]
#   mv NET@x,y@dx,dy   move every NET track end and via at (x, y) (within 0.02 mm) by (dx, dy)
#   w NET@x,y@width   set the width of NET tracks with an end at (x, y)
# Prints every gap under 0.32 mm from the moved copper, before and after, and pads it lands on. Saves only with --save.
def cp(v):
    return p.VECTOR2I(int(v.x), int(v.y))
KEEP = []
moved = []; before = {}
ops = args[1:]
def at(v, x, y):
    return abs(mm(v.x) - x) < 0.021 and abs(mm(v.y) - y) < 0.021
plan = []
#   sp NET@x,y@LAYER   split NET's track on LAYER that passes (x, y) there (done before the moves)
import math as _m
for i in range(1, len(args), 2):
    if args[i] != "sp":
        continue
    net, xy, lay = args[i + 1].split("@"); x, y = map(float, xy.split(","))
    for t in list(b.GetTracks()):
        if t.Type() == p.PCB_VIA_T or sh(t.GetNetname()) != net or t.GetLayerName() != lay:
            continue
        ax, ay, bx, by = mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y)
        L2 = (bx - ax) ** 2 + (by - ay) ** 2
        u = ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / L2 if L2 else 0
        if 0.01 < u < 0.99 and _m.hypot(ax + u * (bx - ax) - x, ay + u * (by - ay) - y) < 0.02:
            q = p.VECTOR2I(FM(x), FM(y)); n2 = t.Duplicate(); n2.SetStart(q); t.SetEnd(q); b.Add(n2); KEEP.append(n2)
            print("split %s at (%.3f, %.3f)" % (net, x, y))
            break
for op in ops:
    kind, rest = op.split(" ", 1) if " " in op else (op, "")
for i in range(1, len(args), 2):
    kind, spec = args[i], args[i + 1]
    if kind == "sp":
        continue
    net, xy, d = spec.split("@"); x, y = map(float, xy.split(","))
    for t in b.GetTracks():
        if sh(t.GetNetname()) != net:
            continue
        if t.Type() == p.PCB_VIA_T:
            if at(t.GetPosition(), x, y): plan.append((kind, t, "pos", d))
        else:
            if at(t.GetStart(), x, y): plan.append((kind, t, "s", d))
            if at(t.GetEnd(), x, y): plan.append((kind, t, "e", d))
M = list({id(q[1]): q[1] for q in plan}.values())
if not M:
    print("nothing at those points"); sys.exit(1)
cx = sum(mm((m.GetPosition() if m.Type() == p.PCB_VIA_T else m.GetStart()).x) for m in M) / len(M)
cy = sum(mm((m.GetPosition() if m.Type() == p.PCB_VIA_T else m.GetStart()).y) for m in M) / len(M)
objs = list(b.GetTracks())
b.BuildConnectivity(); U0 = b.GetConnectivity().GetUnconnectedCount(False)
g0 = gaps(M, objs, cx, cy)
for kind, t, w, d in plan:
    if kind == "mv":
        dx, dy = map(float, d.split(",")); dv = p.VECTOR2I(FM(dx), FM(dy))
        if w == "pos": t.SetPosition(cp(t.GetPosition()) + dv)
        elif w == "s": t.SetStart(cp(t.GetStart()) + dv)
        else: t.SetEnd(cp(t.GetEnd()) + dv)
    elif kind == "w":
        t.SetWidth(FM(float(d)))
g1 = gaps(M, objs, cx, cy)
names = {0: "F", 31: "B"}
for k in sorted(set(g0) | set(g1), key=lambda k: g1.get(k, 9)):
    a, c = g0.get(k, 9), g1.get(k, 9)
    if min(a, c) < 0.32:
        flag = "WORSE" if c < a - 0.002 and c < 0.32 else ("better" if c > a + 0.002 else "")
        print("  %-16s %s %.3f -> %.3f %s" % (k[0], "F" if k[1] == p.F_Cu else "B", a, c, flag))
b.BuildConnectivity(); U1 = b.GetConnectivity().GetUnconnectedCount(False)
if U1 != U0:
    print("  CONNECTIVITY: unconnected %d -> %d" % (U0, U1))
if "--save" in sys.argv and U1 <= U0:
    b.Save(B); print("saved")
