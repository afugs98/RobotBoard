import sys, pcbnew as p
src, dst, out, net = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
a = p.LoadBoard(src); b = p.LoadBoard(dst)
nb = b.FindNet(net) if hasattr(b, 'FindNet') else None
keep = []
rm = [t for t in b.GetTracks() if t.GetNetname().split('/')[-1] == net]
for t in rm: keep.append(t); b.Remove(t)
n = 0
ni = [x for x in b.GetNetsByNetcode().values() if x.GetNetname().split('/')[-1] == net][0]
for t in a.GetTracks():
    if t.GetNetname().split('/')[-1] != net: continue
    c = t.Duplicate(); c.SetParent(b); c.SetNet(ni); b.Add(c); n += 1
print("removed", len(rm), "added", n)
b.Save(out)
