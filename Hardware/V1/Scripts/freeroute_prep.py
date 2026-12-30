#!/usr/bin/env python3
"""MainBoardFreeroute (2026-12-30): prepare the routed board for Freerouting 2.6.0 and write its Specctra DSN.

    freeroute_prep.py <in.kicad_pcb> <out.kicad_pcb> <out.dsn> [--split=fcu|both] [--protect=rules|all]

KiCad's bundled Python (pcbnew). Reads the board, never the repo copy in place.

1. Removes the copper the checker found wrong on d18acdb (REMOVE below): the PACK_PROT neck (every PACK_PROT track
   under the 1.0 mm class width) and the USB_3V3 neck (under 0.4 mm). Refills the zones and saves <out.kicad_pcb>.
2. Exports the DSN with pcbnew.ExportSpecctraDSN and rewrites it for this board's rules:
   - In1 and In2 become power layers: Freerouting routes no tracks there and joins plane nets through vias.
   - Outer-layer pours: the zone OUTLINES KiCad exports become the actual FILLED copper (each fill island its own
     conduction area), so a pad counts as joined to a pour only where the fill really reaches it.
   - The four Zio socket fan-out zones (route_board.fanout_zones) become keep-outs on F.Cu and B.Cu, and every
     socket pad (J1502-J1505) is taken out of its net, so the 61 deferred stubs stay unrouted.
   - Existing copper: the guarded nets (R5), WSn_PWR and the fan-out anchor vias are always (type protect), so
     Freerouting can't move or rip them. With --protect=all, every existing track and via is protected too.
   - Net classes rebuilt from route_board.wclass(): signal and high-Z 0.15 mm with 0.45/0.2 or 0.6/0.3 vias; supply
     0.4 mm; Power 1.0 mm, BRAKE_PWR 2.0 mm, 0.25 mm clearance and 0.8/0.4 vias; WSn_LDO 1.0 mm. Guarded nets: 0.65 mm
     clearance (R5's band, against every net), F.Cu only except K_BUF. R3: a 1.0 mm class_class clearance between the
     high-Z and the Power classes. R2: split-sensitive nets (analog, fast clocks, SPI) on F.Cu only (--split=fcu,
     default), so no new split-net copper goes on B.Cu.
"""
import functools
import json
import math
import os
import re
import sys

import pcbnew as p
print = functools.partial(print, flush=True)

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
OPTS = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
SRC, OUT_PCB, OUT_DSN = ARGS
sys.argv = [sys.argv[0], "--board=" + SRC]          # route_board reads its options at import
sys.path.insert(0, HERE)
import route_board as RB    # noqa: E402

SPLIT_MODE = OPTS.get("split", "fcu")
PROTECT = OPTS.get("protect", "rules")
EXTRA_REMOVE = set(OPTS["remove"].split(",")) if OPTS.get("remove") else set()   # net:width pairs, e.g. 3V3:0.4

# net short name -> remove every track narrower than this (mm)
REMOVE = {} if OPTS.get("remove") == "none" else {"PACK_PROT": 1.0, "USB_3V3": 0.4}   # --remove=none: a later pass
for e in EXTRA_REMOVE - {"none"}:
    n, w = e.split(":")
    REMOVE[n] = float(w)

b = p.LoadBoard(SRC)
short = RB.short
gone = {}
dead = []
for t in list(b.GetTracks()):
    if t.Type() != p.PCB_TRACE_T:
        continue
    n = short(t.GetNetname())
    if n in REMOVE and p.ToMM(t.GetWidth()) < REMOVE[n] - 1e-6:
        gone.setdefault(n, [0, 0.0])
        gone[n][0] += 1
        gone[n][1] += p.ToMM(t.GetLength())
        dead.append(t)
