#!/usr/bin/env python3
"""MainBoardFinish4, hand step: copy one net's tracks and vias from another route of the same placement onto a
board, taking out the other nets' copper in their way, so route_board.py --only can route those again. KiCad's
bundled Python, in place on DST:

    transplant.py <SRC board> <DST board> NET [--clr=0.25] [--dry]

- Copies every track and via of NET on SRC (the same placement: MainBoardReroute4's board for cff772c's) that DST
  doesn't already have.
- Takes out, on DST, each chain (route_board.old_chains) of another net with copper closer than --clr mm (edge to
  edge, route_board.copper_gap) to the copied copper; only chains route_board.ripold may rip (signal copper of nets
  outside ripold_keep_out). If any copper in the way may not be ripped, nothing is changed and it says where.
- Prints the nets taken out, for the --only run that follows (route them again), and saves DST.
check_ripold.py on the board before and after the --only run is the check that nothing ended worse.
"""
import os
import sys

SRC, DST, NET = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3]
OPTS = dict(a[2:].split("=", 1) if "=" in a else (a[2:], "1") for a in sys.argv[4:] if a.startswith("--"))
CLR = float(OPTS.get("clr", "0.25"))
HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0], "--board=" + DST]
sys.path.insert(0, os.path.join(HERE, ".."))
import pcbnew as p  # noqa: E402

import route_board as RB  # noqa: E402

s, d = p.LoadBoard(SRC), p.LoadBoard(DST)
d.BuildConnectivity()
M = RB.Model(d)
code = M.code[NET]
keep_out = RB.ripold_keep_out(M)
have = {(t.Type(), RB._pt(t.GetStart()) if t.Type() == p.PCB_TRACE_T else RB._pt(t.GetPosition()),
         RB._pt(t.GetEnd()) if t.Type() == p.PCB_TRACE_T else None) for t in d.GetTracks() if t.GetNetCode() == code}
new = []
for t in s.GetTracks():
    if RB.short(t.GetNetname()) != NET:
        continue
    key = (t.Type(), RB._pt(t.GetStart()) if t.Type() == p.PCB_TRACE_T else RB._pt(t.GetPosition()),
           RB._pt(t.GetEnd()) if t.Type() == p.PCB_TRACE_T else None)
    if key in have:
        continue
    c = t.Duplicate()
    c.SetParent(d)
    c.SetNetCode(code)
    new.append(c)
boxes = [(c, RB.bbox_items([c])) for c in new]
pads_of = {}
for fp in d.GetFootprints():
    for pd in fp.Pads():
        pads_of.setdefault(pd.GetNetCode(), []).append(pd)
rip, blocked = [], []
for c in sorted({t.GetNetCode() for t in d.GetTracks()} - {code, 0}):
    near = [t for t in d.GetTracks() if t.GetNetCode() == c and
            any(RB._boxes_hit(RB.bbox_items([t]), bb, CLR) and RB.copper_gap(t, nc) < CLR for nc, bb in boxes)]
    if not near:
        continue
    ids = {x.m_Uuid.AsString() for x in near}
    for items, bb in RB.old_chains(d, c, pads_of.get(c, [])):
        if not any(x.m_Uuid.AsString() in ids for x in items):
            continue
        if c in keep_out or not RB.ripable(items, M.fz):
            blocked.append((M.nets[c], RB.bbox_items([x for x in items if x.m_Uuid.AsString() in ids])))
        else:
            rip.append((c, items))
print("%s: %d items to copy from %s" % (NET, len(new), os.path.basename(os.path.dirname(SRC)) or SRC))
if blocked:
    for n, bb in blocked:
        print("BLOCKED by %s at (%.2f, %.2f)-(%.2f, %.2f): may not be ripped" % ((n,) + tuple(bb)))
    print("nothing changed")
    sys.exit(1)
nets = sorted({M.nets[c] for c, _ in rip})
print("in the way: %d chains of %d nets: %s" % (len(rip), len(nets), ",".join(nets)))
if "dry" in OPTS:
    sys.exit(0)
for c, items in rip:
    for it in items:
        d.Remove(it)
for c in new:
    d.Add(c)
p.SaveBoard(DST, d)
print("saved; route again with --only=%s" % ",".join(nets))
