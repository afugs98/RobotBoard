# pairdiff.py before after [lim=0.32]: every (net, net, layer) whose min copper gap is under lim on `after` and lower
# than on `before` (or new), F.Cu and B.Cu, tracks, vias, pads, pours (stored fills). Lists the worst first.
import sys, math, collections
sys.path.insert(0, "/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardMerge5/Hardware/V1/Scripts")
import pcbnew as p, rail_rule as RG
LIM = float(sys.argv[3]) if len(sys.argv) > 3 else 0.32
def scan(path):
    b = p.LoadBoard(path)
    names = {RG.short(n.GetNetname()) for n in b.GetNetsByNetcode().values()}
    out = {}
    for L in (p.F_Cu, p.B_Cu):
        its = [it for it in RG.items(b, names, L, True) if it.net and not it.net.startswith("unconnected")]
        G = RG.Grid()
        for it in its:
            if it.kind == "pour": continue
            for sg in it.segs: G.add(sg, it)
        for it in its:
            for sg in it.segs:
                for og, oi in G.near(sg, LIM):
                    if oi.net == it.net or (it.kind != "pour" and oi.net < it.net): continue
                    d, ps, _ = RG._closest(sg, og)
                    if d < LIM:
                        k = tuple(sorted((it.net, oi.net))) + (L,)
                        if d < out.get(k, (9,))[0]: out[k] = (d, ps)
    return out
A = scan(sys.argv[1]); B = scan(sys.argv[2])
rows = [(v[0], k, A.get(k, (None,))[0], v[1]) for k, v in B.items() if v[0] < A.get(k, (9,))[0] - 0.002]
rows.sort()
for d, k, a, ps in rows:
    print("%-16s %-16s %s %.3f (was %s) at (%.2f, %.2f)" % (k[0], k[1], "F" if k[2] == p.F_Cu else "B", d,
                                                           "%.3f" % a if a is not None else "none", ps[0], ps[1]))
print("pairdiff: %d worse or new under %.2f" % (len(rows), LIM))
