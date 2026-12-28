"""MainBoardPlacement (2026-12-28): the four Nucleo Zio socket footprints, RobotBoardV1.pretty/NucleoZio_Socket_2xNN.

Why a project footprint: KiCad's PinSocket_2xNN_P2.54mm_Vertical puts pad 2 at x = -2.54 mm (it models a socket that
mates FACE TO FACE with a PinHeader, whose pad 2 is at +2.54). Our sockets don't mate face to face: the Nucleo sits
top-up and its Zio pins go straight through it, so each socket pad n must sit right under Zio pin n as seen from the
top. In H1503's frame (KiCad Module:ST_Morpho_Connector_144_STLink_MountingHoles) Zio pin 2 is at +2.54 mm x from
pin 1 and pin 3 at +2.54 mm y (Research/2026-12-28-ZioPositionsFromUM2408.md). That is the PinHeader order, which no
rotation of the stock socket gives (it would need a mirror).

So each footprint here is KiCad's stock PinSocket 2xNN mirrored in x: same pads (1.7 mm, 1.0 mm drill), courtyard,
silk and fab, pad 2 at +2.54 mm. Its 3D model is the stock socket's, moved +2.54 mm in x so the body sits over the
mirrored pads (the body is symmetric; a socket has no pin-1 mark).

Run with plain python3 from Hardware/V1/Scripts. Deterministic: a re-run writes byte-identical files.
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "RobotBoardV1.pretty")
SRC = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/Connector_PinSocket_2.54mm.pretty"
ROWS = {"CN7": 10, "CN8": 8, "CN9": 15, "CN10": 17}


def num(s):
    v = float(s)
    return ("%.4f" % v).rstrip("0").rstrip(".") if v != int(v) else str(int(v))


def mirror_x(text):
    # every coordinate pair in the footprint: (at x y [rot]), (start x y), (end x y), (mid x y), (center x y), (xy x y)
    def flip(m):
        x = -float(m.group(2))
        return "(%s %s %s" % (m.group(1), num(x) if x != 0 else "0", m.group(3))
    return re.sub(r"\((at|start|end|mid|center|xy) (-?[\d.]+) (-?[\d.]+)", flip, text)


def build(rows):
    name_src = "PinSocket_2x%02d_P2.54mm_Vertical" % rows
    name = "NucleoZio_Socket_2x%02d_P2.54mm" % rows
    t = open(os.path.join(SRC, name_src + ".kicad_mod")).read()
    head, model = t.split("\t(model ", 1)
    head = mirror_x(head)
    head = head.replace('(footprint "%s"' % name_src, '(footprint "%s"' % name, 1)
    head = head.replace('(property "Value" "%s"' % name_src, '(property "Value" "%s"' % name, 1)
    head = head.replace('(generator "kicad-footprint-generator")', '(generator "robotboard_build")', 1)
    head = re.sub(r'\(descr "[^"]*"\)',
                  '(descr "Nucleo-144 Zio socket: 2x%02d 2.54 mm female socket, THT, 8.5 mm body, hand-fit. KiCad\'s '
                  'PinSocket_2x%02d_P2.54mm_Vertical mirrored in x, so pad 2 is at +2.54 mm (the PinHeader order): pad n '
                  'sits under the Nucleo\'s Zio pin n with the Nucleo top-up (MainBoardPlacement, Scripts/'
                  'make_zio_sockets.py)")' % (rows, rows), head, count=1)
    head = head.replace('(property "KiLib_Generator" "connector/pin_header_socket"',
                        '(property "Source" "%s mirrored in x (Scripts/make_zio_sockets.py)"' % name_src, 1)
    model = model.replace("(offset\n\t\t\t(xyz 0 0 0)", "(offset\n\t\t\t(xyz 2.54 0 0)", 1)
    if "(xyz 2.54 0 0)" not in model:
        raise SystemExit("model offset not found in " + name_src)
    open(os.path.join(OUT, name + ".kicad_mod"), "w").write(head + "\t(model " + model)
    return name


if __name__ == "__main__":
    for cn, rows in sorted(ROWS.items()):
        print(cn, build(rows))
