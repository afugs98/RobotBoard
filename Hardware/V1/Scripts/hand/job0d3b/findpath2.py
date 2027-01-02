# findpath.py <board> NET width x0,y0,x1,y1 sx,sy,SL tx,ty,TL [viacost]
# Dijkstra on a 0.05 mm grid, F/B, for one NET track of `width`: keeps WIDEGAP/RAILGAP 0.3 mm from the pairs rail_rule
# names (both orders), 0.17 mm DRC from everything else; vias need the same room on both layers. Prints the path as
# layer runs and via points (simplified), for job0d3_reshape link / job0d3_addvia.
import sys, heapq, os
sys.path.insert(0, "/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardMerge5/Hardware/V1/Scripts")
import numpy as np
import pcbnew as p
import rail_rule as RG
b = p.LoadBoard(sys.argv[1]); net = sys.argv[2]; W = float(sys.argv[3])
X0, Y0, X1, Y1 = [float(v) for v in sys.argv[4].split(",")]
s = sys.argv[5].split(","); t = sys.argv[6].split(",")
VC = float(sys.argv[7]) if len(sys.argv) > 7 else 2.0
import os
MARGIN = float(os.environ.get("MARGIN", "0")); DPTOL = float(os.environ.get("DPTOL", "0"))
R = 0.05; NX, NY = int((X1-X0)/R), int((Y1-Y0)/R)
gx = X0 + (np.arange(NX)+0.5)*R; gy = Y0 + (np.arange(NY)+0.5)*R
GX, GY = np.meshgrid(gx, gy)
names = {RG.short(ni.GetNetname()) for ni in b.GetNetsByNetcode().values()}
LAY = [p.F_Cu, p.B_Cu]
import json
_ns = json.load(open("/private/tmp/claude-501/s/859286711241/scratchpad/rs/j0d3/before.kicad_pro"))["net_settings"]
_cc = {c["name"]: c.get("clearance", 0.15) for c in _ns["classes"]}
CLR = {RG.short(q["pattern"]): _cc.get(q["netclass"], 0.15) for q in _ns.get("netclass_patterns", [])}
# HIGHZ=1: the net is high-Z (check_routing R3): keep 1.0 mm (+0.02) from every Power-class net's copper, same layer
import route_board as RB
POWER = {RG.short(ni.GetNetname()) for ni in b.GetNetsByNetcode().values() if RB.wclass(ni.GetNetname()) in ("p10", "p20")}
HIGHZ = os.environ.get("HIGHZ") == "1"
trk = []; via = []
for L in LAY:
    dmin = np.full((NY, NX), 9.0); dreq = np.full((NY, NX), 9.0)   # distance minus required, per item
    blk = np.zeros((NY, NX), bool); vblk = np.zeros((NY, NX), bool)
    for it in RG.items(b, names, L, True):
        if it.net == net:
            continue
        wide = RG.wide_kind(net, it.net) or RG.wide_kind(it.net, net) or RG.pair_kind(net, it.net) or RG.pair_kind(it.net, net)
        req = max(0.3 if wide else 0.17, CLR.get(it.net, 0) + 0.02) + MARGIN
        if net in RB.GUARDED and RB.aggressor(it.net) and it.kind != "trk":   # R5 band (tracks: check R5 after)
            req = max(req, CLR.get(it.net, 0.15) + RB.GUARD_GAP + 0.02)
        if HIGHZ and it.net in POWER:
            req = max(req, 1.02)
        for (x0, y0, x1, y1, r) in it.segs:
            if max(x0, x1) + r + 1 < X0 or min(x0, x1) - r - 1 > X1 or max(y0, y1) + r + 1 < Y0 or min(y0, y1) - r - 1 > Y1:
                continue
            dx, dy = x1-x0, y1-y0; LL = dx*dx+dy*dy
            tt = np.zeros_like(GX) if LL == 0 else np.clip(((GX-x0)*dx+(GY-y0)*dy)/LL, 0, 1)
            d = np.hypot(GX-x0-tt*dx, GY-y0-tt*dy) - r
            blk |= d < req + W/2
            vblk |= d < req + 0.225
    edge = (GX < X0+0.3) | (GX > X1-0.3) | (GY < Y0+0.3) | (GY > Y1-0.3)
    trk.append(blk); via.append(vblk)
# IN2OK=1: B.Cu cells must sit over one In2 net at the centre and at +-(W/2 + SPLIT_GUARD) (check_routing R2), except
# inside the antipad of one of the net's own vias
if os.environ.get("IN2OK") == "1":
    in2z = [z for z in b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(p.In2_Cu)]
    ownv = [(p.ToMM(v.GetPosition().x), p.ToMM(v.GetPosition().y), p.ToMM(v.GetWidth(p.F_Cu)) / 2 + RB.IN2_CLR + 0.02)
            for v in b.GetTracks() if v.Type() == p.PCB_VIA_T and RG.short(v.GetNetname()) == net]
    hw = W / 2 + RB.SPLIT_GUARD
    def _n(x, y):
        v = p.VECTOR2I(p.FromMM(float(x)), p.FromMM(float(y))); return {z.GetNetCode() for z in in2z if z.GetFilledPolysList(p.In2_Cu).Contains(v)}
    bad = np.zeros((NY, NX), bool)
    for j in range(NY):
        for i in range(NX):
            if trk[1][j, i]:
                continue
            x, y = gx[i], gy[j]; nets = set(); vo = False
            for dx, dy in ((0, 0), (hw, 0), (-hw, 0), (0, hw), (0, -hw)):
                n_ = _n(x + dx, y + dy)
                if n_: nets |= n_
                elif not any((x+dx-cx)**2 + (y+dy-cy)**2 <= rr*rr for cx, cy, rr in ownv): vo = True
            bad[j, i] = vo or len(nets) > 1
    trk[1] |= bad
    print("IN2OK: B cells off solid In2", int(bad.sum()))
