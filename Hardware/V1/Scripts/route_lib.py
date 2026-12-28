"""Routing helpers for the main board (stage 2): polygon rings from pcbnew and a numpy-only PNG writer.

Adapted from the power board's Scripts/route_lib.py (branch PowerBoardRouting, 4b916e7, by the power board builder).
Changes: the main board's size (300 x 160 mm since MainBoardPlacement; 200 x 160 before) and build_layout.py's page offset (50, 50 mm), so grid coordinates are
board mm from the top-left corner.
"""
import struct
import zlib

import numpy as np
import pcbnew as p

RES = 0.05                 # mm per cell
W, H = 300.0, 160.0        # board, mm (MainBoardPlacement: 300 x 160; was 200 x 160)
OX, OY = 50.0, 50.0        # build_layout.py's page offset
NX, NY = int(W / RES), int(H / RES)


def poly_rings(sps):
    """SHAPE_POLY_SET -> list of (outline_pts, [hole_pts...]) in board mm."""
    out = []
    for i in range(sps.OutlineCount()):
        ol = sps.Outline(i)
        o = np.array([[p.ToMM(ol.CPoint(k).x) - OX, p.ToMM(ol.CPoint(k).y) - OY] for k in range(ol.PointCount())])
        hs = []
        for h in range(sps.HoleCount(i)):
            hl = sps.Hole(i, h)
            hs.append(np.array([[p.ToMM(hl.CPoint(k).x) - OX, p.ToMM(hl.CPoint(k).y) - OY]
                                for k in range(hl.PointCount())]))
        out.append((o, hs))
    return out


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
