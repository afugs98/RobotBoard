# ripnet.py board NET[,NET...] [x0,y0,x1,y1]: remove the nets' tracks and vias (inside the box if given); save.
import sys, pcbnew as p
b = p.LoadBoard(sys.argv[1]); nets = set(sys.argv[2].split(",")); mm = p.ToMM
box = [float(v) for v in sys.argv[3].split(",")] if len(sys.argv) > 3 else None
def inb(v): return box is None or (box[0] <= mm(v.x) <= box[2] and box[1] <= mm(v.y) <= box[3])
keep = []; n = 0
for t in list(b.GetTracks()):
    if t.GetNetname().split("/")[-1] not in nets: continue
    if t.Type() == p.PCB_VIA_T: ok = inb(t.GetPosition())
    else: ok = inb(t.GetStart()) and inb(t.GetEnd())
    if ok: keep.append(t); b.Remove(t); n += 1
b.Save(sys.argv[1]); print("ripped", n)