# --clear=x:y:r:NET+NET[:vias];... (board mm): delete the listed nets' tracks (and vias, or with "vias" only vias)
# whose copper comes within r of the point, so Freerouting routes those joins again. Never a guarded net (R5).
VIA_KEEP = []        # (x, y, r) board mm: via keep-outs written into the DSN for the repairs
for spec in [c for c in OPTS.get("clear", "").split(";") if c]:
    f_ = spec.split(":")
    cx, cy, cr, nets_ = float(f_[0]), float(f_[1]), float(f_[2]), set(f_[3].split("+"))
    mode = f_[4] if len(f_) > 4 else "tracks"
    assert not (nets_ & (RB.GUARDED | RB.GUARDED_2L)), "never clear guarded-net copper"
    c = p.VECTOR2I(p.FromMM(cx + RB.OX), p.FromMM(cy + RB.OY))
    n_ = 0
    for t in list(b.GetTracks()):
        if short(t.GetNetname()) not in nets_ and "*" not in nets_:
            continue
        if short(t.GetNetname()) in RB.GUARDED | RB.GUARDED_2L:
            continue
        isv = t.Type() == p.PCB_VIA_T
        if mode == "vias" and not isv:
            continue
        if isv:
            d = math.hypot(t.GetPosition().x - c.x, t.GetPosition().y - c.y) - t.GetWidth(p.F_Cu) / 2
        else:
            d = p.SEG(t.GetStart(), t.GetEnd()).Distance(c) - t.GetWidth() / 2
        if d <= p.FromMM(cr) and t.m_Uuid.AsString() not in {x.m_Uuid.AsString() for x in dead}:
            dead.append(t)
            n_ += 1
    if mode == "vias":
        VIA_KEEP.append((cx, cy, cr))
    print("clear (%.2f, %.2f) r %.2f %s %s: %d items" % (cx, cy, cr, "+".join(sorted(nets_)), mode, n_))
for t in dead:
    b.Delete(t)

b.BuildConnectivity()
dead2 = []
for v in list(b.GetTracks()):
    if v.Type() == p.PCB_VIA_T and short(v.GetNetname()) in REMOVE:
        c = b.GetConnectivity()
        if len(list(c.GetConnectedItems(v))) == 0:
            dead2.append(v)
            gone.setdefault(short(v.GetNetname()), [0, 0.0])
            gone[short(v.GetNetname())].append("via")
for v in dead2:
    b.Delete(v)
for n, g in sorted(gone.items()):
    print("removed %s: %d tracks, %.1f mm%s" % (n, g[0], g[1], (", %d lone vias" % g.count("via")) if "via" in g else ""))


# ---------------------------------------------------------------- contacts Freerouting can see
# KiCad joins copper that overlaps. Freerouting joins a trace to another trace only where they share a corner, and to
# a pad or via only where a trace's end lies inside it. route_board.py joins a new path wherever it meets its island,
# often in the middle of a track, so without this Freerouting sees ~1,500 "unrouted" items on a board KiCad calls
# joined. For every same-net, same-layer meeting we split the met track there and, where the end isn't on the met
# track's centre line, add a link from the end to the split point. The link lies inside copper that's already there
# (within the met track's half-width), so no copper moves and nothing new reaches past the old outline.
LINK_W = 100000                  # nm: the scaffold links to pad and via centres (deleted again after the import)
SCAFFOLD = []                    # (net code, layer, start, end) of every link added here


