"""Write every footprint's position, rotation and footprint name from a board, as a layout seed (board mm, top-left
origin). Usage (KiCad's Python): export_seed.py <board.kicad_pcb> <out.json>"""
import json, sys
import pcbnew as p
OX, OY = 50.0, 50.0                    # build_layout.py's page offset
b = p.LoadBoard(sys.argv[1])
out = {}
for f in b.GetFootprints():
    r = f.GetReference()
    if r.startswith(("MH", "FID", "REF")) or not r[0].isalpha():
        continue
    pos = f.GetPosition()
    out[r] = [round(p.ToMM(pos.x) - OX, 6), round(p.ToMM(pos.y) - OY, 6), int(round(f.GetOrientationDegrees())) % 360,
              str(f.GetFPID().GetLibItemName())]
json.dump(out, open(sys.argv[2], "w"), indent=0, sort_keys=True)
print("%d footprints" % len(out))
