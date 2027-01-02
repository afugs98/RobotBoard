import sys, math, collections, pcbnew as p
b = p.LoadBoard(sys.argv[1]); lim = float(sys.argv[2]) if len(sys.argv) > 2 else 90
ends = collections.defaultdict(list)
for t in b.GetTracks():
    if t.GetClass() != 'PCB_TRACK': continue
    s, e = t.GetStart(), t.GetEnd()
    if s == e: continue
    for a, o in ((s, e), (e, s)):
        ends[(t.GetNetname().split('/')[-1], t.GetLayerName(), a.x, a.y)].append((o.x - a.x, o.y - a.y))
for (n, L, x, y), v in ends.items():
    if len(v) != 2: continue
    (ax, ay), (bx, by) = v
    c = (ax * bx + ay * by) / math.hypot(ax, ay) / math.hypot(bx, by)
    ang = math.degrees(math.acos(max(-1, min(1, c))))
    if ang < lim: print("ACUTE %.1f %s %s (%.3f, %.3f)" % (ang, n, L, p.ToMM(x), p.ToMM(y)))
