import sys, collections
sys.path.insert(0, sys.argv[2] if len(sys.argv) > 2 else "/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardMerge5/Hardware/V1/Scripts")
import pcbnew as p, rail_rule as RG
# gscan.py board [scripts dir] : RAILGAP (with baseline gate) and WIDEGAP spots, one line each
b = p.LoadBoard(sys.argv[1])
sp, ws = RG.spots(b)
new, n = RG.gate(sp + ws, RG.read_tsv(RG.BASELINE))
print("RAILGAP %d + %d waived, baseline %s, new or worse %d" % (len(sp), len(ws), n, len(new)))
for s in new: print("  NEW " + RG.fmt(s))
wsp, wws = RG.wide_spots(b)
print("WIDEGAP %d %s waived %d failing %d" % (len(wsp), dict(collections.Counter(s["kind"] for s in wsp)), len(wws), len(RG.wide_gate(wsp, wws))))
for s in wsp + wws: print("  W " + RG.fmt(s))
for s in sp + ws: print("  R " + RG.fmt(s))
