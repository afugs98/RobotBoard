"""Print pins of stock KiCad symbols: python3 libquery.py Lib:Name ..."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from sexpr import parse, find, findall
SYMDIR = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols"
_cache = {}
def load_lib(lib, path=None):
    if lib not in _cache:
        p = path or os.path.join(SYMDIR, lib + ".kicad_sym")
        _cache[lib] = {s[1]: s for s in findall(parse(open(p).read())[0], "symbol")}
    return _cache[lib]
def get_symbol(lib, name, path=None):
    return load_lib(lib, path)[name]
def pins(sym, lib=None, path=None):
    """[(number, name, type, x, y, angle, unit)] following extends."""
    ext = find(sym, "extends")
    if ext:
        return pins(get_symbol(lib, ext[1], path), lib, path)
    out = []
    for sub in findall(sym, "symbol"):
        unit = int(sub[1].rsplit("_", 2)[-2])
        for p in findall(sub, "pin"):
            at = find(p, "at"); nm = find(p, "name"); num = find(p, "number")
            out.append((num[1], nm[1], str(p[1]), float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0, unit))
    return out
if __name__ == "__main__":
    for a in sys.argv[1:]:
        lib, name = a.split(":", 1)
        s = get_symbol(lib, name)
        props = {p[1]: p[2] for p in findall(s, "property")}
        print("==", a, "| fp:", props.get("Footprint"), "| ext:", find(s, "extends"))
        for p in sorted(pins(s, lib), key=lambda t: (t[6], len(t[0]), t[0])):
            print("  ", p)
