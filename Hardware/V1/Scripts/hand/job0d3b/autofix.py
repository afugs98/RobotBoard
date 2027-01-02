# autofix.py board SPEC ...   SPEC = SAFE/OTHER@LAYER@x,y   (KiCad Python)
# For each spot: push the OTHER side (job0d3_push side o), else the SAFE side (s); keep the move only if the pair is
# now >= 0.3 mm and the moved net is no closer than before to any net it was under 0.32 mm from, and comes under
# 0.32 mm of no new net (both copper layers, 4 mm round the spot). Prints one line per spot.
import sys, os, subprocess, shutil, re, math
sys.path.insert(0, "/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardMerge5/Hardware/V1/Scripts")
import pcbnew as p, rail_rule as RG
PY = sys.executable
PUSH = "/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardMerge5/Hardware/V1/Scripts/hand/job0d3_push.py"
CASCADE = "--cascade" in sys.argv
sys.argv = [a for a in sys.argv if a != "--cascade"]
B = sys.argv[1]; TMP = B + ".af.kicad_pcb"
LIM = 0.32
def neigh(b, net, x, y, r=4.0):
    names = {RG.short(n.GetNetname()) for n in b.GetNetsByNetcode().values()}
    out = {}
    for L in (p.F_Cu, p.B_Cu):
        S = RG.items(b, {net}, L, False); O = RG.items(b, names - {net}, L, True)
        G = RG.Grid()
        for it in O:
            for sg in it.segs: G.add(sg, it)
        for si in S:
            for sg in si.segs:
                if min(math.hypot(sg[0]-x, sg[1]-y), math.hypot(sg[2]-x, sg[3]-y)) > r and \
                   math.hypot((sg[0]+sg[2])/2-x, (sg[1]+sg[3])/2-y) > r: continue
                for og, oi in G.near(sg, LIM):
                    d, _, _ = RG._closest(sg, og)
                    if d < LIM:
                        k = (oi.net, L)
                        out[k] = min(out.get(k, 9), d)
    return out
def pairgap(b, s, o, x, y, L):
    """The pair's gap on layer L where the closest points lie within 1.2 mm of the spot."""
    best = 9
    S = RG.items(b, {s}, L, False); O = RG.items(b, {o}, L, True)
    for si in S:
        for sg in si.segs:
            for oi in O:
                for og in oi.segs:
                    d, ps, po = RG._closest(sg, og)
                    if d < best and min(math.hypot(ps[0]-x, ps[1]-y), math.hypot(po[0]-x, po[1]-y)) < 1.2:
                        best = d
    return best
BB = p.LoadBoard(B)
for spec in sys.argv[2:]:
    pair, lay, xy = spec.split("@")[:3]
    LL = {"F.Cu": p.F_Cu, "B.Cu": p.B_Cu}[lay]
    s, o = pair.split("/"); x, y = map(float, xy.split(","))
    res = "FAILED"
    g0 = pairgap(BB, s, o, x, y, LL)
    if g0 >= 0.3:
        print("%-48s clear already (%.3f)" % (spec, g0), flush=True)
        continue
    for side in ("o", "s"):
        shutil.copy(B, TMP)
        r = subprocess.run([PY, PUSH, TMP, "%s@%s" % (spec, side)], capture_output=True, text=True).stdout
        m = re.search(r"moved (\S+) (via|track)", r)
        if not m:
            continue
        net = m.group(1)
        TB = p.LoadBoard(TMP)
        before = neigh(BB, net, x, y); after = neigh(TB, net, x, y)
        g = pairgap(TB, s, o, x, y, LL)
        bad = [(k, before.get(k), v) for k, v in after.items() if k[0] not in (s, o) and v < before.get(k, LIM) - 0.002]
        if g >= 0.3 and bad and CASCADE and len(bad) <= 2:
            # one level of cascade: push each net the move crowded away from the moved net, then re-judge
            for (xn, xl), _, _ in bad:
                r2 = subprocess.run([PY, PUSH, TMP, "%s/%s@%s@%.2f,%.2f@o" % (net, xn, "F.Cu" if xl == p.F_Cu else "B.Cu",
                                                                              x, y)], capture_output=True, text=True).stdout
                r += " | " + (r2.strip().splitlines()[-1][:80] if r2.strip() else "no cascade move")
            TB = p.LoadBoard(TMP)
            for xn in {k[0][0] for k in bad}:
                aft_x = neigh(TB, xn, x, y); bef_x = neigh(BB, xn, x, y)
                if any(v < bef_x.get(k, LIM) - 0.002 and k[0] not in (net,) for k, v in aft_x.items()):
                    break
            else:
                after = neigh(TB, net, x, y)
                g = pairgap(TB, s, o, x, y, LL)
                bad = [(k, before.get(k), v) for k, v in after.items() if k[0] not in (s, o) and
                       v < before.get(k, LIM) - 0.002]
        if g >= 0.3 and not bad:
            shutil.copy(TMP, B); BB = TB; res = "ok side %s: %s; pair now %.3f" % (side, r.strip().splitlines()[-1][:110], g); break
        res = (res if res.startswith("rejected") else "rejected") + " | side %s: %s (pair %.3f, worse %s)" % (side, r.strip().splitlines()[-1][-70:] if r.strip() else "-", g, ["%s %s %.3f<%s" % (k[0], "F" if k[1] == p.F_Cu else "B", v, "%.3f" % b_ if b_ else "new") for k, b_, v in bad][:4])
    print("%-48s %s" % (spec, res), flush=True)
if os.path.exists(TMP): os.remove(TMP)
