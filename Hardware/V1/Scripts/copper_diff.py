#!/usr/bin/env python3
"""Copper diff of two boards (job 0b, CheckStep4V2 MUST 5; job 0c, CheckJob0b NITs 1-2): per net, every track, arc,
via (with its unconnected-layer flags), pad (its copper outline on each layer, so size, shape, roundrect and chamfer
ratios and rotation, plus drill and unconnected-layer mode), zone (outline and stored fill), and every copper graphic
(footprint graphics such as JP701's and JP702's bridges, board shapes and copper text, as their polygons); plus every
footprint's position, rotation, side and library id. Run with KiCad's Python:

    $PY Scripts/copper_diff.py <before> <after> [--allow=NET,...] [--allow-fills=NET,...] [--allow-moves=REF,...]
                               [--allow-at=NET@x,y@r;...] [-v]

It prints the nets whose copper changed, the footprints that moved or changed, and a last line "copper_diff: PASS" or
"copper_diff: FAIL (...)". It fails (exit 1) if a net outside --allow changed, or a footprint outside --allow-moves
moved or changed. --allow-fills allows only a net's stored fills to change (its tracks, vias, pads, zone outlines and
graphics must not), so allowing GND's refilled plane can't hide a GND track change. Fills are compared as stored in
the files (no refill). Coordinates are rounded to 0.1 um.

Job 0d.3b (CheckJob0d3 item 4): a net in --allow-fills may also change, beyond its fills, (a) the pads and copper
graphics of the footprints in --allow-moves, and (b) its tracks and vias with every end within r mm of a point
listed for it in --allow-at (KiCad mm). Anything else on it fails. So "GND: fills, plus the stub at R779 and the via
at WDT_RC" is stated, and checked, item by item.
"""
import collections
import hashlib
import sys

import pcbnew as p


def sh(n):
    return n.split("/")[-1]


def r(v):
    return round(p.ToMM(v), 4)


def _poly_hash(ps):
    out = []
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        ring = [(r(o.CPoint(k).x), r(o.CPoint(k).y)) for k in range(o.PointCount())]
        holes = []
        for h in range(ps.HoleCount(i)):
            ho = ps.Hole(i, h)
            holes.append(tuple((r(ho.CPoint(k).x), r(ho.CPoint(k).y)) for k in range(ho.PointCount())))
        out.append((tuple(ring), tuple(sorted(holes))))
    return hashlib.sha256(repr(sorted(out)).encode()).hexdigest()[:16]


def _shape_hash(item, layer):
    ps = p.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(ps, layer, 0, p.FromMM(0.001), p.ERROR_INSIDE)
    return _poly_hash(ps)


def load(path):
    b = p.LoadBoard(path)
    d = collections.defaultdict(list)
    for t in b.GetTracks():
        n = sh(t.GetNetname())
        if t.Type() == p.PCB_VIA_T:
            d[n].append(("via", r(t.GetPosition().x), r(t.GetPosition().y), r(t.GetWidth(p.F_Cu)), r(t.GetDrill()),
                         t.TopLayer(), t.BottomLayer(), bool(t.GetRemoveUnconnected()), bool(t.GetKeepStartEnd()),
                         int(t.Padstack().UnconnectedLayerMode())))
        elif t.Type() == p.PCB_ARC_T:
            d[n].append(("arc", t.GetLayer(), r(t.GetStart().x), r(t.GetStart().y), r(t.GetMid().x), r(t.GetMid().y),
                         r(t.GetEnd().x), r(t.GetEnd().y), r(t.GetWidth())))
        else:
            a, c = sorted([(r(t.GetStart().x), r(t.GetStart().y)), (r(t.GetEnd().x), r(t.GetEnd().y))])
            d[n].append(("seg", t.GetLayer(), a, c, r(t.GetWidth())))
    fps = {}
    for f in b.GetFootprints():
        ref = f.GetReference()
        fps[ref] = (r(f.GetPosition().x), r(f.GetPosition().y), round(f.GetOrientationDegrees(), 3), f.GetLayer(),
                    f.GetFPIDAsString())
        for pd in f.Pads():
            sz = pd.GetSize()
            lays = tuple(pd.GetLayerSet().CuStack())
            d[sh(pd.GetNetname())].append(("pad", ref, pd.GetNumber(), r(pd.GetPosition().x), r(pd.GetPosition().y),
                                           r(sz.x), r(sz.y), round(pd.GetOrientationDegrees(), 3), pd.GetShape(),
                                           r(pd.GetDrillSize().x), r(pd.GetDrillSize().y), lays,
                                           int(pd.GetUnconnectedLayerMode()),
                                           tuple(_poly_hash(pd.GetEffectivePolygon(L, p.ERROR_INSIDE))
                                                 for L in lays)))
        for g in f.GraphicalItems():
            if g.IsOnCopperLayer():
                for L in g.GetLayerSet().CuStack():
                    d[sh(g.GetNetname()) if hasattr(g, "GetNetname") else ""].append(
                        ("fpgraphic", ref, g.GetClass(), L, _shape_hash(g, L)))
    for g in b.GetDrawings():
        if g.IsOnCopperLayer():
            for L in g.GetLayerSet().CuStack():
                d[sh(g.GetNetname()) if hasattr(g, "GetNetname") else ""].append(
                    ("graphic", g.GetClass(), L, _shape_hash(g, L)))
    for z in b.Zones():
        n = sh(z.GetNetname())
        lays = tuple(z.GetLayerSet().CuStack())
        ol = z.Outline()
        d[n].append(("zone", z.GetZoneName(), lays, z.GetAssignedPriority() if hasattr(z, "GetAssignedPriority")
                     else z.GetPriority(), r(z.GetLocalClearance() or 0) if hasattr(z, "GetLocalClearance") else 0,
                     hashlib.sha256(repr([(r(ol.CVertex(k).x), r(ol.CVertex(k).y))
                                          for k in range(ol.TotalVertices())]).encode()).hexdigest()[:16]))
        for L in lays:
            d[n].append(("fill", z.GetZoneName(), L, _poly_hash(z.GetFilledPolysList(L))))
    return d, fps


