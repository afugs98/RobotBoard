# Independent check: pad centers by subpixel edge midpoints (not blob centroid),
# scale from least-squares pitch fit over all morpho rows/cols (not two endpoints).
import sys, numpy as np
from PIL import Image
from scipy import ndimage

a = np.array(Image.open(sys.argv[1]).convert('L')).astype(float)
H, W = a.shape
LEVEL = (103 + 254) / 2.0  # pad fill ~103, paper ~254

mask = a < 150
lab, n = ndimage.label(mask)
objs = ndimage.find_objects(lab)

def crossings(profile, c):
    """subpixel positions where profile crosses LEVEL going outward from index c"""
    # left
    i = c
    while i > 0 and profile[i] < LEVEL: i -= 1
    l = i + (LEVEL - profile[i]) / (profile[i + 1] - profile[i])
    i = c
    while i < len(profile) - 1 and profile[i] < LEVEL: i += 1
    r = (i - 1) + (LEVEL - profile[i - 1]) / (profile[i] - profile[i - 1])
    return l, r

pads = []
for k, sl in enumerate(objs):
    h = sl[0].stop - sl[0].start; w = sl[1].stop - sl[1].start
    if not (20 <= h <= 40 and 20 <= w <= 40 and abs(h - w) <= 3):
        continue
    sub = lab[sl] == k + 1
    fill = sub.sum() / (h * w)
    if fill < 0.65:
        continue
    yc = (sl[0].start + sl[0].stop) // 2; xc = (sl[1].start + sl[1].stop) // 2
    # average over several scan lines near the center, edge midpoints
    xs = []; ys = []
    for d in (-4, -2, 0, 2, 4):
        l, r = crossings(a[yc + d, :], xc); xs.append((l + r) / 2)
        t, b = crossings(a[:, xc + d], yc); ys.append((t + b) / 2)
    pads.append((np.median(xs), np.median(ys), w, h, fill))
pads = np.array(pads)
np.save('pads.npy', pads)
print('pads found', len(pads))
