#!/usr/bin/env python3
"""POURS: the pour gate (2027-01-01, after MainBoardFreeroute2; Wags's ruling: on the strict gate list, run on every
routing change, hand routes included). A Freerouting try ran PF_AT_LIM_N 293 mm across three B.Cu power pours:
PUMP_LO lost 26 % of its area, SW_24V split in two, and every gate passed, because WIDTH checks only tracks. This
checks the pours themselves. Run with KiCad's bundled Python, at nice 20:

    $PY Scripts/check_pours.py <before board> <after board> [--allow=NET[@LAYER]:reason ...] [--allow-file=<tsv>]
        [--<threshold>=<value> ...] [--no-necks] [--scratch=<dir>] [--keep] [-v]
        [--prev-commit=<sha> --cur-commit=<sha> [--board-unchanged=<reason>] [--cur-uncommitted=<reason>]]

A job run names its two commits (Scripts/job_guard.py, Wags, after the re-check of 6f069e3): the run stops with
"check_pours: FAIL (guard: ...)" on a self-compare (the same commit twice), a prev that isn't a strict ancestor of
cur, or two board files with the same sha256 unless --board-unchanged gives the reason (a job that doesn't touch the
board); the flag with boards that differ also fails; and (after 4cf6a4d) a board file that isn't its commit's board,
or (after 22f332a) a .kicad_pro or .kicad_dru beside it that isn't that commit's, unless --cur-uncommitted=<reason>
marks a test run's after files (gate_check refuses that in a job). The flag with cur's committed files, an empty
reason, or both flags together (--board-unchanged and --cur-uncommitted) also fail. The commits, the boards line
(each side's pcb, pro and dru sha256) and the board-unchanged line go in the header.

The thresholds and lists are in Scripts/pour_rules.py (DEFAULTS; each one is also an option, e.g. --miss-pct=5).
gate_check.py fails a log whose rule header isn't the defaults', so an option is for trying things, never for a job.

- Each board must have its own .kicad_pro and .kicad_dru beside it, with the same stem; without them a board fills
  differently (CheckPourGate MUST 1), so the gate refuses it (exit 2). Both are copied into <scratch>/before and
  <scratch>/after (each emptied first) and refilled there with pcbnew's ZONE_FILLER, the same KiCad for both. The
  inputs are never written; their sha256 is checked at the end.
- For every zone, per copper layer: net, layer, filled area (mm2) and island count, before and after.
- Every zone is gated (CheckPourGate MUST 4) except the nets in pour_rules.SIGNAL_POURS (empty today), which are
  reported as "info".
- A zone's layer MISSes if its island count rises or a before island now overlaps two or more after islands (a
  split), or by its layer's rule:
  - "outer" (F.Cu, B.Cu): a loss over --miss-pct of its before area or over --miss-mm2; WARN over --warn-pct or
    --warn-mm2. A new neck (below) WARNs, and MISSes on a high-current net.
  - "plane" (the inner layers, In1.Cu and In2.Cu): a loss over --plane-miss-pct (WARN over --plane-warn-pct; lead,
    2027-01-01: via antipads cost a plane about 1.5 mm2 each, so a plane has no total mm2 line), or one new void
    over --void-miss-mm2 (WARN over --void-warn-mm2; Wags's void rule, CheckPourGate MUST 3). A void is one
    connected piece of the before fill less the after fill: an antipad, a row of merged antipads, a keep-out.
  A zone that's gone is a MISS. Each row says which rule it used. An allowed net (--allow, or a row of
  --allow-file) is ALLOW: shown, with its reason, and never fails, up to the verdict its line allows.
- Neck (outer layers; CheckPourGate MUST 2): at each width w of the ladder, the pieces of at least --neck-area mm2
  left after eroding the fill by w/2, before vs after. A rise at some widths is a new neck: the copper there narrowed
  from the widest such w (the old width, "-" if past the ladder's top) to the narrowest (the new width, both
  bisected to 0.05 mm). It WARNs when the new width is under --neck-warn-mm and narrower than the old by more than
  --neck-warn-pct; on a high-current net (pour_rules.HIGH_CURRENT; the lead, 2027-01-01) that's a MISS. Because it
  compares piece counts width by width, a cut shows even where a narrower neck elsewhere in the pour was already the
  minimum. A fill that didn't change isn't measured ("same").
- Voids (inner layers): the largest new void is shown on the row with its place and the new items that touch it. A
  void that joins two or more holes of the before fill into one is an info line; on a GND plane
  (pour_rules.GND_PLANES) it WARNs when the joined hole is over --join-warn-mm2.
- For each zone layer that lost area: the after board's new tracks and vias (not in the before board, matched as
  copper_diff matches them) that reach the before fill, by net: the lost area within its copper's reach (the copper
  grown by its clearance and the zone's minimum width), and the lost pieces it touches (so a piece the fill dropped
  because the track cut it off is counted too). Lost pieces no new track or via touches are listed apart.

One line per zone layer ("ok", "WARN", "MISS", "ALLOW" or "info" for a signal pour), then "inputs unchanged: yes",
a "POURS:" count line, and "check_pours: PASS (...)" or "check_pours: FAIL (...)". Exit 1 on any MISS, 2 on a usage
error (nothing refilled).
--allow-file: a TSV of net, layer (or *), the worst verdict it allows (WARN or MISS), reason; # starts a comment.
--allow=NET[@LAYER]:reason allows up to MISS. Every allowance is printed in the header ("allowed: ...").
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
import job_guard as JG  # noqa: E402
import pour_rules as PR  # noqa: E402

SPLIT_MIN = 0.05      # mm2: an after island counts against a before island only if they share at least this
NECK_RES = 0.05
JOIN_SCAN = 40        # the largest voids of a plane row checked for joined holes
ERR = p.FromMM(0.005)
MM2 = 1e12            # nm2 per mm2
V = dict(PR.DEFAULTS)


def sh(n):
    return n.split("/")[-1]


def r(v):
    return round(p.ToMM(v), 4)


def sha16(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()[:16]


def missing_project(path):
    base = os.path.splitext(path)[0]
    return [os.path.basename(base + e) for e in (".kicad_pro", ".kicad_dru") if not os.path.exists(base + e)]


def copy_board(path, scratch, tag):
    """The board and its project files, copied under scratch/tag (emptied first) with the same stem, so LoadBoard
    reads its own net classes and custom rules and nothing left from an earlier run."""
    d = os.path.join(scratch, tag)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    stem = os.path.splitext(os.path.basename(path))[0]
    out = os.path.join(d, stem + ".kicad_pcb")
    shutil.copyfile(path, out)
    for ext in (".kicad_pro", ".kicad_dru"):
        shutil.copyfile(os.path.splitext(path)[0] + ext, os.path.join(d, stem + ext))
    return out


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


def load(path, scratch, tag, log):
    bp = copy_board(path, scratch, tag)
    b = p.LoadBoard(bp)
    p.ZONE_FILLER(b).Fill(b.Zones())
    log("%-6s %s (sha256 %s), refilled in %s" % (tag, path, sha16(path), os.path.dirname(bp)))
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


def pieces_after_erosion(fill, w):
    e = p.SHAPE_POLY_SET(fill)
    e.Deflate(p.FromMM(w / 2.0), p.CORNER_STRATEGY_ROUND_ALL_CORNERS, ERR)
    return sum(1 for k in range(e.OutlineCount()) if e.Subset(k, k + 1).Area() / MM2 >= V["neck-area"])


class Pieces:
    """pieces_after_erosion of one fill, cached by width."""
    def __init__(self, fill):
        self.fill, self.c = fill, {}

    def __call__(self, w):
        w = round(w, 4)
        if w not in self.c:
            self.c[w] = pieces_after_erosion(self.fill, w)
        return self.c[w]


def new_necks(fb, fa):
    """The new necks of a fill: [(new width, old width or None past the ladder's top)], one per run of ladder widths
    where the after fill erodes into more pieces than the before fill."""
    B, A = Pieces(fb), Pieces(fa)
    lad = PR.NECK_LADDER
    rise = [A(w) > B(w) for w in lad]
    out = []
    i = 0
    while i < len(lad):
        if not rise[i]:
            i += 1
            continue
        j = i
        while j + 1 < len(lad) and rise[j + 1]:
            j += 1
        lo, hi = (lad[i - 1] if i else 0.0), lad[i]
        while hi - lo > NECK_RES:
            mid = (lo + hi) / 2
            if A(mid) > B(mid):
                hi = mid
            else:
                lo = mid
        new = hi
        old = None
        if j < len(lad) - 1:
            lo, hi = lad[j], lad[j + 1]
            while hi - lo > NECK_RES:
                mid = (lo + hi) / 2
                if A(mid) > B(mid):
                    lo = mid
                else:
                    hi = mid
            old = lo
        out.append((new, old))
        i = j + 1
    return out


def holes_of(fill):
    hs = []
    for i in range(fill.OutlineCount()):
        for j in range(fill.HoleCount(i)):
            h = p.SHAPE_POLY_SET()
            h.AddOutline(fill.Hole(i, j))
            hs.append((h, h.BBox(), h.Area() / MM2))
    return hs


def voids_of(lost):
    """The lost region's connected pieces of at least VOID_MIN mm2: [(mm2, piece, x, y)], largest first."""
    u = p.SHAPE_POLY_SET(lost)
    u.Unfracture()
    out = []
    for k in range(u.OutlineCount()):
        q = u.Subset(k, k + 1)
        a = q.Area() / MM2
        if a >= PR.VOID_MIN:
            c = q.BBox().Centre()
            out.append((a, q, p.ToMM(c.x), p.ToMM(c.y)))
    out.sort(key=lambda t: -t[0])
    return out


def joined_holes(voids, fb, fa):
    """For the largest voids: the after hole each sits in (over half its area), if that hole joins two or more
    holes of the before fill (a void that only grows one hole isn't a join). Returns [(after hole mm2, before holes
    in it, largest before hole mm2, void mm2, x, y)], biggest hole first."""
    ha, hb = holes_of(fa), holes_of(fb)
    out = []
    for a, q, x, y in voids[:JOIN_SCAN]:
        qb = q.BBox()
        hit = None
        for h, hbx, harea in ha:
            if hbx.Intersects(qb):
                t = p.SHAPE_POLY_SET(h)
                t.BooleanIntersection(q)
                if t.Area() / MM2 > 0.5 * a:
                    hit = (h, hbx, harea)
                    break
        if hit is None:
            continue
        h, hbx, harea = hit
        inside = []
        for g, gb, garea in hb:
            if gb.Intersects(hbx):
                t = p.SHAPE_POLY_SET(g)
                t.BooleanIntersection(h)
                if t.Area() > 0:
                    inside.append(garea)
        if len(inside) >= 2 and harea > a + PR.VOID_MIN:
            out.append((harea, len(inside), max(inside), a, x, y))
    out.sort(key=lambda t: -t[0])
    return out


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


def blame(zb, lost, new_items):
    """What cut a zone layer. lost is the before fill less the after fill; its pieces are its separate outlines (an
    antipad, a track's channel, or an island the fill dropped once a track cut it off). Returns
    ([(net, tracks, track mm, vias, mm2 of the loss in its copper's reach, mm2 of the lost pieces it touches)],
    mm2 of lost pieces no new track or via touches, {net: its new copper's reach, a SHAPE_POLY_SET})."""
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
    return out, rest, {n: e for n, e in per.items()}


def touching(piece, per):
    """The nets whose new copper's reach touches piece, as 'NET (n vias, m tracks)'."""
    out = []
    pb = piece.BBox()
    for n, (nt, ln, nv, u) in per.items():
        if not u.BBox().Intersects(pb):
            continue
        x = p.SHAPE_POLY_SET(u)
        x.BooleanIntersection(piece)
        if x.Area() > 0:
            out.append("%s (%s)" % (n, ", ".join(s for s in ("%d vias" % nv if nv else "",
                                                             "%d tracks" % nt if nt else "") if s)))
    return ", ".join(out) or "no new track or via"


def parse_allow(spec, allow):
    if ":" not in spec or not spec.split(":", 1)[1].strip():
        raise ValueError("--allow needs a reason: --allow=NET[@LAYER]:reason (got %r)" % spec)
    who, why = spec.split(":", 1)
    net, _, layer = who.partition("@")
    allow[(net.strip(), layer.strip() or "*")] = ("MISS", why.strip())


def read_allow_file(path, allow):
    for ln in open(path).read().splitlines():
        if ln.strip() and not ln.lstrip().startswith("#"):
            c = ln.split("\t")
            if len(c) != 4 or c[2].strip() not in ("WARN", "MISS") or not c[3].strip() or not c[0].strip():
                raise ValueError("bad allow-file row (net, layer or *, WARN or MISS, reason): %r" % ln)
            allow[(c[0].strip(), c[1].strip() or "*")] = (c[2].strip(), c[3].strip())


def main(argv):
    try:
        argv, guard = JG.take_options(argv)
    except JG.GuardError as e:
        print("check_pours: usage error: %s" % e)
        return 2
    args = [a for a in argv[1:] if not a.startswith("-")]
    allow = {}
    scratch_opt = None
    try:
        for a in argv[1:]:
            if a.startswith("--allow="):
                parse_allow(a[len("--allow="):], allow)
            elif a.startswith("--allow-file="):
                read_allow_file(a[len("--allow-file="):], allow)
            elif a.startswith("--scratch="):
                scratch_opt = a[len("--scratch="):]
            elif a.startswith("--") and "=" in a:
                k, v = a[2:].split("=", 1)
                if k not in PR.DEFAULTS:
                    raise ValueError("unknown option --%s" % k)
                V[k] = float(v)
            elif a.startswith("-") and a not in ("-v", "--no-necks", "--keep"):
                raise ValueError("unknown option %s" % a)
    except (ValueError, OSError) as e:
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
        miss = missing_project(f)
        if miss:
            print("check_pours: usage error: %s has no %s beside it. Without its project a board fills differently "
                  "(CheckPourGate MUST 1): copy the board with its .kicad_pro and .kicad_dru, same stem"
                  % (f, " or ".join(miss)))
            return 2
    try:
        glines = JG.check(guard, before, after)
    except JG.GuardError as e:
        print("check_pours: FAIL (guard: %s)" % e)
        return 1
    necks = "--no-necks" not in argv
    h0 = (sha16(before), sha16(after))
    scratch = scratch_opt or tempfile.mkdtemp(prefix="check_pours_")
    os.makedirs(scratch, exist_ok=True)
    print("check_pours: KiCad %s, pcbnew ZONE_FILLER on scratch copies" % p.GetBuildVersion())
    for ln in PR.header_lines(V, necks) + glines:
        print(ln)
    for (n, L), (mx, why) in sorted(allow.items()):
        print("allowed: %s on %s up to %s: %s" % (n, "every layer" if L == "*" else L, mx, why))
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

    def gated(net, cls):
        if net in PR.SIGNAL_POURS:
            return None
        if net in PR.HIGH_CURRENT:
            return "gated, high-current"
        return "gated (class %s)" % (cls or "none")

    print("%-5s %-14s %-7s %10s %10s %9s %8s %-9s %-15s %-5s %s" % ("", "net", "layer", "before", "after", "mm2",
                                                                    "%", "islands", "neck / void", "rule", "zone"))
    misses, warns, allowed, ngated, sig = [], [], [], 0, 0
    for k in sorted(set(zb) | set(za)):
        b0, a0 = zb.get(k), za.get(k)
        x = b0 or a0
        why_g = gated(x.net, x.cls)
        plane = x.layer not in ("F.Cu", "B.Cu")
        al = allow.get((x.net, x.layer), allow.get((x.net, "*")))
        if b0 is None:
            print("info  %-14s %-7s %10s %10.2f %9s %8s %-9s %-15s %-5s %s   (new zone)" % (
                x.net, x.layer, "-", a0.area, "", "", "- -> %d" % a0.islands, "", "-", x.name))
            continue
        aa = a0.area if a0 else 0.0
        loss = b0.area - aa
        pct = 100.0 * loss / b0.area if b0.area > 0 else 0.0
        lost = p.SHAPE_POLY_SET(b0.fill)
        if a0 is not None:
            lost.BooleanSubtract(a0.fill)
        lost_a = lost.Area() / MM2
        changed = a0 is None or lost_a > 1e-6
        if a0 is not None and not changed:
            gain = p.SHAPE_POLY_SET(a0.fill)
            gain.BooleanSubtract(b0.fill)
            changed = gain.Area() / MM2 > 1e-6
        split = 0
        why, warns_here, extra_lines = [], [], []
        col = "same" if not changed else "-"
        if a0 is None:
            why = ["zone gone"]
        else:
            split = split_of(b0.fill, a0.fill) if changed else 1
            if a0.islands > b0.islands or split >= 2:
                why.append("split (islands %d -> %d%s)" % (b0.islands, a0.islands,
                                                          ", one before island now in %d" % split if split >= 2
                                                          else ""))
            if plane:
                if pct > V["plane-miss-pct"] + 1e-9:
                    why.append("lost %.2f mm2 (%.2f %%)" % (loss, pct))
                elif pct > V["plane-warn-pct"] + 1e-9:
                    warns_here.append("lost %.2f mm2 (%.2f %%)" % (loss, pct))
            else:
                if loss > V["miss-mm2"] + 1e-9 or pct > V["miss-pct"] + 1e-9:
                    why.append("lost %.2f mm2 (%.2f %%)" % (loss, pct))
                elif loss > V["warn-mm2"] + 1e-9 or pct > V["warn-pct"] + 1e-9:
                    warns_here.append("lost %.2f mm2 (%.2f %%)" % (loss, pct))
        per = {}
        if changed and (lost_a > 0.01 or split >= 2 or a0 is None):
            nets, rest, per = blame(b0, lost, new)
            for n, nt, ln, nv, ar, tp in nets:
                extra_lines.append("        cut by %-14s %2d tracks %7.1f mm, %2d vias: %8.2f mm2 of the loss in its "
                                   "reach, %8.2f mm2 in the lost pieces it touches" % (n, nt, ln, nv, ar, tp))
            if lost_a > 0.01:
                extra_lines.append("        lost %.2f mm2 in all (the fill also gains where copper left); %.2f mm2 of "
                                   "it in pieces no new track or via touches (a pad, zone or rule change)"
                                   % (lost_a, rest))
        if plane and a0 is not None and changed:
            vs = voids_of(lost)
            if vs:
                va, vq, vx, vy = vs[0]
                col = "void %.2f" % va
                extra_lines.append("        largest void %.2f mm2 at (%.1f, %.1f), touched by %s (%d voids, %.2f mm2)"
                                   % (va, vx, vy, touching(vq, per), len(vs), sum(t[0] for t in vs)))
                vtxt = "one void %.2f mm2 at (%.1f, %.1f)" % (va, vx, vy)
                if va > V["void-miss-mm2"] + 1e-9:
                    why.append(vtxt)
                elif va > V["void-warn-mm2"] + 1e-9:
                    warns_here.append(vtxt)
                js = joined_holes(vs, b0.fill, a0.fill)
                if js:
                    ha, nh, hb, jv, jx, jy = js[0]
                    extra_lines.append("        joins holes: a void of %.2f mm2 at (%.1f, %.1f) joins %d holes "
                                       "(largest %.2f mm2) into one of %.2f mm2 (%d such voids)"
                                       % (jv, jx, jy, nh, hb, ha, len(js)))
                    if x.net in PR.GND_PLANES and ha > V["join-warn-mm2"] + 1e-9:
                        warns_here.append("a void at (%.1f, %.1f) joins %d holes (largest %.2f mm2) into one of "
                                          "%.2f mm2" % (jx, jy, nh, hb, ha))
        if necks and not plane and a0 is not None and changed:
            nn = new_necks(b0.fill, a0.fill)
            flagged = []
            for nw, old in nn:
                ob = old if old is not None else PR.NECK_LADDER[-1]
                if nw < V["neck-warn-mm"] - 1e-9 and nw < ob * (1 - V["neck-warn-pct"] / 100.0) - 1e-9:
                    flagged.append((nw, old, ob))
            show = min(flagged) if flagged else (min(nn) if nn else None)
            if show:
                col = "%s -> %.2f" % ("%.2f" % show[1] if show[1] is not None else "-", show[0])
            if flagged:
                nw, old, ob = min(flagged)
                t = "neck %s -> %.2f mm (%.0f %% narrower)" % ("%.2f" % old if old is not None else
                                                               "none up to %g" % ob, nw, 100.0 * (1 - nw / ob))
                if x.net in PR.HIGH_CURRENT:
                    why.append(t + ", high-current net")
                else:
                    warns_here.append(t)
        elif not necks and not plane:
            col = "off"
        warn = bool(warns_here)
        if not why_g:
            st = "info"
            sig += 1
        elif al is not None and (why or warn) and (al[0] == "MISS" or not why):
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
        if why_g:
            ngated += 1
        note = ""
        if st == "info" and (why or warn):
            note = "   (signal pour, not gated: %s)" % "; ".join(why or warns_here)
        elif st == "ALLOW":
            note = "   (allowed: %s; would be %s)" % (al[1], "MISS: " + "; ".join(why) if why else
                                                     "WARN: " + "; ".join(warns_here))
        elif st == "MISS":
            note = "   " + "; ".join(why) + ("   (allowed up to WARN only)" if al is not None else "")
        elif st == "WARN":
            note = "   " + "; ".join(warns_here)
        print("%-5s %-14s %-7s %10.2f %10.2f %+9.2f %+7.2f%% %-9s %-15s %-5s %s%s" % (
            st, x.net, x.layer, b0.area, aa, -loss, -pct, "%d -> %s" % (b0.islands, a0.islands if a0 else "-"),
            col, "plane" if plane else "outer", x.name, note))
        if verbose:
            print("        power: %s" % (why_g or "no (a signal pour)"))
        for ln in extra_lines:
            print(ln)
    ok_inputs = (sha16(before), sha16(after)) == h0
    print("inputs unchanged: %s" % ("yes" if ok_inputs else "NO"))
    if not scratch_opt and "--keep" not in argv:
        shutil.rmtree(scratch, ignore_errors=True)
    print("POURS: %d zone layers, %d gated, %d signal; MISS %d, WARN %d, allowed %d" % (
        len(set(zb) | set(za)), ngated, sig, len(misses), len(warns), len(allowed)))
    if not ok_inputs:
        misses.append("an input file changed during the run")
    if misses:
        print("check_pours: FAIL (%s)" % " | ".join(misses))
        return 1
    print("check_pours: PASS (%d gated zone layers%s%s)" % (
        ngated, ", WARN: " + ", ".join(warns) if warns else "", ", allowed: " + ", ".join(allowed) if allowed else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
