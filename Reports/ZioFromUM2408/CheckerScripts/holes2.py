import numpy as np
from PIL import Image
a = np.array(Image.open('fig5-000.png').convert('L')).astype(float)
x0, sx, y0, sy = 237.14, 15.8537, 601.95, 15.8988
LEVEL = (103 + 254) / 2
def edges(profile, c):
    i = c
    while profile[i] < LEVEL: i -= 1
    l = i + (LEVEL - profile[i]) / (profile[i+1] - profile[i])
    i = c
    while profile[i] < LEVEL: i += 1
    r = (i-1) + (LEVEL - profile[i-1]) / (profile[i] - profile[i-1])
    return l, r
for gx, gy in ((8.89, 72.39), (54.6, 72.4)):
    xc, yc = int(round(x0 + gx*sx)), int(round(y0 + gy*sy))
    # iterate twice to re-center
    for it in range(3):
        xs=[sum(edges(a[yc+d,:], xc))/2 for d in (-14,-10,10,14)]
        ys=[sum(edges(a[:,xc+d], yc))/2 for d in (-14,-10,10,14)]
        xc, yc = int(round(np.median(xs))), int(round(np.median(ys)))
    l, r = edges(a[yc+14,:], xc)
    print('bottom hole near (%.2f,%.2f): measured (%.3f, %.3f) mm; xs %s ys %s' % (gx, gy, (np.median(xs)-x0)/sx, (np.median(ys)-y0)/sy, np.round(xs,1), np.round(ys,1)))
