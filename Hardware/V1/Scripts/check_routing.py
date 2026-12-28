#!/usr/bin/env python3
"""Checks the routed main board against the checker's routing rules R2-R4 (README "Routing plan"); DRC can't express
them with the JLC rules file, which the canary keeps byte-identical.

- R2: no B.Cu track of an SPI, I2C-clock or analog net over an In2 split or void (the In2 fill is the reference).
- R3: any Power-class copper (pads, tracks, vias, filled zones) within 1.0 mm of a high-Z net's copper, on the same
  layer. A high-Z pad is exempt against a net its own part also carries (a divider's top resistor, a FET's gate and
  drain): that gap is the part's own.
- R4: each wheel LDO's thermal-pad vias, and that its PTC's LDO-side pad touches the WSn_LDO pour fill.
- WSn_PWR: on F.Cu only, no vias.
- R5 (MainBoardPlacement fix pass): the guarded nets (route_board.GUARDED) on F.Cu only, no vias, and no aggressor
  copper (route_board.aggressor) within 0.15 + GUARD_GAP mm of a guarded track, either way round. Waived where the
  pin pitch sets the gap: where the guarded track, or the aggressor track or via, is within GUARD_ESC (+ 0.2 mm) of
  its own net's pad.

Run with KiCad's bundled Python on a board whose zones are filled:  check_routing.py [board]
Exit code 1 if any rule fails.
"""
import os
import re
import sys

import pcbnew as p

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import route_board as RB    # noqa: E402  (net sets and classes only; importing doesn't route)

BOARD = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "RobotBoardV1.kicad_pcb")
b = p.LoadBoard(BOARD)
short = RB.short
fails = []

power = {n.GetNetCode() for n in b.GetNetsByNetcode().values() if RB.wclass(n.GetNetname()) in ("p10", "p20")}
highz = {n.GetNetCode() for n in b.GetNetsByNetcode().values() if RB.wclass(n.GetNetname()) == "hz"}
split = {n.GetNetCode() for n in b.GetNetsByNetcode().values()
         if RB.ANALOG_RE.match(short(n.GetNetname())) or short(n.GetNetname()) in RB.FAST_CLK
         or RB.SPI_RE.match(short(n.GetNetname()))}


def shapes(layer, nets):
    out = []
    for fp in b.GetFootprints():
        for pd in fp.Pads():
            if pd.GetNetCode() in nets and pd.IsOnLayer(layer) and pd.FlashLayer(layer):
                out.append((pd.GetNetCode(), pd.GetEffectiveShape(layer), pd))
    for t in b.GetTracks():
        if t.GetNetCode() in nets and t.IsOnLayer(layer):
            out.append((t.GetNetCode(), t.GetEffectiveShape(layer), t))
    return out


# R3: does any Power-class copper on the same layer come within 1.0 mm (and 0.5 mm) of a high-Z net's copper?
r3 = {}
for layer in (p.F_Cu, p.B_Cu):
    hv = shapes(layer, power)
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.GetNetCode() in power and z.IsOnLayer(layer):
            fz = z.GetFilledPolysList(layer)
            if fz.OutlineCount():
                hv.append((z.GetNetCode(), fz, z))
    for nc, sh, it in shapes(layer, highz):
        bb = it.GetBoundingBox()
        bb.Inflate(p.FromMM(1.5))
        name = short(it.GetNetname())
        own = it.GetParentFootprint() if it.Type() == p.PCB_PAD_T else None
        own_nets = {q.GetNetCode() for q in own.Pads()} if own else set()
        for nc2, s2, it2 in hv:
            if not bb.Intersects(it2.GetBoundingBox()):
                continue
            if nc2 in own_nets:          # inherent to the part: the divider's top resistor, the FET's gate and drain
                continue
            for lim in (0.5, 1.0):
                if s2.Collide(sh, p.FromMM(lim) - p.FromMM(0.005)):
                    where = it.GetParentFootprint().GetReference() if it.Type() == p.PCB_PAD_T else "track"
                    cur = r3.get(name)
                    if cur is None or lim < cur[0]:
                        r3[name] = (lim, "F" if layer == p.F_Cu else "B", where, short(it2.GetNetname()))
                    break
