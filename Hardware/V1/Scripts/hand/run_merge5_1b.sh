#!/bin/sh
# MainBoardMerge5 step 1b (2026-12-31): the steps that made this commit's board from Merge5's (62900ae), in order.
# Run from Hardware/V1 with a scratch dir S; heavy steps at nice 20, one at a time. Each router step saves the board
# it's given, in place; keep the repo's .kicad_pro and .kicad_dru beside every copy (pcbnew's Save writes a default
# .kicad_pro next to a board that has none, and then DRC and the router read the wrong classes).
#   sh Scripts/hand/run_merge5_1b.sh <scratch dir>
# Logs of the runs as made: Exports/RobotBoardV1-MainBoardMerge5-1b-2026-12-31-route_*.log ("_unused": tries whose
# board was dropped; see the report, section 1b). The replay isn't bit-exact: the router's results depend on the
# exact board it starts from, and steps 3 and 9 ran before the later script fixes noted there.
set -e
S=$1
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
H=Scripts/hand
E=Exports/RobotBoardV1-MainBoardMerge5-1b-2026-12-31
mkdir -p $S/b $S/ref $S/s1af
git show 62900ae:Hardware/V1/RobotBoardV1.kicad_pcb > $S/b/RobotBoardV1.kicad_pcb
git show 8e4ecd2:Hardware/V1/RobotBoardV1.kicad_pcb > $S/ref/f4.kicad_pcb
git archive 1af1c54 Hardware/V1/Scripts | tar -x -C $S/s1af
pro() { cp RobotBoardV1.kicad_pro $1/RobotBoardV1.kicad_pro; cp RobotBoardV1.kicad_dru $1/RobotBoardV1.kicad_dru; }
B=$S/b/RobotBoardV1.kicad_pcb
pro $S/b
# 1. Fix 1, power: F103 back to its 8e4ecd2 spot; MOTOR_BUS_IN's 8e4ecd2 trunk (1.0 mm) back; MOTOR_BUS's 0.55 mm
#    at F103.2 out; U724's old 3V3 spur (Merge5's plane_reach copper, in MOTOR_BUS_IN's corridor) out; F.Cu pours
#    at both F103 pads. The uuids file lists the spur (chain.py from U724.4 on 62900ae).
git show HEAD:Hardware/V1/Exports/RobotBoardV1-MainBoardMerge5-1b-2026-12-31-u724_3v3.uuids > $S/u724_3v3.uuids
nice -n 20 $PY $H/merge5_fix1b_power.py $B $S/b/p1.kicad_pcb $S/ref/f4.kicad_pcb $S/u724_3v3.uuids
mv $S/b/p1.kicad_pcb $B; pro $S/b
# 2. Fix 2 setup: TRK_FUSED's 0.55 mm path and START_RAW (it ran in the old corridor) out; TRK_VIN's 1.0 mm link
#    by Q1101 to 1.4 mm (board mm for rip.py's box, KiCad mm for widen.py)
nice -n 20 $PY $H/rip.py $B --box=155,108,171.9,124.5@TRK_FUSED --nets=START_RAW
nice -n 20 $PY $H/widen.py $B TRK_VIN 1.4 229.93,153.72,229.93,153.97
pro $S/b
# 3. Job R1: TRK_FUSED, 3V3 (U724's island) and START_RAW. Run with the scripts at 1af1c54, before R701 went into
#    REF_AMPS: with R701 light, the router finds no way for U724's island at all (jobs R1d, R1e, and plane_reach up
#    to 130 mm windows); with R701 at 2 A it ran 166 mm up the west edge at 0.55 mm, which step 7 thins.
nice -n 20 $PY $S/s1af/Hardware/V1/Scripts/route_board.py --board=$B --passes=1 --small --anchors --ripold=1.0 \
  --ripmax=2 --only=TRK_FUSED,3V3,START_RAW
cp $B $S/ref/r1.kicad_pcb; pro $S/b
# 4. TRK_FUSED again, from F1101.2: PACK_PROT's dead end at F1101's old spot out, TRK_FUSED out but Q1101.3's sense
#    track, and the thin signal chains in the corridor out (KiCad mm)
nice -n 20 $PY $H/merge5_fix1b_trk.py $B
nice -n 20 $PY $H/ripchains.py $B 211.0,160.0,219.5,175.0
pro $S/b
# 5. Jobs R1b-a (TRK_FUSED alone: 1.4 mm, doubled 1.2 mm vias) and R1b-b (the seven nets step 4 took out, ripold)
nice -n 20 $PY Scripts/route_board.py --norailgap --board=$B --passes=1 --small --anchors --only=TRK_FUSED
nice -n 20 $PY Scripts/route_board.py --norailgap --board=$B --passes=1 --small --anchors --ripold=1.0 --ripmax=2 \
  --only=BUS_LOW,ESOK_IN,ESTOP_OK,ESTOP_SENSE,POR_OK,PR_VREF_L,REGEN_F_A
