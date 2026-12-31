"""MainBoardReroute4: strip.py BOARD BASE: take out every track, every via not on BASE (same net, same spot), and the SWPOUR_* zones.
BASE was 089ce85's board (the placement-era vias the router keeps). KiCad's bundled Python, in place."""
import sys
import pcbnew as p
b = p.LoadBoard(sys.argv[1]); base = p.LoadBoard(sys.argv[2])
key = lambda v: (v.GetNetname(), round(p.ToMM(v.GetPosition().x), 2), round(p.ToMM(v.GetPosition().y), 2))
keep = {key(v) for v in base.GetTracks() if v.Type() == p.PCB_VIA_T}
nt = nv = kv = 0
for t in list(b.GetTracks()):
    if t.Type() == p.PCB_VIA_T:
        if key(t) in keep:
            kv += 1
            continue
        nv += 1
    else:
        nt += 1
    b.Delete(t)
zn = [z.GetZoneName() for z in b.Zones()]
bz = sorted(z.GetZoneName() for z in base.Zones())
nz = 0
for z in list(b.Zones()):
    if z.GetZoneName().startswith("SWPOUR_"):
        b.Delete(z); nz += 1
print("removed %d tracks, %d vias, %d SWPOUR zones; kept %d of the base's %d vias" % (nt, nv, nz, kv, len(keep)))
print("zones now %d, base %d; names not on base: %s" % (len(list(b.Zones())), len(bz), sorted(set(z.GetZoneName() for z in b.Zones()) - set(bz))))
b.Save(sys.argv[1])