print("R3: %d high-Z nets; Power-class copper within 1.0 mm of %d" % (len(highz), len(r3)))
for k, (lim, L, where, other) in sorted(r3.items(), key=lambda kv: kv[1][0]):
    print("   %-14s within %.1f mm of %s (%s.Cu, at %s)" % (k, lim, other, L, where))
pad_only = {k for k, v in r3.items() if v[2] != "track"}
if r3:
    fails.append("R3: %s" % ", ".join(sorted(r3)))

# R2: sample along each B.Cu track of a split net; at each point the In2 fill must be one net across the track width
in2 = [z for z in b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(p.In2_Cu)]


def in2_net_at(x, y):
    v = p.VECTOR2I(int(x), int(y))
    nets = set()
    for z in in2:
        fp_ = z.GetFilledPolysList(p.In2_Cu)
        if fp_.Contains(v):
            nets.add(z.GetNetCode())
    return nets


r2_bad = []
for t in b.GetTracks():
    if t.Type() != p.PCB_TRACE_T or t.GetLayer() != p.B_Cu or t.GetNetCode() not in split:
        continue
    s, e = t.GetStart(), t.GetEnd()
    L = max(1, int(((e.x - s.x) ** 2 + (e.y - s.y) ** 2) ** 0.5 / p.FromMM(0.2)))
    hw = t.GetWidth() / 2 + p.FromMM(RB.SPLIT_GUARD)
    for k in range(L + 1):
        x = s.x + (e.x - s.x) * k / L
        y = s.y + (e.y - s.y) * k / L
        seen = set()
        for dx, dy in ((0, 0), (hw, 0), (-hw, 0), (0, hw), (0, -hw)):
            n = in2_net_at(x + dx, y + dy)
            seen |= n if n else {0}
        if len(seen) != 1 or 0 in seen:
            r2_bad.append((t.GetNetname().split("/")[-1], round(p.ToMM(x) - RB.OX, 1), round(p.ToMM(y) - RB.OY, 1)))
            break
print("R2: B.Cu tracks of split-sensitive nets over an In2 split or void: %d" % len(r2_bad))
for r in r2_bad[:30]:
    print("   %s at (%.1f, %.1f)" % r)
if r2_bad:
    fails.append("R2: %d tracks" % len(r2_bad))

# WSn_PWR: F.Cu only, no vias
bad = []
for t in b.GetTracks():
    n = short(t.GetNetname())
    if re.match(r"^WS[1-4]_PWR$", n) and (t.Type() == p.PCB_VIA_T or t.GetLayer() != p.F_Cu):
        bad.append(n)
print("WSn_PWR off F.Cu or on a via: %d" % len(bad))
if bad:
    fails.append("WSn_PWR layer: %s" % sorted(set(bad)))

# R5: the guarded nets
gnets = {n.GetNetCode() for n in b.GetNetsByNetcode().values() if short(n.GetNetname()) in RB.GUARDED}
anets = {n.GetNetCode() for n in b.GetNetsByNetcode().values() if n.GetNetCode() > 0 and RB.aggressor(short(n.GetNetname()))}
r5 = []
for t in b.GetTracks():
    if t.GetNetCode() in gnets and (t.Type() == p.PCB_VIA_T or t.GetLayer() != p.F_Cu):
        r5.append("%s %s" % (short(t.GetNetname()), "via" if t.Type() == p.PCB_VIA_T else "on B.Cu"))
gap = p.FromMM(0.15 + RB.GUARD_GAP) - p.FromMM(0.005)
apads = {}
for fp in b.GetFootprints():
    for pd in fp.Pads():
        if pd.GetNetCode() in anets:
            apads.setdefault(pd.GetNetCode(), []).append(pd)
