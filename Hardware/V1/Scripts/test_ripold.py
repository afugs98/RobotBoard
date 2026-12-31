#!/usr/bin/env python3
"""MainBoardFinish4 (check of e9b5283): self-test for route_board.py --ripold, on cff772c's board. KiCad's bundled
Python; nothing is saved to the board, and nothing is routed:

    test_ripold.py <cff772c board> [NET,NET ...]    (the --only nets; default: every net with an open island)

MAY RIP:
  1 some chain of signal copper within 1.5 mm of an open island is planned for the rip
  2 an island and the chains it rips are one unit; units share no net
MUST NEVER RIP:
  3 no planned item is of a guarded, one-layer, Power-class, plane, switch-node, floored or hand-drawn net
    (ripold_norip.txt), and none is wider than signal copper (tracks 0.20 mm, vias 0.50 mm) or by the fan-out zones
  4 the same with a hand-drawn net that has copper there added to --norip (the plan must drop it)
A NET THAT MUST BE UNDONE (ripold_verdict, net by net):
  5 a ripped net that was joined and is left open (in numbers)                                    -> undone
  6 an open net no better                                                                         -> undone
  7 an open net better                                                                            -> kept
  8 on the board: one planned chain of a joined net taken out and not routed again, counted
    as ripold counts it                                                                           -> undone
Cases 9 and 10 [added after the first run]: the check names are read with a leading digit (3V3). Case 11:
an open net that was also ripped is kept only if better.
Exit 1 if any case goes the wrong way.
"""
import os
import sys

BOARD = os.path.abspath(sys.argv[1])
NETS = sys.argv[2] if len(sys.argv) > 2 else None
HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0], "--board=" + BOARD] + (["--only=" + NETS] if NETS else [])
sys.path.insert(0, HERE)
import pcbnew as p  # noqa: E402

import route_board as RB  # noqa: E402
import route_width as W  # noqa: E402

res = []


def case(n, text, want, got, note=""):
    ok = bool(got) == bool(want)
    res.append(ok)
    print("%2d %-4s %-78s %s%s" % (n, "ok" if ok else "BAD", text, "yes" if got else "no",
                                   " (%s)" % note if note else ""))


b = p.LoadBoard(BOARD)
p.ZONE_FILLER(b).Fill(b.Zones())
b.BuildConnectivity()
M = RB.Model(b)
if not NETS:
    RB.ONLY = {M.nets[c] for c in M.nets if RB.open_islands(M, c)}
todo, units = RB.ripold_plan(b, M, 1.5)
items = [(c, it) for u in units for c, its in u["ripped"].items() for it in its]
print("plan: %d open islands, %d units, %d items of %d nets" % (len(todo), len(units), len(items),
                                                                len({c for c, _ in items})))
case(1, "signal copper within 1.5 mm of an open island is planned", True, bool(items))
seen, clash = {}, []
for k, u in enumerate(units):
    for n in u["nets"]:
        if n in seen:
            clash.append(M.nets[n])
        seen[n] = k
case(2, "units share no net", True, not clash, ", ".join(clash[:5]))
ko = RB.ripold_keep_out(M)
badn = sorted({M.nets[c] for c, _ in items if c in ko})
wide = [it for _, it in items if (it.Type() == p.PCB_VIA_T and p.ToMM(it.GetWidth()) > 0.50 + 1e-6) or
        (it.Type() == p.PCB_TRACE_T and p.ToMM(it.GetWidth()) > 0.20 + 1e-6)]
fan = [it for _, it in items if any(RB.zone_dist(p.ToMM(q.x) - RB.OX, p.ToMM(q.y) - RB.OY, M.fz) <= RB.ANCHOR_REACH + 0.5
                                    for q in ((it.GetStart(), it.GetEnd()) if it.Type() == p.PCB_TRACE_T
                                              else (it.GetPosition(),)))]
floored = sorted({M.nets[c] for c, _ in items if W.has_floor(M.nets[c])})
hand = sorted({M.nets[c] for c, _ in items if M.nets[c] in RB.norip_nets()})
case(3, "nothing planned of a kept-out, floored or hand net, or wider than signal copper", True,
     not (badn or wide or fan or floored or hand),
     "kept-out %s, wide %d, by the fan-out %d, floored %s, hand %s" % (badn[:3], len(wide), len(fan), floored[:3],
                                                                     hand[:3]))
