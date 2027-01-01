#!/usr/bin/env python3
"""Copper diff of two boards (job 0b, CheckStep4V2 MUST 5): per net, every track, arc, via, pad and zone (outline and
stored fill), plus every footprint's position, rotation, side and library id. Run with KiCad's Python:

    $PY Scripts/copper_diff.py <before.kicad_pcb> <after.kicad_pcb> [--allow=NET,NET,...] [--allow-moves=REF,...] [-v]

It prints the nets whose copper changed, the footprints that moved or changed, and a last line "copper_diff: PASS" or
"copper_diff: FAIL (...)". It fails (exit 1) if a net outside --allow changed, or a footprint outside --allow-moves
moved or changed. Fills are compared as stored in the files (no refill): a job that refills must say so and allow the
nets. Coordinates are rounded to 0.1 um.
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


def load(path):
    b = p.LoadBoard(path)
    d = collections.defaultdict(list)
    for t in b.GetTracks():
        n = sh(t.GetNetname())
        if t.Type() == p.PCB_VIA_T:
            d[n].append(("via", r(t.GetPosition().x), r(t.GetPosition().y), r(t.GetWidth(p.F_Cu)), r(t.GetDrill()),
                         t.TopLayer(), t.BottomLayer()))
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
            d[sh(pd.GetNetname())].append(("pad", ref, pd.GetNumber(), r(pd.GetPosition().x), r(pd.GetPosition().y),
                                           r(sz.x), r(sz.y), round(pd.GetOrientationDegrees(), 3), pd.GetShape(),
                                           r(pd.GetDrillSize().x), r(pd.GetDrillSize().y),
                                           tuple(pd.GetLayerSet().CuStack())))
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


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("-")]
    allow = set()
    moves = set()
    verbose = "-v" in argv
    for a in argv[1:]:
        if a.startswith("--allow="):
            allow |= {x for x in a[len("--allow="):].split(",") if x}
        if a.startswith("--allow-moves="):
            moves |= {x for x in a[len("--allow-moves="):].split(",") if x}
    if len(args) != 2:
        print(__doc__)
        return 2
    nets, fp = diff(args[0], args[1])
    print("%d nets with changed copper" % len(nets))
    for n, (rm, ad) in nets.items():
        print("  %-18s -%d +%d%s" % (n, len(rm), len(ad), "" if n in allow else "   NOT ALLOWED"))
        if verbose:
            for k in rm:
                print("     -", k)
            for k in ad:
                print("     +", k)
    print("%d footprints moved or changed" % len(fp))
    for k, (x, y) in fp.items():
        print("  %-10s %s -> %s%s" % (k, x, y, "" if k in moves else "   NOT ALLOWED"))
    bad_n = sorted(set(nets) - allow)
    bad_f = sorted(set(fp) - moves)
    if bad_n or bad_f:
        print("copper_diff: FAIL (nets not allowed: %s; footprints not allowed: %s)" % (bad_n or "none",
                                                                                       bad_f or "none"))
        return 1
    print("copper_diff: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
