# rr.py board out|--dry CMD ... : edit.py's commands plus
#   delbox NET LAYER x0,y0,x1,y1   delete NET's tracks on LAYER with both ends in the box
#   mvvia NET x,y dx,dy            move NET's via at (x, y) and every NET track end on it
# then prints the unconnected count, and every gap under 0.34 mm from the new or moved copper to any other net's
# copper (exact, SHAPE Collide bisection, pads/tracks/vias/stored fills) and to NPTH holes (hole edge). Saves to out.
import sys, pcbnew as p
sys.path.insert(0, "/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardMerge5/Hardware/V1/Scripts")
b = p.LoadBoard(sys.argv[1]); OUT = sys.argv[2]; mm = p.ToMM; FM = p.FromMM; new = []; keep = []; MOVED = []; GONE = set()
b.BuildConnectivity(); u0 = b.GetConnectivity().GetUnconnectedCount(False)
sh = lambda s: s.split("/")[-1]
def net(n):
    for k, v in b.GetNetsByNetcode().items():
        if sh(v.GetNetname()) == n: return v
    raise SystemExit("no net " + n)
def at(v, x, y, tol=0.021): return abs(mm(v.x) - x) < tol and abs(mm(v.y) - y) < tol
def V(s): x, y = map(float, s.split(",")); return p.VECTOR2I(FM(x), FM(y))
a = sys.argv[3:]; i = 0
while i < len(a):
    c = a[i]
    if c == "path":
        n, lay, w, pts = a[i + 1:i + 5]; i += 5; P = [V(s) for s in pts.split(";")]
        for j in range(len(P) - 1):
            t = p.PCB_TRACK(b); t.SetStart(P[j]); t.SetEnd(P[j + 1]); t.SetWidth(FM(float(w))); t.SetLayer(b.GetLayerID(lay)); t.SetNet(net(n)); b.Add(t); new.append(t)
    elif c == "via":
        n, xy, d, dr = a[i + 1:i + 5]; i += 5
        v = p.PCB_VIA(b); v.SetPosition(V(xy)); v.SetWidth(FM(float(d))); v.SetDrill(FM(float(dr))); v.SetNet(net(n)); b.Add(v); new.append(v)
    elif c == "delvia":
        n, xy = a[i + 1:i + 3]; i += 3; x, y = map(float, xy.split(",")); k = 0
        for t in list(b.GetTracks()):
            if t.Type() == p.PCB_VIA_T and sh(t.GetNetname()) == n and at(t.GetPosition(), x, y):
                keep.append(t); GONE.add(t.m_Uuid.AsString()); b.Remove(t); k += 1
        print("delvia", n, xy, k)
    elif c == "delseg":
        n, p0, p1 = a[i + 1:i + 4]; i += 4; x0, y0 = map(float, p0.split(",")); x1, y1 = map(float, p1.split(",")); k = 0
        for t in list(b.GetTracks()):
            if t.Type() == p.PCB_VIA_T or sh(t.GetNetname()) != n: continue
            s, e = t.GetStart(), t.GetEnd()
            if (at(s, x0, y0) and at(e, x1, y1)) or (at(s, x1, y1) and at(e, x0, y0)):
                keep.append(t); GONE.add(t.m_Uuid.AsString()); b.Remove(t); k += 1
        print("delseg", n, p0, p1, k)
    elif c == "delbox":
        n, lay, bx = a[i + 1:i + 4]; i += 4; x0, y0, x1, y1 = map(float, bx.split(",")); L = b.GetLayerID(lay); k = 0
        inb = lambda v: x0 <= mm(v.x) <= x1 and y0 <= mm(v.y) <= y1
        for t in list(b.GetTracks()):
            if t.Type() == p.PCB_TRACE_T and sh(t.GetNetname()) == n and t.GetLayer() == L and inb(t.GetStart()) and inb(t.GetEnd()):
                keep.append(t); GONE.add(t.m_Uuid.AsString()); b.Remove(t); k += 1
        print("delbox", n, lay, k)
    elif c == "mvvia":
        n, xy, d = a[i + 1:i + 4]; i += 4; x, y = map(float, xy.split(",")); dx, dy = map(float, d.split(",")); D = p.VECTOR2I(FM(dx), FM(dy)); k = 0
        for t in list(b.GetTracks()):
            if sh(t.GetNetname()) != n: continue
            if t.Type() == p.PCB_VIA_T:
                if at(t.GetPosition(), x, y): t.SetPosition(t.GetPosition() + D); new.append(t); k += 1
            else:
                mv = False
                if at(t.GetStart(), x, y): t.SetStart(t.GetStart() + D); mv = True
                if at(t.GetEnd(), x, y): t.SetEnd(t.GetEnd() + D); mv = True
                if mv: new.append(t); k += 1
        print("mvvia", n, xy, k)
    elif c == "viasize":    # set NET's via at x,y to DIA / DRILL
        n, xy, d, dr = a[i + 1:i + 5]; i += 5; x, y = map(float, xy.split(",")); k = 0
        for t in list(b.GetTracks()):
            if t.Type() == p.PCB_VIA_T and sh(t.GetNetname()) == n and at(t.GetPosition(), x, y):
                t.SetWidth(FM(float(d))); t.SetDrill(FM(float(dr))); new.append(t); k += 1
        print("viasize", n, xy, k)
    elif c == "fpmove":
        r, d = a[i + 1:i + 3]; i += 3; dx, dy = map(float, d.split(","))
        f = b.FindFootprintByReference(r); f.Move(p.VECTOR2I(FM(dx), FM(dy))); print("fpmove", r, d); MOVED.append(f)
    elif c == "mvend":      # move NET track ends (not vias) at x,y on LAYER
        n, lay, xy, d = a[i + 1:i + 5]; i += 5; x, y = map(float, xy.split(",")); dx, dy = map(float, d.split(",")); D = p.VECTOR2I(FM(dx), FM(dy)); L = b.GetLayerID(lay); k = 0
        for t in list(b.GetTracks()):
            if t.Type() != p.PCB_TRACE_T or sh(t.GetNetname()) != n or t.GetLayer() != L: continue
            mv = False
            if at(t.GetStart(), x, y): t.SetStart(t.GetStart() + D); mv = True
            if at(t.GetEnd(), x, y): t.SetEnd(t.GetEnd() + D); mv = True
            if mv: new.append(t); k += 1
        print("mvend", n, lay, xy, k)
    else:
        raise SystemExit("bad command " + c)
