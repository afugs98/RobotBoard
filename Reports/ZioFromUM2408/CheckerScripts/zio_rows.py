import numpy as np
P = np.load('pads_mm.npy'); X, Y, F = P.T
claims = {  # name: (odd x, even x, first y, rows)
    'CN8': (7.62, 10.16, 10.16, 8),
    'CN9': (7.62, 10.16, 33.02, 15),
    'CN7': (53.34, 55.88, 1.016, 10),
    'CN10': (53.34, 55.88, 27.94, 17),
}
worst = 0
for name, (xo, xe, y1, n) in claims.items():
    print('==', name)
    found = 0; miss = []
    for side, xc in (('odd', xo), ('even', xe)):
        for r in range(n):
            yc = y1 + 2.54 * r
            m = (abs(X - xc) < 0.5) & (abs(Y - yc) < 0.8)
            if m.sum() != 1:
                miss.append((side, r + 1)); continue
            i = np.where(m)[0][0]; found += 1
            dx, dy = X[i] - xc, Y[i] - yc
            worst = max(worst, abs(dx), abs(dy))
            pin = 2 * r + (1 if side == 'odd' else 2)
            if r in (0, n - 1) or abs(dy) > 0.03 or abs(dx) > 0.03 or F[i] > 0.9:
                print('  pin %2d %-4s meas (%.3f, %.3f) claim (%.3f, %.3f) d=(%+.3f,%+.3f) fill %.2f%s'
                      % (pin, side, X[i], Y[i], xc, yc, dx, dy, F[i], ' SQUARE' if F[i] > 0.9 else ''))
    print('  found %d/%d; missing %s' % (found, 2 * n, miss))
    # extra pads near the column beyond claimed range?
    for xc in (xo, xe):
        m = (abs(X - xc) < 0.5)
        ys = Y[m]
        extra = [y for y in ys if not any(abs(y - (y1 + 2.54 * r)) < 0.8 for r in range(n))]
        print('  other pads in column x=%.2f: %s' % (xc, np.round(sorted(extra), 3)))
print('largest |d| over all found Zio pads: %.3f mm' % worst)
