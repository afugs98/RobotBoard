#!/usr/bin/env python3
"""Self-test for route_rules.py and route_repair.py's protected nets (MainBoardRouteSmall, checker on d18acdb).
KiCad's bundled Python, run from Hardware/V1:

    test_route_rules.py <d18acdb board> <scratch dir> [<03c9070 board> [<new routed board, or -> [<81924ee board>
                        [<cff772c board>]]]]

The board must be the routed board of d18acdb (git show d18acdb:Hardware/V1/RobotBoardV1.kicad_pcb), where the
checker found each problem by hand. Nothing is saved to it; route_repair runs on a copy in <scratch dir>.

Cases that must FAIL on d18acdb (the checker's findings):
  1 ISLANDS counts 247 stuck connections (pads-only islands_of gave 230; the 17 anchor vias were invisible)
  2 PADLESS lists the 17 anchor vias joined to nothing (MOD_3V3, NUC_VIN, N_BUMP1 among them)
  3 R4I fails on all four WSn_LDO (LDO OUT and PTC on different islands; R4 passed)
  4 WIDTH fails on PACK_PROT (the 0.4 mm run to F1101, 3 A needs 0.90 mm)
  5 WIDTH fails on USB_3V3 (the 0.2 mm neck U302 -> U202, base floor 0.40 mm)
  6 FANOUT_END: N_BUMP1's anchor via isn't on an island with a pad
Synthetic cases:
  7 ONE fails when one H7_HB segment is taken out (in memory)
  8 route_repair: a violation between an H7_HB segment and another net's segment takes the other one only
  9 route_repair: a violation between two protected segments (H7_HB, WS1_PWR) removes nothing and exits 1
Controls that must PASS:
 10 ONE passes for H7_HB and WS1_PWR on the board as it is
 11 WIDTH passes SW_24V's 0.2 mm link to R910 (a light pad: the 12 A net's only failure is elsewhere)
 12 FANOUT_END: N_UARTA_RX's 330R pad is on an island with a pad
MainBoardRouteSmall fixes (checker on 03c9070; Wags's cases a-c). With the 03c9070 board (zones refilled), cases
that must FAIL on its copper, as the checker found it:
 13 (a) WIDTH: TRK_SW at 0.15 mm from U1101.8 to L1101.1 (a switch node with no floor before)
 14 (b) WIDTH: TRK_5V 0.40 mm < 0.45 mm and TRK_VIN 0.55 mm < 0.63 mm, joined by T-joins the old graph split off
 15 (b) WIDTH: the two TRK_5V 0.6/0.3 vias that carry 1.8 A against their 1.5 A rating
 16 PACK_PROT: its 1.2/0.6 via at (163.47, 117.18) is below the layer-change rating (route_width.VIA_GROUP_AMPS:
    4.3 A until MainBoardMerge5 1b, 5.3 A since, with F1101's 4 A trip in the basis)
 17 PACK_PROT: one of its 1.0 mm segments narrowed to 0.9 mm (in memory) fails the 1.0 mm floor
Synthetic, on the same board, in memory:
 18 (b) net_graph: a TRK_VIN corner pulled back 0.05 mm along its segment (an overlapping corner) stays one piece
 19 (b) net_graph: a TRK_VIN segment's end moved onto the middle of the next segment (a T-join) stays one piece
 20 (c) CLASS fails when any of TRK_SW (switch node), TRK_FUSED (fused feed), 5V_AUX (rail), BRAKE_PWR (current
        table) is put on "sig", or K_BUF (guarded) on "hz"; each one alone
 21 FLOOR fails when TRK_SW's floor is taken out of route_width.NET_AMPS
Controls that must PASS: 22 CLASS and FLOOR as the code stands. With the new routed board: 23 WIDTH passes TRK_SW,
TRK_5V, TRK_VIN, PACK_PROT, BRAKE_PWR, 3V3 and 3V3_BUCK (tracks and vias).
The Freerouting check's via findings (ac14571), cases that must FAIL:
 24 BRAKE_PWR: the 7 single 0.8/0.4 vias in d18acdb's copper, each carrying 5 A against its 2.0 A (EST)
 25 3V3 and 3V3_BUCK: d18acdb's 0.6/0.3 vias at 2 A against 1.5 A, and their tracks under 0.51 mm
 26 (03c9070 board, in memory) a 5 A BRAKE_PWR segment moved to B.Cu through one 0.8/0.4 via at each end
MainBoardRouteSmall fixes 2 (checker on 81924ee, fixes 1-4, 10, 16). With 81924ee's board (zones filled), cases that
must FAIL, on its own copper or planted in memory:
 27 TRK_SW's two series 0.6/0.3 vias at (190.38, 102.78) and (191.38, 106.78): the SW pin carries the net's 2.5 A
 28 BRAKE_PWR's 0.55 mm trunk segment (30.17, 36.97)-(30.22, 35.92): not a neck (a 1.80 mm pad isn't fine pitch
    against 1.82 mm, and it's a trunk)
 29 a 3V3 trunk segment (>= 1.5 A) at 0.40 mm plus an identical 0.40 mm copy on top: it must fail as one unit
    ("x2", 0.51 mm needed) and pass with the units split, so the unit cut catches it (MainBoardRouteSmall 23; the
    old case, a 0.20 mm BRAKE_PWR pair, failed on the loop floor either way)
 30 a PACK_PROT layer change made two 0.45/0.2 vias more than 3 mm apart (2.0 A < the 5.3 A basis)
 31 FLOOR with any one of CHAIN_K, STOP_RET, CON2_HI, MOD_3V3, BUCK_VCC, TRK_VCC, PERIPH_EN, GND's floors removed
 32 VIP: a via touching a pad only through a diagonal hash cell, and one centred in a thermal pad that also
    touches a non-thermal pad
MainBoardRouteSmall 23 (checker on 377dc68, findings 1 and 3). With the new routed board, in memory, cases that must
FAIL:
 33 BRAKE_PWR's three B.Cu joints out of J902.1, J903.1 and J904.1 put back to 377dc68's 1.00 mm (each 1.03 mm long,
    beside 2.00 mm stair-step copper that the old unit merge lent its width)
 34 the 3V3 pour neck at U202 pin 7 once its POUR_NECK_OK exception is taken out
 35 AUX_SW's tracks at 0.20 mm under a pour cut to a 0.25 mm band (a narrow pour over a narrow trunk)
 36 the same with a 0.20 mm path beside it, so the pour is in a loop: it must fail its loop floor (re-check of
    cff772c: the "redundant piece" skip let a pour count as the copper round its own tracks)
 37 the U202 neck with its POUR_NECK_OK minimum raised to 0.40 mm (above the neck's 0.33 mm), at its own place
 38 the U202 neck with a copy over its east half, the entry's box cut back between them (every member in it)
PASS (check of e9b5283):
 39 the U202 neck as it is (0.33 mm, its entry's minimum 0.30 mm): passes, and is listed as excepted
Cases 33-39 plant faults on cff772c's copper: pass that board as a 6th argument when the new board is another route.
MainBoardChargerSW (checker on ef46df6), always run, on a stand-in board model (36 and 37 there, 40 and 41 here):
 40 JOINED with every listed net present and none stuck must PASS
 41 JOINED with CHG_OVR_N missing (the net still named EXP3_P14) must FAIL, naming CHG_OVR_N
Exit 1 if any case goes the wrong way.
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD, SCR = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
B03 = os.path.abspath(sys.argv[3]) if len(sys.argv) > 3 else None    # 03c9070's board (cases 13-19)
BNEW = os.path.abspath(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4] != "-" else None   # the new routed board (23)
B81 = os.path.abspath(sys.argv[5]) if len(sys.argv) > 5 else None    # 81924ee's board (cases 27-32)
BCFF = os.path.abspath(sys.argv[6]) if len(sys.argv) > 6 else None   # cff772c's board (cases 33-37)
sys.argv = [sys.argv[0], "--board=" + BOARD]           # route_board reads its options at import
sys.path.insert(0, HERE)
import pcbnew as p  # noqa: E402

import route_board as RB  # noqa: E402
import route_rules as RR  # noqa: E402

b = p.LoadBoard(BOARD)
M = RR.model(b)
code = {v: k for k, v in M.nets.items()}
res = []


def case(n, text, want_fail, failed, got=""):
    ok = failed == want_fail
    res.append(ok)
    print("%2d %-4s %-72s %s%s" % (n, "ok" if ok else "BAD", text, "fails" if failed else "passes",
                                   " (%s)" % got if got else ""))


ISL = RR.all_islands(M)
fails, lines, stuck, deferred = RR.islands_rules(M, ISL)
case(1, "ISLANDS: 247 stuck on d18acdb", True, len(stuck) == 247, "%d stuck, %d deferred" % (len(stuck), len(deferred)))
padless = [(M.nets[n], g) for n, gs in ISL.items() for g in gs if RB.n_pads(g) == 0]
names = {n for n, _ in padless}
case(2, "PADLESS: 17 anchor vias joined to nothing", True,
     len(padless) == 17 and {"MOD_3V3", "NUC_VIN", "N_BUMP1"} <= names, "%d" % len(padless))
f4, _ = RR.r4_islands(M, ISL)
case(3, "R4I: all four WSn_LDO", True, len(f4) == 4, ", ".join(f4))
wf, wl, _ = RR.width_rule(b, {"PACK_PROT", "USB_3V3", "SW_24V"})
case(4, "WIDTH: PACK_PROT", True, any(s.startswith("WIDTH: PACK_PROT") for s in wf), ", ".join(wf))
case(5, "WIDTH: USB_3V3", True, any(s.startswith("WIDTH: USB_3V3") for s in wf))
bump = code["N_BUMP1"]
anchor = [it for g in ISL[bump] if RB.n_pads(g) == 0 for it in g if it.Type() == p.PCB_VIA_T]
case(6, "FANOUT_END: N_BUMP1's anchor via", True, bool(anchor) and not RR.fanout_end_ok(ISL, bump, anchor[0]))

# 7: take one H7_HB segment out, in memory
hb = code["H7_HB"]
segs = sorted([t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and t.GetNetCode() == hb],
              key=lambda t: -t.GetLength())
n0 = len(RR.all_islands(M, {hb})[hb])
cut, f7 = None, []
for t in segs[:20]:                               # the longest segment whose removal splits the net (an overlapped
    b.Remove(t)                                   # one doesn't)
    b.BuildConnectivity()
    if len(RR.all_islands(M, {hb})[hb]) > n0:
        cut = t
        f7, _, _, _ = RR.islands_rules(M, RR.all_islands(M, {hb}))
    b.Add(t)
    b.BuildConnectivity()
    if cut:
        break
case(7, "ONE: H7_HB with one segment taken out", True, any(s.startswith("ONE") and "H7_HB" in s for s in f7),
     "segment %.1f mm" % p.ToMM(cut.GetLength()) if cut else "no splitting segment found")
f10, _, _, _ = RR.islands_rules(M, RR.all_islands(M, {hb, code["WS1_PWR"]}))
case(10, "ONE: H7_HB and WS1_PWR as routed", False, any(s.startswith("ONE") for s in f10), ", ".join(f10))

# 8, 9: route_repair on a copy, with a made-up DRC report
os.makedirs(SCR, exist_ok=True)
cp = os.path.join(SCR, "repair_test.kicad_pcb")
shutil.copy(BOARD, cp)
pro = os.path.splitext(BOARD)[0] + ".kicad_pro"
if os.path.exists(pro):
    shutil.copy(pro, os.path.join(SCR, "RobotBoardV1.kicad_pro"))   # route_board reads the project by this name
g_seg = segs[0]
other = [t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and RB.short(t.GetNetname()) == "SCK_E"]
other = other or [t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and RB.group(t.GetNetname()) == 4]
o_seg = other[0]
w1 = [t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and RB.short(t.GetNetname()) == "WS1_PWR"][0]
U = lambda t: t.m_Uuid.AsString()  # noqa: E731


def drc(pairs):
    return {"violations": [{"type": "clearance", "items": [{"uuid": U(a), "description": RB.short(a.GetNetname())},
                                                           {"uuid": U(c), "description": RB.short(c.GetNetname())}]}
                           for a, c in pairs]}


def repair(pairs):
    js = os.path.join(SCR, "repair_test.json")
    json.dump(drc(pairs), open(js, "w"))
    shutil.copy(BOARD, cp)
    r = subprocess.run([sys.executable, os.path.join(HERE, "route_repair.py"), cp, js], capture_output=True, text=True)
    left = {U(t) for t in p.LoadBoard(cp).GetTracks()}
    return r.returncode, r.stdout, left


rc, out, left = repair([(g_seg, o_seg)])
case(8, "route_repair: H7_HB kept, %s taken" % RB.short(o_seg.GetNetname()), False,
     not (rc == 0 and U(g_seg) in left and U(o_seg) not in left), "exit %d" % rc)
rc, out, left = repair([(g_seg, w1)])
case(9, "route_repair: H7_HB against WS1_PWR, nothing taken, exit 1", True,
     rc == 1 and U(g_seg) in left and U(w1) in left and "NOT REPAIRED" in out, "exit %d" % rc)

# 11: SW_24V's light link to R910
r910 = [pd for fp in b.GetFootprints() if fp.GetReference() == "R910" for pd in fp.Pads()
        if RB.short(pd.GetNetname()) == "SW_24V"]
thin = [t for t in b.GetTracks() if t.Type() == p.PCB_TRACE_T and RB.short(t.GetNetname()) == "SW_24V"
        and p.ToMM(t.GetWidth()) <= 0.2 + 1e-6]
near = [t for t in thin if r910 and (r910[0].HitTest(t.GetStart()) or r910[0].HitTest(t.GetEnd()))]
sw_bad = [s for s in wl if s.strip().startswith("SW_24V ") and "0.20 mm <" in s]
case(11, "WIDTH: SW_24V 0.2 mm link to R910", False, not near or bool(sw_bad),
     "%d thin segments at R910, %d flagged" % (len(near), len(sw_bad)))

can = code["N_UARTA_RX"]
rpad = [pd for fp in b.GetFootprints() if fp.GetReference().startswith("R") and fp.GetValue() == "330R"
        for pd in fp.Pads() if pd.GetNetCode() == can]
case(12, "FANOUT_END: N_UARTA_RX's 330R pad", False, not (rpad and RR.fanout_end_ok(ISL, can, rpad[0])))

# ------------------------------------------------------------------ MainBoardRouteSmall fixes (cases 13-23)
import route_width as W  # noqa: E402


def bad_lines(lines, net):
    return [x.strip() for x in lines if x.strip().startswith(net + " ") and ("mm <" in x or "rated" in x)]


if B03:
    b3 = p.LoadBoard(B03)
    b3.BuildConnectivity()
    f3, l3, _ = RR.width_rule(b3, {"TRK_SW", "TRK_5V", "TRK_VIN", "PACK_PROT"})
    u1101 = b3.FindFootprintByReference("U1101").FindPadByNumber("8")
    l1101 = b3.FindFootprintByReference("L1101").FindPadByNumber("1")
    sw = [t for n, t, need in RR.LAST_BAD if n == "TRK_SW"]
    near_u = any(u1101.HitTest(t.GetStart()) or u1101.HitTest(t.GetEnd()) for t in sw)
    near_l = any(l1101.HitTest(t.GetStart()) or l1101.HitTest(t.GetEnd()) for t in sw)
    case(13, "(a) WIDTH: TRK_SW 0.15 mm, U1101.8 to L1101.1", True,
         bool(sw) and all(p.ToMM(t.GetWidth()) < 0.16 for t in sw) and near_u and near_l,
         "%d segments, at U1101.8 %s, at L1101.1 %s" % (len(sw), near_u, near_l))
    t5 = [x for x in bad_lines(l3, "TRK_5V") if "0.40 mm < 0.45 mm" in x]
    tv = [x for x in bad_lines(l3, "TRK_VIN") if "0.55 mm < 0.63 mm" in x]
    case(14, "(b) WIDTH: TRK_5V 0.40 < 0.45 and TRK_VIN 0.55 < 0.63 (T-joins)", True, bool(t5) and bool(tv),
         "%d and %d segments" % (len(t5), len(tv)))
    v5 = [x for x in bad_lines(l3, "TRK_5V") if "rated 1.5 A" in x]
    case(15, "(b) WIDTH: two TRK_5V 0.6 mm vias over their 1.5 A", True, len(v5) == 2, "; ".join(v5))
    PPA = "< %.2f A" % W.VIA_GROUP_AMPS["PACK_PROT"]   # MainBoardMerge5 1b: the basis, not a fixed 4.30
    vp = [x for x in bad_lines(l3, "PACK_PROT") if "(163.47, 117.18)" in x and PPA in x]
    case(16, "PACK_PROT: the 1.2/0.6 via at (163.47, 117.18) under its %s basis" % PPA[2:], True, bool(vp),
         "; ".join(vp))
    pp = sorted([t for t in b3.GetTracks() if t.Type() == p.PCB_TRACE_T and RB.short(t.GetNetname()) == "PACK_PROT"
                 and p.ToMM(t.GetWidth()) >= 0.99], key=lambda t: -t.GetLength())[0]
    w0 = pp.GetWidth()
    pp.SetWidth(p.FromMM(0.9))
    f17, l17, _ = RR.width_rule(b3, {"PACK_PROT"})
    hit = [x for x in bad_lines(l17, "PACK_PROT") if "0.90 mm < 1.00 mm" in x]
    pp.SetWidth(w0)
    case(17, "PACK_PROT: a 1.0 mm segment at 0.9 mm", True, bool(hit), hit[0] if hit else "")

    # 18, 19: move a TRK_VIN track end, in memory, and count net_graph's pieces with pads
    def pieces(bd, net):
        J, adj = RR.net_graph(bd, net)
        seen, n = set(), 0
        for s0 in range(len(J)):
            if s0 in seen or J[s0][0] != "pad":
                continue
            n += 1
            st = [s0]
            seen.add(s0)
            while st:
                x = st.pop()
                for y in adj[x]:
                    if y not in seen:
                        seen.add(y)
                        st.append(y)
        return n
    nv = [k for k, v in b3.GetNetsByNetcode().items() if RB.short(v.GetNetname()) == "TRK_VIN"][0]
    trs = [t for t in b3.GetTracks() if t.Type() == p.PCB_TRACE_T and t.GetNetCode() == nv]
    n0 = pieces(b3, nv)
    pair = None
    for t in sorted(trs, key=lambda t: -t.GetLength()):
        for u in trs:
            if u is not t and u.GetLayer() == t.GetLayer() and u.GetStart() == t.GetEnd() and \
                    u.GetLength() > p.FromMM(1.0) and t.GetLength() > p.FromMM(1.0):
                pair = (t, u)
                break
        if pair:
            break
    t, u = pair
    A, Bp = t.GetStart(), t.GetEnd()
    d = (A - Bp)
    k = p.FromMM(0.05) / max(d.EuclideanNorm(), 1)
    back = p.VECTOR2I(int(Bp.x + d.x * k), int(Bp.y + d.y * k))
    t.SetEnd(back)                                   # t now ends 0.05 mm short of u's start: the copper overlaps
    n18 = pieces(b3, nv)
    t.SetEnd(Bp)
    case(18, "(b) net_graph: an overlapping corner (TRK_VIN, 0.05 mm)", False, n18 != n0,
         "%d pieces with pads, %d before" % (n18, n0))
    mid = p.VECTOR2I((A.x + Bp.x) // 2, (A.y + Bp.y) // 2)
    u.SetStart(mid)                                  # u starts mid-way along t: a T-join
    n19 = pieces(b3, nv)
    u.SetStart(Bp)
    case(19, "(b) net_graph: a T-join (TRK_VIN, end onto mid-segment)", False, n19 != n0,
         "%d pieces with pads, %d before" % (n19, n0))

    # 26: a 5 A net with single 0.8/0.4 vias (the Freerouting check: BRAKE_PWR's 7 in d18acdb's copper). In memory:
    # a long BRAKE_PWR F.Cu segment that carries the full 5 A is split in three, the middle third moved to B.Cu
    # through one 0.8/0.4 via at each end.
    nb5 = [k for k, v in b3.GetNetsByNetcode().items() if RB.short(v.GetNetname()) == "BRAKE_PWR"][0]
    J5, adj5 = RR.net_graph(b3, nb5)
    pick = None
    for k in sorted(range(len(J5)), key=lambda k: -(J5[k][1].GetLength() if J5[k][0] == "trk" else 0)):
        if J5[k][0] != "trk" or J5[k][1].GetLayer() != p.F_Cu or J5[k][1].GetLength() < p.FromMM(4.0):
            continue
        need_, cur_, loop_ = RR._cut_need("BRAKE_PWR", J5, RR._cut(adj5, {k}, len(J5)))
        if not loop_ and cur_ >= 5.0 - 1e-6:
            pick = J5[k][1]
            break
    v26 = []
    if pick:
        A, Bp = pick.GetStart(), pick.GetEnd()
        Mv = p.VECTOR2I(A.x + (Bp.x - A.x) // 3, A.y + (Bp.y - A.y) // 3)
        Nv = p.VECTOR2I(A.x + 2 * (Bp.x - A.x) // 3, A.y + 2 * (Bp.y - A.y) // 3)
        added = []
        for a_, c_, L in ((Mv, Nv, p.B_Cu), (Nv, Bp, p.F_Cu)):
            t_ = p.PCB_TRACK(b3)
            t_.SetStart(a_)
            t_.SetEnd(c_)
            t_.SetWidth(pick.GetWidth())
            t_.SetLayer(L)
            t_.SetNetCode(nb5)
            b3.Add(t_)
            added.append(t_)
        for pos in (Mv, Nv):
            v_ = p.PCB_VIA(b3)
            v_.SetPosition(pos)
            v_.SetDrill(p.FromMM(0.4))
            v_.SetWidth(p.FromMM(0.8))
            v_.SetLayerPair(p.F_Cu, p.B_Cu)
            v_.SetViaType(p.VIATYPE_THROUGH)
            v_.SetNetCode(nb5)
            b3.Add(v_)
            added.append(v_)
        pick.SetEnd(Mv)
        f26, l26, _ = RR.width_rule(b3, {"BRAKE_PWR"})
        pick.SetEnd(Bp)
        for x in added:
            b3.Remove(x)
        v26 = [x for x in bad_lines(l26, "BRAKE_PWR") if "via 0.80" in x and "rated 2.0 A < 5.00 A" in x]
    case(26, "BRAKE_PWR (5 A): a layer change through one 0.8/0.4 via", True, len(v26) == 2,
         "; ".join(v26) if v26 else ("no 5 A segment found" if not pick else "not flagged"))

# 20-22: CLASS and FLOOR (code only, no board needed)
names = {RB.short(n.GetNetname()): n.GetNetname() for n in b.GetNetsByNetcode().values()}
f22c, _ = RR.class_rule(names)
f22f, _ = RR.floor_rule()
orig = RB.wclass
got = []
for net, cls in (("TRK_SW", "sig"), ("TRK_FUSED", "sig"), ("5V_AUX", "sig"), ("BRAKE_PWR", "sig"), ("K_BUF", "hz")):
    RB.wclass = (lambda f, net=net, cls=cls: cls if RB.short(f) == net else orig(f))
    fx, lx = RR.class_rule(names)
    got.append((net, bool(fx) and any(x.strip().startswith(net + " ") for x in lx)))
RB.wclass = orig
case(20, "(c) CLASS: TRK_SW, TRK_FUSED, 5V_AUX, BRAKE_PWR on sig, K_BUF on hz", True, all(g for _, g in got),
     ", ".join("%s %s" % (n, "caught" if g else "MISSED") for n, g in got))
keep = W.NET_AMPS.pop("TRK_SW")
f21, l21 = RR.floor_rule()
W.NET_AMPS["TRK_SW"] = keep
case(21, "FLOOR: TRK_SW's floor taken out", True, bool(f21) and any("TRK_SW" in x for x in l21), ", ".join(f21))
case(22, "CLASS and FLOOR as the code stands", False, bool(f22c or f22f), ", ".join(f22c + f22f))

# 24, 25: the Freerouting check's via findings, on d18acdb's own copper (the first board)
b.BuildConnectivity()
f24, l24, _ = RR.width_rule(b, {"BRAKE_PWR", "3V3", "3V3_BUCK"})
# MainBoardRouteSmall fixes 2: the via rule now rates every via-only cut (two single vias in series round a loop
# are one cut of 4.0 A), so the 7 single vias show up in one-via or two-via cuts: count the distinct vias
v24 = {(round(p.ToMM(v.GetPosition().x), 2), round(p.ToMM(v.GetPosition().y), 2))
       for n_, vs, want, rated in RR.LAST_VIAS if n_ == "BRAKE_PWR" for v in vs
       if abs(p.ToMM(v.GetBoundingBox().GetWidth()) - 0.80) < 0.01}
OLD7 = {(31.72, 24.42), (25.58, 21.28), (31.72, 33.03), (29.58, 20.17), (41.62, 61.67), (29.58, 15.33), (32.67, 47.67)}
v24 = {(round(x - 50, 2), round(y - 50, 2)) for x, y in v24}
case(24, "BRAKE_PWR: d18acdb's 7 single 0.8/0.4 vias at 5 A", True, OLD7 <= v24,
     "%d of the 7 caught; %d 0.8/0.4 vias in failing cuts in all (the pair at (17.42, 15.72) is new: two vias "
     "%.1f A < 5 A)" % (len(OLD7 & v24), len(v24), 4.0))
v25 = [x for n_ in ("3V3", "3V3_BUCK") for x in bad_lines(l24, n_) if "via 0.60" in x and "rated 1.5 A < 2.00 A" in x]
t25 = [x for n_ in ("3V3", "3V3_BUCK") for x in bad_lines(l24, n_) if "< 0.51 mm (2.00 A)" in x]
# fixes 2: U401 (ESP32) is rated 0.5 A and R781 is light, so the vias to U401.2 and R781.1 no longer fail: 6 of 8
case(25, "3V3, 3V3_BUCK: 0.6/0.3 vias and tracks under 0.51 mm at 2 A (d18acdb)", True, len(v25) == 6 and bool(t25),
     "%d vias, %d tracks" % (len(v25), len(t25)))

if BNEW:
    bn = p.LoadBoard(BNEW)
    bn.BuildConnectivity()
    fn, ln, _ = RR.width_rule(bn)
    case(23, "WIDTH on the new board: every floored net, tracks and vias", False, bool(fn), ", ".join(fn))
# Cases 33-37 plant faults on cff772c's copper (the BRAKE_PWR joints, U202's pour, AUX_SW's pour): give that board as
# the 6th argument when the new board is another route (MainBoardReroute4); without it they use the new board.
BC = BCFF or BNEW         # (read with the other arguments: sys.argv is reset for route_board at import)
if BC:
    if BC != BNEW:
        bn = p.LoadBoard(BC)
        bn.BuildConnectivity()
    # MainBoardRouteSmall 23 (checker on 377dc68). 33: BRAKE_PWR's three B.Cu joints out of J902.1-J904.1 as 377dc68
    # had them (1.00 mm, 1.03 mm long, beside 2.00 mm stair-step copper), put back in memory: each must fail
    J33 = [(10.775, 26.275), (10.775, 37.875), (10.775, 49.475)]
    t33 = []
    for t in bn.GetTracks():
        if t.Type() == p.PCB_TRACE_T and t.GetLayer() == p.B_Cu and RB.short(t.GetNetname()) == "BRAKE_PWR" and any(
                abs(p.ToMM(t.GetStart().x) - 50 - x) < 0.02 and abs(p.ToMM(t.GetStart().y) - 50 - y) < 0.02
                for x, y in J33):
            t33.append((t, t.GetWidth()))
            t.SetWidth(p.FromMM(1.0))
    f33, l33, _ = RR.width_rule(bn, {"BRAKE_PWR"})
    for t, w0 in t33:
        t.SetWidth(w0)
    h33 = [x for x in bad_lines(l33, "BRAKE_PWR") if "1.00 mm < 1.82 mm (5.00 A)" in x and
           any("(%.1f, %.1f)" % (x_, y_) in x for x_, y_ in J33)]
    case(33, "BRAKE_PWR: 377dc68's three 1.00 mm joints at J902.1-J904.1, beside 2.0 mm stair steps", True,
         len(t33) == 3 and len(h33) == 3, "%d joints, %d fail: %s" % (len(t33), len(h33), "; ".join(h33)))
    # 34: the 3V3 pour neck at U202 pin 7 must fail once its POUR_NECK_OK exception is taken out
    keep34 = dict(RR.POUR_NECK_OK)
    RR.POUR_NECK_OK.clear()
    f34, l34, _ = RR.width_rule(bn, {"3V3"})
    RR.POUR_NECK_OK.update(keep34)
    h34 = [x for x in bad_lines(l34, "3V3") if x.startswith("3V3 pour ")]
    case(34, "3V3: the pour neck at U202 pin 7, its exception taken out", True, bool(h34), h34[0] if h34 else "")
    # 35: a narrow pour over a narrow trunk: AUX_SW's tracks to 0.20 mm and its pour's fill to a 0.25 mm band along
    # them, in memory (the 2.5 A link needs 0.70 mm)
    na = [k for k, v in bn.GetNetsByNetcode().items() if RB.short(v.GetNetname()) == "AUX_SW"][0]
    za = [z for z in bn.Zones() if z.GetNetCode() == na and z.GetZoneName() == "SWPOUR_AUX_SW"]
    h35, n35 = [], 0
    if za:
        keepf = p.SHAPE_POLY_SET(za[0].GetFilledPolysList(p.F_Cu))
        band = p.SHAPE_POLY_SET()
        kept = []
        for t in bn.GetTracks():
            if t.Type() == p.PCB_TRACE_T and t.GetNetCode() == na and t.GetLayer() == p.F_Cu:
                kept.append((t, t.GetWidth()))
                t.SetWidth(p.FromMM(0.20))
                tt = p.PCB_TRACK(bn)
                tt.SetStart(t.GetStart())
                tt.SetEnd(t.GetEnd())
                tt.SetWidth(p.FromMM(0.25))
                tt.SetLayer(p.F_Cu)
                sg = p.SHAPE_POLY_SET()
                tt.TransformShapeToPolygon(sg, p.F_Cu, 0, p.FromMM(0.005), p.ERROR_INSIDE)
                band.BooleanAdd(sg)
                n35 += 1
        za[0].SetFilledPolysList(p.F_Cu, band)
        f35, l35, _ = RR.width_rule(bn, {"AUX_SW"})
        # 36 (checker's re-check of cff772c): the same narrow pour in a loop. A 0.20 mm path 1 mm off the link joins
        # its two ends, so the pour is a loop member; it must fail its loop floor, not be skipped as "redundant"
        # copper inside the pour round it
        ends = sorted((p.ToMM(q.x), p.ToMM(q.y)) for t, _ in kept for q in (t.GetStart(), t.GetEnd()))
        (xa, ya), (xb, yb) = ends[0], ends[-1]
        par = []
        for (x0, y0), (x1, y1) in (((xa, ya), (xa, ya - 1.0)), ((xa, ya - 1.0), (xb, ya - 1.0)),
                                   ((xb, ya - 1.0), (xb, yb))):
            tp = p.PCB_TRACK(bn)
            tp.SetStart(p.VECTOR2I(p.FromMM(x0), p.FromMM(y0)))
            tp.SetEnd(p.VECTOR2I(p.FromMM(x1), p.FromMM(y1)))
            tp.SetWidth(p.FromMM(0.20))
            tp.SetLayer(p.F_Cu)
            tp.SetNetCode(na)
            bn.Add(tp)
            par.append(tp)
        f36, l36, _ = RR.width_rule(bn, {"AUX_SW"})
        for tp in par:
            bn.Remove(tp)
        za[0].SetFilledPolysList(p.F_Cu, keepf)
        for t, w0 in kept:
            t.SetWidth(w0)
        h35 = [x for x in bad_lines(l35, "AUX_SW") if x.startswith("AUX_SW pour 0.2")]
        h36 = [x for x in bad_lines(l36, "AUX_SW") if x.startswith("AUX_SW pour 0.2") and "in a loop" in x]
    else:
        h36 = []
    case(35, "AUX_SW: a 0.25 mm pour over 0.20 mm tracks (%d segments)" % n35, True, bool(h35), h35[0] if h35 else "")
    case(36, "AUX_SW: the same 0.25 mm pour in a loop (a 0.20 mm path beside it)", True, bool(h36),
         h36[0] if h36 else "")
    # 37: POUR_NECK_OK's minimum: with the U202 entry's minimum raised above the neck's 0.33 mm, the neck must fail
    keep37 = dict(RR.POUR_NECK_OK)
    for k_ in list(RR.POUR_NECK_OK):
        RR.POUR_NECK_OK[k_] = (0.40, RR.POUR_NECK_OK[k_][1])
    f37, l37, _ = RR.width_rule(bn, {"3V3"})
    RR.POUR_NECK_OK.clear()
    RR.POUR_NECK_OK.update(keep37)
    U202N = "(47.9, 19.1)"             # the U202 pin 7 neck's place in WIDTH's lines (check of e9b5283: match it)
    h37 = [x for x in bad_lines(l37, "3V3") if x.startswith("3V3 pour ") and U202N in x]
    case(37, "3V3: the U202 pour neck under its POUR_NECK_OK minimum (raised to 0.40 mm)", True, bool(h37),
         h37[0] if h37 else "")
    # 38 (check of e9b5283): every segment of the unit must lie in the box. A unit is the copies of one piece of
    # track lying over each other (_near: a copy's ends inside the piece's copper), so on this geometry no member can
    # reach past the real box. In memory: a copy of the neck's segment laid over its east half, ending 0.09 mm past
    # the segment's end (inside its copper, so one unit), and the entry's box cut back to x1 = segment end + 0.04 mm.
    # The segment then lies inside the box and the copy reaches out: the neck must fail (the old check looked at the
    # unit's first member only)
    nc3 = [k for k, v in bn.GetNetsByNetcode().items() if RB.short(v.GetNetname()) == "3V3"][0]
    neck = [t for t in bn.GetTracks() if t.Type() == p.PCB_TRACE_T and t.GetNetCode() == nc3 and t.GetLayer() == p.F_Cu
            and all(47.8 <= p.ToMM(q.x) - 50 <= 48.4 and 18.9 <= p.ToMM(q.y) - 50 <= 19.2
                    for q in (t.GetStart(), t.GetEnd()))]
    h38, n38 = [], 0
    if neck:
        t0_ = max(neck, key=lambda t: t.GetLength())
        a_, b_ = t0_.GetStart(), t0_.GetEnd()
        if a_.x > b_.x:
            a_, b_ = b_, a_
        ax, ay, bx, by = p.ToMM(a_.x), p.ToMM(a_.y), p.ToMM(b_.x), p.ToMM(b_.y)
        L_ = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
        ux, uy = (bx - ax) / L_, (by - ay) / L_
        tp = p.PCB_TRACK(bn)
        tp.SetStart(p.VECTOR2I(p.FromMM((ax + bx) / 2), p.FromMM((ay + by) / 2)))
        tp.SetEnd(p.VECTOR2I(p.FromMM(bx + 0.09 * ux), p.FromMM(by + 0.09 * uy)))
        tp.SetWidth(t0_.GetWidth())
        tp.SetLayer(p.F_Cu)
        tp.SetNetCode(nc3)
        bn.Add(tp)
        keep38 = dict(RR.POUR_NECK_OK)
        RR.POUR_NECK_OK.clear()
        for (n_, x0, y0, x1, y1), v_ in keep38.items():
            RR.POUR_NECK_OK[(n_, x0, y0, (bx - 50 + 0.04) if n_ == "3V3" else x1, y1)] = v_
        seen38 = []
        orig38 = RR._pour_ok

        def spy38(name, J, unit, wmm):
            if name == "3V3":
                seen38.append(len(unit))
            return orig38(name, J, unit, wmm)
        RR._pour_ok = spy38
        f38, l38, _ = RR.width_rule(bn, {"3V3"})
        RR._pour_ok = orig38
        RR.POUR_NECK_OK.clear()
        RR.POUR_NECK_OK.update(keep38)
        bn.Remove(tp)
        n38 = max(seen38 or [0])
        h38 = [x for x in bad_lines(l38, "3V3") if x.startswith("3V3 pour ")]
    case(38, "3V3: the U202 neck with a copy over its east half, box cut back past one member", True,
         bool(h38) and n38 >= 2, (h38[0] if h38 else "no neck segment found in the box" if not neck else "") +
         "; largest unit judged: %d members" % n38)
    # 39 (check of e9b5283): the U202 neck at 0.33 mm still passes under the tightened code (0.30 mm minimum, every
    # segment in the box), and is listed as excepted, at its own place
    f39, l39, _ = RR.width_rule(bn, {"3V3"})
    h39 = [x for x in bad_lines(l39, "3V3")]
    e39 = [x.strip() for x in l39 if "excepted (POUR_NECK_OK): 3V3 pour" in x and "(47.9, 19.1)" in x]
    case(39, "3V3: the U202 neck at 0.33 mm, its entry as written (0.30 mm minimum)", False, bool(h39) or not e39,
         (h39[0] if h39 else "") or (e39[0][:90] if e39 else "not listed as excepted"))

if B81:
    b8 = p.LoadBoard(B81)
    b8.BuildConnectivity()

    def at(net, x, y, tol=0.03):
        for t in b8.GetTracks():
            if t.Type() == p.PCB_VIA_T and RB.short(t.GetNetname()) == net and \
                    abs(p.ToMM(t.GetPosition().x) - 50 - x) < tol and abs(p.ToMM(t.GetPosition().y) - 50 - y) < tol:
                return t
        return None
    f27, l27, _ = RR.width_rule(b8, {"TRK_SW"})
    v27 = [x for x in bad_lines(l27, "TRK_SW") if "rated" in x and ("(190.38, 102.78)" in x or "(191.38, 106.78)" in x)]
    case(27, "TRK_SW: two series 0.6/0.3 vias carry the SW pin's 2.5 A (81924ee)", True, len(v27) == 2, "; ".join(v27))
    f28, l28, _ = RR.width_rule(b8, {"BRAKE_PWR"})
    t28 = [x for x in bad_lines(l28, "BRAKE_PWR") if "0.55 mm < 1.82 mm" in x and "(30.2, 37.0)-(30.2, 35.9)" in x]
    case(28, "BRAKE_PWR: the 0.55 mm trunk 'neck' (30.17, 36.97)-(30.22, 35.92) (81924ee)", True, bool(t28),
         t28[0] if t28 else "")
    # 29 (MainBoardRouteSmall 23, checker on 377dc68, finding 4): an overlapping copy caught by the unit cut itself.
    # A 3V3 trunk segment (a cut carrying >= 1.5 A) set to 0.40 mm with an identical 0.40 mm copy on top: cut
    # together they carry the cut's current and need 0.51 mm, so the line must say "x2"; cut one at a time (units
    # split, in memory) each is a loop at 3V3's BASE 0.40 mm and passes. So the merge, not a loop floor, catches it.
    n29 = [k for k, v in b8.GetNetsByNetcode().items() if RB.short(v.GetNetname()) == "3V3"][0]
    J8, adj8 = RR.net_graph(b8, n29)
    pick = None
    for k in sorted(range(len(J8)), key=lambda k: -(J8[k][1].GetLength() if J8[k][0] == "trk" else 0)):
        if J8[k][0] != "trk" or RR._in_zone(J8, adj8, k):
            continue
        need_, cur_, loop_ = RR._cut_need("3V3", J8, RR._cut(adj8, {k}, len(J8)))
        if not loop_ and cur_ >= 1.5 and need_ > 0.40 + 1e-6:
            pick = J8[k][1]
            break
    t29, c29, why29 = [], [], "no 3V3 trunk segment found"
    if pick is not None:
        w0 = pick.GetWidth()
        pick.SetWidth(p.FromMM(0.40))
        dup = p.PCB_TRACK(b8)
        dup.SetStart(pick.GetStart())
        dup.SetEnd(pick.GetEnd())
        dup.SetWidth(p.FromMM(0.40))
        dup.SetLayer(pick.GetLayer())
        dup.SetNetCode(n29)
        b8.Add(dup)
        f29, l29, _ = RR.width_rule(b8, {"3V3"})
        units0 = RR._units
        RR._units = lambda J, adj: [[k] for k in range(len(J)) if J[k][0] == "trk"]
        f29c, l29c, _ = RR.width_rule(b8, {"3V3"})
        RR._units = units0
        b8.Remove(dup)
        pick.SetWidth(w0)
        s0 = pick.GetStart()
        where = "(%.1f, %.1f)" % (p.ToMM(s0.x) - 50, p.ToMM(s0.y) - 50)
        t29 = [x for x in bad_lines(l29, "3V3") if "0.40 mm < 0.51 mm" in x and " x2 " in x and where in x]
        c29 = [x for x in bad_lines(l29c, "3V3") if "0.40 mm" in x and where in x]
        why29 = (t29[0] if t29 else "no x2 line") + ("; split: " + c29[0] if c29 else "; split units: passes")
    case(29, "3V3: a 0.40 mm trunk segment and its identical copy fail only as one unit (x2)", True,
         bool(t29) and not c29, why29)
    # 30: a PACK_PROT layer change as two 0.45/0.2 vias, the second moved 3.5 mm out on F.Cu and B.Cu stubs
    v1, v2 = at("PACK_PROT", 149.675, 88.825, 0.05), at("PACK_PROT", 150.875, 88.125, 0.05)
    keep = [(v.GetPosition(), v.GetWidth(p.F_Cu), v.GetDrillValue()) for v in (v1, v2)]
    for v in (v1, v2):
        v.SetWidth(p.FromMM(0.45))
        v.SetDrill(p.FromMM(0.2))
    q2 = v2.GetPosition()
    dx, dy = q2.x - v1.GetPosition().x, q2.y - v1.GetPosition().y
    L_ = (dx * dx + dy * dy) ** 0.5
    q3 = p.VECTOR2I(int(q2.x + dx / L_ * p.FromMM(3.5)), int(q2.y + dy / L_ * p.FromMM(3.5)))
    npp = v1.GetNetCode()
    stubs = []
    for lay in (p.F_Cu, p.B_Cu):
        t_ = p.PCB_TRACK(b8)
        t_.SetStart(q2)
        t_.SetEnd(q3)
        t_.SetWidth(p.FromMM(0.4))
        t_.SetLayer(lay)
        t_.SetNetCode(npp)
        b8.Add(t_)
        stubs.append(t_)
    v2.SetPosition(q3)
    dist = ((q3.x - v1.GetPosition().x) ** 2 + (q3.y - v1.GetPosition().y) ** 2) ** 0.5
    f30, l30, _ = RR.width_rule(b8, {"PACK_PROT"})
    v2.SetPosition(keep[1][0])
    for t_ in stubs:
        b8.Remove(t_)
    for v, (q, w_, d_) in zip((v1, v2), keep):
        v.SetWidth(w_)
        v.SetDrill(d_)
    v30 = [x for x in bad_lines(l30, "PACK_PROT") if "0.45+0.45" in x and
           "rated 2.0 A < %.2f A" % W.VIA_GROUP_AMPS["PACK_PROT"] in x]
    case(30, "PACK_PROT: two 0.45/0.2 vias %.1f mm apart at one layer change" % p.ToMM(dist), True, bool(v30),
         v30[0] if v30 else "")
    # 31: FLOOR, each of the nets the checker's P6 found unguarded, its floor taken out alone
    got31 = []
    for n_ in ("CHAIN_K", "STOP_RET", "CON2_HI", "MOD_3V3", "BUCK_VCC", "TRK_VCC", "PERIPH_EN", "GND"):
        keep_ = W.NET_AMPS.pop(n_)
        f31, l31 = RR.floor_rule()
        W.NET_AMPS[n_] = keep_
        got31.append((n_, bool(f31) and any(x.strip().startswith(n_ + ":") for x in l31)))
    case(31, "FLOOR: one of CHAIN_K .. GND's floors taken out (each alone)", True, all(g for _, g in got31),
         ", ".join("%s %s" % (n_, "caught" if g else "MISSED") for n_, g in got31))
    # 32: VIP, in memory: (a) a via touching a pad's corner from the diagonal hash cell (a 0.2 mm hash); (b) a via
    # centred in a pad taken as thermal that also touches a neighbouring pad
    pads32 = [pd for fp in b8.GetFootprints() if fp.GetReference() == "U202" for pd in fp.Pads()]
    pa = sorted(pads32, key=lambda pd: pd.GetNumber())[0]
    bb = pa.GetBoundingBox()
    via = p.PCB_VIA(b8)
    via.SetWidth(p.FromMM(0.45))
    via.SetDrill(p.FromMM(0.2))
    via.SetLayerPair(p.F_Cu, p.B_Cu)
    via.SetViaType(p.VIATYPE_THROUGH)
    r = p.FromMM(0.225)
    via.SetPosition(p.VECTOR2I(bb.GetRight() + int(r * 0.55), bb.GetBottom() + int(r * 0.55)))
    b8.Add(via)
    f32a, l32a, c32a = RR.vip_rule(b8, G=200000)
    b8.Remove(via)
    nb = sorted(pads32, key=lambda pd: (pd.GetPosition() - pa.GetPosition()).EuclideanNorm())[1]
    qa, qb = pa.GetPosition(), nb.GetPosition()
    mid = p.VECTOR2I(int(qa.x + 0.28 * (qb.x - qa.x)), int(qa.y + 0.28 * (qb.y - qa.y)))
    via.SetPosition(mid)
    b8.Add(via)
    old_th = RR.thermal_pads
    RR.thermal_pads = lambda bd: old_th(bd) | {("U202", pa.GetNumber())}
    f32b, l32b, c32b = RR.vip_rule(b8)
    RR.thermal_pads = old_th
    b8.Remove(via)
    case(32, "VIP: a diagonal-cell touch, and a thermal-pad via touching a non-thermal pad", True,
         c32a[1] >= 1 and c32b[1] >= 1, "touching: %d (diagonal), %d (thermal + neighbour)" % (c32a[1], c32b[1]))

# MainBoardChargerSW (checker on ef46df6): JOINED's missing-net branch, on a stand-in board model (no board needed).
# 40 (36 on MainBoardChargerSW): every net in joined_base.txt present, nothing stuck: passes. 41 (37 there):
# CHG_OVR_N still named EXP3_P14 (a board without the charger update): must fail, naming CHG_OVR_N.
class _StandIn:
    pass


_m = _StandIn()
_base = RR.joined_base()
_m.nets = {i + 1: n for i, n in enumerate(_base)}
f40, l40 = RR.joined_rule(_m, {})
case(40, "JOINED: every listed net on the board, none stuck (stand-in model)", False, bool(f40), ", ".join(f40))
_m.nets = {i + 1: ("EXP3_P14" if n == "CHG_OVR_N" else n) for i, n in enumerate(_base)}
f41, l41 = RR.joined_rule(_m, {})
case(41, "JOINED: CHG_OVR_N missing (still EXP3_P14): fails by name", True,
     f41 == ["JOINED missing nets: CHG_OVR_N"] and any("not on this board" in x and "CHG_OVR_N" in x for x in l41),
     ", ".join(f41))

print("%d of %d as expected" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)
