"""Every changed net and every safety / WIDEGAP net against every other net at GAP, with rail_rule's own (exact)
sampling and pin-pitch waiver. usage: allscreen2.py <scripts dir> <board> <changed nets file> <out tsv>"""
import sys; sys.path.insert(0, sys.argv[1])
import pcbnew as p, rail_rule as RG
b = p.LoadBoard(sys.argv[2])
CH = {l.strip() for l in open(sys.argv[3]) if l.strip()}
SAFE = RG.SAFE_HIGH | RG.SAFE_LOW | set(RG.COIL_CHAIN) | RG.HB_NETS | set(RG.G_NETS) | RG.wide_safe() | CH
def kind(s, r):
    if r == s or r.startswith("unconnected") or r == "" or RG.same_node(s, r): return None
    return "X"
names = {RG.short(ni.GetNetname()) for ni in b.GetNetsByNetcode().values()}
sp, ws = RG.spots(b, RG.GAP, True, kind, SAFE, names)
with open(sys.argv[4], "w") as f:
    for s in sp + ws:
        f.write("%s\t%s\t%s\t%.3f\t%.2f\t%.2f\t%d\t%s\t%s\n" % (s["safe"], s["rail"], s["layer"], s["gap"], s["x"], s["y"], s["n"], "W" if s in ws else "", ",".join(sorted(s.get("refs", []) or []))))
print(len(sp), "spots", len(ws), "waived")
