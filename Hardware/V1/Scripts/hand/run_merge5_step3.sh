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
nice -n 20 $PY Scripts/route_board.py --board=$B --passes=1 --fanout --only=NUC_VIN,MOD_3V3; pro
$PY $H/narrow.py $B NUC_VIN 1.0 0.55; pro
$PY $H/prune_dangling.py $B NUC_VIN; pro
[ "$LAST" = H1 ] && { cp $B RobotBoardV1.kicad_pcb; exit 0; }
