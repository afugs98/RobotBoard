import numpy as np
p = np.load('pads.npy'); X, Y, Wd, Ht, F = p.T

def col(xc, tol=8):
    m = abs(X - xc) < tol
    return m

# --- morpho columns: assign row index, fit y = y0 + k*py (least squares, all 4 columns jointly)
mcols = {0.0: 237, 2.54: 276, 60.96: 1203, 63.50: 1245}
rows_k, rows_y, xs_px, xs_mm = [], [], [], []
py_guess = 40.4
for mm, c in mcols.items():
    m = col(c)
    ys = np.sort(Y[m])
    # morpho row 1 = first pad below the extra 2-pin header; find the 36-run
    xs_px += list(X[m]); xs_mm += [mm] * m.sum()
    cand = ys
    print('morpho col %5.2f: %d pads, x px mean %.2f sd %.2f' % (mm, m.sum(), X[m].mean(), X[m].std()))
    rows_y.append(cand)
# reference y0 = the row-1 of morpho: identify by large gap after the 2-pin header
allk, ally = [], []
for ys in rows_y:
    d = np.diff(ys)
    big = np.where(d > 100)[0]
    start = big[-1] + 1 if len(big) else 0
    body = ys[start:]
    ally.append(body)
y0g = np.median([b[0] for b in ally])
for b in ally:
    k = np.round((b - y0g) / py_guess)
    allk += list(k); rows_y_ = None
    allk_y = None
K = np.concatenate([np.round((b - y0g) / py_guess) for b in ally])
Yb = np.concatenate(ally)
A = np.vstack([np.ones_like(K), K]).T
(y0, py), res, *_ = np.linalg.lstsq(A, Yb, rcond=None)
r = Yb - (y0 + py * K)
print('morpho rows: n=%d, k range %d..%d, y0=%.2f px, pitch=%.4f px -> sy=%.4f px/mm, resid rms %.3f px max %.3f px'
      % (len(K), K.min(), K.max(), y0, py, py / 2.54, r.std(), abs(r).max()))
sy = py / 2.54
# x scale: fit x_px = x0 + sx*mm
A = np.vstack([np.ones(len(xs_mm)), xs_mm]).T
(x0, sx), *_ = np.linalg.lstsq(A, np.array(xs_px), rcond=None)
rx = np.array(xs_px) - (x0 + sx * np.array(xs_mm))
print('morpho cols: x0=%.2f px, sx=%.4f px/mm, resid rms %.3f max %.3f px' % (x0, sx, rx.std(), abs(rx).max()))
print('sx/sy = %.5f  (%.3f %%)' % (sx / sy, (sx / sy - 1) * 100))
print('single-scale alt: if sy used for x, 63.50 mm span -> %.3f mm' % (63.5 * sx / sy))

def tomm(x, y): return (x - x0) / sx, (y - y0) / sy

# all pads in mm
Xm, Ym = tomm(X, Y)
np.save('pads_mm.npy', np.vstack([Xm, Ym, F]).T)
print()
print('Column x positions (mm) of all non-morpho clusters with >=3 pads:')
used = np.zeros(len(X), bool)
for mm, c in mcols.items(): used |= col(c)
order = np.argsort(Xm)
clusters = []
for i in order:
    if used[i]: continue
    for cl in clusters:
        if abs(np.mean(Xm[cl]) - Xm[i]) < 0.5: cl.append(i); break
    else: clusters.append([i])
for cl in clusters:
    if len(cl) >= 3:
        print('  x = %.3f mm (/2.54 = %.4f), n=%d, sd %.3f' % (Xm[cl].mean(), Xm[cl].mean() / 2.54, len(cl), Xm[cl].std()))
