import sys, numpy as np
r = np.load(sys.argv[1]); x, y = r[:,0], r[:,1]
cols = [237, 276, 357, 399, 1083, 1122, 1203, 1245]
cx = {c: np.median(x[abs(x-c) < 6]) for c in cols}
s = (cx[1245] - cx[237]) / 63.50
print('px/mm from morpho outer columns (63.50 mm): %.3f' % s)
for c in cols: print('col %4d at %.2f mm from left morpho outer; /2.54 = %.3f' % (c, (cx[c]-cx[237])/s, (cx[c]-cx[237])/s/2.54))
for c in cols:
    ys = np.sort(y[abs(x-c) < 6]); d = np.diff(ys)
    print('col %4d: %d pads, y %.1f..%.1f px, median pitch %.2f px = %.3f mm' % (c, len(ys), ys[0], ys[-1], np.median(d), np.median(d)/s))
# rows relative to morpho top row (morpho col 237 first pad)
y0 = np.sort(y[abs(x-237) < 6])[0]
for c in cols[2:6]:
    ys = np.sort(y[abs(x-c) < 6])
    gaps = np.where(np.diff(ys) > 1.5*np.median(np.diff(ys)))[0]
    groups = np.split(ys, gaps+1)
    for g in groups: print('col %4d group: %2d pads, first %.2f mm, last %.2f mm below morpho row 1 (/2.54: %.3f, %.3f)' % (c, len(g), (g[0]-y0)/s, (g[-1]-y0)/s, (g[0]-y0)/s/2.54, (g[-1]-y0)/s/2.54))
