#!/usr/bin/env python3
"""Measure the 1:1 print. Plain python3; uses pdfinfo and pdftocairo (poppler) if they are on the PATH.

    python3 check_print_pdf.py <MainBoardV1-1to1-Letter.pdf> [mech.json]

1. Page size of every page (pdfinfo): must be US Letter, 612 x 792 pt (215.9 x 279.4 mm), either way round.
2. Vector check: reads each page's drawing commands (all streams, inflated), follows the transform matrix, and
   measures every filled shape in the scale-bar color: one 100 x 1.6 mm bar in x and one 1.6 x 100 mm bar in y per page.
3. Vector check of the Zio dots (pin 1 squares and pin dots) on every tile (each tile holds all 100 dots, clipped to
   its viewport, so the check runs on every tile): the CN8 odd column to the
   CN7 even column (the outermost dot columns) must be 48.26 mm, the CN7 last row to the CN10 first row 4.064 mm, and
   with mech.json every dot spacing is checked against the board's own pad positions.
4. Raster check: renders each page at 600 dpi (pdftocairo) and measures the scale bars' pixels.
Exit 1 on any miss over 0.05 mm (vector) or 0.1 mm (raster).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zlib

PT = 25.4 / 72
BAR = (0.0, 0.0, 0.55)
PIN1 = (0.85, 0.0, 0.0)
BLACK = (0.0, 0.0, 0.0)


def pages_streams(data):
    """Each page's content stream(s), inflated, in page order (enough for matplotlib's simple PDFs)."""
    objs = {}
    for m in re.finditer(rb"(\d+) 0 obj(.*?)endobj", data, re.S):
        objs[int(m.group(1))] = m.group(2)

    def stream(n):
        o = objs[n]
        m = re.search(rb"stream\r?\n(.*)endstream", o, re.S)
        raw = m.group(1)
        return zlib.decompress(raw) if b"FlateDecode" in o else raw
    root_pages = [n for n, o in objs.items() if re.search(rb"/Type\s*/Pages", o)]
    order = []

    def walk(n):
        o = objs[n]
        if re.search(rb"/Type\s*/Pages", o):
            kids = re.search(rb"/Kids\s*\[(.*?)\]", o, re.S).group(1)
            for k in re.findall(rb"(\d+) 0 R", kids):
                walk(int(k))
        else:
            order.append(n)
    top = [n for n in root_pages if not re.search(rb"/Parent", objs[n])]
    walk(top[0])
    out = []
    for n in order:
        o = objs[n]
        c = re.search(rb"/Contents\s*(\[.*?\]|\d+ 0 R)", o, re.S).group(1)
        refs = [int(k) for k in re.findall(rb"(\d+) 0 R", c)]
        out.append(b"\n".join(stream(k) for k in refs))
    return out


TOK = re.compile(rb"/[^\s/\[\]()<>]+|\((?:\\.|[^\\)])*\)|<[0-9A-Fa-f\s]*>|\[|\]|[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?|[A-Za-z'\"*]+")


def mul(a, b):
    return [a[0] * b[0] + a[1] * b[2], a[0] * b[1] + a[1] * b[3], a[2] * b[0] + a[3] * b[2],
            a[2] * b[1] + a[3] * b[3], a[4] * b[0] + a[5] * b[2] + b[4], a[4] * b[1] + a[5] * b[3] + b[5]]


def fills(content):
    """Every filled path: (rgb, bbox in mm)."""
    ctm = [1, 0, 0, 1, 0, 0]
    stack, col, pts, stack_n, res = [], (0, 0, 0), [], [], []
    for t in TOK.findall(content):
        try:
            stack_n.append(float(t)); continue
        except ValueError:
            pass
        op = t.decode("latin1")
        a = stack_n; stack_n = []
        if op == "q":
            stack.append((ctm[:], col))
        elif op == "Q":
            ctm, col = stack.pop() if stack else (ctm, col)
        elif op == "cm" and len(a) >= 6:
            ctm = mul(a[-6:], ctm)
        elif op == "rg" and len(a) >= 3:
            col = tuple(round(v, 3) for v in a[-3:])
        elif op == "g" and a:
            col = (round(a[-1], 3),) * 3
        elif op in ("m", "l") and len(a) >= 2:
            pts.append(a[-2:])
        elif op == "c" and len(a) >= 6:
            pts += [a[-6:-4], a[-4:-2], a[-2:]]
        elif op == "re" and len(a) >= 4:
            x, y, w, h = a[-4:]
            pts += [[x, y], [x + w, y + h]]
        elif op in ("f", "F", "f*", "B", "B*", "b", "b*"):
            if pts:
                tp = [(p[0] * ctm[0] + p[1] * ctm[2] + ctm[4], p[0] * ctm[1] + p[1] * ctm[3] + ctm[5]) for p in pts]
                xs = [p[0] * PT for p in tp]; ys = [p[1] * PT for p in tp]
                res.append((col, (min(xs), min(ys), max(xs), max(ys))))
            pts = []
        elif op in ("n", "S", "s"):
            pts = []
        elif op in ("BT",):
            pass
    return res


def close(c, ref, tol=0.002):
    return all(abs(a - b) <= tol for a, b in zip(c, ref))


def main():
    pdf = sys.argv[1]
    mech = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else None
    bad = []
    # 1. page sizes
    info = subprocess.run(["pdfinfo", "-f", "1", "-l", "999", pdf], capture_output=True, text=True).stdout
    sizes = re.findall(r"Page\s+\d+ size:\s+([\d.]+) x ([\d.]+) pts", info)
    print("1. page sizes (pdfinfo):")
    for i, (w, h) in enumerate(sizes, 1):
        w, h = float(w), float(h)
        ok = sorted((round(w, 2), round(h, 2))) == [612.0, 792.0]
        print("   page %d: %.2f x %.2f pt = %.2f x %.2f mm %s" % (i, w, h, w * PT, h * PT, "Letter OK" if ok else "NOT LETTER"))
        if not ok:
            bad.append("page %d is not Letter" % i)
    data = open(pdf, "rb").read()
    pages = pages_streams(data)
    print("2. scale bars, vector (filled shapes in the bar color, mm):")
    for i, c in enumerate(pages, 1):
        bars = [b for col, b in fills(c) if close(col, BAR)]
        xs = [b for b in bars if b[2] - b[0] > b[3] - b[1]]
        ys = [b for b in bars if b[2] - b[0] < b[3] - b[1]]
        for name, lst, k in (("x", xs, 0), ("y", ys, 1)):
            if len(lst) != 1:
                bad.append("page %d: %d %s bars" % (i, len(lst), name)); continue
            b = lst[0]
            L = b[2 + k] - b[k]
            print("   page %d %s bar: %.4f mm long (from %.2f to %.2f mm on the page)" % (i, name, L, b[k], b[2 + k]))
            if abs(L - 100) > 0.05:
                bad.append("page %d %s bar %.4f mm" % (i, name, L))
    print("3. Zio dots, vector:")
    for i, c in enumerate(pages, 1):
        f = fills(c)
        dots = [((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) for col, b in f
                if (close(col, BLACK) and abs(b[2] - b[0] - 0.9) < 0.05 and abs(b[3] - b[1] - 0.9) < 0.05)
                or (close(col, PIN1) and abs(b[2] - b[0] - 1.2) < 0.05 and abs(b[3] - b[1] - 1.2) < 0.05)]
        if len(dots) < 50:             # the cover's legend has a dot and a square; tiles have all 100
            continue
        cols = sorted({round(x, 2) for x, _ in dots})
        span = max(x for x, _ in dots) - min(x for x, _ in dots)
        print("   page %d: %d dots; outer columns %.4f mm apart (CN8 odd to CN7 even, want 48.26)" % (i, len(dots), span))
        if abs(span - 48.26) > 0.05:
            bad.append("page %d: Zio outer columns %.4f mm" % (i, span))
        xl = min(x for x, _ in dots)
        left = sorted({round(y, 3) for x, y in dots if x < xl + 3})
        gaps = [round(b - a, 3) for a, b in zip(left, left[1:])]
        odd = [g for g in gaps if abs(g - 2.54) > 0.02]
        print("   page %d: left sockets' row gaps other than 2.54 mm: %s (CN7 last row to CN10 first row, want 4.064)"
              % (i, odd))
        if len(odd) != 1 or abs(odd[0] - 4.064) > 0.05:
            bad.append("page %d: CN7-CN10 gap %s" % (i, odd))
        if mech:
            pads = [(q["x"], q["y"]) for q in mech["zio"]]
            if len(pads) != len(dots):
                bad.append("page %d: %d dots for %d pads" % (i, len(dots), len(pads)))
            else:
                ox = min(x for x, _ in dots) - min(x for x, _ in pads)
                oy = min(y for _, y in dots) - min(y for _, y in pads)
                worst = 0
                for px, py in pads:
                    d = min(((x - px - ox) ** 2 + (y - py - oy) ** 2) ** 0.5 for x, y in dots)
                    worst = max(worst, d)
                print("   page %d: every dot against the board's pads (after one shift): worst %.4f mm" % (i, worst))
                if worst > 0.05:
                    bad.append("page %d: a dot is %.3f mm off its pad" % (i, worst))
    print("4. scale bars, raster (600 dpi, pdftocairo):")
    if shutil.which("pdftocairo"):
        try:
            import numpy as np
            from matplotlib import image as mpimg
        except ImportError:
            np = None
        if np is None:
            print("   skipped: numpy/matplotlib missing")
        else:
            tmp = tempfile.mkdtemp()
            subprocess.run(["pdftocairo", "-png", "-r", "600", pdf, os.path.join(tmp, "p")], check=True)
            for fn in sorted(os.listdir(tmp)):
                im = mpimg.imread(os.path.join(tmp, fn))[:, :, :3]
                tgt = np.array(BAR)
                m = np.all(np.abs(im - tgt) < 0.06, axis=2)
                lab = fn.split("-")[-1].split(".")[0]
                # the x bar is the longest unbroken run of bar pixels in any row; the y bar in any column
                def longest(a):
                    best = 0
                    for line in a:
                        if not line.any():
                            continue
                        d = np.diff(np.concatenate(([0], line.astype(np.int8), [0])))
                        starts, ends = np.where(d == 1)[0], np.where(d == -1)[0]
                        best = max(best, int((ends - starts).max()))
                    return best
                xl = longest(m) / 600 * 25.4; yl = longest(m.T) / 600 * 25.4
                print("   page %s: x bar %.2f mm, y bar %.2f mm (1 px = 0.042 mm)" % (lab, xl, yl))
                for nm, v in (("x", xl), ("y", yl)):
                    if abs(v - 100) > 0.1:
                        bad.append("raster page %s %s bar %.2f mm" % (lab, nm, v))
            shutil.rmtree(tmp)
    else:
        print("   skipped: pdftocairo not found")
    print("check_print_pdf: %s" % ("FAIL: " + "; ".join(bad) if bad else "PASS"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
