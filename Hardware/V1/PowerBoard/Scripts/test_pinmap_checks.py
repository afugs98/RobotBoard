#!/usr/bin/env python3
"""Mutation tests for check_netlist.py sections G (every pad on a net) and H (pin maps vs the datasheet table).

Usage: python3 Hardware/V1/PowerBoard/Scripts/test_pinmap_checks.py <netlist.net> <scratch dir>
Makes deliberately broken copies in <scratch dir> and checks that check_netlist.py fails each one with the expected
G or H message, and passes the unbroken netlist. Prints PASS or FAIL; exit 0 only on PASS.
"""
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sexpr import parse, dump, find, findall  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
NET, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
CHECK = [sys.executable, os.path.join(HERE, "check_netlist.py")]
src = open(NET).read()


def run(net, *extra):
    r = subprocess.run(CHECK + [net] + list(extra), capture_output=True, text=True)
    return r.returncode, r.stdout


def write(name, text):
    p = os.path.join(OUT, name)
    open(p, "w").write(text)
    return p


def tree():
    return parse(src)[0]


def save(name, root):
    return write(name, dump(root))


def node_of(root, ref, pin):
    for net in findall(find(root, "nets"), "net"):
        for nd in findall(net, "node"):
            if find(nd, "ref")[1] == ref and find(nd, "pin")[1] == pin:
                return net, nd
    raise SystemExit("node %s.%s not found" % (ref, pin))


def net_named(root, name):
    for net in findall(find(root, "nets"), "net"):
        if find(net, "name")[1].lstrip("/").split("/")[-1] == name:
            return net
    raise SystemExit("net %s not found" % name)


def swap_libpart_pins(root, lib, part, a, b):
    """Swap two pins' names in a libpart: a symbol numbered unlike the datasheet (e.g. K and A swapped)."""
    for lp in findall(find(root, "libparts"), "libpart"):
        if find(lp, "lib")[1] == lib and find(lp, "part")[1] == part:
            pins = {find(q_, "num")[1]: find(q_, "name") for q_ in findall(find(lp, "pins"), "pin")}
            pins[a][1], pins[b][1] = pins[b][1], pins[a][1]
            return root
    raise SystemExit("libpart %s:%s not found" % (lib, part))


cases = []
ok, out = run(NET)
cases.append(("unbroken netlist passes", ok == 0 and "RESULT: 0 problems" in out, out.strip().splitlines()[-1]))

# G1: a power pad with no net (the LDO's IN pin 8 dropped from the netlist)
r = tree()
net, nd = node_of(r, "U201", "8")
net.remove(nd)
rc, out = run(save("g1-no-net.net", r))
cases.append(("G: U201 pad 8 without a net fails", rc and "G: U201 pad 8" in out,
              [l_ for l_ in out.splitlines() if l_.startswith("FAIL G")]))

# G2: a pad on the NC list that is wired anyway is caught too (the LDO's NC pin 3 moved onto GND)
r = tree()
net, nd = node_of(r, "U201", "3")
net.remove(nd)
net_named(r, "GND").append(nd)
rc, out = run(save("g2-nc-wired.net", r))
cases.append(("G: U201 pad 3 (NC list) on a net fails", rc and "G: U201 pad 3 is listed as NC" in out,
              [l_ for l_ in out.splitlines() if l_.startswith("FAIL G")]))

# H1: the TVS symbol's K and A swapped (the main board's TO-277A failure, symbol side)
rc, out = run(save("h1-diode-swapped.net", swap_libpart_pins(tree(), "Device", "D_Zener", "1", "2")))
cases.append(("H: D_Zener K/A swapped fails", rc and "H: D101 Device:D_Zener pin 1" in out,
              [l for l in out.splitlines() if l.startswith("FAIL H")][:2]))

# H2: the high-side land's pads 1 and 4 renumbered (gate and source swapped: footprint side)
fpdir = os.path.join(OUT, "h2-pretty")
shutil.rmtree(fpdir, ignore_errors=True)
shutil.copytree(os.path.join(HERE, "..", "PowerBoardV1.pretty"), fpdir)
fpf = os.path.join(fpdir, "SON5x6_DualLand_NTMFS5C628NL_CSD18540Q5B.kicad_mod")
t = open(fpf).read()
assert '(pad "1" ' in t and '(pad "4" ' in t
t = t.replace('(pad "1" ', '(pad "@" ', 1).replace('(pad "4" ', '(pad "1" ', 1).replace('(pad "@" ', '(pad "4" ', 1)
open(fpf, "w").write(t)
rc, out = run(NET, "--fp-dir=" + fpdir)
cases.append(("H: SON land with gate and source pads swapped fails", rc and "H: Q401 pad 1 (S)" in out,
              [l for l in out.splitlines() if l.startswith("FAIL H")][:2]))

# H3: the TOLL's symbol swapped to G-D-S numbering (a Q_NMOS_GDS-style mistake)
rc, out = run(save("h3-toll-gds.net", swap_libpart_pins(tree(), "Transistor_FET", "Q_NMOS_GSD", "2", "3")))
cases.append(("H: TOLL symbol S/D swapped fails", rc and "H: Q402 Transistor_FET:Q_NMOS_GSD pin 2" in out,
              [l for l in out.splitlines() if l.startswith("FAIL H")][:2]))

good = all(c[1] for c in cases)
for name, res, detail in cases:
    print("  %s  %s\n        %s" % ("ok  " if res else "BAD ", name, detail))
print("PASS" if good else "FAIL")
sys.exit(0 if good else 1)
