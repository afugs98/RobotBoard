import sys, os
S = '/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardMerge5/Hardware/V1/Scripts'; sys.path.insert(0, S)
BOARD = os.path.abspath(sys.argv[1]); sys.argv = [sys.argv[0], "--board=" + BOARD]
import pcbnew as p
import route_board as RB
b = p.LoadBoard(BOARD); short = RB.short
power = {n.GetNetCode() for n in b.GetNetsByNetcode().values() if RB.wclass(n.GetNetname()) in ("p10", "p20")}
highz = {n.GetNetCode() for n in b.GetNetsByNetcode().values() if RB.wclass(n.GetNetname()) in ("hz", "hzg")}
def shapes(layer, nets):
    out = []
    for fp in b.GetFootprints():
        for pd in fp.Pads():
            if pd.GetNetCode() in nets and pd.IsOnLayer(layer) and pd.FlashLayer(layer):
                out.append((pd.GetNetCode(), pd.GetEffectiveShape(layer), pd))
    for t in b.GetTracks():
        if t.GetNetCode() in nets and t.IsOnLayer(layer):
            out.append((t.GetNetCode(), t.GetEffectiveShape(layer), t))
    return out
for layer in (p.F_Cu, p.B_Cu):
    hv = shapes(layer, power)
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.GetNetCode() in power and z.IsOnLayer(layer):
            fz = z.GetFilledPolysList(layer)
            if fz.OutlineCount(): hv.append((z.GetNetCode(), fz, z))
    for nc, sh, it in shapes(layer, highz):
        bb = it.GetBoundingBox(); bb.Inflate(p.FromMM(1.5))
        own = it.GetParentFootprint() if it.Type() == p.PCB_PAD_T else None
        own_nets = {q.GetNetCode() for q in own.Pads()} if own else set()
        for nc2, s2, it2 in hv:
            if not bb.Intersects(it2.GetBoundingBox()) or nc2 in own_nets: continue
            if s2.Collide(sh, p.FromMM(1.0) - p.FromMM(0.005)):
                g = next(x for x in range(0, 1001, 5) if s2.Collide(sh, p.FromMM(x / 1000)))
                if it.Type() == p.PCB_PAD_T: w = it.GetParentFootprint().GetReference()
                else: w = "%s (%.3f,%.3f)-(%.3f,%.3f)" % (it.GetClass(), p.ToMM(it.GetStart().x), p.ToMM(it.GetStart().y), p.ToMM(it.GetEnd().x), p.ToMM(it.GetEnd().y))
                print("%.3f %s %s %s vs %s %s" % (g / 1000, "F" if layer == p.F_Cu else "B", short(it.GetNetname()), w, short(it2.GetNetname()), it2.GetClass()))
