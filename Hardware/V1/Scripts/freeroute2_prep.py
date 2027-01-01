#!/usr/bin/env python3
"""MainBoardFreeroute2 (2027-01-01): Freerouting 2.6.0 on the stuck SIGNAL nets only, every existing track and via
fixed, so Freerouting can only add copper. Writes the Specctra DSN. KiCad's bundled Python (pcbnew):

    freeroute2_prep.py <in.kicad_pcb> <out.kicad_pcb> <out.dsn> [--only=NET,NET] [--skip=NET,NET]

Reads <in> (never the repo copy in place); <out.kicad_pcb> is the prepped board (scaffold links added) that
freeroute_import.py and freeroute2_merge.py read back. Beside <out.dsn> it writes -targets.json (the nets routed, with
their stuck joins), -excluded.json (the stuck nets left out, with why), -scaffold.json, -ignore.txt and -keepouts.json.

What Freerouting may route (the targets): nets KiCad calls incomplete (pads and vias in more than one connected
group), whose class is the signal, high-Z or Field24 one (route_board.wclass: sig, hz, f2), and which are none of:
a Power-class net; MOTOR_BUS, MOTOR_BUS_IN, TRK_FUSED (PROTECTED); a floored net (route_width.NET_AMPS); a net on
rail_rule's rail list (RAILS); a plane or supply net; an R5 guarded net or WSn_PWR. Every other net goes in an ignored
*_done class, so Freerouting adds no copper to it.

Existing copper: every wire and via is (type protect). Freerouting can't move or rip any of it.

Rules Freerouting is given (its classes):
- targets: 0.15 mm tracks, 0.45/0.2 vias (the router's --small sizes); clearance 0.15 mm, Field24 0.25 mm.
- R2: split-sensitive targets (analog, fast clocks, SPI) on F.Cu only.
- R3: high-Z targets 1.0 mm from Power-class nets (class_class).
- R5: aggressor targets 0.65 mm from the guarded nets (class_class).
- RAILGAP: SAFE_HIGH targets 0.31 mm from every rail net, SAFE_LOW targets 0.31 mm from GND (class_class).
- SW_KEEP: every target 1.0 mm from the buck switch nodes (route_board's hard band).
- done classes keep their own clearance (0.25 mm Power and Field24, 0.15 mm the rest).

Keep-outs Freerouting can't work out itself (written into the DSN structure):
- PTH and NPTH via spacing: a via keep-out round every drilled pad, for a via centre at drill radius + 0.45 mm
  (JLC hole to hole, pads) + the 0.2 mm via drill's radius + 0.02 mm, or for a plated pad its copper's outer
  radius + 0.30 mm (inner-layer PTH hole to copper) + 0.12 mm, whichever is bigger. Round every NPTH hole also a copper keep-out,
  for copper at hole radius + 0.22 mm (JLC hole to copper 0.2 mm).
- In2 voids (R2): a via keep-out along every existing B.Cu track of a split-sensitive net, the track's half-width +
  SPLIT_GUARD + IN2_CLR + the via radius + 0.03 mm, so no new via's In2 antipad opens a void under it. (New
  split-net copper stays on F.Cu, so no new split track crosses a void.)
- Thermals (the starved-thermal DRC): a via keep-out round every through-hole pad of a plane net inside its own
  inner plane, pad radius + 0.5 + THERM_EXT + IN2_CLR + via radius; and round outer-pour pads carrying >= 1 A,
  as route_board does.
- The Nucleo (H1503's five standoff holes): a copper keep-out, F.Cu and B.Cu, of SPACER_OD / 2 + 0.2 mm, for the
  metal spacer on top and the screw head below. (The fan-out zones are released, --fanout: no keep-out there.)
- VIP: a via keep-out over every target net's own SMD pad (its bounding box; thermal pads aside), so no new via sits
  in or touches one (check_routing VIP; Freerouting 2.6.0 put vias at pad edges with via_in_pad off).
- Each via keep-out is sized as the centre distance wanted less the via radius and the 0.15 mm clearance Freerouting
  keeps from it. A keep-out an existing target-net item would break is shrunk to clear it, or dropped: Freerouting
  treats a contact at a pre-existing violation as missing. freeroute2_clean.py checks the result again.
- The ESP32 antenna keep-out: as KiCad exports it. The In2 no-fill rule areas are dropped: they limit In2's pour
  only, and In1/In2 carry no routing here.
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
STEM = os.path.splitext(OUT_DSN)[0]
sys.argv = [sys.argv[0], "--board=" + SRC, "--fanout", "--small"]   # route_board reads its options at import
sys.path.insert(0, HERE)
import route_board as RB    # noqa: E402
import route_width as W     # noqa: E402
import rail_rule as RG      # noqa: E402

ONLY = set(OPTS["only"].split(",")) if OPTS.get("only") else None
SKIP = set(OPTS["skip"].split(",")) if OPTS.get("skip") else set()
PROT = {"MOTOR_BUS", "MOTOR_BUS_IN", "TRK_FUSED"}
SPACER_OD = 4.0                      # check_placement.SPACER_OD (ASSUMED there: round M2.5 spacer)
VIA_D, VIA_H = 0.45, 0.20            # the targets' via

b = p.LoadBoard(SRC)
short = RB.short
b.BuildConnectivity()
conn = b.GetConnectivity()

# ---------------------------------------------------------------- which nets: incomplete, then the target filter
nodes = {}
for fp in b.GetFootprints():
    for pd in fp.Pads():
        if pd.GetNetCode() > 0:
            nodes.setdefault(pd.GetNetCode(), []).append(pd)
for v in b.GetTracks():
    if v.Type() == p.PCB_VIA_T and v.GetNetCode() > 0:
        nodes.setdefault(v.GetNetCode(), []).append(v)
incomplete = {}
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


def why_not(full):
    s = short(full)
    c = RB.wclass(full)
    if s in PROT:
        return "PROTECTED (MOTOR_BUS, MOTOR_BUS_IN, TRK_FUSED)"
    if full in RB.POWER_FULL or s in RB.POWER_FULL or c in ("p10", "p20"):
        return "Power class"
    if s in RB.GUARDED or s in RB.GUARDED_2L:
        return "R5 guarded net"
    if re.match(r"^WS[1-4]_PWR$", s):
        return "WSn_PWR"
    if W.has_floor(s):
        return "floored (route_width.NET_AMPS)"
    if s in RG.RAILS:
        return "on rail_rule's rail list"
    if s in RB.PLANE_NETS or s in RB.SUPPLY:
        return "plane or supply net"
    if c not in ("sig", "hz", "f2"):
        return "class %s (not signal)" % c
    if ONLY is not None and s not in ONLY:
        return "not in --only"
    if s in SKIP:
        return "--skip"
    return None


TARGETS, EXCLUDED = {}, {}
for full, n in sorted(incomplete.items()):
    w = why_not(full)
    if w:
        EXCLUDED[full] = (n, w)
    else:
        TARGETS[full] = n
TARGET_CODES = {b.FindNet(n).GetNetCode() for n in TARGETS}
print("KiCad: %d nets incomplete, %d joins; targets %d nets, %d joins; left out %d nets, %d joins" % (
    len(incomplete), sum(incomplete.values()), len(TARGETS), sum(TARGETS.values()), len(EXCLUDED),
    sum(v[0] for v in EXCLUDED.values())))
for full, (n, w) in sorted(EXCLUDED.items(), key=lambda kv: kv[1][1]):
    print("   left out %-16s %d join(s): %s" % (short(full), n, w))
json.dump(TARGETS, open(STEM + "-targets.json", "w"), indent=0, sort_keys=True)
json.dump({short(k): v for k, v in EXCLUDED.items()}, open(STEM + "-excluded.json", "w"), indent=0, sort_keys=True)
# freeroute_import.py reads <session>-incomplete.json: only the targets may get new copper
json.dump(TARGETS, open(STEM + "-incomplete.json", "w"), indent=0, sort_keys=True)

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
        if net not in TARGET_CODES:
            continue                 # MainBoardFreeroute2: only the targets need contacts Freerouting can see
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
        if v.Type() != p.PCB_VIA_T or v.GetNetCode() not in TARGET_CODES:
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
          open(STEM + "-scaffold.json", "w"))
print("scaffold links (deleted after the import): %d" % len(SCAFFOLD))
p.ZONE_FILLER(b).Fill(b.Zones())
p.SaveBoard(OUT_PCB, b)
b = p.LoadBoard(OUT_PCB)
assert p.ExportSpecctraDSN(b, OUT_DSN)
txt = open(OUT_DSN).read()


# ---------------------------------------------------------------- helpers
def kx(v):                      # KiCad internal units -> DSN um (resolution um 10)
    return "%.1f" % (v / 1000.0)


def ky(v):
    return "%.1f" % (-v / 1000.0)


def q(name):
    return '"%s"' % name if re.search(r'[\s()"{}]', name) or "/" in name else name


def block_end(s, i):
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


def drop_blocks(st, head, test):
    pieces, pos, n = [], 0, 0
    while True:
        k = st.find(head, pos)
        if k < 0:
            pieces.append(st[pos:])
            break
        e = block_end(st, k)
        blk = st[k:e]
        pieces.append(st[pos:k])
        if test(blk):
            n += 1
            pos = e
            while pos < len(st) and st[pos] in " \n":
                pos += 1
            pieces.append("    ")
        else:
            pieces.append(blk)
            pos = e
    return "".join(pieces), n


# ---------------------------------------------------------------- layers: In1, In2 are planes
for L in ("In1.Cu", "In2.Cu"):
    txt, n = re.subn(r"(\(layer %s\s*\(type )signal\)" % re.escape(L), r"\1power)", txt)
    assert n == 1, L

s0 = txt.index("(structure")
s1 = block_end(txt, s0)
st = txt[s0:s1]
# outer-layer pour outlines -> the actual fill islands
st, removed_planes = drop_blocks(st, "(plane ", lambda blk: re.search(r"\(polygon (F|B)\.Cu ", blk) is not None)
fills = []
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
print("outer-layer pours: %d zone outlines replaced by %d fill islands" % (removed_planes, len(fills)))
# KiCad exports every rule area as a keep-out: drop the In1/In2 ones (the no-fill areas over header pins)
st, nko = drop_blocks(st, "(keepout ", lambda blk: re.search(r"\((polygon|rect|circle|path) In[12]\.Cu ", blk) is not None)
print("In1/In2 keep-outs dropped: %d" % nko)

# ---------------------------------------------------------------- keep-outs Freerouting can't see
# Freerouting keeps a via's copper, plus its clearance (CLR), off a via keep-out, and any copper plus clearance off a
# keep-out. So each radius below is the centre distance we want, less the via radius and CLR. A keep-out that an
# EXISTING target-net item would already break is shrunk to clear it, or dropped: Freerouting treats a contact at a
# pre-existing violation as missing and would route that join again. freeroute2_clean.py checks the hole spacing,
# R2, thermals (DRC) and the Nucleo circle again on the result, so a smaller keep-out only steers less.
VR = VIA_D / 2
CLR = 0.15
prims = []         # [kind, name, layers, shape]; shape ("c", x, y, r) nm/mm mixed: x, y nm, r mm; or ("s", ax, ay, bx, by, hw)
counts = {"hole": 0, "npth": 0, "split": 0, "thermal": 0, "nucleo": 0, "shrunk": 0, "dropped": 0}
in_zones = [(z, L) for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetCode() > 0
            for L in (p.In1_Cu, p.In2_Cu, p.F_Cu, p.B_Cu) if z.IsOnLayer(L)]
for fp in b.GetFootprints():
    for pd in fp.Pads():
        dr = pd.GetDrillSize()
        if dr.x <= 0:
            continue
        c = pd.GetPosition()
        r_h = p.ToMM(max(dr.x, dr.y)) / 2
        tag = "%s_%s" % (fp.GetReference(), pd.GetNumber())
        # JLC hole to hole 0.45 mm (pads), for the 0.2 mm via drill: centre at r_h + 0.45 + 0.10 + 0.02. A plated
        # pad's copper also needs the via's hole 0.30 mm off it (the inner-layer PTH hole-to-copper rule, which KiCad
        # checks both ways): centre at the pad's outer radius + 0.30 + 0.10 + 0.02.
        need = r_h + 0.57
        if pd.GetAttribute() != p.PAD_ATTRIB_NPTH:
            sz = pd.GetSize(p.F_Cu)
            need = max(need, p.ToMM(max(sz.x, sz.y)) / 2 + 0.42)
        prims.append(["via_keepout", "hole_" + tag, ("F.Cu", "B.Cu"), ("c", c.x, c.y, need - VR - CLR)])
        counts["hole"] += 1
        if pd.GetAttribute() == p.PAD_ATTRIB_NPTH:
            prims.append(["keepout", "npth_" + tag, ("F.Cu", "B.Cu"), ("c", c.x, c.y, r_h + 0.22 - CLR)])
            counts["npth"] += 1
            if fp.GetReference() == "H1503":
                prims.append(["keepout", "nucleo_" + tag, ("F.Cu", "B.Cu"), ("c", c.x, c.y, SPACER_OD / 2 + 0.2)])
                counts["nucleo"] += 1
            continue
        nm = short(pd.GetNetname())
        r_p = p.ToMM(max(pd.GetSize().x, pd.GetSize().y)) / 2
        for z, L in in_zones:
            if z.GetNetCode() != pd.GetNetCode() or not z.Outline().Contains(c):
                continue
            gap = p.ToMM(z.GetThermalReliefGap())
            if L in (p.In1_Cu, p.In2_Cu):
                prims.append(["via_keepout", "therm_%s_%s" % (tag, b.GetLayerName(L)), ("F.Cu", "B.Cu"),
                              ("c", c.x, c.y, r_p + gap + RB.THERM_EXT + RB.IN2_CLR + 0.03 - CLR)])
                counts["thermal"] += 1
            elif nm not in RB.PLANE_NETS and W.NET_AMPS.get(nm, (0.0,))[0] >= RB.THERM_MIN_A:
                LN = b.GetLayerName(L)
                prims.append(["keepout", "thermo_%s_%s" % (tag, LN), (LN,), ("c", c.x, c.y, r_p + gap + RB.THERM_EXT)])
                counts["thermal"] += 1
# VIP: no new via in or touching a target net's own SMD pad (other nets' pads keep their clearance anyway); thermal
# pads aside. The keep-out is the pad's bounding box, so Freerouting keeps the via's copper CLR off it.
import route_rules as RR    # noqa: E402
THERM = RR.thermal_pads(b)
counts["smd"] = 0
for fp in b.GetFootprints():
    for pd in fp.Pads():
        if pd.GetAttribute() != p.PAD_ATTRIB_SMD or pd.GetNetCode() not in TARGET_CODES:
            continue
        if (fp.GetReference(), pd.GetNumber()) in THERM:
            continue
        bb = pd.GetBoundingBox()
        prims.append(["via_keepout", "smd_%s_%s" % (fp.GetReference(), pd.GetNumber()), ("F.Cu", "B.Cu"),
                      ("r", bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())])
        counts["smd"] += 1
# In2 voids: no new via whose antipad would reach an existing split-net B.Cu track; in 0.5 mm pieces
split_codes = {n.GetNetCode() for n in b.GetNetsByNetcode().values()
               if RB.ANALOG_RE.match(short(n.GetNetname())) or short(n.GetNetname()) in RB.FAST_CLK
               or RB.SPI_RE.match(short(n.GetNetname())) or short(n.GetNetname()) in RB.GUARDED_2L}
PIECE = p.FromMM(0.5)
for t in b.GetTracks():
    if t.Type() != p.PCB_TRACE_T or t.GetLayer() != p.B_Cu or t.GetNetCode() not in split_codes:
        continue
    s_, e_ = t.GetStart(), t.GetEnd()
    hw = p.ToMM(t.GetWidth()) / 2 + RB.SPLIT_GUARD + RB.IN2_CLR + 0.03 - CLR
    n_ = max(1, int(math.ceil((e_ - s_).EuclideanNorm() / PIECE)))
    for k in range(n_):
        ax, ay = s_.x + (e_.x - s_.x) * k / n_, s_.y + (e_.y - s_.y) * k / n_
        bx, by = s_.x + (e_.x - s_.x) * (k + 1) / n_, s_.y + (e_.y - s_.y) * (k + 1) / n_
        prims.append(["via_keepout", "split_%d_%d" % (counts["split"], k), ("F.Cu", "B.Cu"), ("s", ax, ay, bx, by, hw)])
    counts["split"] += 1

# existing target-net copper: vias (for via keep-outs), and tracks, vias, pads (for keep-outs), per layer
TV, TW = [], []          # (x, y, r nm) vias; (layer name, shape) for tracks and pads
for t in b.GetTracks():
    if t.GetNetCode() not in TARGET_CODES:
        continue
    if t.Type() == p.PCB_VIA_T:
        TV.append((t.GetPosition().x, t.GetPosition().y, t.GetWidth(p.F_Cu) / 2))
    else:
        TW.append((b.GetLayerName(t.GetLayer()), t.GetEffectiveShape(t.GetLayer()), t.GetBoundingBox()))
for fp in b.GetFootprints():
    for pd in fp.Pads():
        if pd.GetNetCode() in TARGET_CODES:
            for L in (p.F_Cu, p.B_Cu):
                if pd.IsOnLayer(L) and pd.FlashLayer(L):
                    TW.append((b.GetLayerName(L), pd.GetEffectiveShape(L), pd.GetBoundingBox()))


def seg_d(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    u = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - ax - u * dx, py - ay - u * dy)


keep_txt = []
KEEP = []
for kind, name, layers, sh in prims:
    if sh[0] == "r":
        _, x0, y0, x1, y1 = sh
        g = 0
        for vx, vy, vr in TV:                      # an existing target via this close: shrink the box to clear it
            dx = max(x0 - vx, 0, vx - x1)
            dy = max(y0 - vy, 0, vy - y1)
            d = p.ToMM(math.hypot(dx, dy) - vr) - CLR - 0.01
            if d < 0:
                g = min(g, d)
        if g < 0:
            counts["shrunk"] += 1
            x0, y0, x1, y1 = x0 - p.FromMM(g), y0 - p.FromMM(g), x1 + p.FromMM(g), y1 + p.FromMM(g)
            if x1 - x0 < p.FromMM(0.05) or y1 - y0 < p.FromMM(0.05):
                counts["dropped"] += 1
                continue
        for LN in layers:
            keep_txt.append('    (%s "%s" (rect %s %s %s %s %s))\n' % (kind, name, LN, kx(x0), ky(y1), kx(x1), ky(y0)))
        continue
    if sh[0] == "c":
        _, cx, cy, r = sh
        lim = r
        if kind == "via_keepout":
            for vx, vy, vr in TV:
                if abs(vx - cx) < p.FromMM(r + 2) and abs(vy - cy) < p.FromMM(r + 2):
                    d = p.ToMM(math.hypot(vx - cx, vy - cy) - vr) - CLR - 0.01
                    lim = min(lim, d)
        else:
            C = p.VECTOR2I(int(cx), int(cy))
            for LN, shp, bb in TW:
                far = abs(bb.Centre().x - cx) > p.FromMM(r + 8) or abs(bb.Centre().y - cy) > p.FromMM(r + 8)
                if LN not in layers or far:
                    continue
                for rr in [r - 0.05 * j for j in range(int(r / 0.05) + 1)]:
                    if not shp.Collide(C, p.FromMM(rr + CLR + 0.01)):
                        break
                lim = min(lim, rr)
            for vx, vy, vr in TV:
                if abs(vx - cx) < p.FromMM(r + 2) and abs(vy - cy) < p.FromMM(r + 2):
                    lim = min(lim, p.ToMM(math.hypot(vx - cx, vy - cy) - vr) - CLR - 0.01)
        if lim < r - 1e-6:
            counts["shrunk"] += 1
        if lim < 0.05:
            counts["dropped"] += 1
            continue
        for LN in layers:
            keep_txt.append('    (%s "%s" (circle %s %.1f %s %s))\n' % (kind, name, LN, 2000 * lim, kx(cx), ky(cy)))
        KEEP.append((kind, name, round(p.ToMM(cx) - RB.OX, 3), round(p.ToMM(cy) - RB.OY, 3), round(lim, 3)))
    else:
        _, ax, ay, bx, by, hw = sh
        lim = hw
        for vx, vy, vr in TV:
            if abs(vx - ax) < p.FromMM(hw + 3) and abs(vy - ay) < p.FromMM(hw + 3):
                lim = min(lim, p.ToMM(seg_d(vx, vy, ax, ay, bx, by) - vr) - CLR - 0.01)
        if lim < 0.3:              # less than the track itself and a little: drop the piece
            counts["dropped"] += 1
            continue
        h = p.FromMM(lim)
        dx, dy = bx - ax, by - ay
        Ls = math.hypot(dx, dy) or 1.0
        ux, uy = dx / Ls, dy / Ls
        nx, ny = -uy, ux
        pts = [(ax - ux * h + nx * h, ay - uy * h + ny * h), (bx + ux * h + nx * h, by + uy * h + ny * h),
               (bx + ux * h - nx * h, by + uy * h - ny * h), (ax - ux * h - nx * h, ay - uy * h - ny * h)]
        coords = "  ".join("%s %s" % (kx(x), ky(y)) for x, y in pts + [pts[0]])
        for LN in layers:
            keep_txt.append('    (%s "%s" (polygon %s 0  %s))\n' % (kind, name, LN, coords))
print("keep-outs: via keep-outs round %d drilled pads (%d NPTH copper keep-outs), %d split-net B.Cu tracks (in pieces), "
      "%d thermal, %d Nucleo standoff holes, %d target SMD pads; %d shrunk and %d dropped for existing target-net copper"
      % (counts["hole"], counts["npth"], counts["split"], counts["thermal"], counts["nucleo"], counts["smd"],
         counts["shrunk"], counts["dropped"]))
json.dump({"counts": counts, "circles": KEEP}, open(STEM + "-keepouts.json", "w"))
k = st.index("    (via ")
st = st[:k] + "".join(fills) + "".join(keep_txt) + st[k:]
st = st.replace('(via "Via[0-3]_600:300_um"', '(via "Via[0-3]_450:200_um" "Via[0-3]_600:300_um"', 1) \
    if '"Via[0-3]_450:200_um"' not in st.split("(via ", 1)[1].split(")", 1)[0] else st
txt = txt[:s0] + st + txt[s1:]
if '(padstack "Via[0-3]_450:200_um"' not in txt:
    k = txt.index('    (padstack "Via[0-3]_')
    txt = txt[:k] + ('    (padstack "Via[0-3]_450:200_um"\n' + "".join(
        "      (shape (circle %s 450))\n" % L for L in ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu")) +
        "      (attach off)\n    )\n") + txt[k:]

# ---------------------------------------------------------------- network: classes
n0 = txt.index("(network")
n1 = block_end(txt, n0)
nw = txt[n0:n1]
c0 = nw.index("    (class ")
nets_part = nw[:c0]
names = [n.strip('"') for n in re.findall(r'\(net ("[^"]*"|\S+)\n', nets_part)]


def split_net(s):
    return bool(RB.ANALOG_RE.match(s)) or s in RB.FAST_CLK or bool(RB.SPI_RE.match(s))


RAIL_ALL = RG.RAILS
groups = {}
for full in names:
    s = short(full)
    if full in TARGETS:
        c = RB.wclass(full)                        # sig, hz or f2
        cls = c + ("s" if split_net(s) else "")
        if RB.aggressor(s):
            cls += "_ag"
        if s in RG.SAFE_HIGH:
            cls += "_sh"
        if s in RG.SAFE_LOW:
            cls += "_sl"
    else:
        c = RB.wclass(full) if not s.startswith("unconnected-") else "sig"
        clr25 = c in ("p10", "p20", "p02", "p04", "p06", "f2") or RB.is_field(full)
        if s in RB.GUARDED or s in RB.GUARDED_2L:
            role = "guard"
        elif s in RB.SW_NETS:
            role = "sw"
        elif c in ("p10", "p20"):
            role = "pw"
        elif s == "GND":
            role = "gnd"
        elif s in RAIL_ALL:
            role = "rail"
        else:
            role = "other"
        cls = "%s%s_done" % (role, "25" if clr25 else "")
    groups.setdefault(cls, []).append(full)
V45, V60, V80 = '"Via[0-3]_450:200_um"', '"Via[0-3]_600:300_um"', '"Via[0-3]_800:400_um"'


def rule_of(cls):
    """(width um, clearance um, vias, layers or None)"""
    if cls.endswith("_done"):
        return (150, 250 if "25" in cls.split("_")[0] else 150, [V60], None)
    base = cls.split("_")[0]
    clr = 250 if base.startswith("f2") else 150
    lays = ["F.Cu"] if base.endswith("s") else None
    return (150, clr, [V45], lays)


cls_txt = []
for cls, nets in sorted(groups.items()):
    w, c, vias, lays = rule_of(cls)
    body = "    (class %s %s\n      (circuit\n        (use_via %s)\n" % (cls, " ".join(q(n) for n in nets), " ".join(vias))
    if lays:
        body += "        (use_layer %s)\n" % " ".join(lays)
    body += "      )\n      (rule\n        (width %d)\n        (clearance %d)\n      )\n    )\n" % (w, c)
    cls_txt.append(body)
    print("class %-12s %4d nets: width %d, clearance %d, vias %s%s" % (cls, len(nets), w, c, " ".join(vias),
                                                                        (", layers " + " ".join(lays)) if lays else ""))
n_cc = []


def cc(a, c2, clr):
    cls_txt.append("    (class_class (classes %s %s)\n      (rule (clearance %d))\n    )\n" % (a, c2, clr))
    n_cc.append((a, c2, clr))


tg = [c for c in groups if not c.endswith("_done")]
done = [c for c in groups if c.endswith("_done")]
for a in tg:
    base = a.split("_")[0]
    for d in done:
        role = d.split("_")[0].rstrip("25")
        clr = 0
        if role == "sw":
            clr = max(clr, int(1000 * RB.SW_KEEP))                       # SW_KEEP
        if role == "pw" and base.startswith("hz"):
            clr = max(clr, int(1000 * RB.HV_CLR))                        # R3
        if role == "guard" and "_ag" in a:
            clr = max(clr, int(1000 * (0.15 + RB.GUARD_GAP)))            # R5
        if "_sh" in a and role in ("rail", "pw", "sw"):
            clr = max(clr, int(1000 * RG.GAP) + 10)                      # RAILGAP, stuck high
        if "_sl" in a and role == "gnd":
            clr = max(clr, int(1000 * RG.GAP) + 10)                      # RAILGAP, stuck low
        if clr:
            cc(a, d, clr)
print("class_class rules: %d" % len(n_cc))
IGNORE = sorted(done)
open(STEM + "-ignore.txt", "w").write(",".join(IGNORE) + "\n")
print("ignored classes: %s" % ",".join(IGNORE))
txt = txt[:n0] + nets_part + "".join(cls_txt) + "  )" + txt[n1:]

# ---------------------------------------------------------------- wiring: everything protected, one wire per segment
w0 = txt.index("(wiring")
w1 = block_end(txt, w0)
wr = txt[w0:w1]
npro = 0
outl = ["(wiring\n"]
i = wr.index("(", 1)
while True:
    e = block_end(wr, i)
    it = wr[i:e]
    it = re.sub(r"\s*\(type \w+\)", "", it).rstrip()
    assert it.endswith(")")
    tail = "(type protect))"
    mp = re.match(r"\(wire \(path (\S+) ([\d.]+)\s+([-\d.\s]+)\)(.*)\)$", it, re.S)
    if mp:
        lay_, wd_, rest = mp.group(1), mp.group(2), mp.group(4)
        xs = mp.group(3).split()
        pts = [(xs[i], xs[i + 1]) for i in range(0, len(xs), 2)]
        for a_, c_ in zip(pts, pts[1:]):
            outl.append("    (wire (path %s %s  %s %s  %s %s)%s%s\n" % (lay_, wd_, a_[0], a_[1], c_[0], c_[1], rest, tail))
            npro += 1
    else:
        outl.append("    " + it[:-1] + tail + "\n")
        npro += 1
    j = wr.find("(", e)
    if j < 0:
        break
    i = j
outl.append("  )")
txt = txt[:w0] + "".join(outl) + txt[w1:]
print("wiring: %d items, all protected" % npro)
open(OUT_DSN, "w").write(txt)
print("wrote %s and %s" % (OUT_PCB, OUT_DSN))
