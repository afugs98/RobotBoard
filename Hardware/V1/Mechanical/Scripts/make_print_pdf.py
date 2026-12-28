#!/usr/bin/env python3
"""The 1:1 print of the main board, tiled on US Letter. Plain python3 with matplotlib (no KiCad needed):

    python3 make_print_pdf.py <mech.json from extract_board.py> <out.pdf> [--commit 847a123]

How the scale is kept exact: every page is a Letter-size figure (8.5 x 11 in) with one full-page axes in paper mm
and one viewport axes whose size in mm equals its data range in mm, so 1 board mm = 1 paper mm. No "tight" bounding
box, no autoscale, aspect "auto" (the figure itself fixes it). check_print_pdf.py measures the result.

Page 1 is the cover (instructions, the Nucleo check, a NOT-to-scale overview). Then one page per tile, named by
row letter (A = top) and column number (1 = left). Every tile has: its viewport, 5 mm of overlap past each cut line,
dashed cut lines with alignment targets, corner crop marks, a 100 mm scale bar in x and in y, its ID and a map.
"""
import json
import math
import sys

import matplotlib
matplotlib.use("pdf")
import matplotlib.pyplot as plt                                          # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages                    # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Rectangle   # noqa: E402

matplotlib.rcParams.update({"pdf.fonttype": 42, "font.family": "DejaVu Sans", "font.size": 6,
                            "lines.solid_capstyle": "butt", "path.simplify": False})

IN = 25.4
MARGIN = 10.0          # mm, the printer's no-print border
LEFT_STRIP = 10.0      # mm, the y scale bar
BOTTOM_STRIP = 24.0    # mm, the x scale bar, tile ID, map, legend
OV = 10.0              # mm of overlap between neighbors (5 mm each side of the cut line)
PAD = 22.0             # mm of drawing around the board, for cable arrows and labels
BAR_COLOR = (0.0, 0.0, 0.55)      # the scale bars' fill: check_print_pdf.py looks for exactly this color
ZIO_COLOR = (0.0, 0.0, 0.0)
PIN1_COLOR = (0.85, 0.0, 0.0)
SPACER_OD = 4.0        # mm: the round M2.5 spacer the report now recommends (ASSUMED until measured)
STACK = 8.5            # mm: Nucleo underside above our board (EST: the 8.5 mm socket body)
NUC_PCB = 1.6
RJ45_H = 13.5          # mm above the Nucleo's top (EST)

KIND = {  # color, label
    "horiz": ((0.85, 0.4, 0.0), "connector, cable leaves sideways (arrow)"),
    "vert": ((0.0, 0.5, 0.15), "connector or header, plug comes from above"),
    "fuse": ((0.5, 0.1, 0.6), "fuse holder, fuse lifts out upward"),
    "tall": ((0.35, 0.25, 0.15), "tall part, no cable"),
    "zio": ((0.1, 0.3, 0.75), "Zio socket body (pad rows +-1.27 mm, ASSUMED)"),
}
NUC_COLOR = (0.1, 0.3, 0.75)
ARROW_COLOR = (0.85, 0.0, 0.0)


def kind(pt):
    if pt["zio"]:
        return "zio"
    if "Fuseholder" in pt["fp"]:
        return "fuse"
    c = pt["cable"]
    if "horizontal" in c:
        return "horiz"
    if c.startswith("up"):
        return "vert"
    return "tall"


def hlabel(pt):
    h = pt["height"]
    if h is None:
        return "h ?"
    est = pt["height_src"].startswith("EST")
    return "h %s%s" % (("%.1f" % h).rstrip("0").rstrip("."), " EST" if est else "")


def layout(ext_w, ext_h):
    """Pick portrait or landscape, whichever needs fewer tiles (portrait on a tie)."""
    best = None
    for orient, (pw, ph) in (("portrait", (8.5 * IN, 11 * IN)), ("landscape", (11 * IN, 8.5 * IN))):
        vw = pw - 2 * MARGIN - LEFT_STRIP
        vh = ph - 2 * MARGIN - BOTTOM_STRIP
        cw, ch = vw - OV, vh - OV
        nc, nr = math.ceil(ext_w / cw), math.ceil(ext_h / ch)
        cand = (nc * nr, 0 if orient == "portrait" else 1, dict(orient=orient, pw=pw, ph=ph, vw=vw, vh=vh, cw=cw,
                                                                ch=ch, nc=nc, nr=nr))
        if best is None or cand[:2] < best[:2]:
            best = cand
    return best[2]


def tile_name(r, c):
    return "%s%d" % (chr(ord("A") + r), c + 1)


# --------------------------------------------------------------------------- drawing the board (board mm)
PT = 25.4 / 72                     # mm per point


