#!/bin/sh
# MainBoardRouteSmall fixes 2 (2026-12-30/31): the steps from 81924ee's board to the committed one, in order.
# Run from a scratch folder holding a copy of 81924ee's board as RobotBoardV1.kicad_pcb with the repo's
# RobotBoardV1.kicad_pro beside it (the router reads the Power class patterns from it). Heavy steps run at nice 20.
# usage: run_fixes2.sh <Scripts dir> <step>    (steps: move r1 r2 r3 r4 finish; each step works on ./RobotBoardV1.kicad_pcb)
set -e
S=$1
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
F="swig/python\|assert\|debug: adding\|wxapp"
B=$PWD/RobotBoardV1.kicad_pcb
route() { nice -n 20 $PY $S/route_board.py --norailgap --board=$B --passes=2 --small --only=$1 2>&1 | grep -v -i "$F" > $2.log
          grep -E "^pass|FAILED|WIDTH LEFT|unconnected after" $2.log | sort -u; }
draw() { nice -n 20 $PY $S/hand/draw.py $B "$@" 2>&1 | grep -v -i "$F"; }
case $2 in
move)   # C: the pump driver next to Q1001, L1101 under U1101 (prints old and new positions)
  nice -n 20 $PY $S/board_route_move.py $B $B ;;
r1)     # D: take out the moved parts' nets, copper under the new courtyards, BRAKE_PWR (re-sized), the lost nets
        # and what closed them in (GND round Q902.4 / Q903.4, WSn_LDO at U200x), then route
  nice -n 20 $PY $S/hand/rip.py $B --nets=GATE_12V,PUMP_G,PUMP_GH,PUMP_GL,PUMP_ON,TRK_SW,TRK_FB,TRK_VCC,TRK_5V,BRAKE_PWR,BRAKE2_G,BRAKE3_G,WS1_FB,WS2_FB,WS3_FB,WS4_FB \
    --court=U1001,C1001,C1002,D1001,R1001,R1002,L1101,R1101,R1102,C1104 "--box=12.3,22.0,14.8,25.9@GND" "--box=12.3,33.6,14.8,37.5@GND" \
    "--box=144.0,36.2,149.2,41.0@WS1_LDO" "--box=157.5,44.5,161.5,48.5@WS2_LDO" "--box=171.8,45.2,177.5,49.5@WS3_LDO" \
    "--box=142.5,46.8,147.5,52.0@WS4_LDO" "--box=189.5,100.4,191.2,106.8"
  route BRAKE_PWR,PACK_PROT,BRAKE2_G,BRAKE3_G,WS1_FB,WS2_FB,WS3_FB,WS4_FB,GND,WS1_LDO,WS2_LDO,WS3_LDO,WS4_LDO,TRK_SW,TRK_VCC,TRK_FB,TRK_5V,GATE_12V,PUMP_G,PUMP_GH,PUMP_GL,PUMP_ON,TFT_MOSI r1
  # PUMP_GH came out with two vias (PUMPG allows one): drawn by hand on F.Cu over R1002, 7.3 mm
  nice -n 20 $PY $S/hand/rip.py $B --nets=PUMP_GH
  nice -n 20 $PY $S/hand/draw.py $B PUMP_GH F.Cu 0.4 39.75,63.45 39.75,62.08 34.78,62.08 34.78,63.06
  # WS1_FB: U2001.2 is boxed in by H7_HB (guarded, F.Cu only) and the thermal pad; a 0.15 mm stub between the pin
  # row and the thermal pad to a via clear of H7_HB, for the router to finish
  nice -n 20 $PY $S/hand/draw.py $B WS1_FB F.Cu 0.15 145.72,37.10 145.72,36.71 144.42,36.71 144.25,36.85 --via=144.25,36.85,0.45,0.2 ;;
