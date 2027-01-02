import sys, json, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle
d = json.load(open(sys.argv[1])); x0, y0, x1, y1 = map(float, sys.argv[3:7])
fig, ax = plt.subplots(figsize=(8, 8 * (y1 - y0) / (x1 - x0)))
cols = {"3V3": "#4a7fff", "GND": "#bbbbbb", "3V3_PERIPH": "#ff9a4a"}
for pl in d["polys"]:
    ax.add_patch(Polygon(pl["pts"], closed=True, fc=cols.get(pl["net"], "#88dd88"), ec="k", lw=0.3, alpha=0.8))
    for h in pl["holes"]: ax.add_patch(Polygon(h, closed=True, fc="white", ec="k", lw=0.3))
for x, y, r, n in d["vias"]:
    ax.add_patch(Circle((x, y), r, fc="none", ec="red" if n == "3V3" else "k", lw=0.8)); ax.text(x, y, n, fontsize=5, ha="center")
ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.set_aspect("equal"); plt.savefig(sys.argv[2], dpi=110, bbox_inches="tight")
