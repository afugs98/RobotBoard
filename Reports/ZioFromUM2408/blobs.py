import sys, numpy as np
from PIL import Image
from scipy import ndimage
im = np.array(Image.open(sys.argv[1]).convert('L')).astype(float)
dark = im < 110
lab, n = ndimage.label(dark)
objs = ndimage.find_objects(lab)
res = []
for i, sl in enumerate(objs):
    h = sl[0].stop - sl[0].start; w = sl[1].stop - sl[1].start
    area = (lab[sl] == i + 1).sum()
    if 18 <= h <= 40 and 18 <= w <= 40 and abs(h - w) <= 4 and area > 0.6 * h * w * 0.785:
        cy, cx = ndimage.center_of_mass(dark[sl] & (lab[sl] == i + 1))
        res.append((sl[1].start + cx, sl[0].start + cy, w, h, area / (w * h)))
print(im.shape, len(res))
np.save(sys.argv[2], np.array(res))
xs = np.array([r[0] for r in res]); 
for x in sorted(set(np.round(xs / 3) * 3)): 
    k = (abs(xs - x) < 2.5).sum()
    if k > 3: print('col x~%.0f count %d' % (x, k))
