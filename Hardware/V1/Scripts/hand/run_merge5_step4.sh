#!/bin/sh
# MainBoardMerge5 step 4 (2027-01-01): the hand jobs on 0846f3d's copper, in order, one commit per job. Run from
# Hardware/V1 on a copy of 0846f3d's board B (default: the repo board); heavy steps at nice 20, one at a time.
#   sh Scripts/hand/run_merge5_step4.sh [B] [LAST job, e.g. J1]
# Gates after each job: the step 4 plan V2's table (Reports/2027-01-01-MainBoardMerge5-Step4PlanV2.md, section 4).
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
H=Scripts/hand
B=${1:-RobotBoardV1.kicad_pcb}
LAST=${2:-}
pro() { git checkout -- RobotBoardV1.kicad_pro 2>/dev/null || true; }
# J0: code only (rail_rule.py, protected_copper.py, check_routing, route_board). No board change.
# J1: pruning. N_UARTB_RX's spare anchor via (327.825, 132.225) goes with prune_dangling (its two tracks get links to
#     the old via centre, where they still meet). N_UARTA_RX's (327.825, 119.575) can't: its track runs through
#     J1504.4's pad, so prune_dangling would take the whole branch and open J1504.4; merge5_step4_uarta.py takes the
#     via and trims the track to inside the pad. MOD_3V3's "stub" (R2137.2 to the via at (299.775, 132.575)) stays:
#     that via touches U1505.14's F.Cu track mid-segment, so it's the only joint for 31 of MOD_3V3's 39 pads (the step
#     4 plan V1 called it a dead end: wrong). No rails, no guarded nets touched.
nice -n 20 $PY $H/prune_dangling.py $B N_UARTB_RX; pro
nice -n 20 $PY $H/merge5_step4_uarta.py $B; pro
[ "$LAST" = J1 ] && exit 0
# J0c: code, lists and text only. No board change.
# J0d (CheckJob0b MUST B1, option c with a): the schematic first (build_schematic.py, at 2406cc7). Then Q730 and R782
#     go in and the two pads move (Q723.2 GND -> KB_S, U722.6 3V3 -> K1_ON, each losing its old stub and via), and
#     route_board joins KB_S, K1_ON and the two new GND pads, nothing else. The first spot tried, east of Q723 at
#     (147.25, 167.25), was boxed in (CK_DIV60's F.Cu diagonal, CHAIN_K, and PACK_PROT's 2 mm B.Cu run under it):
#     KB_S and K1_ON both failed there. The spot used is by K1_ON's new U722.6 branch, west in the K1 cluster.
#     The F.Fab title is generated (fab_title.py).
nice -n 20 $PY $H/job0d_board.py $B RobotBoardV1.kicad_sch; pro
nice -n 20 $PY Scripts/route_board.py --board=$B --passes=1 --fanout --only=K1_ON,KB_S,GND; pro
$PY Scripts/fab_title.py $B "Step4 job 0d"; pro
[ "$LAST" = J0d ] && exit 0