vok = ~(via[0] | via[1])
if os.environ.get("DBG"):
    for nm, (x, y) in (("start", s[:2]), ("target", t[:2])):
        j, i = int((float(y)-Y0)/R), int((float(x)-X0)/R)
        print(nm, "trk F/B blocked", trk[0][j, i], trk[1][j, i], "via ok", vok[j, i])
    print("free cells F/B", (~trk[0]).sum(), (~trk[1]).sum())
    import zlib, struct
    img = np.full((NY, NX, 3), 255, np.uint8)
    img[trk[0]] = (255, 150, 150); img[trk[1]] = (150, 150, 255); img[trk[0] & trk[1]] = (120, 60, 120)
    img[~vok & ~trk[0] & ~trk[1]] = (230, 230, 150)
    for (x, y) in (s[:2], t[:2]):
        j, i = int((float(y)-Y0)/R), int((float(x)-X0)/R); img[max(j-3,0):j+4, max(i-3,0):i+4] = (0, 160, 0)
    raw = b"".join(b"\x00" + img[j].tobytes() for j in range(NY))
    def ch(t_, d): return struct.pack(">I", len(d)) + t_ + d + struct.pack(">I", zlib.crc32(t_+d) & 0xffffffff)
    open(os.environ["DBG"], "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", NX, NY, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw)) + ch(b"IEND", b""))
def cell(x, y): return int((float(y)-Y0)/R), int((float(x)-X0)/R)
sl = 0 if s[2] == "F" else 1; tl = 0 if t[2] == "F" else 1
sj, si = cell(s[0], s[1]); tj, ti = cell(t[0], t[1])
# clear a small disc round the start and end (own copper ends sit inside other nets' required room sometimes)
for (j, i, l) in ((sj, si, sl), (tj, ti, tl)):
    trk[l][max(j-2,0):j+3, max(i-2,0):i+3] = False
INF = 1e18
dist = np.full((2, NY, NX), INF); prev = {}
dist[sl, sj, si] = 0; pq = [(0, sl, sj, si)]
steps = [(-1,0,1),(1,0,1),(0,-1,1),(0,1,1),(-1,-1,1.414),(-1,1,1.414),(1,-1,1.414),(1,1,1.414)]
while pq:
    d, l, j, i = heapq.heappop(pq)
    if d > dist[l, j, i]: continue
    if (l, j, i) == (tl, tj, ti): break
    for (dj, di, c) in steps:
        nj, ni = j+dj, i+di
        if 0 <= nj < NY and 0 <= ni < NX and not trk[l][nj, ni]:
            nd = d + c*R
            if nd < dist[l, nj, ni]:
                dist[l, nj, ni] = nd; prev[(l, nj, ni)] = (l, j, i); heapq.heappush(pq, (nd, l, nj, ni))
    if vok[j, i]:
        ol = 1-l; nd = d + VC
        if not trk[ol][j, i] and nd < dist[ol, j, i]:
            dist[ol, j, i] = nd; prev[(ol, j, i)] = (l, j, i); heapq.heappush(pq, (nd, ol, j, i))
if dist[tl, tj, ti] >= INF:
    print("NO PATH"); sys.exit(1)
node = (tl, tj, ti); pts = [node]
while node in prev:
    node = prev[node]; pts.append(node)
pts.reverse()
# simplify: split into layer runs, keep direction changes
runs = []; cur = [pts[0]]
for a in pts[1:]:
    if a[0] != cur[-1][0]:
        runs.append(cur); cur = [a]
    else:
        cur.append(a)
runs.append(cur)
def xy(n): return (round(X0 + (n[2]+0.5)*R, 3), round(Y0 + (n[1]+0.5)*R, 3))
print("length %.2f mm, vias %d" % (dist[tl, tj, ti] - VC*(len(runs)-1), len(runs)-1))
for k, r in enumerate(runs):
    keep = [r[0]]
    for m in range(1, len(r)-1):
        d1 = (r[m][1]-r[m-1][1], r[m][2]-r[m-1][2]); d2 = (r[m+1][1]-r[m][1], r[m+1][2]-r[m][2])
        if d1 != d2: keep.append(r[m])
    if len(r) > 1: keep.append(r[-1])
    if DPTOL > 0 and len(keep) > 2:
        P = [xy(n) for n in r]
        def dp(a, z):
            (ax, ay), (zx, zy) = P[a], P[z]; L = ((zx-ax)**2 + (zy-ay)**2) ** 0.5 or 1e-9
            best, bi = 0, None
            for m in range(a+1, z):
                d = abs((zx-ax)*(ay-P[m][1]) - (ax-P[m][0])*(zy-ay)) / L
                if d > best: best, bi = d, m
            return [a, z] if best <= DPTOL else dp(a, bi)[:-1] + dp(bi, z)
        idx = dp(0, len(P)-1); keep = [r[m] for m in idx]
    print("%s %s" % ("F.Cu" if r[0][0] == 0 else "B.Cu", " ".join("%.3f,%.3f" % xy(n) for n in keep)))
    if k < len(runs)-1: print("via %.3f,%.3f" % xy(r[-1]))
