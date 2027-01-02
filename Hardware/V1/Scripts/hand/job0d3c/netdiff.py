import sys, pcbnew as p, collections
def sig(path):
    b = p.LoadBoard(path); d = collections.defaultdict(set)
    for t in b.GetTracks():
        n = t.GetNetname().split('/')[-1]
        if t.GetClass() == 'PCB_VIA':
            d[n].add(('v', t.GetPosition().x, t.GetPosition().y, t.GetWidth(p.F_Cu), t.GetDrill()))
        else:
            a, c = sorted([(t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)])
            d[n].add(('t', t.GetLayer(), a, c, t.GetWidth()))
    for f in b.GetFootprints():
        for pd in f.Pads():
            d[pd.GetNetname().split('/')[-1]].add(('p', f.GetReference(), pd.GetNumber(), pd.GetPosition().x, pd.GetPosition().y))
    return d
A, B = sig(sys.argv[1]), sig(sys.argv[2])
for n in sorted(set(A) | set(B)):
    if A.get(n, set()) != B.get(n, set()): print(n)
