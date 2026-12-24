"""Routing helpers (Draft8 routing): a scanline rasteriser for pcbnew polygons and a numpy-only PNG writer."""
import numpy as np, zlib, struct
import pcbnew as p

RES = 0.05  # mm per cell
W = H = 100.0
NX, NY = int(W / RES), int(H / RES)

def poly_rings(sps):
    """SHAPE_POLY_SET -> list of (outline_pts, [hole_pts...]) in mm."""
    out = []
    for i in range(sps.OutlineCount()):
        ol = sps.Outline(i)
        o = np.array([[p.ToMM(ol.CPoint(k).x), p.ToMM(ol.CPoint(k).y)] for k in range(ol.PointCount())])
        hs = []
        for h in range(sps.HoleCount(i)):
            hl = sps.Hole(i, h)
            hs.append(np.array([[p.ToMM(hl.CPoint(k).x), p.ToMM(hl.CPoint(k).y)] for k in range(hl.PointCount())]))
        out.append((o, hs))
    return out

def fill_rings(mask, rings, value=True):
    """Even-odd fill of all rings (outline + holes) at cell centres."""
    allr = []
    for o, hs in rings:
        allr.append(o); allr.extend(hs)
    if not allr:
        return
    pts = np.concatenate(allr)
    y0 = max(int(np.floor(pts[:, 1].min() / RES)), 0); y1 = min(int(np.ceil(pts[:, 1].max() / RES)), NY - 1)
    edges = []
    for r in allr:
        a = r; b = np.roll(r, -1, axis=0)
        edges.append(np.hstack([a, b]))
    E = np.concatenate(edges)
    E = E[E[:, 1] != E[:, 3]]
    for j in range(y0, y1 + 1):
        yc = (j + 0.5) * RES
        sel = ((E[:, 1] <= yc) & (E[:, 3] > yc)) | ((E[:, 3] <= yc) & (E[:, 1] > yc))
        if not sel.any():
            continue
        e = E[sel]
        xs = np.sort(e[:, 0] + (yc - e[:, 1]) * (e[:, 2] - e[:, 0]) / (e[:, 3] - e[:, 1]))
        for k in range(0, len(xs) - 1, 2):
            i0 = max(int(np.ceil(xs[k] / RES - 0.5)), 0); i1 = min(int(np.floor(xs[k + 1] / RES - 0.5)), NX - 1)
            if i1 >= i0:
                mask[j, i0:i1 + 1] = value

def shape_poly(item, layer, inflate_mm):
    sps = p.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(sps, layer, p.FromMM(inflate_mm), p.FromMM(0.005), p.ERROR_OUTSIDE)
    return sps

def write_png(path, rgb):
    h, w, _ = rgb.shape
    raw = b"".join(b"\x00" + rgb[y].astype(np.uint8).tobytes() for y in range(h))
    def chunk(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
    open(path, "wb").write(png)
