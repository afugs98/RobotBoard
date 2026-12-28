#!/usr/bin/env python3
"""Measure the exported STEP. Plain python3, no CAD library: it reads the STEP text itself.

    python3 check_step.py <MainBoardV1.step> <MainBoardV1-STEP-boxes.json> [mech.json [--json real_extents.json]]

1. Walks the assembly (NEXT_ASSEMBLY_USAGE_OCCURRENCE + ITEM_DEFINED_TRANSFORMATION) from the root, so every
   product instance gets its world transform.
2. The board body: its world extent must be the outline (0..W, 0..H in board mm) and the board thickness in z.
3. Every box from make_step.py: its world extent must match where the footprint puts it (board mm, z above the
   board's nominal top face, z = board thickness, where kicad-cli sets every part), within 0.01 mm. Every box must be in the file exactly once.
4. Counts the parts whose real KiCad models are in the file (instances named by reference).
5. With mech.json: each connector or tall part that has a real model, its extent in the STEP; its height must match
   the placement report's (KiCad-model) height within 0.05 mm. --json writes those extents.
Exit 1 on any miss.
"""
import json
import re
import sys

ENT = re.compile(r"#(\d+)\s*=\s*(.*?);\s*$", re.S | re.M)
REF = re.compile(r"#(\d+)")
NUM = r"([-+]?\d*\.?\d+(?:[Ee][-+]?\d+)?)"


def parse(path):
    txt = open(path, errors="replace").read()
    data = txt.split("DATA;", 1)[1].rsplit("ENDSEC;", 1)[0]
    ents = {}
    for chunk in data.split(";\n"):
        chunk = chunk.strip()
        m = re.match(r"#(\d+)\s*=\s*(.*)", chunk, re.S)
        if m:
            ents[int(m.group(1))] = " ".join(m.group(2).split())
    return ents


def args_refs(s):
    return [int(x) for x in REF.findall(s)]


def vec(ents, i):
    s = ents[i]
    nums = re.findall(NUM, s.split("(", 2)[2]) if s.startswith(("CARTESIAN_POINT", "DIRECTION")) else []
    return [float(v) for v in nums[:3]]


def axis(ents, i):
    """AXIS2_PLACEMENT_3D -> 4x4 matrix (columns x, y, z, origin)."""
    r = args_refs(ents[i])
    o = vec(ents, r[0])
    z = vec(ents, r[1]) if len(r) > 1 else [0, 0, 1]
    x = vec(ents, r[2]) if len(r) > 2 else [1, 0, 0]
    d = sum(a * b for a, b in zip(x, z))
    x = [a - d * b for a, b in zip(x, z)]
    n = sum(a * a for a in x) ** 0.5
    x = [a / n for a in x]
    y = [z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0]]
    return [[x[0], y[0], z[0], o[0]], [x[1], y[1], z[1], o[1]], [x[2], y[2], z[2], o[2]], [0, 0, 0, 1]]


def mmul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def inv(m):
    r = [[m[j][i] for j in range(3)] for i in range(3)]
    t = [-sum(r[i][k] * m[k][3] for k in range(3)) for i in range(3)]
    return [r[0] + [t[0]], r[1] + [t[1]], r[2] + [t[2]], [0, 0, 0, 1]]


def apply(m, p):
    return [m[i][0] * p[0] + m[i][1] * p[1] + m[i][2] * p[2] + m[i][3] for i in range(3)]


