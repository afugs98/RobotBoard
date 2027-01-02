#!/usr/bin/env python3
"""Checks the routed main board against the checker's routing rules R2-R4 (README "Routing plan"); DRC can't express
them with the JLC rules file, which the canary keeps byte-identical.

- R2: no B.Cu track of an SPI, I2C-clock or analog net over an In2 split or void (the In2 fill is the reference).
  Fix pass 2/3: where a track reaches its own via, the void that is that via's own antipad is waived; nothing else.
- R3: any Power-class copper (pads, tracks, vias, filled zones) within 1.0 mm of a high-Z net's copper, on the same
  layer. A high-Z pad is exempt against a net its own part also carries (a divider's top resistor, a FET's gate and
  drain): that gap is the part's own.
- R4: each wheel LDO's thermal-pad vias, and that its PTC's LDO-side pad touches the WSn_LDO pour fill.
- WSn_PWR: on F.Cu only, no vias.
- FANOUT (routing stage): no other copper inside a Zio socket fan-out zone; lists the deferred socket stubs and the
  end point each socket net is routed up to.
- R5 (MainBoardPlacement fix pass): the guarded nets on F.Cu only, no vias, and no aggressor copper within 0.15 mm +
  GUARD_GAP of a guarded track; waived only at the actual meeting point, near a net's own pad. See r5_rule.py.
- MainBoardRouteSmall (checker, d18acdb), in route_rules.py: ISLANDS (every island joined but the deferred socket
  stubs), PADLESS (no island without a pad), ONE (each guarded and WSn_PWR net one island), R4I (each wheel LDO's
  OUT and its PTC on one island: R4 only tested that the PTC pad sat in the fill), FANOUT end points on the net's
  main island, and WIDTH (every floored net's tracks as wide as their current needs, route_width.py).
- MainBoardRouteSmall fixes 2 (checker on 81924ee): JOINED (no net joined on the base board 03c9070, joined_base.txt,
  left with a stuck island, unless route_rules.JOINED_EXCEPT lists it) and PUMPG (the pump gate nets short).
- MainBoardMerge5 step 4 (CheckStep4Plan MUSTs 2-5): RAILGAP (rail copper 0.3 mm from the safety nets, GND 0.3 mm
  from the stuck-low ones, all copper layers; a count gate against railgap_baseline.tsv: no new spot, no more spots;
  see rail_rule.py) and PROTECTED (MOTOR_BUS, MOTOR_BUS_IN and TRK_FUSED byte-identical to
  protected_copper_base.txt; see protected_copper.py). --railgap-base=<tsv> checks against another baseline.

Run with KiCad's bundled Python on a board whose zones are filled:  check_routing.py [board]
Exit code 1 if any rule fails.
"""
import os
import re
import sys

import pcbnew as p

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
RELEASED = "--fanout" in sys.argv   # MainBoardMerge5 step 2: the fan-out is released (see FANOUT below)
_ARGV = list(sys.argv)
_args = [a for a in sys.argv[1:] if not a.startswith("--")]
BOARD = _args[0] if _args else os.path.join(HERE, "..", "RobotBoardV1.kicad_pcb")
sys.argv = [sys.argv[0], "--board=" + BOARD] + (["--fanout"] if RELEASED else [])   # route_board reads its options at import
import route_board as RB    # noqa: E402  (net sets and classes only; importing doesn't route)
import route_rules as RR    # noqa: E402

b = p.LoadBoard(BOARD)
M = RR.model(b)
ISL = RR.all_islands(M)
short = RB.short
fails = []

power = {n.GetNetCode() for n in b.GetNetsByNetcode().values() if RB.wclass(n.GetNetname()) in ("p10", "p20")}
highz = {n.GetNetCode() for n in b.GetNetsByNetcode().values() if RB.wclass(n.GetNetname()) in ("hz", "hzg")}
split = {n.GetNetCode() for n in b.GetNetsByNetcode().values()
         if RB.ANALOG_RE.match(short(n.GetNetname())) or short(n.GetNetname()) in RB.FAST_CLK
         or RB.SPI_RE.match(short(n.GetNetname())) or short(n.GetNetname()) in RB.GUARDED_2L}   # fix pass 3: K_BUF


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
r2_own = 0
# A track reaching its own via has to cross that via's own antipad, where it changes layer. Fix pass 3 (checker nit 5):
# only the void that is that antipad is waived. At each sample point, every offset point that finds no In2 copper must
# lie inside the antipad of one of the track's own vias (via radius + In2's clearance + 0.02 mm), and the In2 copper
# the other offset points find must be one net. Any other void or a split still fails.
own_vias = {}
for v in b.GetTracks():
    if v.Type() == p.PCB_VIA_T and v.GetNetCode() in split:
        own_vias.setdefault(v.GetNetCode(), []).append((v.GetPosition(), v.GetWidth(p.F_Cu) / 2))