r2)     # TRK_VCC first (TRK_SW now runs between U1101.6 and C1104), then what r1 left open
  nice -n 20 $PY $S/hand/rip.py $B --nets=TRK_5V
  route TRK_VCC r2a
  # GATE_12V's R912.1: BRAKE_PWR's new 2.0 mm trunk wraps it on three sides; take that piece out, join R912 first
  nice -n 20 $PY $S/hand/rip.py $B "--box=38.5,23.8,44.2,30.0@BRAKE_PWR"
  route TRK_5V,TFT_MOSI,WS1_FB,WS2_LDO,GATE_12V,PUMP_ON,TRK_FB r2b
  # BRAKE_PWR would not re-join round GATE_12V's new straight F.Cu feed to R912.1 (x 42.12, y 28-46): that feed
  # goes to B.Cu under BRAKE_PWR's way (two 0.6/0.3 vias), then BRAKE_PWR is routed again whole
  nice -n 20 $PY $S/hand/rip.py $B --nets=BRAKE_PWR "--box=42.0,28.2,42.3,45.0@GATE_12V"
  nice -n 20 $PY $S/hand/draw.py $B GATE_12V F.Cu 0.2 41.85,27.53 41.85,28.75 --via=41.85,28.75,0.6,0.3
  nice -n 20 $PY $S/hand/draw.py $B GATE_12V B.Cu 0.2 41.85,28.75 42.12,29.10 42.12,38.90 --via=42.12,38.90,0.6,0.3
  nice -n 20 $PY $S/hand/draw.py $B GATE_12V F.Cu 0.2 42.12,38.90 42.12,45.97
  route BRAKE_PWR r2e
  # TRK_VCC: TRK_SW (one layer) runs between U1101.6 and C1104, so VCC goes under it on B.Cu: a via between
  # U1101 pins 6 and 5, one beside C1104.1 (a GND via too close to C1104.1 taken out); TRK_5V and WS2_FB out again
  nice -n 20 $PY $S/hand/rip.py $B --nets=TRK_5V,TRK_VCC,WS2_FB "--box=191.8,102.8,192.5,103.5@GND"
  nice -n 20 $PY $S/hand/draw.py $B TRK_VCC F.Cu 0.2 187.60,103.68 187.43,104.31 --via=187.43,104.31,0.45,0.2
  nice -n 20 $PY $S/hand/draw.py $B TRK_VCC B.Cu 0.2 187.43,104.31 190.90,104.31 191.45,103.76 191.45,102.55 --via=191.45,102.55,0.45,0.2
  nice -n 20 $PY $S/hand/draw.py $B TRK_VCC F.Cu 0.2 191.45,102.55 191.45,103.50
  # WS2_LDO (1.0 mm) first: WS2_FB had taken its way round R2015
  route WS2_LDO r2f
  route WS2_FB,GND,TRK_5V,TFT_MOSI,PUMP_ON r2g
  # TFT_MOSI to J1901.6: TFT_BL_OUT's F.Cu run beside J1901 walls it off (B.Cu would cross J1901's In2 antipads, R2)
  nice -n 20 $PY $S/hand/rip.py $B --nets=TFT_BL_OUT
  route TFT_MOSI r2h
  route TFT_BL_OUT r2i ;;
r3)     # safety-chain and power joins
  route NUC_VIN,USB_VBUS,3V3_PERIPH,PERIPH_EN,SAFE_SCL,SAFE_SDA,CHG_INH_N,SW_DRV2,SW_ON_K,K1_Q4,TRIP_CLR_N,PRE_G,PS_G,PUMP_ON,BRAKE1_SNS,BRAKE2_SNS,BRAKE3_SNS,BRAKE4_SNS,BRAKE_RELEASE,QST_G,START_RAW,START_RAW2,START_SUP2,SW24_BUF,TRIP_A,HOLD_IN,CON_AUX_RAW,NF_OK,ONB_OK,ONB_SNS,SHORT_OK,MDD,MDD_N,PR_NFAULT_N r3
  # then a local rip-up for what r3 left open. First run on r3.log in its own order: 3V3_PERIPH's U1605.3 via sat in an
  # In2 pocket between a DAC_SDA and a GND via, so the fill never reached it; ripping the thin copper round it joined
  # it (248 -> 246). Then stopped (BRAKE1-3_SNS took 4 min each for nothing) and run again from that board with
  # r3d.log: r3's FAILED lines, power first, then the safety chain, BRAKEn_SNS last, CON_AUX_RAW out (joined in pass 2)
  sh $S/hand/localrip.sh $S $B r3d.log 1.0 246
  # stopped after 4 islands (USB_VBUS's two joined, 246 -> 242; NUC_VIN, PUMP_ON and PS_G no better) and the board put
  # back to the last kept state: at 4-5 min an island it would have taken 3 hours. Instead, by hand, the short joins
  # inside each net's local cluster (the router only joins an island to the rest of the net, so three bare pads of one
  # net side by side stay apart while the long leg fails), and PUMP_ON's way out of U1001.6 across the power strip
  # (B.Cu under PACK_PROT's F.Cu at y 61.5, over In2's GND, to a via clear of PACK_PROT), then one run with rip-up
  draw PS_G F.Cu 0.2 128.28,7.60 128.29,9.80
  draw PS_G F.Cu 0.2 128.28,7.60 130.25,7.20
  draw ONB_SNS F.Cu 0.2 170.60,95.53 172.50,95.53
  draw MDD_N F.Cu 0.2 105.10,125.78 107.46,125.69
  draw MDD_N F.Cu 0.2 107.46,125.69 107.46,126.60 108.28,127.40 108.28,127.70
  draw PUMP_ON F.Cu 0.2 40.70,65.73 40.70,66.85 --via=40.70,66.85,0.45,0.2
  draw PUMP_ON B.Cu 0.2 40.70,66.85 47.60,66.85 47.60,61.50 52.00,61.50 --via=52.00,61.50,0.45,0.2
  nice -n 20 $PY $S/route_board.py --norailgap --board=$B --passes=1 --small --ripup=2 --only=PUMP_ON,PS_G,ONB_SNS,MDD_N,SW_DRV2,SW_ON_K,TRIP_CLR_N,HOLD_IN,NF_OK,MDD,SAFE_SDA,SAFE_SCL,PRE_G,QST_G,START_RAW,START_RAW2,START_SUP2,SW24_BUF,TRIP_A,SHORT_OK,PR_NFAULT_N,BRAKE_RELEASE,NUC_VIN,BRAKE1_SNS,BRAKE2_SNS,BRAKE3_SNS,BRAKE4_SNS 2>&1 | grep -v -i "$F" > r3e.log ;;