# 4: a net the plan rips, declared hand-drawn: the plan must drop it
if items:
    victim = M.nets[items[0][0]]
    RB.OPT["norip"] = victim
    _, units4 = RB.ripold_plan(b, M, 1.5)
    del RB.OPT["norip"]
    still = victim in {M.nets[c] for u in units4 for c in u["ripped"]}
    case(4, "a net added to --norip (%s) is no longer planned" % victim, True, not still)
else:
    case(4, "a net added to --norip is no longer planned", True, False, "nothing planned")
# 5-7: the verdict in numbers (net by net)
nm = {1: "OPEN_NET", 2: "RIPPED_NET"}
v5 = RB.ripold_verdict(2, False, True, {2: 0}, {2: 1}, nm)
case(5, "a ripped net joined before (0) and left open (1): kept?", False, v5[0], v5[1])
v6 = RB.ripold_verdict(1, True, False, {1: 2}, {1: 2}, nm)
case(6, "an open net no better (2 -> 2): kept?", False, v6[0], v6[1])
v7 = RB.ripold_verdict(1, True, False, {1: 2}, {1: 1}, nm)
case(7, "an open net better (2 -> 1): kept?", True, v7[0], v7[1])
v7b = RB.ripold_verdict(1, True, True, {1: 1}, {1: 1}, nm)  # [added after the first run]
case(11, "an open net also ripped, no better (1 -> 1): kept?", False, v7b[0], v7b[1])
# 8: on the board: take out one planned chain of a net with no open island, route nothing, count as ripold does
pick = None
for k, u8 in enumerate(units):
    for c, its in u8["ripped"].items():
        if not RB.open_islands(M, c):
            pick = (u8, c, its)
            break
    if pick:
        break
if pick:
    u8, c, its = pick
    cnt0 = {n: len(RB.open_islands(M, n)) for n in u8["nets"]}
    for it in its:
        b.Remove(it)
    p.ZONE_FILLER(b).Fill(b.Zones())
    b.BuildConnectivity()
    cnt1 = {n: len(RB.open_islands(M, n)) for n in u8["nets"]}
    for it in its:
        b.Add(it)
    ok8, why8 = RB.ripold_verdict(c, False, True, cnt0, cnt1, M.nets)
    case(8, "%s's planned chain taken out and not routed again: kept?" % M.nets[c], False, ok8, why8)
else:
    case(8, "a joined net's planned chain taken out and not routed again: kept?", False, True, "no such chain")
# [Added after the first run] the check results are read by name, and a plane net's name starts with a digit: the
# first run's 3V3 on JOINED (U1601.21 cut off from its pour) was dropped by the name filter and not caught
fk = RB._fail_keys(["FANOUT: 4", "JOINED: 3V3, BRAKE4_SNS, 3V3_PERIPH", "WIDTH: GND (0.20 mm < 0.30)"])
case(9, "check names read: 3V3 and 3V3_PERIPH on JOINED, GND on WIDTH, FANOUT 4", True,
     fk == {"FANOUT": 4, "JOINED": {"3V3", "BRAKE4_SNS", "3V3_PERIPH"}, "WIDTH": {"GND"}}, str(fk))
f0, f1 = RB._fail_keys(["JOINED: BRAKE4_SNS"]), RB._fail_keys(["JOINED: BRAKE4_SNS, 3V3"])
case(10, "a plane net new on JOINED is a new failure", True, f1["JOINED"] - f0["JOINED"] == {"3V3"})
# [Added, MainBoardMerge5] check of Finish4, should fix 1: a crashed check_routing must not read as a pass
f12 = RB._check_fails_file(os.path.join(os.path.dirname(os.path.abspath(__file__)), "no_such_board.kicad_pcb"))
case(12, "check_routing on a missing board: no FAILS line, a new failure", True,
     f12 is None and RB._new_failures(["FANOUT: 4"], f12) == [("CHECK_ROUTING", None)], str(f12))
case(13, "no FAILS line on the board before: a new failure too", True,
     RB._new_failures(None, ["FANOUT: 4"]) == [("CHECK_ROUTING", None)])
case(14, "the same FAILS on both boards: no new failure", False, RB._new_failures(["FANOUT: 4", "JOINED: 3V3"],
                                                                                  ["FANOUT: 4", "JOINED: 3V3"]))
print("%d of %d as expected" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)