def in_own_antipad(x, y, net):
    return any(((x - c.x) ** 2 + (y - c.y) ** 2) ** 0.5 <= r + p.FromMM(RB.IN2_CLR + 0.02)
               for c, r in own_vias.get(net, []))


for t in b.GetTracks():
    if t.Type() != p.PCB_TRACE_T or t.GetLayer() != p.B_Cu or t.GetNetCode() not in split:
        continue
    s, e = t.GetStart(), t.GetEnd()
    L = max(1, int(((e.x - s.x) ** 2 + (e.y - s.y) ** 2) ** 0.5 / p.FromMM(0.2)))
    hw = t.GetWidth() / 2 + p.FromMM(RB.SPLIT_GUARD)
    for k in range(L + 1):
        x = s.x + (e.x - s.x) * k / L
        y = s.y + (e.y - s.y) * k / L
        nets_, void_other, void_own = set(), False, False
        for dx, dy in ((0, 0), (hw, 0), (-hw, 0), (0, hw), (0, -hw)):
            n = in2_net_at(x + dx, y + dy)
            if n:
                nets_ |= n
            elif in_own_antipad(x + dx, y + dy, t.GetNetCode()):
                void_own = True
            else:
                void_other = True
        if void_other or len(nets_) > 1:
            r2_bad.append((t.GetNetname().split("/")[-1], round(p.ToMM(x) - RB.OX, 1), round(p.ToMM(y) - RB.OY, 1)))
            break
        if void_own:
            r2_own += 1
print("R2: B.Cu tracks of split-sensitive nets over an In2 split or void: %d (sample points waived at own vias: %d)"
      % (len(r2_bad), r2_own))
for r in r2_bad[:60]:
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

# R5: the guarded nets (Scripts/r5_rule.py; self-test: Scripts/test_r5.py)
import r5_rule  # noqa: E402
r5, n_ex, n_g, n_a = r5_rule.r5_check(b)
print("R5: %d guarded nets, %d aggressor nets; problems %d (sample points waived near own pads: %d)" % (n_g, n_a, len(r5),
                                                                                                   n_ex))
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
f_, l_ = RR.r4_islands(M, ISL)
print("\n".join(l_))
fails += f_

# FANOUT (routing stage): no track, via or outer pour of any net inside a socket fan-out zone, and each socket pad
# of a non-plane net is a deferred stub whose net has an end point (own pad or via) within FANOUT_END / ANCHOR_REACH
# of the zone. The deferred stubs are listed: they are the unconnected items DRC reports. Plane-net socket pads (GND)
# are skipped: no FANOUT rule checks that they reach their plane (ISLANDS and DRC's unconnected list do). Corrected
# in MainBoardMerge5 step 3 (checker's CheckZio nit 6): this comment used to say each pad "reaches its plane (GND)".
fz = RB.fanout_zones(b)


def zrect(x0, y0, x1, y1):
    ps = p.SHAPE_POLY_SET()
    ps.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        ps.Append(p.FromMM(x + RB.OX), p.FromMM(y + RB.OY))
    return ps


zr = [(r, zrect(x0, y0, x1, y1)) for r, x0, y0, x1, y1 in fz]
inside = []
for t in b.GetTracks():
    for L in (p.F_Cu, p.B_Cu):
        if t.IsOnLayer(L):
            sh = t.GetEffectiveShape(L)
            for r, ps in zr:
                if ps.Collide(sh, 0):
                    inside.append("%s %s in %s's zone" % (short(t.GetNetname()), "via" if t.Type() == p.PCB_VIA_T
                                                          else "track", r))
for z in b.Zones():
    if z.GetIsRuleArea():
        continue
    for L in (p.F_Cu, p.B_Cu):
        if z.IsOnLayer(L):
            fp_ = z.GetFilledPolysList(L)
            for r, ps in zr:
                bb = fp_.BBox()
                x0, y0 = p.ToMM(bb.GetLeft()) - RB.OX, p.ToMM(bb.GetTop()) - RB.OY
                x1, y1 = p.ToMM(bb.GetRight()) - RB.OX, p.ToMM(bb.GetBottom()) - RB.OY
                _, a0, b0, a1, b1 = [q for q in fz if q[0] == r][0]
                if x0 < a1 and a0 < x1 and y0 < b1 and b0 < y1:
                    c = zrect(a0, b0, a1, b1)
                    c.BooleanIntersection(fp_)
                    if c.OutlineCount() and c.Area() > 0:
                        inside.append("%s pour (%s.Cu) in %s's zone" % (short(z.GetNetname()), "F" if L == p.F_Cu
                                                                        else "B", r))