r4)     # the other nets joined on 03c9070 (joined_base.txt) and open now
  # (r3e above: 237 -> 235, PS_G and one MDD_N leg joined; the rip-up round found none of this run's paths to take)
  nice -n 20 $PY $S/route_board.py --norailgap --board=$B --passes=1 --small --only=CHG_OK_BUF,DISP_RST,DISP_SCK,ESP33,EXP3_P15,EXP3_P17,EXP_ENC2_A,EXP_PWM1,GPS_TX_O,H7_PWM_L,ISF_L_A,ISR_R_A,MB_DIV,N_SPI3_MISO,N_UARTA_RX,PR_DIR_L,PR_DIR_R,RBR_E,TFT_SCK,TFT_SCK_E,WS4_B,WS4_E,WS4_F 2>&1 | grep -v -i "$F" > r4.log
  # (235 -> 231.) Then a wide local rip-up for the safety nets joined on 03c9070 and still open: r3f.log is r3e.log's
  # FAILED lines for SW_DRV2, SW_ON_K, TRIP_CLR_N, HOLD_IN and NF_OK (HOLD_IN is walled off by MOD_VIN's floored track)
  sh $S/hand/localrip.sh $S $B r3f.log 0.8 231 wide ;;
finish) # what was done, in order. DRC json and route_repair take out dangling stubs and clearance errors; the
        # DRCs that count run in Hardware/V1, where the .kicad_dru's courtyard and JLC rules apply (a DRC in a scratch
        # folder with no .kicad_dru misses them)
  nice -n 20 /Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli pcb drc --format json --severity-all -o drc.json $B >/dev/null
  nice -n 20 $PY $S/route_repair.py $B drc.json 2>&1 | grep -v -i "$F" > repair.log || true; tail -3 repair.log
  nice -n 20 $PY $S/hand/sw_pour.py $S $B BUCK_SW,TRK_SW,NVB_SW,AUX_SW
  # PUMP_ON's hand way out (r3e) didn't join, and its B.Cu leg crossed a GND via at (42.12, 67.22): taken out.
  # PS_G's local joins came within 1 mm of PACK_PROT (R3): drawn again from the pads' far edges
  nice -n 20 $PY $S/hand/rip.py $B "--box=40.4,61.2,52.4,67.2@PUMP_ON" "--box=128.2,7.1,130.35,9.85@PS_G"
  draw PS_G F.Cu 0.2 128.28,7.85 128.29,9.80
  draw PS_G F.Cu 0.2 128.28,8.60 129.90,8.60 130.25,8.25 130.25,7.60
  # WIDTH on copper from before 3b6b0f9's rules (trunk necks, VCC pins, loops): fix_widths on these nets
  nice -n 20 $PY $S/route_board.py --norailgap --board=$B --passes=1 --small --fixw --only=3V3,3V3_BUCK,AUX_VCC,K1_HOLD,NVB_VCC,TRK_VIN
  # that run's 3V3_BUCK re-route left U202.3 open (fix_widths now puts the copper back when that happens): a 0.2 mm
  # leg from the pin to the 0.55 mm trunk 0.9 mm west of it
  draw 3V3_BUCK F.Cu 0.2 45.05,19.595 46.125,19.595
  nice -n 20 /Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli pcb drc --format json --severity-all -o drc5.json $B >/dev/null
  nice -n 20 $PY $S/route_repair.py $B drc5.json         # dangling TFT_MOSI, 3V3_BUCK, USB_CC2 stubs; a 3V3 track widened
                                                         # into U202.8's clearance
  # 3V3 at U202's output pins (0.5 mm pitch, no room for 0.51 mm): 81924ee's 0.2 mm copper put back, then a small
  # pour over it (sw_pour --box) joins pins 2 and 7 to the 0.55 mm trunk at full width; the fill keeps clear of the
  # USB_3V3 via at (48.28, 19.62)
  nice -n 20 $PY $S/hand/rip.py $B "--box=47.3,18.9,48.98,19.4@3V3"
  draw 3V3 F.Cu 0.2 46.42,19.08 47.28,19.08
  draw 3V3 F.Cu 0.2 47.92,19.08 48.28,19.03 48.42,19.03 48.53,19.08 48.67,19.17 48.72,19.22 48.97,19.33
  draw 3V3 F.Cu 0.55 48.97,19.33 54.78,23.38
  nice -n 20 $PY $S/hand/sw_pour.py $S $B 3V3 --w=0.51 --box=45.1,17.5,49.0,19.4
  # (R1001 / R1002 were tried 0.40 mm lower for Q1001's SON courtyard gap, but there they overlap F901's
  # courtyard: put back. Open: DRC courtyards_overlap 2, see board_route_move.py.)
  nice -n 20 $PY $S/board_display_silk.py $B $B          # "3V3: J1 SHORTED" moved: L1101 now sits on its old spot
  nice -n 20 $PY $S/hand/refill.py $B $B ;;
esac
