#!/usr/bin/env python3
"""Compare a KiCad netlist export (kicadsexpr) against design.py, pin by pin.

Usage: python3 Scripts/check_netlist.py <netlist.net>
Exit 0 when every pin in design.py is on the net the design says (or unconnected for NC).
"""
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sexpr import parse, find, findall  # noqa: E402
import design  # noqa: E402

root = parse(open(sys.argv[1]).read())[0]
got = {}      # (ref, pin) -> net name
for net in findall(find(root, "nets"), "net"):
    name = find(net, "name")[1].lstrip("/")
    name = name.split("/")[-1]
    for node in findall(net, "node"):
        got[(find(node, "ref")[1], find(node, "pin")[1])] = name
bad = 0
nets_design = {}
for p in design.PARTS:
    for pin, net in p["pins"].items():
        pins = [pin]
        if pin.startswith("["):  # stacked pin notation, e.g. [1,15,38,39]
            pins = pin.strip("[]").split(",")
        for pn in pins:
            g = got.get((p["ref"], pn), got.get((p["ref"], pin)))
            if net == "NC":
                if g and not g.startswith("unconnected-") and not g.startswith("Net-("):
                    print("NC pin on a net: %s.%s -> %s" % (p["ref"], pn, g)); bad += 1
                continue
            nets_design.setdefault(net, set()).add((p["ref"], pn))
            if g != net:
                print("MISMATCH %s.%s: design %s, netlist %s" % (p["ref"], pn, net, g)); bad += 1
print("checked %d parts, %d nets: %d problems" % (len(design.PARTS), len(nets_design), bad))
sys.exit(1 if bad else 0)