gpd = {}
for fp in b.GetFootprints():
    for pd in fp.Pads():
        if pd.GetNetCode() in gnets:
            gpd.setdefault(pd.GetNetCode(), []).append(pd)


def near_own(sh, pads):
    """True if the shape comes within GUARD_ESC + 0.2 mm (the track's width) of one of its own net's pads."""
    return any(pd.GetEffectiveShape(p.F_Cu).Collide(sh, p.FromMM(RB.GUARD_ESC + 0.2)) for pd in pads)


n_ex = 0
for layer in (p.F_Cu, p.B_Cu):
    G = [(nc, sh, it) for nc, sh, it in shapes(layer, gnets) if it.Type() != p.PCB_PAD_T]
    A = shapes(layer, anets) + [(v.GetNetCode(), v.GetEffectiveShape(layer), v) for v in b.GetTracks()
                                if v.Type() == p.PCB_VIA_T and v.GetNetCode() in anets]
    for nc, sh, it in G:
        bb = it.GetBoundingBox(); bb.Inflate(p.FromMM(1.0))
        for nc2, s2, it2 in A:
            if not bb.Intersects(it2.GetBoundingBox()) or not s2.Collide(sh, gap):
                continue
            if near_own(sh, gpd.get(nc, [])) or (it2.Type() != p.PCB_PAD_T and near_own(s2, apads.get(nc2, []))):
                n_ex += 1
                continue
            c_ = it2.GetPosition() if it2.Type() != p.PCB_TRACE_T else it2.GetStart()
            r5.append("%s track within %.2f mm of %s %s at (%.1f, %.1f) (%s.Cu)" % (
                short(it.GetNetname()), 0.15 + RB.GUARD_GAP, short(it2.GetNetname()),
                "via" if it2.Type() == p.PCB_VIA_T else "track", p.ToMM(c_.x) - RB.OX, p.ToMM(c_.y) - RB.OY,
                "F" if layer == p.F_Cu else "B"))
print("R5: %d guarded nets, %d aggressor nets; problems %d (waived near pads: %d)" % (len(gnets), len(anets),
                                                                                         len(r5), n_ex))
for r in r5[:30]:
    print("   " + r)
if r5:
    fails.append("R5: %d" % len(r5))

# R4
for n in (1, 2, 3, 4):
    w = "WS%d" % n
    ldo = [fp for fp in b.GetFootprints() if any(short(pd.GetNetname()) == w + "_LDO" for pd in fp.Pads())
           and fp.GetValue().startswith("TPS7A4001")]
    ptc = [fp for fp in b.GetFootprints() if any(short(pd.GetNetname()) == w + "_LDO" for pd in fp.Pads())
           and fp.GetReference().startswith("F")]
    zl = [z for z in b.Zones() if short(z.GetNetname()) == w + "_LDO" and z.IsOnLayer(p.F_Cu)]
    msg = []
    for U in ldo:
        ep = [pd for pd in U.Pads() if short(pd.GetNetname()) == "GND" and pd.GetSize().x > p.FromMM(1.0)]
        vias = [v for v in b.GetTracks() if v.Type() == p.PCB_VIA_T and short(v.GetNetname()) == "GND"
                and any(e.HitTest(v.GetPosition()) for e in ep)]
        msg.append("%s thermal-pad GND vias %d" % (U.GetReference(), len(vias)))
        if len(vias) < 4:
            fails.append("R4: %s has %d thermal vias" % (U.GetReference(), len(vias)))
    for F in ptc:
        pd = [q for q in F.Pads() if short(q.GetNetname()) == w + "_LDO"][0]
        on = any(z.GetFilledPolysList(p.F_Cu).Contains(pd.GetPosition()) for z in zl)
        msg.append("%s LDO-side pad on the %s_LDO pour: %s" % (F.GetReference(), w, "yes" if on else "NO"))
        if not on:
            fails.append("R4: %s not on its pour" % F.GetReference())
    print("R4 %s: %s" % (w, "; ".join(msg)))

print("FAILS: %s" % (fails or "none"))
sys.exit(1 if fails else 0)
