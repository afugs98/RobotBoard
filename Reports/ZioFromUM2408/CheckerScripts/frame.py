import numpy as np
from PIL import Image
from scipy import ndimage
a = np.array(Image.open('fig5-000.png').convert('L')).astype(float)
x0, sx, y0, sy = 237.14, 15.8537, 601.95, 15.8988   # from analyze.py
tomm = lambda x, y: ((x - x0) / sx, (y - y0) / sy)
topx = lambda mm: x0 + mm * sx
topy = lambda mm: y0 + mm * sy
P = np.load('pads_mm.npy'); X, Y, F = P.T

print('-- square pads (fill>0.9) anywhere:')
for i in np.where(F > 0.9)[0]:
    print('   (%.3f, %.3f) fill %.2f' % (X[i], Y[i], F[i]))
print('-- pads on morpho columns above row 1:')
for c in (0, 2.54, 60.96, 63.5):
    m = (abs(X - c) < 0.5) & (Y < -1)
    print('   col %.2f: y %s' % (c, np.round(np.sort(Y[m]), 3)))
print('-- morpho row 1 fills:', [(c, round(float(F[(abs(X-c)<.5)&(abs(Y)<.5)][0]),2)) for c in (0,2.54,60.96,63.5)])

# missing CN10 row 9 (y 48.26): check pixels
LEVEL = (103 + 254) / 2
def edges(profile, c):
    i = c
    while profile[i] < LEVEL: i -= 1
    l = i + (LEVEL - profile[i]) / (profile[i+1] - profile[i])
    i = c
    while profile[i] < LEVEL: i += 1
    r = (i-1) + (LEVEL - profile[i-1]) / (profile[i] - profile[i-1])
    return l, r
print('-- CN10 row 9 check (expected y 48.26):')
for xc in (53.34, 55.88):
    px, py = int(round(topx(xc))), int(round(topy(48.26)))
    print('   pixel at expected center:', a[py, px])
    xs = [(sum(edges(a[py + d, :], px)) / 2) for d in (-9, -7, 7, 9)]
    # vertical edges along a column offset from the center (line is horizontal)
    ys = [(sum(edges(a[:, px + d], py)) / 2) for d in (-9, -7, 7, 9)]
    print('   x meas %.3f mm, y meas %.3f mm (vertical scans cross the dim line, may bias)' % (tomm(np.mean(xs), 0)[0], tomm(0, np.mean(ys))[1]))
    print('   row of pixels near center: ', a[py-3:py+4, px].astype(int))

# mounting holes: big round dark blobs
mask = a < 150
lab, n = ndimage.label(mask)
print('-- holes:')
for k, sl in enumerate(ndimage.find_objects(lab)):
    h = sl[0].stop - sl[0].start; w = sl[1].stop - sl[1].start
    if 40 <= w <= 70 and 40 <= h <= 70:
        yc = (sl[0].start + sl[0].stop) // 2; xc = (sl[1].start + sl[1].stop) // 2
        xs = []; ys = []
        for d in (-12, -8, 8, 12):  # avoid dimension lines through the center
            l, r = edges(a[yc + d, :], xc); xs.append((l + r) / 2)
            t, b = edges(a[:, xc + d], yc); ys.append((t + b) / 2)
        xm, ym = tomm(np.median(xs), np.median(ys))
        print('   hole (%.3f, %.3f) mm  diam~%.2f mm  bbox %dx%d' % (xm, ym, w / sx, w, h))
