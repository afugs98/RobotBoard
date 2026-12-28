import numpy as np
from PIL import Image
a = np.array(Image.open('fig5-000.png').convert('L')).astype(float)
x0, sx, y0, sy = 237.14, 15.8537, 601.95, 15.8988
tomm = lambda x, y: ((x - x0) / sx, (y - y0) / sy)
D = 255 - a
# board left/right edges: average darkness over a y band free of features, near x=-3.25 / 66.75 mm
yb = slice(int(y0 + 30 * sy), int(y0 + 40 * sy))
prof = D[yb, :].mean(axis=0)
def peak(prof, c, hw=25):
    lo, hi = c - hw, c + hw
    seg = prof[lo:hi]; i = np.argmax(seg)
    w = seg[max(i-3,0):i+4]; idx = np.arange(max(i-3,0), i+4)[:len(w)]
    return lo + (w * idx).sum() / w.sum(), seg[i]
for mm in (-3.25, 66.75):
    c = int(round(x0 + mm * sx)); p, h = peak(prof, c)
    print('vertical line near x=%.2f mm: at %.3f mm (strength %.0f)' % (mm, tomm(p, 0)[0], h))
xl = peak(prof, int(round(x0 - 3.25 * sx)))[0]; xr = peak(prof, int(round(x0 + 66.75 * sx)))[0]
print('board width = %.3f mm with sx; would be %.3f mm with sy' % ((xr - xl) / sx, (xr - xl) / sy))
# top/bottom edges: average over an x band
xb = slice(int(x0 + 20 * sx), int(x0 + 28 * sx))
profy = D[:, xb].mean(axis=1)
for mm in (-31.74, 101.6):
    c = int(round(y0 + mm * sy)); p, h = peak(profy, c, 30)
    print('horizontal line near y=%.2f mm: at %.3f mm (strength %.0f)' % (mm, tomm(0, p)[1], h))
yt = peak(profy, int(round(y0 - 31.74 * sy)), 30)[0]; ybm = peak(profy, int(round(y0 + 101.6 * sy)), 30)[0]
print('board height = %.3f mm with sy; would be %.3f with sx' % ((ybm - yt) / sy, (ybm - yt) / sx))
