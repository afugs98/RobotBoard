# Area 1 (the K1A_H7 run) and area 2 (DIS_D corner). Usage: sh steps_a.sh board
set -e
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
H=/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardMerge5/Hardware/V1/Scripts/hand
D=/private/tmp/claude-501/s/859286711241/scratchpad/rs/j0d3b
F="swig/python\|assert\|debug: adding\|wxapp"
B=$1
run() { "$PY" "$@" 2>&1 | grep -v -i "$F" | tail -2; }
run $D/offset.py $B K1A_H7 H7_HB F.Cu 186,70,296,95 want=0.33
run $D/offset.py $B K1A_H7 CANL,H7_HB,HOLES F.Cu 255,82,264,89 want=0.33
run $H/job0d3_push.py $B K1A_H7/TFT_CS_E@F.Cu@218.31,84.90 K1A_H7/EXP_I2C4_SDA@F.Cu@266.81,86.86
run $D/offset.py $B K1A_H7 H7_HB,WS1_FB F.Cu 186,70,296,95 want=0.33
run $H/job0d3_reshape.py $B path K1A_H7 F.Cu 0.2 box=190.7,88.3,203.5,90 190.775,89.675 190.775,91.025 191.225,91.475 191.225,92.175 191.975,92.925 198.025,92.925 201.775,89.175 202.325,89.175 202.725,88.775 203.125,88.775 203.425,88.475
run $H/job0d3_reshape.py $B drop DIS_G 169.225,111.325
run $H/job0d3_rip.py $B DIS_G@box=164.3,111.9,169.3,113.8@F.Cu
run $H/job0d3_reshape.py $B link DIS_G F.Cu 0.15 163.725,112.825 164.525,112.325
run $H/job0d3_reshape.py $B link DIS_G F.Cu 0.15 164.025,113.975 165.475,113.975 165.725,113.925 165.925,113.725 167.425,113.725 168.125,113.025 168.675,112.175 168.675,111.975 168.925,111.725 169.175,111.475
run $H/job0d3_addvia.py $B DIS_G 169.175,111.475 0.45 0.2
run $H/job0d3_rip.py $B DIS_G@box=162.1,112.2,164.6,113.72@F.Cu
run $H/job0d3_reshape.py $B link DIS_G F.Cu 0.15 162.075,113.675 162.325,113.675 163.575,112.425 164.175,112.425 164.525,112.075 164.525,111.925 164.775,111.675
run $H/job0d3_reshape.py $B path K1A_H7 F.Cu 0.2 box=159.45,112.9,165.53,117.15 159.5,117.1 159.9,116.9 162.75,114.05 163.65,113.15 165.45,113.15 165.525,113.025
run $H/job0d3_movefp.py $B R731@0.03,0.2
run $H/job0d3_nudge.py $B 3V3@F.Cu@0.03,0.2 163.575,115.875
run $H/job0d3_push.py $B K1A_H7/EN_PULSE@F.Cu@171.79,107.32
run $H/job0d3_reshape.py $B path K1A_H7 F.Cu 0.2 box=281.9,81,292.2,88.1 281.95,84.975 282.275,85.3 289.55,85.3 291.9,87.65 292.1,88.025
run $D/offset.py $B H7_HB K1A_H7 F.Cu 241.5,74,247.5,79.5 want=0.5
run $D/offset.py $B K1A_H7 H7_HB,HOLES F.Cu 241,74,248,80 want=0.33
run $D/offset.py $B K1A_H7 H7_HB,HOLES F.Cu 186,70,296,95 want=0.33
