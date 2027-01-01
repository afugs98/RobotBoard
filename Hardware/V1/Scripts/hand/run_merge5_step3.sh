#!/bin/sh
# MainBoardMerge5 step 3 (2027-01-01): the hand jobs that made this branch's board from f2429f9's, in order, one
# commit per job. Run from Hardware/V1 with a scratch dir S; heavy steps at nice 20, one at a time. Keep the repo's
# .kicad_pro and .kicad_dru beside every copy. Each job's checks: Exports/RobotBoardV1-MainBoardMerge5-Step3-2027-01-01-<job>-*.
#   sh Scripts/hand/run_merge5_step3.sh <scratch dir> [last job, e.g. H1]
set -e
S=$1
LAST=${2:-H9}
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
H=Scripts/hand
mkdir -p $S/s3
git show f2429f9:Hardware/V1/RobotBoardV1.kicad_pcb > $S/s3/RobotBoardV1.kicad_pcb
pro() { cp RobotBoardV1.kicad_pro $S/s3/RobotBoardV1.kicad_pro; cp RobotBoardV1.kicad_dru $S/s3/RobotBoardV1.kicad_dru; }
B=$S/s3/RobotBoardV1.kicad_pcb
pro
# H1. NUC_VIN, with the J1503.15 stub, and MOD_3V3's J1503.7 stub. route_board joins NUC_VIN only at 1.4 mm (w14):
#     every narrower class runs out of its budget on the 70 mm window. A 1.4 mm path is legal at any narrower width,
#     so narrow.py draws it at 0.55 mm (NUC_VIN's floor is 0.40 mm). Then NUC_VIN's old anchor via, joined by a
#     0.2 mm stub the router added, goes (prune_dangling: it met copper on one layer only).
nice -n 20 $PY Scripts/route_board.py --norailgap --board=$B --passes=1 --fanout --only=NUC_VIN,MOD_3V3; pro
$PY $H/narrow.py $B NUC_VIN 1.0 0.55; pro
$PY $H/prune_dangling.py $B NUC_VIN; pro
[ "$LAST" = H1 ] && { cp $B RobotBoardV1.kicad_pcb; exit 0; }
# H2. HOLD_IN (U1702.4 to R1704.1, 2 mm apart). U1702.4 sat in a pocket closed by 3V3_PERIPH's plane via and its
#     0.40 mm F.Cu diagonal to C1710 (which feeds a 376-track 3V3_PERIPH tree: it can't just go), MOD_VIN's F.Cu
#     run and via, and K_BUF. The diagonal is re-laid 0.1 mm off its via's centre, parallel to K_BUF (0.15 mm clear)
#     and then straight down at x 205.55, which opens a lane: HOLD_IN is drawn by hand (0.15 mm) through the 0.47 mm
#     gap between the two vias and round MOD_VIN's via at 0.155 mm. KiCad mm for rmseg, board mm for draw.
$PY $H/rmseg.py $B 3V3_PERIPH 205.07,143.03,204.82,142.78 205.22,143.82,205.07,143.03 205.28,143.88,205.22,143.82 \
    205.32,144.03,205.28,143.88 205.32,144.12,205.32,144.03 205.43,145.53,205.32,144.12 206.93,147.12,205.43,145.53; pro
$PY $H/draw.py $B 3V3_PERIPH F.Cu 0.4 154.68,92.53 154.75,92.46 155.55,93.26 155.55,95.6 156.93,97.12; pro
$PY $H/draw.py $B HOLD_IN F.Cu 0.15 153.9,92.6 154.2,92.95 154.555,93.05 154.777,93.156 154.956,93.378 154.99,93.667 \
    154.87,93.935 154.35,94.3; pro
[ "$LAST" = H2 ] && { cp $B RobotBoardV1.kicad_pcb; exit 0; }
# H3. BRAKEn_SNS: held, no board change (see the Step3 report: the long run is on the 680k high-Z side).
# H4. D2115.2's old GND via (dangling since step 2 moved it) and its 0.40 mm F.Cu stub from the pad. KiCad mm.
#     The pad keeps In1 GND through the step-2 via at (304.845, 100.495).
$PY $H/rmseg.py $B GND 303.825,99.975,304.025,100.175; pro
$PY $H/rmvia.py $B GND@303.825,99.975; pro
[ "$LAST" = H4 ] && { cp $B RobotBoardV1.kicad_pcb; exit 0; }
# H5. The three open Zio socket pads, J1503.8 (N_SPI3_MISO), J1503.12 (N_UARTB_RX), J1504.4 (N_UARTA_RX), and their
#     far islands: route_board's maps and commit with an exact search (route_dial.py; route_board's A* had run out).
nice -n 20 $PY $H/route_dial.py $B N_SPI3_MISO,N_UARTB_RX,N_UARTA_RX --norailgap --small --fanout; pro
[ "$LAST" = H5 ] && { cp $B RobotBoardV1.kicad_pcb; exit 0; }
# Nit 7 (PERIPH_OK beside K_BUF, PR_ATL beside H7_NRST): left as they were; see the Step3 report.
echo "replayed through $LAST (H5 is the last job): $B"
