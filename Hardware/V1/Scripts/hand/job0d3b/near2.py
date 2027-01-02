import sys, math
sys.path.insert(0, "/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardMerge5/Hardware/V1/Scripts")
import pcbnew as p, rail_rule as RG
# near2.py board NET LAYER x0,y0,x1,y1 [lim=0.3]: every other net's copper closer than lim to NET's in the box
b = p.LoadBoard(sys.argv[1]); NET = sys.argv[2]; L = {"F.Cu": p.F_Cu, "B.Cu": p.B_Cu}[sys.argv[3]]
x0, y0, x1, y1 = map(float, sys.argv[4].split(",")); lim = float(sys.argv[5]) if len(sys.argv) > 5 else 0.3
names = {RG.short(n.GetNetname()) for n in b.GetNetsByNetcode().values()}
S = RG.items(b, {NET}, L, False); O = RG.items(b, names - {NET}, L, True)
G = RG.Grid()
for it in O:
    for sg in it.segs: G.add(sg, it)
res = {}
for si in S:
    for sg in si.segs:
        if not (x0 <= sg[0] <= x1 and y0 <= sg[1] <= y1 or x0 <= sg[2] <= x1 and y0 <= sg[3] <= y1): continue
        for og, oi in G.near(sg, lim):
            d, ps, po = RG._closest(sg, og)
            if d < lim:
                k = (oi.net, round(ps[0]), round(ps[1]))
                if k not in res or d < res[k][0]: res[k] = (d, ps, oi.kind, oi.ref)
for k, (d, ps, kd, ref) in sorted(res.items(), key=lambda kv: kv[1][0]):
    print("%-16s %.3f (%.2f, %.2f) %s %s" % (k[0], d, ps[0], ps[1], kd, ref if kd == "pad" else ""))
