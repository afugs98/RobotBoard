#!/usr/bin/env python3
"""Self-test for route_rules.py and route_repair.py's protected nets (MainBoardRouteSmall, checker on d18acdb).
KiCad's bundled Python, run from Hardware/V1:

    test_route_rules.py <d18acdb board> <scratch dir> [<03c9070 board> [<new routed board>]]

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
 16 PACK_PROT: its 1.2/0.6 via at (163.47, 117.18) is below the 4.3 A layer-change rating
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
BNEW = os.path.abspath(sys.argv[4]) if len(sys.argv) > 4 else None   # the new routed board (case 23)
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
    vp = [x for x in bad_lines(l3, "PACK_PROT") if "(163.47, 117.18)" in x and "< 4.30 A" in x]
    case(16, "PACK_PROT: the 1.2/0.6 via at (163.47, 117.18) under 4.3 A", True, bool(vp), "; ".join(vp))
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
v24 = [x for x in bad_lines(l24, "BRAKE_PWR") if "via 0.80" in x and "rated 2.0 A < 5.00 A" in x]
case(24, "BRAKE_PWR: d18acdb's 7 single 0.8/0.4 vias at 5 A", True, len(v24) == 7, "%d vias" % len(v24))
v25 = [x for n_ in ("3V3", "3V3_BUCK") for x in bad_lines(l24, n_) if "via 0.60" in x and "rated 1.5 A < 2.00 A" in x]
t25 = [x for n_ in ("3V3", "3V3_BUCK") for x in bad_lines(l24, n_) if "< 0.51 mm (2.00 A)" in x]
case(25, "3V3, 3V3_BUCK: 0.6/0.3 vias and tracks under 0.51 mm at 2 A (d18acdb)", True, len(v25) == 8 and bool(t25),
     "%d vias, %d tracks" % (len(v25), len(t25)))

if BNEW:
    bn = p.LoadBoard(BNEW)
    bn.BuildConnectivity()
    fn, ln, _ = RR.width_rule(bn, {"TRK_SW", "TRK_5V", "TRK_VIN", "PACK_PROT", "BRAKE_PWR", "3V3", "3V3_BUCK"})
    case(23, "WIDTH on the new board: TRK_SW, TRK_5V, TRK_VIN, PACK_PROT, BRAKE_PWR, 3V3, 3V3_BUCK", False, bool(fn),
         ", ".join(fn))

print("%d of %d as expected" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)