def norm_contacts(b):
    """Pure-Python geometry (nm integers), applied to the board at the end. Returns (splits, links)."""
    CELL = 2000000                                     # 2 mm buckets

    def dist(a, c):
        return math.hypot(a[0] - c[0], a[1] - c[1])

    def proj(a, c, e):
        dx, dy = c[0] - a[0], c[1] - a[1]
        L2 = dx * dx + dy * dy
        if L2 == 0:
            return a
        u = max(0.0, min(1.0, ((e[0] - a[0]) * dx + (e[1] - a[1]) * dy) / L2))
        return (int(round(a[0] + u * dx)), int(round(a[1] + u * dy)))

    by = {}
    for t in b.GetTracks():
        if t.Type() == p.PCB_TRACE_T:
            by.setdefault((t.GetNetCode(), t.GetLayer()), []).append(t)
    vby = {}
    for v in b.GetTracks():
        if v.Type() == p.PCB_VIA_T:
            c = v.GetPosition()
            vby.setdefault(v.GetNetCode(), []).append(((c.x, c.y), v.GetWidth(p.F_Cu) / 2))
    pby = {}
    for fp in b.GetFootprints():
        for pd in fp.Pads():
            if pd.GetNetCode() > 0:
                pby.setdefault(pd.GetNetCode(), []).append(pd)
    nsplit = nlink = 0
    import time as _t
    _t0 = _t.time()
    for (net, lay), objs in by.items():
        nm = short(b.FindNet(net).GetNetname())
        if nm in RB.GUARDED | RB.GUARDED_2L or re.match(r"^WS[1-4]_PWR$", nm):
            continue                 # left exactly as they are (R5): complete, so Freerouting needs no contacts there
        if "debug" in OPTS:
            print("  ...", net, lay, len(objs), "%.1f" % (_t.time() - _t0))
        _t0 = _t.time()
        S = []                       # [s, e, w, obj]
        for t in objs:
            S.append([(t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y), t.GetWidth(), t])
        corners = {}
        buckets = {}

        def index(i):
            s_, e_ = S[i][0], S[i][1]
            corners.setdefault(s_, set()).add(i)
            corners.setdefault(e_, set()).add(i)
            r = S[i][2]
            for bx in range(int((min(s_[0], e_[0]) - r) // CELL), int((max(s_[0], e_[0]) + r) // CELL) + 1):
                for byy in range(int((min(s_[1], e_[1]) - r) // CELL), int((max(s_[1], e_[1]) + r) // CELL) + 1):
                    buckets.setdefault((bx, byy), set()).add(i)

        def unindex_end(i, pt):
            corners[pt].discard(i)

        for i in range(len(S)):
            index(i)

        def near(pt):
            return buckets.get((int(pt[0] // CELL), int(pt[1] // CELL)), ())

        par = list(range(len(S)))

        def find(i):
            while par[i] != i:
                par[i] = par[par[i]]
                i = par[i]
            return i

        def union(i, j):
            a, c = find(i), find(j)
            if a != c:
                par[a] = c

        for pt, ids in corners.items():
            ids = list(ids)
            for i in ids[1:]:
                union(ids[0], i)

        def connected(E, j):
            """Already joined for Freerouting: E is a corner of a track in j's corner-connected group."""
            return any(find(t) == find(j) for t in corners.get(E, ()))

        def add(seg):
            S.append(seg)
            par.append(len(S) - 1)
            index(len(S) - 1)
            return len(S) - 1

        def split(j, P):
            old = S[j][1]
            unindex_end(j, old)
            S[j][1] = P
            corners.setdefault(P, set()).add(j)
            union(j, add([P, old, S[j][2], None]))

        k = 0
        while k < len(S):
            A = S[k]
            for E in (A[0], A[1]):
                for j in list(near(E)):
                    if j == k:
                        continue
                    B = S[j]
                    if E == B[0] or E == B[1]:
                        continue
                    P = proj(B[0], B[1], E)
                    if dist(P, E) > B[2] / 2:
                        continue
                    if connected(E, j):
                        continue
                    if dist(P, B[0]) < 1000 or dist(P, B[1]) < 1000:
                        P = B[0] if dist(P, B[0]) <= dist(P, B[1]) else B[1]
                        if dist(P, E) > max(A[2], B[2]) / 2:
                            continue
                    else:
                        split(j, P)
                        nsplit += 1
                    if P != E:
                        n_ = add([E, P, LINK_W, None, True])
                        union(n_, j)
                        union(n_, k)
                        nlink += 1
                    else:
                        union(k, j)
            k += 1
        # vias and pads: a track whose copper meets a via or pad of its net, but with no end or corner inside it,
        # gets a corner at the point nearest the via's or pad's centre; where that point is still outside, a thin link
        # from there to the centre
        drills = [(c, r, None) for c, r in vby.get(net, [])]
        for pd in pby.get(net, []):
            if pd.IsOnLayer(lay) and pd.FlashLayer(lay):
                c0 = pd.GetPosition()
                drills.append(((c0.x, c0.y), None, pd.GetEffectiveShape(lay)))
        for c, r, shp in drills:
            def inside(pt):
                return dist(pt, c) <= r if shp is None else shp.Collide(p.VECTOR2I(*pt), 0)
            cand = set()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    cand |= buckets.get((int(c[0] // CELL) + dx, int(c[1] // CELL) + dy), set())
            for j in sorted(cand):
                B = S[j]
                if inside(B[0]) or inside(B[1]):
                    continue
                if shp is None:
                    P = proj(B[0], B[1], c)
                    if dist(P, c) > r + B[2] / 2:
                        continue
                else:
                    if not shp.Collide(p.SEG(p.VECTOR2I(*B[0]), p.VECTOR2I(*B[1])), int(B[2] // 2)):
                        continue
                    P = proj(B[0], B[1], c)
                if dist(P, B[0]) < 1000:
                    P = B[0]
                elif dist(P, B[1]) < 1000:
                    P = B[1]
                else:
                    split(j, P)
                    nsplit += 1
                if not inside(P):
                    union(add([P, c, LINK_W, None, True]), j)
                    nlink += 1
        # apply
        for seg in S:
            s_, e_, w, obj = seg[:4]
            if len(seg) > 4:
                SCAFFOLD.append((net, lay, s_, e_))
            if obj is not None:
                if (obj.GetEnd().x, obj.GetEnd().y) != e_:
                    obj.SetEnd(p.VECTOR2I(*e_))
                continue
            like = objs[0]
            t = p.PCB_TRACK(b)
            t.SetStart(p.VECTOR2I(*s_))
            t.SetEnd(p.VECTOR2I(*e_))
            t.SetWidth(int(w))
            t.SetLayer(lay)
            t.SetNetCode(net)
            b.Add(t)
    # a via that overlaps a pad of its net (route_board's plane vias sit at the pad's edge, with no track): Freerouting
    # joins a via and a pad only when the pad's centre is inside the via (tested), so a thin link from the via's centre
    # to the pad's centre
    nvp = 0
    for v in b.GetTracks():
        if v.Type() != p.PCB_VIA_T or v.GetNetCode() <= 0 or short(v.GetNetname()) in RB.GUARDED | RB.GUARDED_2L:
            continue
        c = v.GetPosition()
        r = v.GetWidth(p.F_Cu) // 2
        for pd in pby.get(v.GetNetCode(), []):
            q = pd.GetPosition()
            if abs(q.x - c.x) > 6000000 or abs(q.y - c.y) > 6000000:
                continue
            for lay in (p.F_Cu, p.B_Cu):
                if not (pd.IsOnLayer(lay) and pd.FlashLayer(lay)):
                    continue
                shp = pd.GetEffectiveShape(lay)
                if shp.Collide(c, r) and math.hypot(q.x - c.x, q.y - c.y) > r - 1000:
                    t = p.PCB_TRACK(b)
                    t.SetStart(c)
                    t.SetEnd(q)
                    t.SetWidth(LINK_W)
                    t.SetLayer(lay)
                    t.SetNetCode(v.GetNetCode())
                    b.Add(t)
                    SCAFFOLD.append((v.GetNetCode(), lay, (c.x, c.y), (q.x, q.y)))
                    nvp += 1
                    break
    print("contacts for Freerouting: %d tracks split, %d links inside existing copper, %d via-pad links"
          % (nsplit, nlink, nvp))


norm_contacts(b)
json.dump([[b.FindNet(n).GetNetname(), b.GetLayerName(L), list(s_), list(e_)] for n, L, s_, e_ in SCAFFOLD],
          open(os.path.splitext(OUT_DSN)[0] + "-scaffold.json", "w"))
print("scaffold links (deleted after the import): %d" % len(SCAFFOLD))
p.ZONE_FILLER(b).Fill(b.Zones())
p.SaveBoard(OUT_PCB, b)
b = p.LoadBoard(OUT_PCB)
assert p.ExportSpecctraDSN(b, OUT_DSN)
txt = open(OUT_DSN).read()

# ---------------------------------------------------------------- helpers
def kx(v):                      # KiCad internal units -> DSN um (resolution um 10: 0.1 um steps)
    return "%.1f" % (v / 1000.0)


def ky(v):
    return "%.1f" % (-v / 1000.0)


def q(name):
    return '"%s"' % name if re.search(r'[\s()"{}]', name) or "/" in name else name


def block_end(s, i):
    """Index just past the balanced s-expression starting at s[i] == '('."""
    d = 0
    j = i
    instr = False
    while True:
        c = s[j]
        if c == '"':
            instr = not instr
        elif not instr:
            if c == "(":
                d += 1
            elif c == ")":
                d -= 1
                if d == 0:
                    return j + 1
        j += 1


# ---------------------------------------------------------------- layers
for L in ("In1.Cu", "In2.Cu"):
    txt, n = re.subn(r"(\(layer %s\s*\(type )signal\)" % re.escape(L), r"\1power)", txt)
    assert n == 1, L

# ---------------------------------------------------------------- outer-layer planes -> filled copper
s0 = txt.index("(structure")
s1 = block_end(txt, s0)
st = txt[s0:s1]
out, i = [], 0
removed_planes = 0
for m in re.finditer(r"\(plane ", st):
    pass
pos = 0
pieces = []
while True:
    k = st.find("(plane ", pos)
    if k < 0:
        pieces.append(st[pos:])
        break
    e = block_end(st, k)
    blk = st[k:e]
    lay = re.search(r"\(polygon (\S+) ", blk).group(1)
    pieces.append(st[pos:k])
    if lay in ("F.Cu", "B.Cu"):
        removed_planes += 1
        # drop it, and the whitespace after
        pos = e
        while pos < len(st) and st[pos] in " \n":
            pos += 1
        pieces.append("    ")
    else:
        pieces.append(blk)
        pos = e
st = "".join(pieces)
fills = []
nfill = 0
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetNetCode() <= 0:
        continue
    for L, LN in ((p.F_Cu, "F.Cu"), (p.B_Cu, "B.Cu")):
        if not z.IsOnLayer(L):
            continue
        ps = p.SHAPE_POLY_SET(z.GetFilledPolysList(L))
        if ps.OutlineCount() == 0:
            continue
        ps.Fracture()
        for oi in range(ps.OutlineCount()):
            ol = ps.Outline(oi)
            pts = [ol.CPoint(k) for k in range(ol.PointCount())]
            if len(pts) < 3:
                continue
            pts.append(pts[0])
            coords = "  ".join("%s %s" % (kx(v.x), ky(v.y)) for v in pts)
            fills.append("    (plane %s (polygon %s 0  %s))\n" % (q(z.GetNetname()), LN, coords))
            nfill += 1
print("outer-layer pours: %d zone outlines replaced by %d fill islands" % (removed_planes, nfill))

# fan-out keep-outs (board mm + page offset -> KiCad mm -> DSN um)
keep = []
KEEP_IN = 0.14      # mm: the keep-out is the zone less this, so a via 0.4 mm outside (an anchor) doesn't count as a
                    # clearance violation at load (Freerouting then ignores its contacts); new copper still keeps
                    # 0.15 - 0.14 = 0.01 mm outside the zone, which check_routing FANOUT tests
for ref, x0, y0, x1, y1 in RB.fanout_zones(b):
    x0, y0, x1, y1 = x0 + KEEP_IN, y0 + KEEP_IN, x1 - KEEP_IN, y1 - KEEP_IN
    X0, X1 = (x0 + RB.OX) * 1000, (x1 + RB.OX) * 1000
    Y0, Y1 = -(y0 + RB.OY) * 1000, -(y1 + RB.OY) * 1000
    for LN in ("F.Cu", "B.Cu"):
        keep.append('    (keepout "fanout_%s" (rect %s %.1f %.1f %.1f %.1f))\n' % (ref, LN, X0, Y1, X1, Y0))
for k_, (cx, cy, cr) in enumerate(VIA_KEEP):
    for LN in ("F.Cu", "B.Cu"):
        keep.append('    (via_keepout "repair_%d" (circle %s %.1f %.1f %.1f))\n' % (k_, LN, 2000 * cr, (cx + RB.OX) * 1000,
                                                                         -(cy + RB.OY) * 1000))
# KiCad exports every rule area as a keep-out. The In2 "no fill" areas over the header pins restrict only In2's pour
# (not tracks or vias), and In1/In2 carry no routing here, so drop the structure-level keep-outs on those layers.
pieces, pos, nko = [], 0, 0
while True:
    k = st.find("(keepout ", pos)
    if k < 0:
        pieces.append(st[pos:])
        break
    e = block_end(st, k)
    blk = st[k:e]
    pieces.append(st[pos:k])
    if re.search(r"\((polygon|rect|circle|path) In[12]\.Cu ", blk):
        nko += 1
        pos = e
        while pos < len(st) and st[pos] in " \n":
            pos += 1
        pieces.append("    ")
    else:
        pieces.append(blk)
        pos = e
st = "".join(pieces)
print("In1/In2 keep-outs dropped (no-fill rule areas, or the inner-layer copies of an all-layer one): %d" % nko)
k = st.index("    (via ")
st = st[:k] + "".join(fills) + "".join(keep) + st[k:]
# signal via 0.45/0.2 (JLC's no-extra-cost floor for a 0.2 mm hole)
st = st.replace('(via "Via[0-3]_600:300_um"', '(via "Via[0-3]_450:200_um" "Via[0-3]_600:300_um"', 1)
txt = txt[:s0] + st + txt[s1:]

# library: the 0.45/0.2 via padstack
k = txt.index('    (padstack "Via[0-3]_600:300_um"')
txt = txt[:k] + ('    (padstack "Via[0-3]_450:200_um"\n' + "".join(
    "      (shape (circle %s 450))\n" % L for L in ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu")) +
    "      (attach off)\n    )\n") + txt[k:]

# ---------------------------------------------------------------- network: socket pins out, classes rebuilt
n0 = txt.index("(network")
n1 = block_end(txt, n0)
nw = txt[n0:n1]
c0 = nw.index("    (class ")
nets_part = nw[:c0]
SOCK = re.compile(r"\s(J150[2-5])-[0-9A-Za-z]+(?=[\s)])")
nsock = len(SOCK.findall(nets_part))
nets_part = SOCK.sub("", nets_part)
nets_part = re.sub(r"\n\s*\(pins\s*\)", "", nets_part)       # a pins list left empty
print("socket pins taken out of their nets: %d" % nsock)
names = re.findall(r'\(net ("[^"]*"|\S+)\n', nets_part)
names = [n.strip('"') for n in names]


def split_net(s):
    return bool(RB.ANALOG_RE.match(s)) or s in RB.FAST_CLK or bool(RB.SPI_RE.match(s))


# Which nets KiCad calls incomplete (pads, less the socket pads, and vias in more than one connected group). Only these
# are routed; every other net goes in a *_done class that Freerouting ignores (--router.autorouter.ignore_net_classes),
# so it adds no copper to a net that's already joined. (Freerouting treats a contact at a pre-existing clearance
# violation as missing, e.g. R5's own-pad waivers, and would otherwise "join" such nets again.)
b.BuildConnectivity()
conn = b.GetConnectivity()
incomplete = {}
nodes = {}
for fp in b.GetFootprints():
    if fp.GetReference() in RB.FANOUT_SOCKETS:
        continue
    for pd in fp.Pads():
        if pd.GetNetCode() > 0:
            nodes.setdefault(pd.GetNetCode(), []).append(pd)
for v in b.GetTracks():
    if v.Type() == p.PCB_VIA_T and v.GetNetCode() > 0:
        nodes.setdefault(v.GetNetCode(), []).append(v)
for nc, its in nodes.items():
    ids = {it.m_Uuid.AsString(): k for k, it in enumerate(its)}
    par = list(range(len(its)))

    def fnd(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    for k, it in enumerate(its):
        for o in conn.GetConnectedItems(it):
            j = ids.get(o.m_Uuid.AsString())
            if j is not None:
                par[fnd(k)] = fnd(j)
    ng = len({fnd(k) for k in range(len(its))})
    if ng > 1:
        incomplete[b.FindNet(nc).GetNetname()] = ng - 1
print("KiCad: %d nets incomplete, %d joins needed (socket pads left out)" % (len(incomplete), sum(incomplete.values())))
json.dump(incomplete, open(os.path.splitext(OUT_DSN)[0] + "-incomplete.json", "w"), indent=0, sort_keys=True)

# --free=sig,s4: existing copper of these classes (exactly these names: no aggressor, split, high-Z, guarded or Power
# class) may be ripped up and rerouted by Freerouting; every other net's copper stays protected.
FREE = set(OPTS["free"].split(",")) if OPTS.get("free") else set()     # or ALL: all but guarded and WSn_PWR


def base(c):
    return c.replace("_done", "").replace("_ag", "")


FREE_NETS = set()
groups = {}
for full in names:
    s = short(full)
    if s.startswith("unconnected-"):
        cls = "sig"
    elif s in RB.GUARDED_2L:
        cls = "guard2l"
    elif s in RB.GUARDED:
        cls = "guard"
    elif re.match(r"^WS[1-4]_PWR$", s):
        cls = "wspwr"
    else:
        cls = RB.wclass(full)
        if cls == "sig" and split_net(s) and SPLIT_MODE == "fcu":
            cls = "split"
        if cls == "hz" and split_net(s) and SPLIT_MODE == "fcu":
            cls = "hzsplit"
        if RB.aggressor(s):
            cls += "_ag"
    if cls in FREE or ("ALL" in FREE and base(cls) not in ("guard", "guard2l", "wspwr")):
        FREE_NETS.add(full)          # free to move: its copper is (type route) and the class is routed
    elif full not in incomplete:
        cls += "_done"
    groups.setdefault(cls, []).append(full)
V45, V60, V80 = '"Via[0-3]_450:200_um"', '"Via[0-3]_600:300_um"', '"Via[0-3]_800:400_um"'
CL = {   # class: (width um, clearance um, vias, layers or None)
    "sig": (150, 150, [V45, V60], None),
    "split": (150, 150, [V45, V60], ["F.Cu"]),
    "hz": (150, 150, [V45, V60], None),
    "hzsplit": (150, 150, [V45, V60], ["F.Cu"]),
    "s4": (400, 150, [V60], None),
    "p02": (1000, 250, [V80], None), "p04": (1000, 250, [V80], None),
    "p10": (1000, 250, [V80], None),
    "p20": (2000, 250, [V80], None),
    "w10": (1000, 150, [V80], None),
    "wspwr": (400, 150, [V60], ["F.Cu"]),
    "guard": (200, 150, [V60], ["F.Cu"]),
    "guard2l": (200, 150, [V60], None),
}


cls_txt = []
for cls, nets in sorted(groups.items()):
    w, c, vias, lays = CL[base(cls)]
    body = "    (class %s %s\n      (circuit\n        (use_via %s)\n" % (cls, " ".join(q(n) for n in nets), " ".join(vias))
    if lays:
        body += "        (use_layer %s)\n" % " ".join(lays)
    body += "      )\n      (rule\n        (width %d)\n        (clearance %d)\n      )\n    )\n" % (w, c)
    cls_txt.append(body)
    print("class %-12s %4d nets: width %d, clearance %d, vias %s%s" % (cls, len(nets), w, c, " ".join(vias),
                                                                        (", layers " + " ".join(lays)) if lays else ""))


def cc(a, c2, clr):
    cls_txt.append("    (class_class (classes %s %s)\n      (rule (clearance %d))\n    )\n" % (a, c2, clr))


# R3: high-Z nets 1.0 mm from Power-class copper
for a in [c for c in groups if base(c) in ("hz", "hzsplit")]:
    for c2 in [c for c in groups if base(c) in ("p10", "p20")]:
        cc(a, c2, 1000)
# R5: guarded nets 0.15 + 0.5 mm from the aggressors (pads, tracks, vias, pours); K_BUF is also high-Z (R3), so
# every guarded class keeps 1.0 mm from Power-class copper
for a in [c for c in groups if base(c) in ("guard", "guard2l")]:
    for c2 in [c for c in groups if "_ag" in c or base(c) in ("p10", "p20")]:
        cc(a, c2, 1000 if base(c2) in ("p10", "p20") else 650)
IGNORE = sorted(c for c in groups if c.endswith("_done"))
open(os.path.splitext(OUT_DSN)[0] + "-ignore.txt", "w").write(",".join(IGNORE) + "\n")
print("ignored classes (already joined): %s" % ",".join(IGNORE))
nw = nets_part + "".join(cls_txt) + "  )"
txt = txt[:n0] + nw + txt[n1:]

# ---------------------------------------------------------------- wiring: protection
w0 = txt.index("(wiring")
w1 = block_end(txt, w0)
wr = txt[w0:w1]
zones = RB.fanout_zones(b)
sock_nets = set()
for fp in b.GetFootprints():
    if fp.GetReference() in RB.FANOUT_SOCKETS:
        for pd in fp.Pads():
            if pd.GetNetCode() > 0:
                sock_nets.add(pd.GetNetname())
protect_nets = {n for n in names if short(n) in RB.GUARDED | RB.GUARDED_2L or re.match(r"^WS[1-4]_PWR$", short(n))}
npro = nrt = 0
outl = ["(wiring\n"]
i = wr.index("(", 1)
while True:
    e = block_end(wr, i)
    it = wr[i:e]
    m = re.search(r'\(net ("[^"]*"|[^)\s]+)\)', it)
    net = m.group(1).strip('"')
    pro = (PROTECT == "all" and net not in FREE_NETS) or net in protect_nets
    if not pro and it.startswith("(via") and net in sock_nets:
        xy = re.search(r'_um"\s+(-?[\d.]+)\s+(-?[\d.]+)', it)
        x, y = float(xy.group(1)) / 1000 - RB.OX, -float(xy.group(2)) / 1000 - RB.OY
        if RB.zone_dist(x, y, zones) <= RB.ANCHOR_REACH + 0.5:
            pro = True                                  # a fan-out end point (anchor or the routed via)
    it = re.sub(r"\s*\(type \w+\)", "", it).rstrip()
    assert it.endswith(")")
    tail = "(type protect))" if pro else "(type route))"
    mp = re.match(r"\(wire \(path (\S+) ([\d.]+)\s+([-\d.\s]+)\)(.*)\)$", it, re.S)
    if mp:
        # one wire per segment: Freerouting joins traces only at a polyline's first and last corners, and KiCad's
        # export runs segments together through T-junction corners
        lay_, wd_, rest = mp.group(1), mp.group(2), mp.group(4)
        xs = mp.group(3).split()
        pts = [(xs[i], xs[i + 1]) for i in range(0, len(xs), 2)]
        for a_, c_ in zip(pts, pts[1:]):
            outl.append("    (wire (path %s %s  %s %s  %s %s)%s%s\n" % (lay_, wd_, a_[0], a_[1], c_[0], c_[1], rest, tail))
            npro += pro
            nrt += not pro
    else:
        it = it[:-1] + tail
        npro += pro
        nrt += not pro
        outl.append("    " + it + "\n")
    j = wr.find("(", e)
    if j < 0:
        break
    i = j
outl.append("  )")
txt = txt[:w0] + "".join(outl) + txt[w1:]
print("wiring: %d protected, %d free to move" % (npro, nrt))
open(OUT_DSN, "w").write(txt)
print("wrote %s and %s" % (OUT_PCB, OUT_DSN))
