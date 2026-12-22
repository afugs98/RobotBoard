"""Build a tiny two-part test board headlessly with KiCad's bundled pcbnew.

Run with KiCad's bundled Python:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 build_board.py
Writes ToolchainTest.kicad_pcb and ToolchainTest.dsn next to this script.
"""
from pathlib import Path
import pcbnew as p

HERE = Path(__file__).resolve().parent
FPLIB = Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints')
mm = p.FromMM
V = lambda x, y: p.VECTOR2I(mm(x), mm(y))

b = p.CreateEmptyBoard()

# 30 x 20 mm outline on Edge.Cuts, origin at (100, 100) mm
x0, y0, w, h = 100, 100, 30, 20
corners = [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)]
for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1]):
    s = p.PCB_SHAPE(b)
    s.SetShape(p.SHAPE_T_SEGMENT)
    s.SetLayer(p.Edge_Cuts)
    s.SetStart(V(ax, ay)); s.SetEnd(V(bx, by)); s.SetWidth(mm(0.1))
    b.Add(s)

# Two nets
nets = {}
for name in ['SIG', 'GND']:
    n = p.NETINFO_ITEM(b, name); b.Add(n); nets[name] = n

def place(lib, name, ref, value, xy, pinmap):
    fp = p.FootprintLoad(str(FPLIB / (lib + '.pretty')), name)
    if not fp:
        raise RuntimeError(f'footprint not found: {lib}:{name}')
    fp.SetFPID(p.LIB_ID(lib, name)); fp.SetReference(ref); fp.SetValue(value)
    fp.SetPosition(V(*xy))
    for pad in fp.Pads():
        net = pinmap.get(pad.GetNumber())
        if net:
            pad.SetNet(nets[net])
    b.Add(fp)
    return fp

place('Resistor_SMD', 'R_0805_2012Metric', 'R1', '1k', (108, 110), {'1': 'SIG', '2': 'GND'})
place('Connector_PinHeader_2.54mm', 'PinHeader_1x02_P2.54mm_Vertical', 'J1', 'Conn', (122, 108.73),
      {'1': 'SIG', '2': 'GND'})

b.BuildConnectivity()
out = HERE / 'ToolchainTest.kicad_pcb'
p.SaveBoard(str(out), b)
b = p.LoadBoard(str(out))  # reload so DSN export sees a saved board
print('footprints:', len(b.GetFootprints()), 'nets:', b.GetNetCount() - 1, 'tracks:', len(b.GetTracks()))
print('DSN export:', p.ExportSpecctraDSN(b, str(HERE / 'ToolchainTest.dsn')))