def text_rect(txt, fs, x, y, ha, va, pad=0.35):
    """Estimated extent of a text in mm (DejaVu Sans averages ~0.56 em per character)."""
    lines = txt.split("\n")
    w = max(len(s_) for s_ in lines) * fs * 0.56 * PT
    h = len(lines) * fs * 1.2 * PT
    x0 = x - (w if ha == "right" else w / 2 if ha == "center" else 0)
    y0 = y - (h if va == "top" else h / 2 if va == "center" else 0)
    return (x0 - pad, y0 - pad, x0 + w + pad, y0 + h + pad)


def _ov(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0]); h = min(a[3], b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0.0


class Labeler:
    """Greedy label placement: the first candidate spot that overlaps nothing, else the least overlap."""

    def __init__(self, ax):
        self.ax, self.obs = ax, []

    def block(self, rect, owner=None):
        self.obs.append((rect, owner))

    def place(self, txt, cands, fs, owner=None, required=True, **kw):
        best = None
        for x, y, ha, va in cands:
            r = text_rect(txt, fs, x, y, ha, va)
            cost = sum(_ov(r, o) for o, ow in self.obs if ow is None or ow != owner)
            if best is None or cost < best[0]:
                best = (cost, x, y, ha, va, r)
            if cost == 0:
                break
        if best[0] > 0 and not required:
            return None
        _, x, y, ha, va, r = best
        self.ax.text(x, y, txt, ha=ha, va=va, fontsize=fs, clip_on=True, linespacing=1.05, zorder=9,
                     bbox=dict(boxstyle="square,pad=0.1", fc=(1, 1, 1, 0.8), ec="none"), **kw)
        self.block(r)
        return r


def around(x0, y0, x1, y1, g=0.8, steps=(0, 3, 7)):
    """Candidate spots round a box: right, left, above, below, then further out."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    out = []
    for s in steps:
        out += [(x1 + g + s, cy, "left", "center"), (x0 - g - s, cy, "right", "center"),
                (cx, y1 + g + s, "center", "bottom"), (cx, y0 - g - s, "center", "top"),
                (x1 + g + s, y1 + g, "left", "bottom"), (x0 - g - s, y1 + g, "right", "bottom"),
                (x1 + g + s, y0 - g, "left", "top"), (x0 - g - s, y0 - g, "right", "top")]
    return out


def draw_board(ax, d, fine=True):
    W, H = d["width"], d["height"]
    clip = dict(clip_on=True)
    lab = Labeler(ax)
    if fine:                                           # 10 mm grid, 50 mm stronger, inside the board only
        for x in range(0, int(W) + 1, 10):
            ax.plot([x, x], [0, H], color=(0.82, 0.82, 0.82) if x % 50 else (0.6, 0.6, 0.6), lw=0.25, zorder=1)
        for y in range(0, int(H) + 1, 10):
            ax.plot([0, W], [y, y], color=(0.82, 0.82, 0.82) if y % 50 else (0.6, 0.6, 0.6), lw=0.25, zorder=1)
    for pl in d["outline"]:
        xs, ys = zip(*pl)
        ax.plot(xs, ys, color="black", lw=0.6 if fine else 0.5, zorder=6)

    # --- shapes first, and every shape is an obstacle for the labels
    parts = [pt for pt in d["parts"] if kind(pt) != "zio"]
    arrows = []
    for pt in parts:
        k = kind(pt)
        col = KIND[k][0]
        poly = pt["courtyard"]
        ax.add_patch(Polygon(poly, closed=True, fill=True, facecolor=col + (0.10,), edgecolor=col,
                             lw=0.5 if fine else 0.3, zorder=4))
        xs = [q[0] for q in poly]; ys = [q[1] for q in poly]
        pt["_box"] = (min(xs), min(ys), max(xs), max(ys))
        lab.block(pt["_box"], pt["ref"])
        if k == "horiz":
            x0, y0, x1, y1 = pt["_box"]
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            side = pt["cable"].split("through the ")[1].split(" edge")[0]
            ex, ey, dx, dy = {"left": (x0, cy, -1, 0), "right": (x1, cy, 1, 0), "top": (cx, y1, 0, 1),
                              "bottom": (cx, y0, 0, -1)}[side]
            L = 13.0
            arrows.append(((ex, ey), (ex + dx * L, ey + dy * L)))
    for h in d["holes"]:
        r = h["drill"] / 2
        ax.add_patch(Circle((h["x"], h["y"]), r, fill=False, ec="black", lw=0.35, zorder=7))
        ax.plot([h["x"] - r - 1, h["x"] + r + 1], [h["y"], h["y"]], color="black", lw=0.2, zorder=7)
        ax.plot([h["x"], h["x"]], [h["y"] - r - 1, h["y"] + r + 1], color="black", lw=0.2, zorder=7)
        if h["ref"] == "H1503":
            ax.add_patch(Circle((h["x"], h["y"]), SPACER_OD / 2, fill=False, ec=NUC_COLOR, lw=0.35, ls=(0, (2, 1)),
                                zorder=7))
        rr = max(r + 1, SPACER_OD / 2) + 0.3
        lab.block((h["x"] - rr, h["y"] - rr, h["x"] + rr, h["y"] + rr))
    nuc_labels = draw_nucleo_shapes(ax, d, fine, lab, arrows)
    for (sx, sy), (ex, ey) in arrows:
        style = "-|>,head_length=2.4,head_width=1.2"
        ax.add_patch(FancyArrowPatch((sx, sy), (ex, ey), arrowstyle=style, mutation_scale=1, color=ARROW_COLOR,
                                     lw=0.9, zorder=8, clip_on=True))
        lab.block((min(sx, ex) - 1.4, min(sy, ey) - 1.4, max(sx, ex) + 1.4, max(sy, ey) + 1.4))
    if not fine:
        return

    # --- fixed texts
    fixed = [("LEFT EDGE", -8.5, H * 0.4, "right", "center", 90), ("RIGHT EDGE", W + 8.5, H / 2, "left", "center", 90)]
    for fx in (0.25, 0.75):
        fixed += [("MAIN BOARD TOP EDGE", W * fx, H + 17.0, "center", "bottom", 0),
                  ("MAIN BOARD BOTTOM EDGE", W * fx, -17.0, "center", "top", 0)]
    for txt, x, y, ha, va, rot in fixed:
        ax.text(x, y, txt, ha=ha, va=va, rotation=rot, fontsize=6, weight="bold", zorder=9, **clip)
    # --- the Nucleo's labels (they matter most), then parts, then holes, then the grid numbers
    for args, kw in nuc_labels:
        lab.place(*args, **kw)
    for pt in sorted(parts, key=lambda q: (q["_box"][2] - q["_box"][0]) * (q["_box"][3] - q["_box"][1])):
        k = kind(pt)
        col = KIND[k][0]
        x0, y0, x1, y1 = pt["_box"]
        txt = "%s%s\n%s" % (pt["ref"], " DNP" if pt["dnp"] else "", hlabel(pt))
        if k == "vert":
            txt += "\nplug from above"
        elif k == "fuse":
            txt += "\nfuse lifts out up"
        fs = 4.6
        r_ = text_rect(txt, fs, 0, 0, "center", "center", pad=0)
        cands = []
        if r_[2] - r_[0] <= x1 - x0 - 0.4 and r_[3] - r_[1] <= y1 - y0 - 0.4:
            cands.append(((x0 + x1) / 2, (y0 + y1) / 2, "center", "center"))
        lab.place(txt, cands + around(x0, y0, x1, y1), fs, owner=pt["ref"], color=col)
    for i, h in enumerate(d["holes"]):
        if h["ref"] == "H1503":
            txt = "M2.5 standoff: hole %.1f,\n%.1f spacer (dashed)\n(%.2f, %.2f)" % (h["drill"], SPACER_OD, h["x"], h["y"])
        else:
            txt = "%s: hole %.1f (M3)\n(%.1f, %.1f)" % (h["ref"], h["drill"], h["x"], h["y"])
        g = SPACER_OD / 2 + 0.6
        cands = []
        for s in (0, 3, 6, 10):
            cands += [(h["x"] + g + s, h["y"] + g, "left", "bottom"), (h["x"] - g - s, h["y"] + g, "right", "bottom"),
                      (h["x"] + g + s, h["y"] - g, "left", "top"), (h["x"] - g - s, h["y"] - g, "right", "top"),
                      (h["x"] + g + s, h["y"], "left", "center"), (h["x"] - g - s, h["y"], "right", "center")]
        lab.place(txt, cands, 4.3, owner="hole%d" % i, color="black" if h["ref"] != "H1503" else NUC_COLOR)
    grey = (0.4, 0.4, 0.4)
    for x in range(0, int(W) + 1, 50):
        lab.place("x %d" % x, [(x, -1.0, "center", "top"), (x, H + 1.0, "center", "bottom")], 4.5, required=False,
                  color=grey)
    for y in range(0, int(H) + 1, 50):
        lab.place("y %d" % y, [(-1.0, y, "right", "center"), (W + 1.0, y, "left", "center")], 4.5, required=False,
                  color=grey)
    lab.place("origin (0, 0)", [(0.8, -1.0, "left", "top"), (-1.0, -1.0, "right", "top")], 4.2, required=False,
              color=grey)


def draw_nucleo_shapes(ax, d, fine, lab, arrows):
    """Draw the Nucleo, its sockets and pins; return its labels for the labeler (placed first)."""
    n = d["nucleo"]
    out = []
    if not n:
        return out
    x0, y0, x1, y1 = n["outline"]
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec=NUC_COLOR, lw=0.9 if fine else 0.5,
                           ls=(0, (6, 2)), zorder=5))
    socks = {}
    for q in d["zio"]:
        socks.setdefault((q["cn"], q["ref"]), []).append(q)
    mid = (x0 + x1) / 2
    for (cn, ref), qs in sorted(socks.items()):
        xs = [q["x"] for q in qs]; ys = [q["y"] for q in qs]
        bx0, bx1, by0, by1 = min(xs) - 1.27, max(xs) + 1.27, min(ys) - 1.27, max(ys) + 1.27
        ax.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0, fc=KIND["zio"][0] + (0.10,), ec=KIND["zio"][0],
                               lw=0.4, zorder=4))
        lab.block((bx0, by0, bx1, by1))
        if not fine:
            continue
        for q in qs:
            if q["pin"] == 1:
                ax.add_patch(Rectangle((q["x"] - 0.6, q["y"] - 0.6), 1.2, 1.2, color=PIN1_COLOR, lw=0, zorder=8))
            else:
                ax.add_patch(Circle((q["x"], q["y"]), 0.45, color=ZIO_COLOR, lw=0, zorder=8))
        p1 = [q for q in qs if q["pin"] == 1][0]
        last = max(qs, key=lambda q: q["pin"])
        inner_left = bx0 > mid                       # right column: its inner side is to the left
        ins = (bx0 - 0.8, "right") if inner_left else (bx1 + 0.8, "left")
        outs = (bx1 + 0.8, "left") if inner_left else (bx0 - 0.8, "right")
        out.append((("%s pin 1" % cn, [(ins[0], p1["y"], ins[1], "center"), (outs[0], p1["y"], outs[1], "center"),
                                       ((bx0 + bx1) / 2, by0 - 0.8, "center", "top")], 5.0),
                    dict(color=PIN1_COLOR, weight="bold")))
        out.append((("%s pin %d" % (cn, last["pin"]), [(ins[0], last["y"], ins[1], "center"),
                                                       (outs[0], last["y"], outs[1], "center"),
                                                       ((bx0 + bx1) / 2, by1 + 0.8, "center", "bottom")], 4.5), {}))
        cands = [(ins[0], by0 + f * (by1 - by0), ins[1], "center") for f in (0.7, 0.55, 0.4, 0.85, 0.25)]
        cands += [(outs[0], by0 + f * (by1 - by0), outs[1], "center") for f in (0.7, 0.5, 0.3)]
        out.append((("%s (%s)\nsocket h 8.5" % (cn, ref), cands, 5.0), dict(color=KIND["zio"][0], weight="bold")))
    for name, f in n["features"].items():
        bx0, by0, bx1, by1 = f["box"]
        ax.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0, fc=NUC_COLOR + (0.12,), ec=NUC_COLOR, lw=0.6,
                               zorder=6))
        lab.block((bx0, by0, bx1, by1))
        dx, dy = f["dir"]
        sx, sy = (bx0 + bx1) / 2 + dx * (bx1 - bx0) / 2, (by0 + by1) / 2 + dy * (by1 - by0) / 2
        L = (sy + 14) if dy < 0 else (d["height"] - sy + 14) if dy > 0 else 14
        arrows.append(((sx, sy), (sx + dx * L, sy + dy * L)))
        top = STACK + NUC_PCB + (RJ45_H if name == "RJ45" else 3.0)
        txt = "%s, on the Nucleo:\ntop ~%.1f mm EST above\nthis board; cable goes\nthe way of the arrow" % (name, top)
        if not fine:
            continue
        out.append(((txt, around(bx0, by0, bx1, by1, steps=(0, 3)), 4.6), dict(color=NUC_COLOR)))
        if name.startswith("ST-LINK"):          # the plug corridor down to the board edge
            cx0, cx1 = (bx0 + bx1) / 2 - 8, (bx0 + bx1) / 2 + 8
            ax.add_patch(Rectangle((cx0, 0), cx1 - cx0, y0, fill=False, ec=ARROW_COLOR, lw=0.4, ls=(0, (2, 1.5)),
                                   zorder=5))
            out.append((("ST-LINK plug corridor,\n16 mm wide: keep clear",
                         [(cx1 + 0.8, y0 / 2, "left", "center"), (cx0 - 0.8, y0 / 2, "right", "center"),
                          (cx1 + 0.8, y0 - 2, "left", "top"), (cx0 - 0.8, y0 - 2, "right", "top")], 4.4),
                        dict(color=ARROW_COLOR)))
    if fine:
        txt = ("NUCLEO-H755ZI-Q outline (dashed), 70 x 133.34 mm, top view.\n"
               "Lay the Nucleo top-up, pins down on the dots.\n"
               "Underside %.1f mm above this board (EST: socket body)\n"
               "Nucleo PCB %.1f mm: its top at %.1f mm EST\n"
               "Tallest Nucleo part: RJ45, top ~%.1f mm EST" % (STACK, NUC_PCB, STACK + NUC_PCB, STACK + NUC_PCB + RJ45_H))
        cx = (x0 + x1) / 2
        out.insert(0, ((txt, [(cx, y0 + 6 + s, "center", "bottom") for s in (0, 4, 8, 12, 50, 60)], 4.8),
                       dict(color=NUC_COLOR)))
    return out


# --------------------------------------------------------------------------- page furniture (paper mm)
def scale_bar_x(ax, x, y, label=True):
    ax.add_patch(Rectangle((x, y), 100.0, 1.6, color=BAR_COLOR, lw=0, zorder=10))
    for i in range(11):
        t = 2.4 if i % 5 == 0 else 1.2
        ax.plot([x + 10 * i, x + 10 * i], [y + 1.6, y + 1.6 + t], color="black", lw=0.2, zorder=10)
    for i in (0, 5, 10):
        ax.text(x + 10 * i, y + 4.4, "%d" % (10 * i), ha="center", va="bottom", fontsize=4.5)
    if label:
        ax.text(x + 50, y - 0.6, "100 mm in x: measure end to end of the blue bar", ha="center", va="top",
                fontsize=5)


def scale_bar_y(ax, x, y, label=True):
    ax.add_patch(Rectangle((x, y), 1.6, 100.0, color=BAR_COLOR, lw=0, zorder=10))
    for i in range(11):
        t = 2.4 if i % 5 == 0 else 1.2
        ax.plot([x + 1.6, x + 1.6 + t], [y + 10 * i, y + 10 * i], color="black", lw=0.2, zorder=10)
    if label:
        ax.text(x - 0.6, y + 50, "100 mm in y: measure end to end of the blue bar", ha="right", va="center",
                fontsize=5, rotation=90)


def target(ax, x, y, r=3.0):
    ax.add_patch(Circle((x, y), r, fill=False, ec="black", lw=0.3, zorder=11))
    ax.add_patch(Circle((x, y), r / 2.5, fill=False, ec="black", lw=0.3, zorder=11))
    ax.plot([x - r - 1, x + r + 1], [y, y], color="black", lw=0.3, zorder=11)
    ax.plot([x, x], [y - r - 1, y + r + 1], color="black", lw=0.3, zorder=11)


def page_axes(fig, pw, ph):
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, pw); ax.set_ylim(0, ph); ax.set_aspect("auto"); ax.axis("off")
    return ax


def minimap(fig, pw, ph, rect, d, L, gx0, gy1, here=None):
    mx, my, mw, mh = rect
    ex0, ey0 = gx0, gy1 - L["nr"] * L["ch"]
    ew, eh = L["nc"] * L["cw"], L["nr"] * L["ch"]
    s = min(mw / ew, mh / eh)
    ax = fig.add_axes([mx / pw, my / ph, ew * s / pw, eh * s / ph])
    ax.set_xlim(ex0, ex0 + ew); ax.set_ylim(ey0, ey0 + eh); ax.axis("off")
    for pl in d["outline"]:
        xs, ys = zip(*pl)
        ax.plot(xs, ys, color="black", lw=0.4)
    n = d["nucleo"]
    if n:
        x0, y0, x1, y1 = n["outline"]
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec=NUC_COLOR, lw=0.3))
    for r in range(L["nr"]):
        for c in range(L["nc"]):
            cx0, cy1 = gx0 + c * L["cw"], gy1 - r * L["ch"]
            on = here == (r, c)
            ax.add_patch(Rectangle((cx0, cy1 - L["ch"]), L["cw"], L["ch"], fc=(1, 0.85, 0.3, 0.6) if on else "none",
                                   ec="black", lw=0.4))
            ax.text(cx0 + L["cw"] / 2, cy1 - L["ch"] / 2, tile_name(r, c), ha="center", va="center",
                    fontsize=7 if here is None else 5, weight="bold" if on else "normal")
    return ax


# --------------------------------------------------------------------------- pages
def tile_page(pdf, d, L, gx0, gy1, r, c, commit):
    pw, ph = L["pw"], L["ph"]
    fig = plt.figure(figsize=(pw / IN, ph / IN))
    pa = page_axes(fig, pw, ph)
    vx, vy = MARGIN + LEFT_STRIP, MARGIN + BOTTOM_STRIP
    vw, vh = L["vw"], L["vh"]
    cx0, cy1 = gx0 + c * L["cw"], gy1 - r * L["ch"]
    cx1, cy0 = cx0 + L["cw"], cy1 - L["ch"]
    bx0, by0 = cx0 - OV / 2, cy0 - OV / 2                       # board mm at the viewport's lower-left corner
    ax = fig.add_axes([vx / pw, vy / ph, vw / pw, vh / ph])
    ax.set_xlim(bx0, bx0 + vw); ax.set_ylim(by0, by0 + vh); ax.set_aspect("auto"); ax.axis("off")
    draw_board(ax, d)
    name = tile_name(r, c)

    # cut lines and targets: the tile right of / below a boundary is cut along it and laid over its neighbor
    nbrs = {"left": c > 0, "right": c < L["nc"] - 1, "top": r > 0, "bottom": r < L["nr"] - 1}
    for side, has in nbrs.items():
        if not has:
            continue
        cut_here = side in ("left", "top")
        other = tile_name(r + {"top": -1, "bottom": 1}.get(side, 0), c + {"left": -1, "right": 1}.get(side, 0))
        if side in ("left", "right"):
            x = cx0 if side == "left" else cx1
            ax.plot([x, x], [by0, by0 + vh], color="black", lw=0.5 if cut_here else 0.3,
                    ls=(0, (4, 2)) if cut_here else (0, (1, 1.5)), zorder=12)
            for f in (0.12, 0.5, 0.88):
                target(ax, x, cy0 + f * L["ch"])
            msg = ("CUT on this dashed line, then lay %s over %s" % (name, other) if cut_here
                   else "%s's cut edge goes on this line" % other)
            ax.text(x + (1.0 if cut_here else -1.0), cy0 + 0.30 * L["ch"], msg, rotation=90, ha="left" if cut_here else "right",
                    va="center", fontsize=5.5, weight="bold" if cut_here else "normal", zorder=12,
                    bbox=dict(boxstyle="square,pad=0.15", fc=(1, 1, 1, 0.85), ec="none"))
        else:
            y = cy1 if side == "top" else cy0
            ax.plot([by0 * 0 + bx0, bx0 + vw], [y, y], color="black", lw=0.5 if cut_here else 0.3,
                    ls=(0, (4, 2)) if cut_here else (0, (1, 1.5)), zorder=12)
            for f in (0.12, 0.5, 0.88):
                target(ax, cx0 + f * L["cw"], y)
            msg = ("CUT on this dashed line, then lay %s over %s" % (name, other) if cut_here
                   else "%s's cut edge goes on this line" % other)
            ax.text(cx0 + 0.30 * L["cw"], y + (-1.0 if cut_here else 1.0), msg, ha="center",
                    va="top" if cut_here else "bottom", fontsize=5.5, weight="bold" if cut_here else "normal",
                    zorder=12, bbox=dict(boxstyle="square,pad=0.15", fc=(1, 1, 1, 0.85), ec="none"))
    # corner crop marks at the cell corners (paper mm)
    px0, py0 = vx + OV / 2, vy + OV / 2
    px1, py1 = px0 + L["cw"], py0 + L["ch"]
    for x, sx in ((px0, -1), (px1, 1)):
        for y, sy in ((py0, -1), (py1, 1)):
            pa.plot([x + sx * 1.0, x + sx * 5.0], [y, y], color="black", lw=0.3, zorder=13)
            pa.plot([x, x], [y + sy * 1.0, y + sy * 5.0], color="black", lw=0.3, zorder=13)
    pa.add_patch(Rectangle((vx, vy), vw, vh, fill=False, ec=(0.7, 0.7, 0.7), lw=0.2))

    # scale bars, ID, map, legend
    scale_bar_y(pa, MARGIN + 6.0, vy + (vh - 100) / 2)
    scale_bar_x(pa, vx + 34.0, MARGIN + 11.0)
    pa.text(vx + 1.0, MARGIN + 12.5, name, fontsize=26, weight="bold", ha="left", va="center")
    pa.text(vx + 1.0, MARGIN + 4.0, "tile %d of %d" % (r * L["nc"] + c + 1, L["nr"] * L["nc"]), fontsize=6,
            ha="left", va="center")
    minimap(fig, pw, ph, (pw - MARGIN - 34.0, MARGIN + 1.0, 33.0, 21.0), d, L, gx0, gy1, here=(r, c))
    pa.text(vx + 34.0, MARGIN + 2.2,
            "Main board V1, 1:1 top view, board commit %s. Print at 100%% / Actual size. Board mm, origin lower-left.\n"
            "Red arrow = cable direction. Dots = Zio pins (red square = pin 1). Heights above this board; EST = estimate." % commit, fontsize=5, ha="left", va="center")
    pdf.savefig(fig)
    plt.close(fig)


def cover_page(pdf, d, L, gx0, gy1, commit, today):
    pw, ph = 8.5 * IN, 11 * IN
    fig = plt.figure(figsize=(pw / IN, ph / IN))
    pa = page_axes(fig, pw, ph)
    x = MARGIN + 4
    y = ph - MARGIN - 4
    pa.text(x, y, "Main board V1: 1:1 print (outline, holes, Nucleo, connectors)", fontsize=13, weight="bold",
            va="top")
    y -= 7
    pa.text(x, y, "Board commit %s, made %s. %.0f x %.0f mm board, %d tiles on US Letter %s (this page + %d)."
            % (commit, today, d["width"], d["height"], L["nr"] * L["nc"], L["orient"], L["nr"] * L["nc"]),
            fontsize=7.5, va="top")
    y -= 7
    pa.add_patch(Rectangle((x - 1, y - 9.5), pw - 2 * MARGIN - 6, 10, fc=(1, 0.93, 0.6), ec="black", lw=0.6))
    pa.text(pw / 2, y - 4.5, "Print at 100% / Actual size, NOT \"Fit to page\" or \"Shrink to fit\"",
            fontsize=11.5, weight="bold", ha="center", va="center")
    y -= 14

    blocks = [
        ("What this is", [
            "A true 1:1 top view of the main board, for laying the real Nucleo and parts on it.",
            "Shows: the board outline; every mounting hole with its diameter; the Nucleo outline and its heights;",
            "every Zio socket pin as a dot (pin 1 of each socket is a red square, labeled); the five Nucleo",
            "standoff holes with a 4.0 mm spacer circle; the ST-LINK USB and RJ45 with their cable directions;",
            "every connector and tall part (> 4.5 mm) as its outline, with its reference, height and cable arrow.",
            "Small parts are left out. Heights marked EST are estimates (no 3D model, or not yet measured).",
        ]),
        ("1. Check the scale first", [
            "Every page has two blue 100 mm bars, one across (x) and one up (y). Measure each end to end with",
            "calipers or a steel ruler. Both should read 100.0 mm (within about 0.5 mm). If either is off,",
            "the printer scaled the page: fix the print setting and print again. Printers often scale x and y",
            "differently, so check both.",
        ]),
        ("2. Tape the tiles", [
            "Lay the tiles out as in the map below (A = top row, 1 = left column).",
            "On each tile that has one, cut along the bold dashed CUT line (left or top edge); throw away the strip.",
            "Lay the cut edge on the neighbor's dotted line, so the half targets and the drawing lines meet.",
            "Tape it. Check: the board outline, the grid lines and the cut targets run straight across the joint.",
        ]),
    ]
    for title, lines in blocks:
        pa.text(x, y, title, fontsize=8.5, weight="bold", va="top")
        y -= 4.6
        for ln in lines:
            pa.text(x + 2, y, ln, fontsize=6.8, va="top")
            y -= 3.4
        y -= 2.5

    # the Nucleo check box
    bh = 50
    pa.add_patch(Rectangle((x - 1, y - bh), pw - 2 * MARGIN - 6, bh, fill=False, ec=NUC_COLOR, lw=1.0))
    yy = y - 3
    pa.text(x + 1, yy, "3. Check the Nucleo", fontsize=8.5, weight="bold", va="top", color=NUC_COLOR)
    yy -= 5
    for ln in [
        "a. Lay the NUCLEO-H755ZI-Q top-up, pins down, on the dots: its ST-LINK USB end toward the board's bottom edge.",
        "   Every pin of CN7, CN8, CN9 and CN10 should sit on a dot. Pin 1 of each (red square) is at the bottom end",
        "   of its odd column. A whole row off, or a 1 mm (40 mil) slip on CN7, shows at once.",
        "b. With calipers on the real Nucleo (the print can't give 0.05 mm):",
        "   - CN8 odd column to CN7 even column, pin center to pin center: 48.26 mm.",
        "   - CN7 last row (pins 19-20) to CN10 first row (pins 1-2): 4.06 mm.",
        "   - The last rows of CN9 and CN10 are level.",
        "c. Put a 4.0 mm round M2.5 spacer on the dashed circle by CN7's pin-1 end (board x 234.85, y 51.9). It must",
        "   clear CN7's socket body. A 4.5 mm spacer would touch it.",
        "d. Check the Nucleo's own holes line up with the five standoff holes, and measure the stack height you",
        "   get (socket + pins); the 8.5 mm here is an estimate.",
    ]:
        pa.text(x + 2, yy, ln, fontsize=6.6, va="top")
        yy -= 3.4
    pa.text(x + 2, yy - 0.5, "Socket positions measured from ST's manual, not ST's CAD files.", fontsize=7,
            weight="bold", va="top", color=PIN1_COLOR)
    y -= bh + 4

    # overview (NOT to scale) with the tile map, and the legend
    pa.text(x, y, "Tile map and overview (NOT to scale)", fontsize=8.5, weight="bold", va="top")
    ov_top = y - 5
    mw, mh = 105, 70
    minimap(fig, pw, ph, (x, ov_top - mh, mw, mh), d, L, gx0, gy1)
    lx = x + mw + 6
    ly = ov_top
    pa.text(lx, ly, "Legend", fontsize=8, weight="bold", va="top")
    ly -= 5
    items = [("line", "black", "board outline (300 x 160 mm), 10 mm grid"),
             ("hole", "black", "mounting hole, true diameter"),
             ("dash", NUC_COLOR, "Nucleo outline; dashed circle = 4.0 mm spacer"),
             ("dot", ZIO_COLOR, "Zio socket pin"),
             ("sq", PIN1_COLOR, "pin 1 of a Zio socket"),
             ("arrow", ARROW_COLOR, "cable direction")]
    items += [("box", KIND[k][0], KIND[k][1]) for k in ("horiz", "vert", "fuse", "tall", "zio")]
    for sym, col, txt in items:
        sx, sy = lx + 2, ly - 1.4
        if sym == "line":
            pa.plot([sx - 1.5, sx + 3], [sy, sy], color=col, lw=0.8)
        elif sym == "hole":
            pa.add_patch(Circle((sx + 0.7, sy), 1.2, fill=False, ec=col, lw=0.4))
        elif sym == "dash":
            pa.plot([sx - 1.5, sx + 3], [sy, sy], color=col, lw=0.9, ls=(0, (4, 1.5)))
        elif sym == "dot":
            pa.add_patch(Circle((sx + 0.7, sy), 0.45, color=col, lw=0))
        elif sym == "sq":
            pa.add_patch(Rectangle((sx + 0.1, sy - 0.6), 1.2, 1.2, color=col, lw=0))
        elif sym == "arrow":
            pa.add_patch(FancyArrowPatch((sx - 1.5, sy), (sx + 3.5, sy), arrowstyle="-|>,head_length=2,head_width=1",
                                         mutation_scale=1, color=col, lw=0.8))
        else:
            pa.add_patch(Rectangle((sx - 1.2, sy - 1.2), 4, 2.4, fc=col + (0.10,), ec=col, lw=0.5))
        pa.text(lx + 7, ly - 1.4, txt, fontsize=6.3, va="center")
        ly -= 4.2
    ly -= 1
    for ln in ["Heights are above the main board's top face.",
               "Nucleo stack (EST until measured): underside %.1f mm," % STACK,
               "top %.1f mm, RJ45 top ~%.1f mm." % (STACK + NUC_PCB, STACK + NUC_PCB + RJ45_H),
               "Board mm: origin at the lower-left corner."]:
        pa.text(lx, ly, ln, fontsize=6.3, va="top")
        ly -= 3.3

    # scale bars on the cover too
    scale_bar_x(pa, x + 20, MARGIN + 6.0)
    scale_bar_y(pa, pw - MARGIN - 6.0, MARGIN + 2.0)
    pdf.savefig(fig)
    plt.close(fig)


def main():
    argv = sys.argv[1:]
    commit = "unknown"
    if "--commit" in argv:
        i = argv.index("--commit")
        commit = argv[i + 1]
        del argv[i:i + 2]
    args = argv
    if len(args) != 2:
        sys.exit(__doc__)
    d = json.load(open(args[0]))
    import datetime
    today = datetime.date.today().isoformat()
    W, H = d["width"], d["height"]
    ext = (-PAD, -PAD, W + PAD, H + PAD)
    L = layout(ext[2] - ext[0], ext[3] - ext[1])
    gx0 = (ext[0] + ext[2]) / 2 - L["nc"] * L["cw"] / 2
    gy1 = (ext[1] + ext[3]) / 2 + L["nr"] * L["ch"] / 2
    with PdfPages(args[1], metadata={"Title": "Main board V1 1:1 print, commit %s" % commit,
                                     "Creator": "make_print_pdf.py"}) as pdf:
        cover_page(pdf, d, L, gx0, gy1, commit, today)
        for r in range(L["nr"]):
            for c in range(L["nc"]):
                tile_page(pdf, d, L, gx0, gy1, r, c, commit)
    print("make_print_pdf: %s, %d x %d tiles (%s), cell %.1f x %.1f mm -> %s"
          % (L["orient"], L["nc"], L["nr"], L["orient"], L["cw"], L["ch"], args[1]))


if __name__ == "__main__":
    main()