def diff(before, after):
    """(changed nets {net: (removed list, added list)}, changed footprints {ref: (before, after)})."""
    A, fa = load(before)
    B, fb = load(after)
    nets = {}
    for n in sorted(set(A) | set(B)):
        ca, cb = collections.Counter(A.get(n, [])), collections.Counter(B.get(n, []))
        if ca != cb:
            nets[n] = (sorted((ca - cb).elements(), key=repr), sorted((cb - ca).elements(), key=repr))
    fp = {k: (fa.get(k), fb.get(k)) for k in sorted(set(fa) | set(fb)) if fa.get(k) != fb.get(k)}
    return nets, fp


def _pts(k):
    """The points of a diff item (track ends, via centre), or None for an item with no point rule."""
    if k[0] == "seg":
        return [k[2], k[3]]
    if k[0] == "arc":
        return [(k[2], k[3]), (k[6], k[7])]
    if k[0] == "via":
        return [(k[1], k[2])]
    return None


def item_ok(n, k, moves, at):
    """A non-fill change on a fill-allowed net n is allowed (see the docstring)."""
    if k[0] == "fill":
        return True
    if k[0] in ("pad", "fpgraphic"):
        return k[1] in moves
    pts = _pts(k)
    return bool(pts) and all(any((x - ax) ** 2 + (y - ay) ** 2 <= rr * rr for ax, ay, rr in at.get(n, []))
                             for x, y in pts)


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("-")]
    allow = set()
    fills = set()
    moves = set()
    at = {}
    verbose = "-v" in argv
    for a in argv[1:]:
        if a.startswith("--allow="):
            allow |= {x for x in a[len("--allow="):].split(",") if x}
        if a.startswith("--allow-fills="):
            fills |= {x for x in a[len("--allow-fills="):].split(",") if x}
        if a.startswith("--allow-moves="):
            moves |= {x for x in a[len("--allow-moves="):].split(",") if x}
        if a.startswith("--allow-at="):
            for x in a[len("--allow-at="):].split(";"):
                if x:
                    n_, xy, rr = x.split("@")
                    ax, ay = (float(v) for v in xy.split(","))
                    at.setdefault(n_, []).append((ax, ay, float(rr)))
    if len(args) != 2:
        print(__doc__)
        return 2
    nets, fp = diff(args[0], args[1])
    print("%d nets with changed copper" % len(nets))
    bad_n = []
    for n, (rm, ad) in nets.items():
        only_fill = all(k[0] == "fill" for k in rm + ad)
        ok = n in allow or (n in fills and all(item_ok(n, k, moves, at) for k in rm + ad))
        if not ok:
            bad_n.append(n)
        print("  %-18s -%d +%d%s%s" % (n or "(no net)", len(rm), len(ad), " (fills only)" if only_fill else
                                      (" (fills and listed items)" if ok and n not in allow else ""),
                                      "" if ok else "   NOT ALLOWED"))
        if n in fills and not only_fill and n not in allow:
            for k in rm + ad:
                if k[0] != "fill":
                    print("     %s %s" % ("listed" if item_ok(n, k, moves, at) else "NOT LISTED", k[:5]))
        if verbose:
            for k in rm:
                print("     -", k)
            for k in ad:
                print("     +", k)
    print("%d footprints moved or changed" % len(fp))
    for k, (x, y) in fp.items():
        print("  %-10s %s -> %s%s" % (k, x, y, "" if k in moves else "   NOT ALLOWED"))
    bad_f = sorted(set(fp) - moves)
    if bad_n or bad_f:
        print("copper_diff: FAIL (nets not allowed: %s; footprints not allowed: %s)" % (bad_n or "none",
                                                                                       bad_f or "none"))
        return 1
    print("copper_diff: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
