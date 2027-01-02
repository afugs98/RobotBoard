# nrst_chunks.py board chainfile [step=18] [pad=3]: reroute a chain chunk by chunk with findpath2 (F.Cu only)
import sys, math, subprocess, re, shutil
PY = "/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3"
D = "/private/tmp/claude-501/s/859286711241/scratchpad/rs/j0d3b"
B, CF = sys.argv[1], sys.argv[2]
kw = dict(a.split("=") for a in sys.argv[3:] if "=" in a)
STEP = float(kw.get("step", 18)); PAD = [float(v) for v in kw.get("pad", "3,6").split(",")]
NET = kw.get("net", "H7_NRST"); W = kw.get("w", "0.2")
pts = [tuple(map(float, q.split(","))) for q in open(CF).read().splitlines()[1].split()]
wp = [0]; acc = 0
for i in range(1, len(pts)):
    acc += math.hypot(pts[i][0]-pts[i-1][0], pts[i][1]-pts[i-1][1])
    if acc >= STEP or i == len(pts) - 1:
        wp.append(i); acc = 0
for a, c in zip(wp, wp[1:]):
    seg = pts[a:c+1]
    x0 = min(q[0] for q in seg); x1 = max(q[0] for q in seg); y0 = min(q[1] for q in seg); y1 = max(q[1] for q in seg)
    ok = False
    for pd in PAD:
        box = "%.2f,%.2f,%.2f,%.2f" % (x0-pd, y0-pd, x1+pd, y1+pd)
        r = subprocess.run([PY, D + "/findpath2.py", B, NET, W, box, "%.3f,%.3f,F" % seg[0], "%.3f,%.3f,F" % seg[-1], "1e9"],
                           capture_output=True, text=True).stdout
        m = [l for l in r.splitlines() if l.startswith("F.Cu ")]
        if m and "vias 0" in r:
            path = m[0].split()[1:]
            out = subprocess.run([PY, D + "/chain.py", B, NET, "F.Cu", "%.3f,%.3f" % seg[0], "%.3f,%.3f" % seg[-1],
                                  "--replace"] + path + ["--width=" + W], capture_output=True, text=True).stdout
            print("chunk %s -> %s (pad %.0f): %s | %s" % (seg[0], seg[-1], pd, [l for l in r.splitlines() if l.startswith("length")],
                                                  out.strip().splitlines()[-1] if out.strip() else "?"), flush=True)
            ok = True
            break
    if not ok:
        print("chunk %s -> %s: NO PATH (kept)" % (seg[0], seg[-1]), flush=True)
