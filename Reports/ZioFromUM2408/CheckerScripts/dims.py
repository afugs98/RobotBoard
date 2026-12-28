import numpy as np
from PIL import Image
a = np.array(Image.open('fig5-000.png').convert('L')).astype(float)
x0, sx, y0, sy = 237.14, 15.8537, 601.95, 15.8988
D = 255 - a
H, W = a.shape
def lines_x(yr, thr=60):
    prof = D[yr[0]:yr[1], :].mean(axis=0)
    out=[]; i=0
    while i < W:
        if prof[i] > thr:
            j=i
            while j < W and prof[j] > thr: j+=1
            idx=np.arange(i,j); w=prof[i:j]; out.append(((w*idx).sum()/w.sum()-x0)/sx); i=j
        else: i+=1
    return np.round(out,3)
def lines_y(xr, thr=60):
    prof = D[:, xr[0]:xr[1]].mean(axis=1)
    out=[]; i=0
    while i < H:
        if prof[i] > thr:
            j=i
            while j < H and prof[j] > thr: j+=1
            idx=np.arange(i,j); w=prof[i:j]; out.append(((w*idx).sum()/w.sum()-y0)/sy); i=j
        else: i+=1
    return np.round(out,3)
# vertical extension lines below the board: between y 104 and 108 mm
for ymm in (103.5, 105, 107, 109, 111):
    yp=int(y0+ymm*sy); print('vertical lines crossing y=%.1f mm:' % ymm, lines_x((yp-3, yp+3)))
# vertical extension lines above the board top (y -33..-36 mm)
for ymm in (-33, -34.5, -36):
    yp=int(y0+ymm*sy); print('vertical lines crossing y=%.1f mm:' % ymm, lines_x((yp-3, yp+3)))
# horizontal extension lines left of the board: x between -6 and -4 mm
for xmm in (-4.5, -6, -8, -12):
    xp=int(x0+xmm*sx); print('horizontal lines crossing x=%.1f mm:' % xmm, lines_y((xp-3, xp+3)))
# horizontal lines right of the board: x 68..72
for xmm in (68, 70, 74):
    xp=int(x0+xmm*sx); print('horizontal lines crossing x=%.1f mm:' % xmm, lines_y((xp-3, xp+3)))
