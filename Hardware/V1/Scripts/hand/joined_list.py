"""Lists the nets with no stuck island on a board (joined_base.txt). usage: joined.py scripts board"""
import sys
sd, board = sys.argv[1], sys.argv[2]
sys.path.insert(0, sd); sys.argv = [sys.argv[0], "--board=" + board]
import pcbnew as p, route_rules as RR, route_board as RB
b = p.LoadBoard(board)
M = RR.model(b)
isl = RR.all_islands(M)
ok, bad = [], []
for net, groups in isl.items():
    name = M.nets[net]
    npads = sum(RB.n_pads(g) for g in groups)
    if npads < 2:
        continue
    (bad if RR.stuck_of(M, net, groups)[0] else ok).append(name)
for n in sorted(ok):
    print(n)
print("# %d joined, %d with a stuck island" % (len(ok), len(bad)), file=sys.stderr)
