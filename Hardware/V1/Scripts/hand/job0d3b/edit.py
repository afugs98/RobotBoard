# edit.py board CMD ... ; commands (applied in order), then saves and prints the unconnected count:
#   path NET LAYER WIDTH x,y;x,y;...      add a polyline
#   via NET x,y DIA DRILL                 add a through via
#   delvia NET x,y                        delete NET's via at (x, y)
#   delseg NET x0,y0 x1,y1                delete NET's track with these ends
#   fpmove REF dx,dy                      move a footprint (its tracks don't follow)
import sys, pcbnew as p
b = p.LoadBoard(sys.argv[1]); mm = p.ToMM; FM = p.FromMM; keep = []
b.BuildConnectivity(); u0 = b.GetConnectivity().GetUnconnectedCount(False)
def net(n):
    for k, v in b.GetNetsByNetcode().items():
        if v.GetNetname().split("/")[-1] == n: return v
    raise SystemExit("no net " + n)
def at(v, x, y): return abs(mm(v.x) - x) < 0.021 and abs(mm(v.y) - y) < 0.021
def V(s): x, y = map(float, s.split(",")); return p.VECTOR2I(FM(x), FM(y))
a = sys.argv[2:]; i = 0
while i < len(a):
    c = a[i]
    if c == "path":
        n, lay, w, pts = a[i + 1:i + 5]; i += 5; P = [V(s) for s in pts.split(";")]
        for j in range(len(P) - 1):
            t = p.PCB_TRACK(b); t.SetStart(P[j]); t.SetEnd(P[j + 1]); t.SetWidth(FM(float(w))); t.SetLayer(b.GetLayerID(lay)); t.SetNet(net(n)); b.Add(t); keep.append(t)
        print("path", n, lay, len(P) - 1, "segments")
    elif c == "via":
        n, xy, d, dr = a[i + 1:i + 5]; i += 5
        v = p.PCB_VIA(b); v.SetPosition(V(xy)); v.SetWidth(FM(float(d))); v.SetDrill(FM(float(dr))); v.SetNet(net(n)); b.Add(v); keep.append(v)
        print("via", n, xy)
    elif c == "delvia":
        n, xy = a[i + 1:i + 3]; i += 3; x, y = map(float, xy.split(","))
        for t in list(b.GetTracks()):
            if t.Type() == p.PCB_VIA_T and t.GetNetname().split("/")[-1] == n and at(t.GetPosition(), x, y):
                keep.append(t); b.Remove(t); print("delvia", n, xy)
    elif c == "delseg":
        n, p0, p1 = a[i + 1:i + 4]; i += 4; x0, y0 = map(float, p0.split(",")); x1, y1 = map(float, p1.split(","))
        for t in list(b.GetTracks()):
            if t.Type() == p.PCB_VIA_T or t.GetNetname().split("/")[-1] != n: continue
            s, e = t.GetStart(), t.GetEnd()
            if (at(s, x0, y0) and at(e, x1, y1)) or (at(s, x1, y1) and at(e, x0, y0)):
                keep.append(t); b.Remove(t); print("delseg", n, p0, p1)
    elif c == "fpmove":
        r, d = a[i + 1:i + 3]; i += 3; dx, dy = map(float, d.split(","))
        f = b.FindFootprintByReference(r); f.Move(p.VECTOR2I(FM(dx), FM(dy))); print("fpmove", r, d)
    else:
        raise SystemExit("bad command " + c)
b.BuildConnectivity(); u1 = b.GetConnectivity().GetUnconnectedCount(False)
print("unconnected %d -> %d" % (u0, u1)); b.Save(sys.argv[1])
