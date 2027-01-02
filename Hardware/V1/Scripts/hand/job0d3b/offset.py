import sys, math, os
sys.path.insert(0, "/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardMerge5/Hardware/V1/Scripts")
import pcbnew as p, rail_rule as RG
# offset.py board NET AWAY1,AWAY2 LAYER x0,y0,x1,y1 [want=0.32] [iters=6] [--dry]
# Moves NET's track corners on LAYER inside the box away from the AWAY nets' copper until each NET segment keeps
# `want` mm edge to edge (splitting a segment where the closest approach is mid-span). Pads stay; a corner on a pad,
# or a via, doesn't move. Prints the moves.
B, NET = sys.argv[1], sys.argv[2]; AW = set(sys.argv[3].split(",")); L = {"F.Cu": p.F_Cu, "B.Cu": p.B_Cu}[sys.argv[4]]
x0, y0, x1, y1 = map(float, sys.argv[5].split(","))
kw = dict(a.split("=") for a in sys.argv[6:] if "=" in a)
WANT = float(kw.get("want", 0.32)); IT = int(kw.get("iters", 6)); DRY = "--dry" in sys.argv
b = p.LoadBoard(B); mm, FM = p.ToMM, p.FromMM
inb = lambda x, y: x0 <= x <= x1 and y0 <= y <= y1
ni = [n for n in b.GetNetsByNetcode().values() if n.GetNetname().split("/")[-1] == NET][0]
keep = []
def tracks():
    return [t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and t.GetNetname().split("/")[-1] == NET and t.GetLayer() == L]
def fixed_pts():
    out = []
    for f in b.GetFootprints():
        for pd in f.Pads():
            if pd.GetNetname().split("/")[-1] == NET:
                out.append(pd)
    return out
pads = fixed_pts()
vias = [(mm(t.GetPosition().x), mm(t.GetPosition().y)) for t in b.GetTracks() if t.Type() == p.PCB_VIA_T and t.GetNetname().split("/")[-1] == NET]
def is_fixed(x, y):
    if any(math.hypot(x - vx, y - vy) < 0.01 for vx, vy in vias): return True
    return any(pd.HitTest(p.VECTOR2I(FM(x), FM(y))) for pd in pads)
other = RG.items(b, AW - {"HOLES"}, L, True)
# HOLES in the away list: every NPTH hole, held at want_holes (0.25) edge to edge; reported as want-relative
WH = float(kw.get("want_holes", 0.25))
segs_o = [(sg, 0.0) for it in other for sg in it.segs]
if "HOLES" in AW:
    for f in b.GetFootprints():
        for pd in f.Pads():
            if pd.GetAttribute() == p.PAD_ATTRIB_NPTH:
                q = pd.GetPosition(); r = mm(pd.GetDrillSize().x) / 2
                segs_o.append(((mm(q.x), mm(q.y), mm(q.x), mm(q.y), r), WANT - WH))
def worst(sg):
    best = None
    for og, bonus in segs_o:
        if og[0] < min(sg[0], sg[2]) - 3 and og[2] < min(sg[0], sg[2]) - 3: continue
        d, ps, po = RG._closest(sg, og)
        d += bonus
        if best is None or d < best[0]: best = (d, ps, po)
    return best
moves = 0
for it in range(IT):
    changed = False
    # split segments whose closest approach is mid-span
    for t in tracks():
        s, e = t.GetStart(), t.GetEnd(); sg = (mm(s.x), mm(s.y), mm(e.x), mm(e.y), mm(t.GetWidth()) / 2)
        if not (inb(sg[0], sg[1]) or inb(sg[2], sg[3])): continue
        w = worst(sg)
        if w is None or w[0] >= WANT - 0.002: continue
        px, py = w[1]
        if min(math.hypot(px - sg[0], py - sg[1]), math.hypot(px - sg[2], py - sg[3])) > 0.15 and inb(px, py):
            t2 = p.PCB_TRACK(b); t2.SetStart(p.VECTOR2I(FM(px), FM(py))); t2.SetEnd(e); t2.SetWidth(t.GetWidth()); t2.SetLayer(L); t2.SetNet(ni)
            b.Add(t2); t.SetEnd(p.VECTOR2I(FM(px), FM(py))); changed = True
    # move corners
    pts = {}
    for t in tracks():
        for get in (t.GetStart, t.GetEnd):
            q = get(); k = (round(mm(q.x), 4), round(mm(q.y), 4)); pts.setdefault(k, []).append((t, get.__name__))
    for (px, py), lst in pts.items():
        if not inb(px, py) or is_fixed(px, py): continue
        # the worst gap of the segments meeting here, and the push direction
        need = None
        for t, _ in lst:
            s, e = t.GetStart(), t.GetEnd(); sg = (mm(s.x), mm(s.y), mm(e.x), mm(e.y), mm(t.GetWidth()) / 2)
            w = worst((px, py, px, py, sg[4]))
            if w and w[0] < WANT - 0.002 and (need is None or w[0] < need[0]): need = w
        if need is None: continue
        d, ps, po = need
        ux, uy = ps[0] - po[0], ps[1] - po[1]; n = math.hypot(ux, uy)
        if n < 1e-6: continue
        k = WANT - d + 0.003
        nx, ny = px + ux / n * k, py + uy / n * k
        for t, g in lst:
            (t.SetStart if g == "GetStart" else t.SetEnd)(p.VECTOR2I(FM(nx), FM(ny)))
        moves += 1; changed = True
    if not changed: break
# report what is still short
short = []
for t in tracks():
    s, e = t.GetStart(), t.GetEnd(); sg = (mm(s.x), mm(s.y), mm(e.x), mm(e.y), mm(t.GetWidth()) / 2)
    if not (inb(sg[0], sg[1]) or inb(sg[2], sg[3])): continue
    w = worst(sg)
    if w and w[0] < WANT - 0.01: short.append("%.3f at (%.2f, %.2f)" % (w[0], w[1][0], w[1][1]))
print("moves %d, iterations %d, still short %d: %s" % (moves, it + 1, len(short), "; ".join(short[:12])))
if not DRY: b.Save(B)