conn = b.GetConnectivity()
deferred, ends = [], []
far_end = []
for fp in b.GetFootprints():
    if fp.GetReference() not in RB.FANOUT_SOCKETS:
        continue
    for q in fp.Pads():
        n = short(q.GetNetname())
        if q.GetNetCode() <= 0 or n.startswith("unconnected") or n in RB.PLANE_NETS:
            continue
        if [it for it in conn.GetConnectedItems(q) if it.Type() in (p.PCB_TRACE_T, p.PCB_VIA_T, p.PCB_PAD_T)
                and it.m_Uuid.AsString() != q.m_Uuid.AsString()]:
            inside.append("%s.%s (%s) is connected: its stub was routed" % (fp.GetReference(), q.GetNumber(), n))
            continue
        best = None
        own_z = [z for z in fz if z[0] == fp.GetReference()]   # routing stage: this pad's own socket zone, and
        qx, qy = p.ToMM(q.GetPosition().x) - RB.OX, p.ToMM(q.GetPosition().y) - RB.OY   # near the pad itself
        for it in list(b.GetTracks()) + [x for f2 in b.GetFootprints() if f2.GetReference() not in RB.FANOUT_SOCKETS
                                         for x in f2.Pads()]:
            if it.GetNetCode() != q.GetNetCode() or it.Type() == p.PCB_TRACE_T:
                continue
            c = it.GetPosition()
            cx, cy = p.ToMM(c.x) - RB.OX, p.ToMM(c.y) - RB.OY
            if ((cx - qx) ** 2 + (cy - qy) ** 2) ** 0.5 > RB.FANOUT_NEAR:
                continue
            d = RB.zone_dist(cx, cy, own_z)
            lim = RB.FANOUT_END if it.Type() == p.PCB_PAD_T else RB.ANCHOR_REACH
            if d <= lim + 0.5 and (best is None or d < best[0]):
                kind = ("pad " + it.GetParentFootprint().GetReference() + "." + it.GetNumber()) \
                    if it.Type() == p.PCB_PAD_T else "via"
                best = (d, kind, p.ToMM(c.x) - RB.OX, p.ToMM(c.y) - RB.OY, it)
        deferred.append((fp.GetReference() + "." + q.GetNumber(), n, best))
        if best is None:
            far_end.append("%s.%s (%s): no end point just outside the zone" % (fp.GetReference(), q.GetNumber(), n))
        elif not RR.fanout_end_ok(ISL, q.GetNetCode(), best[4]):
            far_end.append("%s.%s (%s): end point %s at (%.2f, %.2f) isn't on the net's main island" % (
                fp.GetReference(), q.GetNumber(), n, best[1], best[2], best[3]))
print("FANOUT: zones (margin %.1f mm) %s" % (RB.FANOUT_MARGIN, "; ".join(
    "%s x %.2f-%.2f y %.2f-%.2f" % (r, x0, x1, y0, y1) for r, x0, y0, x1, y1 in fz)))
print("FANOUT: copper of other nets or routed stubs inside: %d; deferred stubs: %d; with no end point: %d" % (
    len(inside), len(deferred), len(far_end)))
for s in (inside + far_end)[:30]:
    print("   " + s)
for pad_, n, best in deferred:
    print("   deferred %-9s %-14s -> %s" % (pad_, n, ("%s at (%.2f, %.2f), %.2f mm outside" % (
        best[1], best[2], best[3], best[0])) if best else "-"))
if RELEASED:
    # --fanout (MainBoardMerge5 step 2, the fan-out released): routed stubs and other nets' copper in a zone are
    # allowed now (DRC covers clearance). What fails is a socket pad still open: not on an island of its net that
    # holds a pad off the sockets. The deferred list above is then the open stubs; ISLANDS still leaves them out.
    opened, total = [], 0
    for fp in b.GetFootprints():
        if fp.GetReference() not in RB.FANOUT_SOCKETS:
            continue
        for q in fp.Pads():
            n = short(q.GetNetname())
            if q.GetNetCode() <= 0 or n.startswith("unconnected") or n in RB.PLANE_NETS:
                continue
            total += 1
            if not RR.fanout_end_ok(ISL, q.GetNetCode(), q):
                opened.append("%s.%s (%s)" % (fp.GetReference(), q.GetNumber(), n))
    print("FANOUT (released): socket signal and power pads %d: joined to their net %d; still open %d%s" % (
        total, total - len(opened), len(opened),
        (": " + ", ".join(opened)) if opened else ""))
    if opened:
        fails.append("FANOUT: %d" % len(opened))
