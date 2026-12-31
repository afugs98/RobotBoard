"""Compare two KiCad netlists: parts (value, footprint, dnp, in-bom) and pins (net per pad, sheet prefix dropped)."""
import re, sys
def parse(p):
    s = open(p).read()
    cs = s[s.index('(components'):s.index('(libparts')]
    comps = {}
    chunks = re.split(r'\n\t\t\(comp\s*\n', cs)[1:]
    for ch in chunks:
        ref = re.search(r'\(ref "([^"]+)"\)', ch).group(1)
        v = re.search(r'\(value "([^"]*)"\)', ch); fp = re.search(r'\(footprint "([^"]*)"\)', ch)
        dnp = bool(re.search(r'\(name "dnp"\)', ch)); nobom = bool(re.search(r'\(name "exclude_from_bom"\)', ch))
        comps[ref] = (v.group(1) if v else None, fp.group(1) if fp else None, "DNP" if dnp else "fit", "noBOM" if nobom else "BOM")
    ns = s[s.index('\n\t(nets'):]
    nets = {}
    for ch in re.split(r'\n\t\t\(net\s*\n', ns)[1:]:
        name = re.search(r'\(name "([^"]*)"\)', ch).group(1).split('/')[-1]
        nets[name] = frozenset(re.findall(r'\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', ch))
    return comps, nets
ca, na = parse(sys.argv[1]); cb, nb = parse(sys.argv[2])
print("parts: %d -> %d, nets: %d -> %d" % (len(ca), len(cb), len(na), len(nb)))
for r in sorted(set(ca) | set(cb)):
    if ca.get(r) != cb.get(r): print("PART %-6s %s\n       -> %s" % (r, ca.get(r), cb.get(r)))
pa = {n: k for k, v in na.items() for n in v}; pb = {n: k for k, v in nb.items() for n in v}
for pin in sorted(set(pa) | set(pb)):
    if pa.get(pin) != pb.get(pin): print("PIN  %s.%s: %s -> %s" % (pin[0], pin[1], pa.get(pin), pb.get(pin)))
for k in sorted(set(na) | set(nb)):
    if k not in na: print("NET+ %s %s" % (k, sorted(nb[k])))
    elif k not in nb: print("NET- %s %s" % (k, sorted(na[k])))