b.BuildConnectivity(); u1 = b.GetConnectivity().GetUnconnectedCount(False)
print("unconnected %d -> %d" % (u0, u1))
for f in MOVED:      # a moved part's pads count as new copper
    new += list(f.Pads())
items = {p.F_Cu: [], p.B_Cu: []}
for L in items:
    for f in b.GetFootprints():
        for pd in f.Pads():
            if pd.GetAttribute() == p.PAD_ATTRIB_NPTH:
                items[L].append(("__HOLE", pd.GetEffectiveHoleShape(), f.GetReference(), pd.GetBoundingBox()))
            elif pd.IsOnLayer(L) and pd.FlashLayer(L) and pd.GetNetCode() > 0:
                items[L].append((sh(pd.GetNetname()), pd.GetEffectiveShape(L), f.GetReference() + "." + pd.GetNumber(), pd.GetBoundingBox()))
    for t in b.GetTracks():
        if t.IsOnLayer(L) and t.GetNetCode() > 0 and (t.Type() != p.PCB_VIA_T or t.FlashLayer(L)):
            items[L].append((sh(t.GetNetname()), t.GetEffectiveShape(L), "via" if t.Type() == p.PCB_VIA_T else "trk", t.GetBoundingBox()))
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.IsOnLayer(L) and z.GetNetCode() > 0:
            fp_ = z.GetFilledPolysList(L)
            if fp_.OutlineCount():
                items[L].append((sh(z.GetNetname()), p.SHAPE_POLY_SET(fp_), "pour", z.GetBoundingBox()))
THR = 0.34; res = []
new = [t for t in new if t.m_Uuid.AsString() not in GONE]
for t in new:
    n = sh(t.GetNetname())
    for L, ln in ((p.F_Cu, "F"), (p.B_Cu, "B")):
        if not t.IsOnLayer(L) or (t.Type() in (p.PCB_VIA_T, p.PCB_PAD_T) and not t.FlashLayer(L)): continue
        s = t.GetEffectiveShape(L); bb = t.GetBoundingBox(); bb.Inflate(FM(THR + 0.05))
        for n2, s2, w2, bb2 in items[L]:
            if n2 == n or not bb.Intersects(bb2): continue
            if n2 == "__HOLE":
                if not s2.Collide(s, FM(THR)): continue
            elif not s2.Collide(s, FM(THR)): continue
            lo, hi = 0.0, THR
            for _ in range(16):
                m = (lo + hi) / 2
                if s2.Collide(s, FM(m)): hi = m
                else: lo = m
            q = t.GetPosition() if t.Type() in (p.PCB_VIA_T, p.PCB_PAD_T) else t.GetStart()
            kd = "via" if t.Type() == p.PCB_VIA_T else ("pad" if t.Type() == p.PCB_PAD_T else "trk")
            res.append((round(hi, 3), ln, n, kd, n2, w2, round(mm(q.x), 2), round(mm(q.y), 2)))
seen = set()
for r in sorted(res):
    k = (r[1], r[2], r[4], r[5])
    if k in seen: continue
    seen.add(k); print("  %.3f %s %s %s / %s %s  near (%.2f, %.2f)" % r)
if not res:
    print("  no gap under %.2f" % THR)
if OUT != "--dry":
    b.Save(OUT); print("saved", OUT)
