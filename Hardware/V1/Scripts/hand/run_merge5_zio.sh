#!/bin/sh
# MainBoardMerge5 step 2, Zio (2027-01-01): the steps that made this commit's board from bf88691's (663aeb3's copper
# plus the "CUT" silk text and R513's note field), in order. Run from Hardware/V1 with a scratch dir S; heavy steps
# at nice 20, one at a time. Keep the repo's .kicad_pro and .kicad_dru beside every copy.
#   sh Scripts/hand/run_merge5_zio.sh <scratch dir>
# Log of the run as made: Exports/RobotBoardV1-MainBoardMerge5-Zio-2027-01-01-route.log (about 65 minutes).
set -e
S=$1
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
E=Exports/RobotBoardV1-MainBoardMerge5-Zio-2027-01-01
mkdir -p $S/z
git show bf88691:Hardware/V1/RobotBoardV1.kicad_pcb > $S/z/RobotBoardV1.kicad_pcb
pro() { cp RobotBoardV1.kicad_pro $1/RobotBoardV1.kicad_pro; cp RobotBoardV1.kicad_dru $1/RobotBoardV1.kicad_dru; }
B=$S/z/RobotBoardV1.kicad_pcb
pro $S/z
# 1. One --only run with the fan-out released (--fanout): the 58 Zio socket signal nets and the stuck nets on the
#    Nucleo sheets (p15, p21) behind them, 103 nets in $E-only.txt. MOD_3V3 and NUC_VIN (floored) and MOTOR_BUS,
#    MOTOR_BUS_IN, TRK_FUSED are not on it. ripold undid all it tried (the log's last lines), so no other net moved.
nice -n 20 $PY Scripts/route_board.py --norailgap --board=$B --passes=1 --small --fanout --ripold=1.0 --ripmax=2 --only=$(cat $E-only.txt)
pro $S/z
# 2. D2115.2's GND: the run's new EXP_ENC2_A via choked the In1 fill round the pad's GND via. Adds a second GND via
#    and stub (no copper moves).
nice -n 20 $PY Scripts/hand/merge5_zio_gndvia.py $B
pro $S/z
cp $B RobotBoardV1.kicad_pcb
