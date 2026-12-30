# necks.py <board> NET:minmm,... : narrow tracks, with the pad each end touches
import sys, pcbnew as p
b = p.LoadBoard(sys.argv[1])
want = {k: float(v) for k, v in (x.split(":") for x in sys.argv[2].split(","))}
pads = {}
for f in b.GetFootprints():
    for pd in f.Pads():
        pads.setdefault(pd.GetNetname().split("/")[-1], []).append(pd)
for t in b.GetTracks():
    n = t.GetNetname().split("/")[-1]
    if t.Type() == p.PCB_VIA_T or n not in want or t.GetWidth() >= p.FromMM(want[n]) - 1:
        continue
    ends = []
    for e in (t.GetStart(), t.GetEnd()):
        hit = [pd for pd in pads.get(n, []) if pd.HitTest(e) and pd.IsOnLayer(t.GetLayer())]
        ends.append("%s.%s(%.2fx%.2f)" % (hit[0].GetParentFootprint().GetReference(), hit[0].GetNumber(),
                    p.ToMM(hit[0].GetSize(t.GetLayer()).x), p.ToMM(hit[0].GetSize(t.GetLayer()).y)) if hit else "-")
    s = t.GetStart()
    print("%-11s w%.2f len%.2f %s at (%.2f,%.2f) ends %s" % (n, p.ToMM(t.GetWidth()), p.ToMM(t.GetLength()), b.GetLayerName(t.GetLayer()), p.ToMM(s.x) - 50, p.ToMM(s.y) - 50, ends))
