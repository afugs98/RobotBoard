import sys, numpy as np
r = np.load(sys.argv[1]); x, y, w, h, fill = r.T
cx0 = np.median(x[abs(x-237) < 6]); cx1 = np.median(x[abs(x-1245) < 6])
sx = (cx1 - cx0) / 63.50
ys = np.sort(y[abs(x-276) < 6]); y0 = ys[0]; sy = (ys[-1] - ys[0]) / 88.9
print('scale x %.3f px/mm, y %.3f px/mm (ratio %.4f)' % (sx, sy, sy/sx))
X = (x - cx0) / sx; Y = (y - y0) / sy
for name, c in [('L outer', 0), ('L inner', 2.54), ('Zio left a', 7.62), ('Zio left b', 10.16), ('Zio right a', 53.34), ('Zio right b', 55.88)]:
    m = abs(X - c) < 0.4
    Yc = np.sort(Y[m]); 
    print('%-12s x=%.3f (meas mean %.3f)' % (name, c, X[m].mean()))
    for yy in Yc:
        i = np.where(m & (abs(Y - yy) < 1e-9))[0][0]
        print('   y %7.3f  /2.54 %7.3f  fill %.2f %s' % (yy, yy/2.54, fill[i], 'SQUARE' if fill[i] > 0.9 else '')) if c > 5 else None
