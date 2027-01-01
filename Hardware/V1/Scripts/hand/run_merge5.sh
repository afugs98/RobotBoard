#!/bin/sh
# MainBoardMerge5 (2026-12-31): the steps that made this commit's board from MainBoardFinish4's (8e4ecd2), in order.
# Run from Hardware/V1 with a scratch dir S; heavy steps at nice 20, one at a time. Each router step saves the board
# it's given, in place; keep the repo's .kicad_pro and .kicad_dru beside every copy.
#   sh Scripts/hand/run_merge5.sh <scratch dir>
set -e
S=$1
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
E=Exports/RobotBoardV1-MainBoardMerge5-2026-12-31
mkdir -p $S/in $S/b
git show 8e4ecd2:Hardware/V1/RobotBoardV1.kicad_pcb > $S/in/RobotBoardV1.kicad_pcb
cp RobotBoardV1.kicad_pro RobotBoardV1.kicad_dru $S/in/
cp RobotBoardV1.kicad_pro RobotBoardV1.kicad_dru $S/b/
# 1. the board update, from the spots in $E-spots.json (merge5_spots.py's picks, then U2110, JP701 and R772 moved
#    by hand: the report, section 2)
nice -n 20 $PY Scripts/board_merge5_update.py $S/in/RobotBoardV1.kicad_pcb $S/b/RobotBoardV1.kicad_pcb $E-spots.json
# 2. the 3V3 pads far from the In2 3V3 pour, with wide search windows (R701.1, R410.1 and JP702.1 follow)
nice -n 20 $PY Scripts/hand/plane_reach.py $S/b/RobotBoardV1.kicad_pcb 3V3 U402.4,U724.4 --margins=12,25,45,70
# 3. the nets the update touched (its ONLY line, less 3V3, plus GND and 3V3_PERIPH), the socket anchor, ripold
ONLY=BMP1_LED_A,BMP1_LED_D,BMP2_LED_A,BMP2_LED_D,BUMP1_IN,BUMP2_IN,CHARGER_PRESENT,CHG_OK_BUF,CHG_OVR_N,ESTOP_SENSE,\
ESTOP_SNS_RAW,ES_LED_A,ES_LED_D,GND,K1_Q3,K1_Q4,MOD_3V3,MOTOR_BUS,MOTOR_BUS_IN,N_BUMP1,N_BUMP2,PACK_PROT,RDY_MB,\
SAFETY_24V,SS_LED_A,SS_LED_D,START_CHG_SEL,START_RAW,START_RAW2,START_SUP,START_SUP2,ST_LED_A,ST_LED_D,TRK_FUSED,3V3_PERIPH
nice -n 20 $PY Scripts/route_board.py --norailgap --board=$S/b/RobotBoardV1.kicad_pcb --passes=1 --small --anchors --ripold=1.0 \
  --ripmax=2 --only=$ONLY
# 4. RDY_MB, left open by step 3's ripold (its new copper met START_RAW's), alone
nice -n 20 $PY Scripts/route_board.py --norailgap --board=$S/b/RobotBoardV1.kicad_pcb --passes=0 --small --only=RDY_MB \
  --ripold=1.0 --ripmax=2
# 5. the Nucleo JP2 note off U2110's silk and pad 1: text 'NUCLEO JP2 ON 3-4 (VIN)' from (302, 189.6) to (281, 189.6)
#    (done with a three-line pcbnew edit: find the PCB_TEXT, SetPosition, SaveBoard)
echo "now move the text (step 5), then: cp $S/b/RobotBoardV1.kicad_pcb . ; git checkout -- RobotBoardV1.kicad_pro"