def main():
    pos = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and sys.argv[i - 1] != "--json"]
    step, boxes_json = pos[0], pos[1]
    mech = json.load(open(pos[2])) if len(pos) > 2 else None
    E = parse(step)
    bj = json.load(open(boxes_json))
    bad = []

    by_type = {}
    for i, s in E.items():
        by_type.setdefault(s.split("(", 1)[0].strip(), []).append(i)

    # product definition -> product name
    pd_name = {}
    for i in by_type.get("PRODUCT_DEFINITION", []):
        pdf = args_refs(E[i])[0]
        prod = args_refs(E[pdf])[0]
        pd_name[i] = re.match(r"PRODUCT\(\s*'([^']*)'", E[prod]).group(1)
    # NAUO -> transform
    pds_of = {}
    for i in by_type.get("PRODUCT_DEFINITION_SHAPE", []):
        r = args_refs(E[i])
        if r:
            pds_of.setdefault(r[0], []).append(i)
    trans = {}
    for i in by_type.get("CONTEXT_DEPENDENT_SHAPE_REPRESENTATION", []):
        rr, pds = args_refs(E[i])[:2]
        nauo = args_refs(E[pds])[0]
        idt = re.search(r"REPRESENTATION_RELATIONSHIP_WITH_TRANSFORMATION\(#(\d+)\)", E[rr])
        a1, a2 = args_refs(E[int(idt.group(1))])[:2]
        trans[nauo] = mmul(axis(E, a2), inv(axis(E, a1)))
    children = {}
    for i in by_type.get("NEXT_ASSEMBLY_USAGE_OCCURRENCE", []):
        m = re.match(r"NEXT_ASSEMBLY_USAGE_OCCURRENCE\(\s*'([^']*)'\s*,\s*'([^']*)'", E[i])
        r = args_refs(E[i])
        children.setdefault(r[0], []).append((i, r[1], m.group(2)))
    child_pds = {c for lst in children.values() for _, c, _ in lst}
    roots = [p for p in children if p not in child_pds]

    # shape representation of a product definition, and its points
    sdr = {}
    for i in by_type.get("SHAPE_DEFINITION_REPRESENTATION", []):
        pds, rep = args_refs(E[i])[:2]
        pd = args_refs(E[pds])[0]
        sdr.setdefault(pd, []).append(rep)
    srr = {}
    for i in by_type.get("SHAPE_REPRESENTATION_RELATIONSHIP", []):
        r = args_refs(E[i])
        if len(r) >= 2:
            srr.setdefault(r[0], []).append(r[1]); srr.setdefault(r[1], []).append(r[0])

    def points(pd):
        seen, out, todo = set(), [], list(sdr.get(pd, []))
        reps = set(todo)
        while todo:
            rep = todo.pop()
            for o in srr.get(rep, []):
                if o not in reps:
                    reps.add(o); todo.append(o)
        stack = []
        for rep in reps:
            s = E[rep]
            items = s[s.index("(") + 1:]
            stack += [j for j in args_refs(items.rsplit(",", 1)[0])          # items, not the context,
                      if not E.get(j, "").startswith("AXIS2_PLACEMENT")]  # and not the frame markers
        while stack:
            i = stack.pop()
            if i in seen or i not in E:
                continue
            seen.add(i)
            s = E[i]
            if s.startswith("CARTESIAN_POINT"):
                out.append(vec(E, i))
            elif not s.startswith(("PRODUCT", "APPLICATION", "(", "GEOMETRIC_REPRESENTATION_CONTEXT")):
                stack += args_refs(s)
        return out

    inst = []                                              # (product name, world transform, path of names)

    def walk(pd, T, path):
        for nauo, child, nm in children.get(pd, []):
            T2 = mmul(T, trans.get(nauo, [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]))
            inst.append((pd_name.get(child, "?"), T2, path + [nm], child))
            walk(child, T2, path + [nm])
    I4 = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
    for r_ in roots:
        walk(r_, I4, [])

    def world_box(pd, T):
        pts = [apply(T, q) for q in points(pd)]
        return [min(q[i] for q in pts) for i in range(3)] + [max(q[i] for q in pts) for i in range(3)] if pts else None

    # 2. the board body
    pcb = [x for x in inst if x[0].endswith("_PCB")]
    print("1. assembly: %d product instances under %d root(s)" % (len(inst), len(roots)))
    if len(pcb) != 1:
        bad.append("board body instances: %d" % len(pcb))
        top = 1.6
    else:
        wb = world_box(pcb[0][3], pcb[0][1])
        print("2. board body '%s': x %.3f..%.3f, y %.3f..%.3f, z %.3f..%.3f mm" % (pcb[0][0], wb[0], wb[3], wb[1], wb[4],
                                                                              wb[2], wb[5]))
        # kicad-cli sets parts on the nominal top face, z = board thickness (bottom face z = 0); the board solid
        # itself is the dielectric stack only, a little thinner, so its own top is not the reference
        top = mech["thickness"] if mech else 1.6
        if mech:
            for got, want, nm, tol in ((wb[0], 0, "x0", 0.01), (wb[1], 0, "y0", 0.01), (wb[3], mech["width"], "x1", 0.01),
                                       (wb[4], mech["height"], "y1", 0.01),
                                       (wb[5] - wb[2], mech["thickness"], "thickness", 0.1)):
                if abs(got - want) > tol:
                    bad.append("board %s %.3f, want %.3f" % (nm, got, want))
    # 3. boxes
    names = {}
    for x in inst:
        names.setdefault(x[0], []).append(x)
    worst = 0.0
    for b in bj["boxes"]:
        found = [x for x in names.get(b["name"], []) if points(x[3])]     # the instance that holds the solid
        if len(found) != 1:
            bad.append("%s: %d instances" % (b["name"], len(found))); continue
        nm, T, path, pd = found[0]
        wb = world_box(pd, T)
        e = b["expect"]
        want = [e[0], e[1], top + e[2], e[3], e[4], top + e[5]]
        d = max(abs(a - c) for a, c in zip(wb, want))
        worst = max(worst, d)
        if d > 0.01:
            bad.append("%s off by %.3f mm: got %s, want %s" % (b["name"], d, [round(v, 2) for v in wb],
                                                                 [round(v, 2) for v in want]))
    print("3. boxes: %d expected, worst position error %.4f mm (z from the board's nominal top face, z = %.3f)"
          % (len(bj["boxes"]), worst, top))
    # 4. real models: component instances (named by reference) that hold a model other than a box
    comp = {}
    for nm, T, path, pd in inst:
        if len(path) >= 2 and not nm.startswith(("Box_", "Nucleo")):
            comp.setdefault(path[0], nm)
    print("4. parts with a real KiCad model in the file: %d" % len(comp))
    rows = bj["rows"]
    want_real = sum(1 for r in rows if r.get("model", "").startswith("real"))
    if len(comp) != want_real:
        bad.append("%d parts with real models in the STEP, the CSV says %d" % (len(comp), want_real))
    # 5. the connectors and tall parts with real models: their extent in the STEP against the height used elsewhere
    if mech:
        refs = {pt["ref"]: pt for pt in mech["parts"]}
        ext = {}
        for nm, T, path, pd in inst:
            if path and path[0] in refs and not nm.startswith("Box_"):
                pts = points(pd)
                if pts:
                    wb = world_box(pd, T)
                    e = ext.setdefault(path[0], list(wb))
                    for k in range(3):
                        e[k] = min(e[k], wb[k]); e[k + 3] = max(e[k + 3], wb[k + 3])
        print("5. connectors and tall parts with real models (board mm; height = top z - %.2f):" % top)
        for r in sorted(ext):
            if r.startswith("_"):
                continue
            e = ext[r]
            h = refs[r]["height"]
            print("   %-6s x %6.2f..%6.2f  y %6.2f..%6.2f  height %5.2f mm (report: %s)"
                  % (r, e[0], e[3], e[1], e[4], e[5] - top, h))
            if h is not None and refs[r]["height_src"] == "KiCad 3D model" and abs(e[5] - top - h) > 0.05:
                bad.append("%s top %.2f, report height %.2f" % (r, e[5] - top, h))
        # the lowest and highest points of all parts (pin tails below the board; the tallest part)
        lo, hi = (None, None), (None, None)
        for nm, T, path, pd in inst:
            if not path or path[0] in ("",) or nm.endswith("_PCB"):
                continue
            pts = points(pd)
            if pts:
                wb = world_box(pd, T)
                if lo[0] is None or wb[2] < lo[0]:
                    lo = (wb[2], path[0])
                if hi[0] is None or wb[5] > hi[0]:
                    hi = (wb[5], path[0])
        print("6. lowest point of any part: z %.2f mm (%s), %.2f mm below the bottom face; highest: z %.2f mm (%s)"
              % (lo[0], lo[1], -lo[0], hi[0], hi[1]))
        ext["_lowest"] = [lo[0], lo[1]]
        ext["_highest"] = [hi[0], hi[1]]
        if "--json" in sys.argv:
            json.dump({r: ([round(v, 3) for v in e] if not r.startswith("_") else e) for r, e in ext.items()},
                      open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)
    print("check_step: %s" % ("FAIL: " + "; ".join(bad[:20]) if bad else "PASS"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
