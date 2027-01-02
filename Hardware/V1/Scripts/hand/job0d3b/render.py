import sys, json, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle
# render.py in.json out.png LAYER x0 y0 x1 y1 NET1,NET2,... (highlight)
d = json.load(open(sys.argv[1])); L = sys.argv[3]; x0, y0, x1, y1 = map(float, sys.argv[4:8])
hl = sys.argv[8].split(",") if len(sys.argv) > 8 else []
cols = ["red", "blue", "green", "magenta", "orange", "cyan", "purple", "brown"]
cm = {n: cols[i % len(cols)] for i, n in enumerate(hl)}
W_ = float(__import__("os").environ.get("W", "16")); fig, ax = plt.subplots(figsize=(W_, W_ * (y1 - y0) / (x1 - x0) + 0.5))
labels = {}
for it in d:
    if it[0] == "trk" and it[2] == L:
        n = it[1]; c = cm.get(n, "0.7"); ax.plot([it[3], it[5]], [it[4], it[6]], color=c, lw=it[7] * 72 * W_ / (x1 - x0), solid_capstyle="round", alpha=0.8, zorder=2 if n in cm else 1)
        if n not in labels: labels[n] = ((it[3] + it[5]) / 2, (it[4] + it[6]) / 2)
    elif it[0] == "via":
        n = it[1]; ax.add_patch(Circle((it[2], it[3]), it[4], color=cm.get(n, "0.45"), zorder=3))
        if n not in labels: labels[n] = (it[2], it[3])
    elif it[0] == "pad" and it[2] == L:
        n = it[1]; ax.add_patch(Polygon(it[4], closed=True, color=cm.get(n, "0.55"), alpha=0.7, zorder=2))
        cx_, cy_ = sum(q[0] for q in it[4]) / len(it[4]), sum(q[1] for q in it[4]) / len(it[4])
        if x0 <= cx_ <= x1 and y0 <= cy_ <= y1: ax.text(cx_, cy_, it[3], fontsize=5, zorder=5, clip_on=True)
        if n not in labels: labels[n] = (it[4][0][0], it[4][0][1])
for n, (x, y) in labels.items():
    if x0 <= x <= x1 and y0 <= y <= y1: ax.text(x, y, n, fontsize=6 if n in cm else 4, color="k", zorder=6)
ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.set_aspect("equal"); ax.grid(True, lw=0.2)
ax.set_xticks([x0 + i for i in range(int(x1 - x0) + 1)]); ax.set_yticks([y0 + i for i in range(int(y1 - y0) + 1)])
ax.tick_params(labelsize=5)
plt.savefig(sys.argv[2], dpi=110, bbox_inches="tight"); print("ok")