pro $S/b
# 6. R1b-b left ESTOP_OK and POR_OK open: POR_OK's old copper back from R1's board; ESTOP_OK by hand (probed)
nice -n 20 $PY $H/restore_nets.py $S/ref/r1.kicad_pcb $B $B ESTOP_OK,POR_OK
nice -n 20 $PY $H/rip.py $B --nets=ESTOP_OK
nice -n 20 $PY $H/merge5_fix1b_estopok.py $S/ref/r1.kicad_pcb $B
pro $S/b
# 7. U724's 3V3 (R1's 166 mm) to 0.25 mm and 0.6/0.3 vias, with links where R1's joints relied on overlap
nice -n 20 $PY $H/merge5_fix1b_3v3thin.py $B
cp $B $S/ref/p2.kicad_pcb; pro $S/b
# 8. Fix 5: the twelve Field24 nets out, and the thin chains along CON_AUX_RAW's old line (it can't keep it at
#    0.25 mm) out
F24=START_SUP,START_SUP2,ESTOP_SNS_RAW,BUMP1_IN,BUMP2_IN,CON_AUX_RAW,AUX_SUP,SS_LED_A,ES_LED_A,ST_LED_A,BMP1_LED_A,BMP2_LED_A
nice -n 20 $PY $H/rip.py $B --nets=$F24
nice -n 20 $PY $H/ripchains.py $B "--along=CON_AUX_RAW@$S/ref/p2.kicad_pcb:0.33" > $S/ripchains.log
pro $S/b
# 9. Job R2c: the Field24 nets and those chains, one run, ripold; CON_AUX_RAW, CHG_INH_RAW and PR_PWM_R first
printf "CON_AUX_RAW\nCHG_INH_RAW\nPR_PWM_R\n" > $S/first.txt
nice -n 20 $PY Scripts/route_board.py --norailgap --board=$B --passes=1 --small --anchors --ripold=1.0 --ripmax=2 \
  --first=$S/first.txt --only=$F24,$(grep ^ONLY $S/ripchains.log | cut -d' ' -f2)
pro $S/b
# 10. R2c left CHG_INH_RAW (J801.1) and PR_PWM_R (R1817.2) open; the router can't draw them from nothing. Their old
#     pieces that clear everything go back, job R2e joins the pieces (ripold), and the stubs come out
nice -n 20 $PY $H/restore_clear.py $S/ref/p2.kicad_pcb $B $B CHG_INH_RAW,PR_PWM_R
pro $S/b
nice -n 20 $PY Scripts/route_board.py --norailgap --board=$B --passes=1 --small --anchors --ripold=1.0 --ripmax=2 \
  --only=CHG_INH_RAW,PR_PWM_R
nice -n 20 $PY $H/merge5_fix1b_3v3thin.py $B
nice -n 20 $PY $H/prune_dangling.py $B CHG_INH_RAW,PR_PWM_R,TMR_RC
pro $S/b
# 11. Job R3: BMP2_LED_D again (its old track ran 0.20 mm from D2133.1, now a Field24 pad)
nice -n 20 $PY $H/rip.py $B --nets=BMP2_LED_D
nice -n 20 $PY Scripts/route_board.py --norailgap --board=$B --passes=1 --small --anchors --ripold=1.0 --ripmax=2 --only=BMP2_LED_D
pro $S/b
# 12. Fix 4: the silk (log: $E-silk.txt)
nice -n 20 $PY $H/merge5_fix1b_silk.py $B --reach=22
pro $S/b
# 13. The check fixes: MOTOR_BUS's via off F103.2 (VIP); the 3V3 pour link back to 0.55 mm (the first 3v3thin's
#     box test missed its diagonal); two tiny loop segments of the U724 chain to the 0.40 mm loop floor
nice -n 20 $PY $H/merge5_fix1b_f103via.py $B
nice -n 20 $PY $H/merge5_fix1b_3v3thin.py $B
nice -n 20 $PY $H/widen.py $B 3V3 0.40 58.98,134.18,58.98,134.03 60.88,106.38,61.02,106.22
pro $S/b
# 14. Step 1c: R1528.2's fan-out GND -> 3V3, and its new Role and note fields (design.py regenerated first)
nice -n 20 $PY $H/merge5_fix1c_r1528.py $B
pro $S/b
echo "now: cp $B . ; git checkout -- RobotBoardV1.kicad_pro ; sh the checks (report, section 1b)"
