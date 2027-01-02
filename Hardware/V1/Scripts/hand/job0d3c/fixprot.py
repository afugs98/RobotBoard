import sys, re
sys.path.insert(0,'/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardMerge5/Hardware/V1/Scripts')
import protected_copper as PC
base, src, out, net = sys.argv[1:5]
def trk_blocks(path):
    lines = open(path).read().split("\n"); res = []
    for i, blk in PC.blocks(lines, 1):
        kind = blk[0].strip()[1:].split()[0].rstrip(")")
        if kind in ("segment", "arc", "via"):
            m = PC.NET_RE.search("\n".join(blk[:12]))
            if m and PC.short(m.group(1)) == net: res.append((i, len(blk), "\n".join(blk)))
    return lines, res
bl, bb = trk_blocks(base); sl, sb = trk_blocks(src)
strip = lambda t: re.sub(r'\(uuid "[^"]*"\)', '', t)
print("geometry equal:", sorted(strip(t) for _, _, t in bb) == sorted(strip(t) for _, _, t in sb))
drop = set(); first = sb[0][0]
for i, n, _ in sb: drop.update(range(i, i + n))
new = []
for k, ln in enumerate(sl):
    if k == first: new.extend(t for _, _, t in bb)
    if k in drop: continue
    new.append(ln)
open(out, "w").write("\n".join(new))
print("replaced", len(sb), "with", len(bb))
