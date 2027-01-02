# look.sh board name layer x y half NETS  -> name.png
PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
x0=$(echo "$4 - $6" | bc); x1=$(echo "$4 + $6" | bc); y0=$(echo "$5 - $6" | bc); y1=$(echo "$5 + $6" | bc)
$PY dump.py $1 $x0 $y0 $x1 $y1 $2.json >/dev/null 2>&1
W=8 python3 render.py $2.json $2.png $3 $x0 $y0 $x1 $y1 $7 >/dev/null
