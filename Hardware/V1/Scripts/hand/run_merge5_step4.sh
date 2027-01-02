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
# J0d3 (Wags's gate on 0c/0d: no single short may hold K1 allowed; lead's 0d.3): the RAILGAP spots on K1's coil path
#     and allow logic, plus K_BUF-CON_G, K_BUF-CON_PG and K_BUF-OPT_B (report: MainBoardMerge5-Job0c0d, section 0d.3).
#     route_board's band now keeps rail_rule's PULL_HELD pairs apart too (RG_PH / RG_LP). K1.8 vs PACK_PROT: the 2 mm
#     run moves 0.05 mm north. Then round 1 takes out the safety net's copper at each spot and routes it again. K1A_H7
#     (guarded, F.Cu only) found no path that way, not even as a fresh full route, so round 2 puts its copper back and
#     moves the neighbours instead (3V3_PERIPH, MOD_3V3 and N_I2C2_SDA vias, the SENS_VIN via, WS1_LDO's and
#     WS2_FBT's runs), with the second-round spots. Round 3 takes CON_PG's old stub under R771.1 (nothing to join).
D=$(dirname $B); cp $B $D/j0d3_before.kicad_pcb
$PY $H/job0d3_nudge.py $B "PACK_PROT@B.Cu@0,-0.05" 117.525,167.325 117.175,167.325 116.975,167.375 116.825,167.425 \
    116.725,167.475 116.675,167.525 116.625,167.525
$PY $H/job0d3_rip.py $B K1A_H7@224.775,81.425,0.5 K1A_H7@281.6,85.0,0.5 K1A_H7@202.3,88.7,0.4 K1A_H7@193.5,89.4,0.6 \
    K1A_H7@209.7,88.3,0.3 K1A_H7@211.0,88.27,0.4 K1A_H7@212.9,88.05,0.4 K1_ALLOW@154.085,123.144,0.25 \
    MDDS_OE_N@150.3,123.15,0.35 SW_G@113.4,137.45,0.3 MOD_3V3@131.925,120.5,0.3 START_GATE@119.35,117.8,0.35 \
    START_PULSE@140.1,111.2,0.4 START_PULSE@137.0,106.5,0.7 START_PULSE@137.6,106.7,0.35 STR_OK@131.95,110.2,0.5 \
    STR_OK@132.05,112.0,0.6 STR_OK@132.15,113.5,0.6 STR_OK@132.3,115.0,0.6 STR_OK@132.45,116.3,0.5 \
    STR_OK@132.575,117.125,0.2 WDT_OK@124.491,112.643,0.3@B.Cu WDT_OK@125.725,114.175,0.2 K1_Q4@145.9,125.8,0.45
nice -n 20 $PY Scripts/route_board.py --board=$B --passes=1 \
    --only=K1A_H7,K1_ALLOW,MDDS_OE_N,SW_G,MOD_3V3,START_GATE,START_PULSE,STR_OK,WDT_OK,K1_Q4; pro
nice -n 20 $PY $H/restore_nets.py $D/j0d3_before.kicad_pcb $B $B K1A_H7; pro
$PY $H/job0d3_rip.py $B STR_OK@132.075,112.8,0.1 STR_OK@132.2,114.3,0.12 MOD_3V3@131.95,120.9,0.15 \
    3V3_PERIPH@224.675,82.025,0.35 3V3_PERIPH@224.775,80.825,0.35 MOD_3V3@281.925,85.575,0.35 \
    N_I2C2_SDA@281.325,84.525,0.35 SENS_VIN@202.425,89.275,0.35 WS1_LDO@193.5,90.22,0.6 WS2_FBT@209.68,88.72,0.25 \
    WS2_FBT@210.98,88.63,0.3 WS2_FBT@212.9,88.4,0.5 START_PULSE@136.175,106.425,0.3 CON_G@148.225,181.275,0.35 \
    CON_PG@149.05,182.7,0.55 OPT_B@132.8,145.82,0.5
nice -n 20 $PY Scripts/route_board.py --board=$B --passes=1 \
    --only=3V3_PERIPH,MOD_3V3,N_I2C2_SDA,SENS_VIN,WS1_LDO,WS2_FBT,START_PULSE,CON_G,CON_PG,OPT_B; pro
$PY $H/job0d3_rip.py $B CON_PG@148.45,183.25,0.75
$PY Scripts/fab_title.py $B "Step4 job 0d.3"; pro
#     The reroutes left stubs and old branches (DRC: 11 track_dangling, 1 via_dangling more). job0d3_safeprune.py takes
#     each out only where KiCad's unconnected count holds (46 items); job0d3_tidy.py trims four overhangs to their
#     joints and swaps three one-layer vias for links. DRC after: 0 track_dangling, the 3 old via_dangling.
nice -n 20 $PY $H/job0d3_safeprune.py $B MOD_3V3,N_I2C2_SDA,MDDS_OE_N,CON_G,K1_Q4,START_GATE,SW_G,CON_PG,WS2_FBT,OPT_B; pro
nice -n 20 $PY $H/job0d3_tidy.py $B; pro
# J0d3 part 2 (CheckJob0c0d MUSTs 1-4 and the lead's calls): WIDEGAP (rail_rule: S coil chain 0.3 mm from every net
#     that can sink the coil current, D heartbeat nets 0.3 mm from clock and data lines, G WDT_OK/STR_OK/K1_ALLOW
#     0.3 mm from push-pull outputs) to 0 spots. The work was iterative on scratch boards: the cluster round Q703 to
#     Q729 (box 118-156 x 114-133) ripped and routed again chain nets first, then hand hops (K1_Q4 and K_BUF under
#     H7_NRST on B.Cu, TMR_HI, BUS_GOOD_BRK and CON_AUX by job0d3_reshape/addvia, R779's GND via moved), pushes,
#     trims and safeprune. Then STR_IN's via off R613.3 (and R613.2), STR_Q round it; and, after the first full gate
#     run failed R3, R2 and VIP, the DIS_D corner again: K_BUF's F.Cu crossing lifted ~0.6 mm north, TMR_HI,
#     BUS_GOOD_BRK and CON_DLY laid again with R3's 1 mm from DIS_D (each high-Z via 1.745 mm from its centre line),
#     K1A_H7's run bent ~0.12 mm off the new vias, and K_BUF's B.Cu run at (145, 127) moved onto solid In2.
#     Its net result is recorded as a copper delta; D2130 moves 0.04 mm in y in all. The delta
#     applies only to the board part 1 made (each 'del' must match): part 1's route steps above ran with route_board
#     before the WIDEGAP bits (RG_CH..RG_PPO), so a rerun with today's route_board routes them differently.
nice -n 20 $PY $H/job0d3_copper.py $B $H/job0d3b_copper.tsv; pro
$PY $H/job0d3_movefp.py $B D2130@0,0.04; pro
$PY Scripts/fab_title.py $B "Step4 job 0d.3"; pro
[ "$LAST" = J0d3 ] && exit 0