elif inside or far_end:
    fails.append("FANOUT: %d" % (len(inside) + len(far_end)))

# MainBoardRouteSmall: islands and widths (route_rules.py)
f_, l_, _, _ = RR.islands_rules(M, ISL)
print("\n".join(l_))
fails += f_
f_, l_, _ = RR.width_rule(b)
print("\n".join(l_))
fails += f_
# MainBoardRouteSmall fixes (checker on 03c9070, findings 1-3, 6): every current-carrying net has a floor, and none
# of them, nor an R5 guarded net, is on the signal or high-Z class
for rule in (RR.floor_rule, lambda: RR.class_rule({short(n.GetNetname()): n.GetNetname()
                                                    for n in b.GetNetsByNetcode().values()})):
    f_, l_ = rule()
    print("\n".join(l_))
    fails += f_
f_, l_, _ = RR.vip_rule(b)                             # finding 9: via-in-pad
print("\n".join(l_))
fails += f_
# MainBoardRouteSmall fixes 2 (checker on 81924ee): no net joined on the base board left unjoined; the pump gates short
for f_, l_ in (RR.joined_rule(M, ISL), RR.pumpg_rule(b)):
    print("\n".join(l_))
    fails += f_

# MainBoardMerge5 step 4: RAILGAP (count gate) and PROTECTED (byte-identical copper)
import rail_rule as RG  # noqa: E402
import protected_copper as PC  # noqa: E402
_rg_sp, _rg_w = RG.spots(b)
_rg_all = _rg_sp + _rg_w
_rg_base_path = next((a[len("--railgap-base="):] for a in _ARGV if a.startswith("--railgap-base=")), RG.BASELINE)
_rg_new, _rg_n = RG.gate(_rg_all, RG.read_tsv(_rg_base_path))
print("RAILGAP: %d spots (stuck high %d, stuck low %d) under %.2f mm and %d waived spots (pin pitch); %d in all, "
      "baseline %s; new or worse %d"
      % (len(_rg_sp), sum(s_["kind"] == "H" for s_ in _rg_sp), sum(s_["kind"] == "L" for s_ in _rg_sp), RG.GAP,
         len(_rg_w), len(_rg_all), _rg_n, len(_rg_new)))
for s_ in _rg_new[:40]:
    print("   NEW " + RG.fmt(s_))
if _rg_new or _rg_n is None or len(_rg_all) > _rg_n:
    fails.append("RAILGAP: %d spots and waived spots, baseline %s, new or worse %d" % (len(_rg_all), _rg_n,
                                                                                    len(_rg_new)))
# job 0d.3 (CheckJob0c0d MUST 2; the lead's heartbeat decision): WIDEGAP, K1's coil low side against every net that
# can sink its current, and the heartbeat nets against the data lines; job 0d.3b adds classes A, P, Q, T, R, N and X
# (rail_rule). No spot at all (rail_rule.wide_gate).
_wg_sp, _wg_w = RG.wide_spots(b)
_wg_f = RG.wide_gate(_wg_sp, _wg_w)
# job 0d.3b: the per-class counts, every class in RG.WIDE_KINDS (the format of "N spots ... failing N" stays)
print("WIDEGAP: %d spots (%s) under %.2f mm and %d waived spots (pin pitch); failing %d" % (
    len(_wg_sp), " ".join("%s %d" % (k_, sum(s_["kind"] == k_ for s_ in _wg_sp)) for k_ in RG.WIDE_KINDS), RG.GAP,
    len(_wg_w), len(_wg_f)))
for s_ in _wg_f[:40]:
    print("   WIDE " + RG.fmt(s_))
# job 0d.3c (CheckJob0d3b SHOULD 3): the waiver list's size, pinned by the gate table (widegap_waivers)
print("WIDEGAP waivers: %d in WIDE_WAIVED_OK" % len(RG.WIDE_WAIVED_OK))
if _wg_f:
    fails.append("WIDEGAP: %d failing" % len(_wg_f))
_pc_f, _pc_l = PC.check(BOARD)
print("\n".join(_pc_l))
fails += _pc_f

print("FAILS: %s" % (fails or "none"))
sys.exit(1 if fails else 0)
