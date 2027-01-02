import sys, collections
def load(f):
    d = collections.defaultdict(list)
    for l in open(f):
        s, r, L, g, x, y, n, w, refs = l.rstrip('\n').split('\t')
        if w == 'W': continue
        d[(s, r, L)].append((float(g), float(x), float(y), refs))
    return d
O, B, N = load(sys.argv[1]), load(sys.argv[2]), load(sys.argv[3])
def near(D, k, x, y):
    c = [g for g, a, b_, _ in D.get(k, []) if abs(a - x) < 1.0 and abs(b_ - y) < 1.0]
    return min(c) if c else None
rows = []
for k, lst in N.items():
    for g, x, y, refs in lst:
        o, b = near(O, k, x, y), near(B, k, x, y)
        t = []
        if o is None or g < o - 0.0015: t.append('fb4:' + ('new' if o is None else '%.3f' % o))
        if b is None or g < b - 0.0015: t.append('dde:' + ('new' if b is None else '%.3f' % b))
        if t: rows.append((g, k, x, y, refs, t))
seen = set()
for g, k, x, y, refs, t in sorted(rows):
    pk = tuple(sorted(k[:2]))
    print('%-16s %-16s %s %.3f (%.2f,%.2f) %-14s %s' % (k[0], k[1], k[2][0], g, x, y, refs, ' '.join(t)))
