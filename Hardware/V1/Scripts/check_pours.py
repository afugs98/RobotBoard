#!/usr/bin/env python3
"""POURS: the pour gate (2027-01-01, after MainBoardFreeroute2; Wags's ruling: on the strict gate list, run on every
routing change, hand routes included). A Freerouting try ran PF_AT_LIM_N 293 mm across three B.Cu power pours:
PUMP_LO lost 26 % of its area, SW_24V split in two, and every gate passed, because WIDTH checks only tracks. This
checks the pours themselves. Run with KiCad's bundled Python, at nice 20:

    $PY Scripts/check_pours.py <before board> <after board> [--allow=NET[@LAYER]:reason ...] [--allow-file=<tsv>]
        [--miss-pct=5] [--miss-mm2=20] [--warn-pct=1] [--warn-mm2=5] [--plane-miss-pct=2] [--plane-warn-pct=0.5]
        [--neck-warn-pct=25] [--neck-warn-mm=2] [--power=NET,...] [--no-necks] [--neck-area=2] [--scratch=<dir>]
        [--keep] [-v]

- Both boards are copied (with their .kicad_pro and .kicad_dru) into a scratch folder and refilled there with
  pcbnew's ZONE_FILLER, the same KiCad for both. The inputs are never written; their sha256 is checked at the end.
- For every zone, per copper layer: net, layer, filled area (mm2) and island count, before and after.
- Power nets (gated): rail_rule's RAILS and LOW_RAILS (GND), plus any zone net whose net class isn't Default
  (Power, Field24), plus --power. Every other zone net is a signal net: reported, never gated.
- A power zone's layer MISSes if its island count rises or a before island now overlaps two or more after islands
  (a split), or on a loss by its layer's rule:
  - "outer" (F.Cu, B.Cu): a loss over --miss-pct of its before area or over --miss-mm2; WARN over --warn-pct or
    --warn-mm2;
  - "plane" (the inner layers, In1.Cu and In2.Cu; lead, 2027-01-01): percentage only, a loss over --plane-miss-pct;
    WARN over --plane-warn-pct. Via antipads cost a plane about 1.5 mm2 each, so an mm2 line failed most jobs.
  A zone that's gone is a MISS. Each row says which rule it used. An allowed net (--allow, with a reason) is
  ALLOW: shown, with its reason, and never fails.
- For each zone layer that lost area: the after board's new tracks and vias (not in the before board, matched as
  copper_diff matches them) that reach the before fill, by net: the lost area within its copper's reach (the copper
  grown by its clearance and the zone's minimum width), and the lost pieces it touches (so a piece the fill dropped
  because the track cut it off is counted too). Lost pieces no new track or via touches are listed apart.
- Neck (reported; it can WARN, never MISS; --no-necks skips it): the narrowest path width w at which eroding an
  island by w/2 cuts it into two or more pieces that each keep at least --neck-area mm2 after the erosion. It
  measures the narrowest constriction between two big parts of a pour, not the path between two particular pads.
  A gated zone WARNs (never MISSes) when its neck narrows by more than --neck-warn-pct and the after neck is under
  --neck-warn-mm; a before neck of "-" (none up to the ladder's top) counts as the top, 10 mm.

One line per zone layer ("ok", "WARN", "MISS", "ALLOW" or "info" for a signal net), then "check_pours: PASS (...)" or
"check_pours: FAIL (...)". Exit 1 on any MISS, 2 on a usage error.
--allow-file: a TSV of net, layer (or *), reason; # starts a comment.
"""
import collections
import hashlib
import math
import os
import shutil
import sys
import tempfile

import pcbnew as p

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rail_rule as RG  # noqa: E402

