#!/usr/bin/env python3
"""Count stuck connections from a kicad-cli DRC JSON: every unconnected item that doesn't touch a Zio socket pad
(J1502-J1505) is stuck. Lists them by net.   drc_stuck.py drc.json"""
import collections, json, re, sys
d = json.load(open(sys.argv[1]))
SOCK = re.compile(r" of (J150[2-5])$")
deferred, stuck = [], []
for u in d["unconnected_items"]:
    its = u["items"]
    net = re.search(r"\[([^\]]*)\]", its[0]["description"]).group(1).split("/")[-1]
    if any(SOCK.search(i["description"]) for i in its):
        deferred.append((net, its))
    else:
        stuck.append((net, its))
print("unconnected %d: deferred socket stubs %d, stuck %d on %d nets"
      % (len(d["unconnected_items"]), len(deferred), len(stuck), len({s[0] for s in stuck})))
c = collections.Counter(v["type"] for v in d["violations"])
print("violations:", dict(sorted(c.items())))
print("parity:", len(d.get("schematic_parity", [])))
if "-v" in sys.argv:
    for net, its in sorted(stuck, key=lambda s: s[0]):
        print("  %-16s %s" % (net, " | ".join("%s @(%.2f,%.2f)" % (re.sub(r"\[[^\]]*\]", "", i["description"]).strip(),
                                                                 i["pos"]["x"] - 50, i["pos"]["y"] - 50) for i in its)))