MISS_PCT, MISS_MM2, WARN_PCT, WARN_MM2 = 5.0, 20.0, 1.0, 5.0     # outer layers
PLANE_MISS_PCT, PLANE_WARN_PCT = 2.0, 0.5                          # inner layers: percentage only (lead, 2027-01-01)
NECK_WARN_PCT, NECK_WARN_MM = 25.0, 2.0   # WARN when a gated zone's neck narrows by more than this and ends under this
SPLIT_MIN = 0.05      # mm2: an after island counts against a before island only if they share at least this
NECK_AREA = 2.0       # mm2 each piece must keep after the erosion to count as a split (--neck-area)
NECK_LADDER = [0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0]   # mm, then bisected to NECK_RES
NECK_RES = 0.05
ERR = p.FromMM(0.005)
MM2 = 1e12            # nm2 per mm2


def sh(n):
    return n.split("/")[-1]


def r(v):
    return round(p.ToMM(v), 4)


def sha16(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()[:16]


def copy_board(path, scratch, tag):
    """The board and its project files, copied under scratch/tag with the same stem (so LoadBoard reads its own
    net classes and custom rules)."""
    d = os.path.join(scratch, tag)
    os.makedirs(d, exist_ok=True)
    stem = os.path.splitext(os.path.basename(path))[0]
    out = os.path.join(d, stem + ".kicad_pcb")
    shutil.copyfile(path, out)
    extra = []
    for ext in (".kicad_pro", ".kicad_dru"):
        src = os.path.splitext(path)[0] + ext
        if os.path.exists(src):
            shutil.copyfile(src, os.path.join(d, stem + ext))
            extra.append(ext)
    return out, extra


def item_key(t):
    """As copper_diff keys tracks, arcs and vias (0.1 um)."""
    n = sh(t.GetNetname())
    if t.Type() == p.PCB_VIA_T:
        return ("via", n, r(t.GetPosition().x), r(t.GetPosition().y), r(t.GetWidth(p.F_Cu)), r(t.GetDrill()),
                t.TopLayer(), t.BottomLayer())
    if t.Type() == p.PCB_ARC_T:
        return ("arc", n, t.GetLayer(), r(t.GetStart().x), r(t.GetStart().y), r(t.GetMid().x), r(t.GetMid().y),
                r(t.GetEnd().x), r(t.GetEnd().y), r(t.GetWidth()))
    a, c = sorted([(r(t.GetStart().x), r(t.GetStart().y)), (r(t.GetEnd().x), r(t.GetEnd().y))])
    return ("seg", n, t.GetLayer(), a, c, r(t.GetWidth()))


def circle(x, y, rad, n=48):
    ps = p.SHAPE_POLY_SET()
    ps.NewOutline()
    for k in range(n):
        a = 2 * math.pi * k / n
        ps.Append(int(x + rad * math.cos(a)), int(y + rad * math.sin(a)))
    return ps


def zone_clearance(z):
    try:
        c = z.GetLocalClearance()
    except Exception:
        c = None
    return int(c or 0)


class ZL:
    """One zone on one copper layer, after the refill."""
    def __init__(self, b, z, L, cls):
        self.net = sh(z.GetNetname())
        self.name = z.GetZoneName()
        self.layer = b.GetLayerName(L)
        self.L = L
        self.cls = cls
        ps = p.SHAPE_POLY_SET(z.GetFilledPolysList(L)) if z.HasFilledPolysForLayer(L) else p.SHAPE_POLY_SET()
        ps.Unfracture()
        self.fill = ps
        self.area = ps.Area() / MM2
        self.islands = ps.OutlineCount()
        self.clear = zone_clearance(z)
        self.minw = z.GetMinThickness()
        ol = z.Outline().BBox()
        self.order = (ol.GetX(), ol.GetY())
        self.neck = None


def load(path, scratch, tag, log):
    bp, extra = copy_board(path, scratch, tag)
    b = p.LoadBoard(bp)
    p.ZONE_FILLER(b).Fill(b.Zones())
    log("%-6s %s (sha256 %s), refilled in %s%s" % (tag, path, sha16(path), os.path.dirname(bp),
                                                   "" if extra else "   (no .kicad_pro beside it: default rules)"))
    zl = []
    for z in b.Zones():
        if z.GetIsRuleArea():
            continue
        cls = z.GetNet().GetNetClassName() if z.GetNet() else ""
        for L in z.GetLayerSet().CuStack():
            zl.append(ZL(b, z, L, cls))
    seen = collections.Counter()
    keyed = {}
    for x in sorted(zl, key=lambda x: (x.net, x.name, x.layer, x.order)):
        k = (x.net, x.name, x.layer)
        seen[k] += 1
        keyed[k + (seen[k],)] = x
    items = collections.defaultdict(list)
    for t in b.GetTracks():
        items[item_key(t)].append(t)
    return b, keyed, items


def split_of(fb, fa):
    """The most after islands any one before island overlaps (by at least SPLIT_MIN)."""
    worst = 0
    abx = [(j, fa.Subset(j, j + 1)) for j in range(fa.OutlineCount())]
    abb = [(j, s, s.BBox()) for j, s in abx]
    for i in range(fb.OutlineCount()):
        bi = fb.Subset(i, i + 1)
        bbx = bi.BBox()
        n = 0
        for j, s, box in abb:
            if not bbx.Intersects(box):
                continue
            x = p.SHAPE_POLY_SET(bi)
            x.BooleanIntersection(s)
            if x.Area() / MM2 >= SPLIT_MIN:
                n += 1
        worst = max(worst, n)
    return worst


def pieces_after_erosion(isl, w):
    e = p.SHAPE_POLY_SET(isl)
    e.Deflate(p.FromMM(w / 2.0), p.CORNER_STRATEGY_ROUND_ALL_CORNERS, ERR)
    return sum(1 for k in range(e.OutlineCount()) if e.Subset(k, k + 1).Area() / MM2 >= NECK_AREA)


def neck(fill):
    """The narrowest neck over the islands (mm), or None if none splits up to the ladder's top."""
    best = None
    for i in range(fill.OutlineCount()):
        isl = fill.Subset(i, i + 1)
        if isl.Area() / MM2 < 2 * NECK_AREA:
            continue
        lo = 0.0
        hit = None
        for w in NECK_LADDER:
            if best is not None and w > best:
                break
            if pieces_after_erosion(isl, w) >= 2:
                hit = w
                break
            lo = w
        if hit is None:
            continue
        while hit - lo > NECK_RES:
            mid = (lo + hit) / 2
            if pieces_after_erosion(isl, mid) >= 2:
                hit = mid
            else:
                lo = mid
        best = hit if best is None else min(best, hit)
    return best


def reach_shape(t, L, reach):
    if t.Type() == p.PCB_VIA_T:
        c = t.GetPosition()
        return circle(c.x, c.y, max(t.GetWidth(p.F_Cu), t.GetDrill()) / 2.0 + reach)
    ps = p.SHAPE_POLY_SET()
    t.TransformShapeToPolygon(ps, L, int(reach), ERR, p.ERROR_OUTSIDE)
    return ps


def on_layer(t, L):
    if t.Type() == p.PCB_VIA_T:
        return t.IsOnLayer(L)
    return t.GetLayer() == L


def blame(zb, za, new_items):
    """What cut a zone layer. The lost region is the before fill less the after fill; its pieces are its separate
    outlines (an antipad, a track's channel, or an island the fill dropped once a track cut it off). Returns
    ([(net, tracks, track mm, vias, mm2 of the loss in its copper's reach, mm2 of the lost pieces it touches)],
    mm2 of lost pieces no new track or via touches, mm2 lost)."""
    lost = p.SHAPE_POLY_SET(zb.fill)
    if za is not None:
        lost.BooleanSubtract(za.fill)
    lost_a = lost.Area() / MM2
    fbox = zb.fill.BBox()
    per = collections.OrderedDict()
    for t in new_items:
        if sh(t.GetNetname()) == zb.net or not on_layer(t, zb.L):
            continue
        try:
            own = t.GetOwnClearance(zb.L)
        except Exception:
            own = 0
        reach = max(zb.clear, own) + zb.minw + p.FromMM(0.05)
        s = reach_shape(t, zb.L, reach)
        if not s.BBox().Intersects(fbox):
            continue
        x = p.SHAPE_POLY_SET(s)
        x.BooleanIntersection(zb.fill)
        if x.Area() <= 0:
            continue
        n = sh(t.GetNetname())
        e = per.setdefault(n, [0, 0.0, 0, p.SHAPE_POLY_SET()])
        if t.Type() == p.PCB_VIA_T:
            e[2] += 1
        else:
            e[0] += 1
            e[1] += p.ToMM(t.GetLength())
        e[3].BooleanAdd(s)
    pieces = [lost.Subset(k, k + 1) for k in range(lost.OutlineCount())]
    pieces = [(q, q.BBox(), q.Area() / MM2) for q in pieces]
    touched = [False] * len(pieces)
    out = []
    for n, (nt, ln, nv, u) in per.items():
        x = p.SHAPE_POLY_SET(u)
        x.BooleanIntersection(lost)
        ubox = u.BBox()
        tp = 0.0
        for k, (q, qbox, qa) in enumerate(pieces):
            if not ubox.Intersects(qbox):
                continue
            y = p.SHAPE_POLY_SET(q)
            y.BooleanIntersection(u)
            if y.Area() > 0:
                tp += qa
                touched[k] = True
        out.append((n, nt, ln, nv, x.Area() / MM2, tp))
    out.sort(key=lambda e: (-e[5], -e[4]))
    rest = sum(qa for k, (q, qbox, qa) in enumerate(pieces) if not touched[k])
    return out, rest, lost_a


def parse_allow(spec, allow):
    if ":" not in spec or not spec.split(":", 1)[1].strip():
        raise ValueError("--allow needs a reason: --allow=NET[@LAYER]:reason (got %r)" % spec)
    who, why = spec.split(":", 1)
    net, _, layer = who.partition("@")
    allow[(net.strip(), layer.strip() or "*")] = why.strip()


def main(argv):
    global NECK_AREA
    args = [a for a in argv[1:] if not a.startswith("-")]
    opt = {}
    allow = {}
    extra_power = set()
    try:
        for a in argv[1:]:
            if a.startswith("--allow="):
                parse_allow(a[len("--allow="):], allow)
            elif a.startswith("--allow-file="):
                for ln in open(a[len("--allow-file="):]).read().splitlines():
                    if ln.strip() and not ln.lstrip().startswith("#"):
                        c = ln.split("\t")
                        if len(c) != 3 or not c[2].strip():
                            raise ValueError("bad allow-file row (net, layer or *, reason): %r" % ln)
                        allow[(c[0].strip(), c[1].strip() or "*")] = c[2].strip()
            elif a.startswith("--power="):
                extra_power |= {x for x in a[len("--power="):].split(",") if x}
            elif a.startswith("--") and "=" in a:
                k, v = a[2:].split("=", 1)
                opt[k] = v
            elif a.startswith("-") and a not in ("-v", "--no-necks", "--keep"):
                raise ValueError("unknown option %s" % a)
        miss_pct = float(opt.pop("miss-pct", MISS_PCT))
        miss_mm2 = float(opt.pop("miss-mm2", MISS_MM2))
        warn_pct = float(opt.pop("warn-pct", WARN_PCT))
        warn_mm2 = float(opt.pop("warn-mm2", WARN_MM2))
        pmiss_pct = float(opt.pop("plane-miss-pct", PLANE_MISS_PCT))
        pwarn_pct = float(opt.pop("plane-warn-pct", PLANE_WARN_PCT))
        nwarn_pct = float(opt.pop("neck-warn-pct", NECK_WARN_PCT))
        nwarn_mm = float(opt.pop("neck-warn-mm", NECK_WARN_MM))
        NECK_AREA = float(opt.pop("neck-area", NECK_AREA))
        scratch_opt = opt.pop("scratch", None)
        if opt:
            raise ValueError("unknown option(s): %s" % ", ".join("--" + k for k in opt))
    except ValueError as e:
        print("check_pours: usage error: %s" % e)
        return 2
    if len(args) != 2:
        print(__doc__)
        return 2
    verbose = "-v" in argv
    before, after = args
    for f in (before, after):
        if not os.path.exists(f):
            print("check_pours: usage error: no such board %s" % f)
            return 2
    necks = "--no-necks" not in argv
    h0 = (sha16(before), sha16(after))
    scratch = scratch_opt or tempfile.mkdtemp(prefix="check_pours_")
    os.makedirs(scratch, exist_ok=True)
    print("check_pours: KiCad %s, pcbnew ZONE_FILLER on scratch copies" % p.GetBuildVersion())
    print("rule outer (F.Cu, B.Cu): MISS on a split, a loss over %g %% or over %g mm2; WARN on a loss over %g %% or "
          "%g mm2" % (miss_pct, miss_mm2, warn_pct, warn_mm2))
    print("rule plane (inner layers): MISS on a split or a loss over %g %%; WARN on a loss over %g %% (no mm2 line)"
          % (pmiss_pct, pwarn_pct))
    print("neck: WARN (never MISS) when a gated zone's neck narrows by more than %g %% and ends under %g mm%s"
          % (nwarn_pct, nwarn_mm, "" if necks else " (off: --no-necks)"))
    rails = RG.RAILS | RG.LOW_RAILS
    print("power nets: rail_rule RAILS + LOW_RAILS (%d names), any zone net whose net class isn't Default, and "
          "--power (%s); other zone nets are signal nets, reported, not gated"
          % (len(rails), ",".join(sorted(extra_power)) or "none"))
    for (n, L), why in sorted(allow.items()):
        print("allowed: %s on %s: %s" % (n, "every layer" if L == "*" else L, why))
    bb, zb, ib = load(before, scratch, "before", print)
    ba, za, ia = load(after, scratch, "after", print)
    new = []
    cb = collections.Counter({k: len(v) for k, v in ib.items()})
    for k, ts in ia.items():
        extra = len(ts) - cb.get(k, 0)
        if extra > 0:
            new.extend(ts[:extra])
    newnets = collections.Counter(sh(t.GetNetname()) for t in new)
    print("new tracks and vias in the after board: %d, on %d nets%s" % (
        len(new), len(newnets), (": " + ", ".join("%s %d" % kv for kv in sorted(newnets.items()))) if
        len(newnets) <= 30 else ""))

    def is_power(net, cls):
        if net in rails or net in extra_power:
            return "rail list" if net in rails else "--power"
        if cls and cls != "Default":
            return "class " + cls
        return None

    print("%-5s %-14s %-7s %10s %10s %9s %8s %-9s %-15s %-5s %s" % ("", "net", "layer", "before", "after", "mm2",
                                                                    "%", "islands", "neck mm", "rule", "zone"))
    misses, warns, allowed, gated, sig = [], [], [], 0, 0
    for k in sorted(set(zb) | set(za)):
        b0, a0 = zb.get(k), za.get(k)
        x = b0 or a0
        why_p = is_power(x.net, x.cls)
        plane = x.layer not in ("F.Cu", "B.Cu")
        al = allow.get((x.net, x.layer), allow.get((x.net, "*")))
        if b0 is None:
            print("info  %-14s %-7s %10s %10.2f %9s %8s %-9s %-15s %-5s %s   (new zone)" % (
                x.net, x.layer, "-", a0.area, "", "", "- -> %d" % a0.islands, "", "-", x.name))
            continue
        aa = a0.area if a0 else 0.0
        loss = b0.area - aa
        pct = 100.0 * loss / b0.area if b0.area > 0 else 0.0
        split = 0
        if a0 is None:
            why = ["zone gone"]
        else:
            split = split_of(b0.fill, a0.fill)
            why = []
            if a0.islands > b0.islands or split >= 2:
                why.append("split (islands %d -> %d%s)" % (b0.islands, a0.islands,
                                                          ", one before island now in %d" % split if split >= 2
                                                          else ""))
            if plane:
                big = pct > pmiss_pct + 1e-9
            else:
                big = loss > miss_mm2 + 1e-9 or pct > miss_pct + 1e-9
            if big:
                why.append("lost %.2f mm2 (%.2f %%)" % (loss, pct))
        warns_here = []
        if not why:
            if plane:
                w = pct > pwarn_pct + 1e-9
            else:
                w = loss > warn_mm2 + 1e-9 or pct > warn_pct + 1e-9
            if w:
                warns_here.append("lost %.2f mm2 (%.2f %%)" % (loss, pct))
        if necks:
            b0.neck = neck(b0.fill) if b0.neck is None else b0.neck
            if a0 is not None:
                a0.neck = neck(a0.fill)
                nb = b0.neck if b0.neck is not None else NECK_LADDER[-1]
                if not why and a0.neck is not None and a0.neck < nwarn_mm - 1e-9 and \
                        a0.neck < nb * (1 - nwarn_pct / 100.0) - 1e-9:
                    warns_here.append("neck %s -> %.2f mm (%.0f %% narrower)" % (
                        "%.2f" % b0.neck if b0.neck is not None else "none up to %g" % nb, a0.neck,
                        100.0 * (1 - a0.neck / nb)))
        warn = bool(warns_here)
        nk = ("%s -> %s" % ("%.2f" % b0.neck if b0.neck is not None else "-",
                             "%.2f" % a0.neck if a0 is not None and a0.neck is not None else "-")) if necks else ""
        if not why_p:
            st = "info"
            sig += 1
        elif al is not None and (why or warn):
            st = "ALLOW"
            allowed.append("%s %s" % (x.net, x.layer))
        elif why:
            st = "MISS"
            misses.append("%s %s %s" % (x.net, x.layer, "; ".join(why)))
        elif warn:
            st = "WARN"
            warns.append("%s %s" % (x.net, x.layer))
        else:
            st = "ok"
        if why_p:
            gated += 1
        note = ""
        if st == "info" and (why or warn):
            note = "   (signal net, not gated: %s)" % "; ".join(why or warns_here)
        elif st == "ALLOW":
            note = "   (allowed: %s; would be %s)" % (al, "MISS: " + "; ".join(why) if why else
                                                     "WARN: " + "; ".join(warns_here))
        elif st == "MISS":
            note = "   " + "; ".join(why)
        elif st == "WARN":
            note = "   " + "; ".join(warns_here)
        print("%-5s %-14s %-7s %10.2f %10.2f %+9.2f %+7.2f%% %-9s %-15s %-5s %s%s" % (
            st, x.net, x.layer, b0.area, aa, -loss, -pct, "%d -> %s" % (b0.islands, a0.islands if a0 else "-"),
            nk, "plane" if plane else "outer", x.name, note))
        if verbose:
            print("        power: %s" % (why_p or "no (signal net)"))
        if loss > 0.01 or split >= 2 or a0 is None:
            nets, rest, lost_a = blame(b0, a0, new)
            for n, nt, ln, nv, ar, tp in nets:
                print("        cut by %-14s %2d tracks %7.1f mm, %2d vias: %8.2f mm2 of the loss in its reach, "
                      "%8.2f mm2 in the lost pieces it touches" % (n, nt, ln, nv, ar, tp))
            if lost_a > 0.01:
                print("        lost %.2f mm2 in all (the fill also gains where copper left); %.2f mm2 of it in "
                      "pieces no new track or via touches (a pad, zone or rule change)" % (lost_a, rest))
    ok_inputs = (sha16(before), sha16(after)) == h0
    print("inputs unchanged: %s" % ("yes" if ok_inputs else "NO"))
    if not scratch_opt and "--keep" not in argv:
        shutil.rmtree(scratch, ignore_errors=True)
    print("POURS: %d zone layers, %d gated (power), %d signal; MISS %d, WARN %d, allowed %d" % (
        len(set(zb) | set(za)), gated, sig, len(misses), len(warns), len(allowed)))
    if not ok_inputs:
        misses.append("an input file changed during the run")
    if misses:
        print("check_pours: FAIL (%s)" % " | ".join(misses))
        return 1
    print("check_pours: PASS (%d gated zone layers%s%s)" % (
        gated, ", WARN: " + ", ".join(warns) if warns else "", ", allowed: " + ", ".join(allowed) if allowed else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
