#!/usr/bin/env python3
"""STEP and 3D renders of the main board, with sized boxes where KiCad has no 3D model and for the Nucleo.
Run with KiCad's bundled Python (pcbnew); it calls kicad-cli. Never opens the KiCad app.

    $KPY make_step.py <board.kicad_pcb> <out dir> [--work <scratch dir>] [--no-render] [--no-step]

What it does:
1. Loads the board (read-only: it never saves over it).
2. For every part whose 3D model is missing from this KiCad install, or which has none (project footprints), and
   whose height is known (from <board dir>/Scripts/check_placement.py, the same heights as the placement report),
   writes a box STEP: the courtyard's extent in the footprint's own frame, from the board up to that height. The
   missing model is hidden and the box takes its place. Holes, fiducials and test pads get nothing.
3. Adds the Nucleo to H1503 as boxes (Nucleo frame = KiCad's ST_Morpho footprint frame):
   - the Nucleo PCB, 70 x 133.34 x 1.6 mm, underside at STACK (8.5 mm EST) above our board;
   - the RJ45 (13.5 mm EST above the Nucleo) and the ST-LINK USB (3 mm EST) at their F.Fab boxes;
   - STEP only: a keep-out envelope over the whole Nucleo, from its top up to the RJ45's top (13.5 mm EST).
4. Saves two board copies in the work dir (one for the STEP, one for the renders without the envelope) and runs
   kicad-cli pcb export step and kicad-cli pcb render (top and iso).
5. Writes <out>/MainBoardV1-STEP-parts.csv (every footprint: real model, box or nothing) and
   <out>/MainBoardV1-STEP-boxes.json (every box, its model-frame size and where it must land in board mm), which
   check_step.py measures in the exported STEP and write_step_notes.py turns into the notes.
"""
import csv
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time

import pcbnew as p

KCLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
MODELS = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/3dmodels"
STACK = 8.5            # mm: the Nucleo's underside above our board (EST: the 8.5 mm socket body; Owner to measure)
NUC_PCB = 1.6          # mm
RJ45_H = 13.5          # mm above the Nucleo's top (EST)
USB_H = 3.0            # mm above the Nucleo's top (EST, ST-LINK USB)
NUC_W, NUC_L = 70.0, 133.34   # mm (ST UM2408)
NO_BOX = ("Fiducial", "TestPoint_Pad", "MountingHole", "NucleoH755ZIQ_Holes")


# --------------------------------------------------------------------------- box STEP writer
def _r(v):
    s = repr(float(round(v, 6)))
    return s if ("." in s or "e" in s or "E" in s) else s + "."


def write_box_step(path, x0, y0, z0, x1, y1, z1, name, rgb):
    """One solid box, AP214, mm, with a color. Faces wound counterclockwise seen from outside."""
    ents = []

    def add(s):
        ents.append(s)
        return "#%d" % len(ents)

    ctx_l = add("( LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.) )")
    ctx_a = add("( NAMED_UNIT(*) PLANE_ANGLE_UNIT() SI_UNIT($,.RADIAN.) )")
    ctx_s = add("( NAMED_UNIT(*) SI_UNIT($,.STERADIAN.) SOLID_ANGLE_UNIT() )")
    unc = add("UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-07),%s,'distance_accuracy_value','confusion accuracy')"
              % ctx_l)
    ctx = add("( GEOMETRIC_REPRESENTATION_CONTEXT(3) GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((%s)) "
              "GLOBAL_UNIT_ASSIGNED_CONTEXT((%s,%s,%s)) REPRESENTATION_CONTEXT('Context #1',"
              "'3D Context with UNIT and UNCERTAINTY') )" % (unc, ctx_l, ctx_a, ctx_s))
    appctx = add("APPLICATION_CONTEXT('core data for automotive mechanical design processes')")
    add("APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,%s)" % appctx)
    pctx = add("PRODUCT_CONTEXT('',%s,'mechanical')" % appctx)
    prod = add("PRODUCT('%s','%s','',(%s))" % (name, name, pctx))
    add("PRODUCT_RELATED_PRODUCT_CATEGORY('part',$,(%s))" % prod)
    pdf_ = add("PRODUCT_DEFINITION_FORMATION('','',%s)" % prod)
    pdctx = add("PRODUCT_DEFINITION_CONTEXT('part definition',%s,'design')" % appctx)
    pd = add("PRODUCT_DEFINITION('design','',%s,%s)" % (pdf_, pdctx))
    pds = add("PRODUCT_DEFINITION_SHAPE('','',%s)" % pd)

    X = (x0, x1); Y = (y0, y1); Z = (z0, z1)
    V = [(X[i & 1], Y[(i >> 1) & 1], Z[(i >> 2) & 1]) for i in range(8)]
    vp = [add("VERTEX_POINT('',%s)" % add("CARTESIAN_POINT('',(%s,%s,%s))" % tuple(_r(c) for c in v))) for v in V]
    faces = [((0, 2, 3, 1), (0, 0, -1), (1, 0, 0)), ((4, 5, 7, 6), (0, 0, 1), (1, 0, 0)),
             ((0, 1, 5, 4), (0, -1, 0), (1, 0, 0)), ((2, 6, 7, 3), (0, 1, 0), (1, 0, 0)),
             ((0, 4, 6, 2), (-1, 0, 0), (0, 1, 0)), ((1, 3, 7, 5), (1, 0, 0), (0, 1, 0))]
    edges = {}

    def edge(a, b):
        key = (min(a, b), max(a, b))
        if key not in edges:
            s, e = V[key[0]], V[key[1]]
            d = [e[i] - s[i] for i in range(3)]
            L = math.sqrt(sum(c * c for c in d))
            dirn = add("DIRECTION('',(%s,%s,%s))" % tuple(_r(c / L) for c in d))
            vec = add("VECTOR('',%s,%s)" % (dirn, _r(L)))
            pnt = add("CARTESIAN_POINT('',(%s,%s,%s))" % tuple(_r(c) for c in s))
            line = add("LINE('',%s,%s)" % (pnt, vec))
            edges[key] = add("EDGE_CURVE('',%s,%s,%s,.T.)" % (vp[key[0]], vp[key[1]], line))
        return edges[key], (a, b) == (min(a, b), max(a, b))

    fids = []
    for loop, n, rd in faces:
        oes = []
        for i in range(4):
            e, fwd = edge(loop[i], loop[(i + 1) % 4])
            oes.append(add("ORIENTED_EDGE('',*,*,%s,%s)" % (e, ".T." if fwd else ".F.")))
        el = add("EDGE_LOOP('',(%s))" % ",".join(oes))
        fb = add("FACE_OUTER_BOUND('',%s,.T.)" % el)
        org = add("CARTESIAN_POINT('',(%s,%s,%s))" % tuple(_r(c) for c in V[loop[0]]))
        ax = add("AXIS2_PLACEMENT_3D('',%s,%s,%s)" % (org, add("DIRECTION('',(%s,%s,%s))" % tuple(_r(c) for c in n)),
                                                       add("DIRECTION('',(%s,%s,%s))" % tuple(_r(c) for c in rd))))
        pl = add("PLANE('',%s)" % ax)
        fids.append(add("ADVANCED_FACE('',(%s),%s,.T.)" % (fb, pl)))
    shell = add("CLOSED_SHELL('',(%s))" % ",".join(fids))
    brep = add("MANIFOLD_SOLID_BREP('%s',%s)" % (name, shell))
    o = add("AXIS2_PLACEMENT_3D('',%s,%s,%s)" % (add("CARTESIAN_POINT('',(0.,0.,0.))"),
                                                 add("DIRECTION('',(0.,0.,1.))"), add("DIRECTION('',(1.,0.,0.))")))
    rep = add("ADVANCED_BREP_SHAPE_REPRESENTATION('',(%s,%s),%s)" % (o, brep, ctx))
    add("SHAPE_DEFINITION_REPRESENTATION(%s,%s)" % (pds, rep))
    col = add("COLOUR_RGB('',%s,%s,%s)" % tuple(_r(c) for c in rgb))
    fsac = add("FILL_AREA_STYLE_COLOUR('',%s)" % col)
    fsa = add("FILL_AREA_STYLE('',(%s))" % fsac)
    ssfa = add("SURFACE_STYLE_FILL_AREA(%s)" % fsa)
    sss = add("SURFACE_SIDE_STYLE('',(%s))" % ssfa)
    ssu = add("SURFACE_STYLE_USAGE(.BOTH.,%s)" % sss)
    psa = add("PRESENTATION_STYLE_ASSIGNMENT((%s))" % ssu)
    sty = add("STYLED_ITEM('color',(%s),%s)" % (psa, brep))
    add("MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',(%s),%s)" % (sty, ctx))
    fn = os.path.basename(path)
    with open(path, "w") as f:
        f.write("ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('sized box'),'2;1');\n"
                "FILE_NAME('%s','2026-12-28T00:00:00',(''),(''),'make_step.py','make_step.py','');\n"
                "FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));\nENDSEC;\nDATA;\n" % fn)
        for i, e in enumerate(ents, 1):
            f.write("#%d=%s;\n" % (i, e))
        f.write("ENDSEC;\nEND-ISO-10303-21;\n")


# --------------------------------------------------------------------------- board helpers
def mm(v):
    return p.ToMM(v.x), p.ToMM(v.y)


def to_local(fp, kx, ky):
    """KiCad absolute mm -> the footprint's own frame (mm, y down), inverse of KiCad's rotation."""
    px, py = mm(fp.GetPosition())
    a = math.radians(fp.GetOrientationDegrees())
    dx, dy = kx - px, ky - py
    return dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)


def courtyard_local_box(fp):
    cy = fp.GetCourtyard(p.F_CrtYd)
    pts = []
    if cy.OutlineCount():
        ol = cy.Outline(0)
        pts = [mm(ol.CPoint(i)) for i in range(ol.PointCount())]
    if not pts:
        bb = fp.GetBoundingBox(False)
        pts = [mm(p.VECTOR2I(x, y)) for x in (bb.GetLeft(), bb.GetRight()) for y in (bb.GetTop(), bb.GetBottom())]
    loc = [to_local(fp, x, y) for x, y in pts]
    return min(q[0] for q in loc), min(q[1] for q in loc), max(q[0] for q in loc), max(q[1] for q in loc)


def model_found(m, board_dir):
    fn = re.sub(r"\$\{KICAD\d*_3DMODEL_DIR\}", MODELS, m.m_Filename).replace("${KIPRJMOD}", board_dir)
    return os.path.exists(fn) or os.path.exists(os.path.splitext(fn)[0] + ".step")


def add_model(fp, path):
    m = p.FP_3DMODEL()
    m.m_Filename = path
    m.m_Show = True
    fp.Models().push_back(m)


def fab_rects_local(fp):
    """The footprint's F.Fab rectangles (connected axis-aligned segments) in its own frame, with the F.Fab text inside."""
    segs, texts = [], []
    for g in fp.GraphicalItems():
        if g.GetLayer() != p.F_Fab:
            continue
        if g.GetClass() in ("PCB_TEXT", "FP_TEXT"):
            texts.append((g.GetText(), to_local(fp, *mm(g.GetPosition()))))
        elif g.GetShape() == p.SHAPE_T_SEGMENT:
            segs.append((to_local(fp, *mm(g.GetStart())), to_local(fp, *mm(g.GetEnd()))))
    groups = []
    for s_ in segs:
        hit = [g_ for g_ in groups if any(abs(q[0] - e[0]) < 1e-3 and abs(q[1] - e[1]) < 1e-3
                                          for e in s_ for seg in g_ for q in seg)]
        new = [s_]
        for g_ in hit:
            new += g_; groups.remove(g_)
        groups.append(new)
    rects = []
    for g_ in groups:
        xs = [q[0] for seg in g_ for q in seg]; ys = [q[1] for seg in g_ for q in seg]
        rects.append((min(xs), min(ys), max(xs), max(ys)))
    rects.sort(key=lambda r: -(r[2] - r[0]) * (r[3] - r[1]))
    named = {}
    for t, (tx, ty) in texts:
        for r in rects[1:]:
            if r[0] <= tx <= r[2] and r[1] <= ty <= r[3]:
                named[t] = r
    return (rects[0] if rects else None), named


def lbox(r, z0, z1):
    """A footprint-frame rectangle (y down) as model coordinates (y up)."""
    return (r[0], -r[3], z0, r[2], -r[1], z1)


# --------------------------------------------------------------------------- main
def main():
    argv = sys.argv[1:]
    opts = {}
    for k in ("--work",):
        if k in argv:
            i = argv.index(k); opts[k] = argv[i + 1]; del argv[i:i + 2]
    flags = {a for a in argv if a.startswith("--")}
    argv = [a for a in argv if not a.startswith("--")]
    if len(argv) != 2:
        sys.exit(__doc__)
    board_path, outdir = os.path.abspath(argv[0]), os.path.abspath(argv[1])
    board_dir = os.path.dirname(board_path)
    work = os.path.abspath(opts.get("--work") or tempfile.mkdtemp(prefix="MechStep"))
    boxdir = os.path.join(work, "BoxModels")
    os.makedirs(boxdir, exist_ok=True)
    os.makedirs(outdir, exist_ok=True)
    sys.path.insert(0, os.path.join(board_dir, "Scripts"))
    import check_placement as cp                     # the board's own heights (placement report)

    # STEP origin = the board's lower-left corner (KiCad's STEP y is the PCB's -y), so STEP x/y = board mm
    b0 = p.LoadBoard(board_path)
    ex, ey = [], []
    for d_ in b0.GetDrawings():
        if d_.GetLayer() == p.Edge_Cuts:
            bb = d_.GetBoundingBox(); hw = d_.GetWidth() / 2
            ex += [p.ToMM(bb.GetLeft() + hw), p.ToMM(bb.GetRight() - hw)]
            ey += [p.ToMM(bb.GetTop() + hw), p.ToMM(bb.GetBottom() - hw)]
    org = (min(ex), max(ey))
    print("STEP origin (board lower-left) at KiCad (%.3f, %.3f) mm" % org)

    def expect(fp, bx):
        """Where a model-frame box should land, in board mm (x, y up) and z above the board's top face."""
        px, py = mm(fp.GetPosition())
        a = math.radians(fp.GetOrientationDegrees())
        xs, ys = [], []
        for mx in (bx[0], bx[3]):
            for my in (bx[1], bx[4]):
                lx, ly = mx, -my                               # model y up -> footprint y down
                kx = px + lx * math.cos(a) + ly * math.sin(a)
                ky = py - lx * math.sin(a) + ly * math.cos(a)
                xs.append(kx - org[0]); ys.append(org[1] - ky)
        return [round(min(xs), 3), round(min(ys), 3), round(bx[2], 3), round(max(xs), 3), round(max(ys), 3),
                round(bx[5], 3)]

    rows, boxes = [], []
    for variant in ("step", "render"):
        b = p.LoadBoard(board_path)
        for fp in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
            ref = fp.GetReference()
            name = str(fp.GetFPID().GetLibItemName())
            ms = list(fp.Models())
            found = [m for m in ms if m.m_Show and model_found(m, board_dir)]
            h, src = cp.part_height(fp)
            row = dict(ref=ref, footprint=name, value=fp.GetValue(), dnp=fp.IsDNP(),
                       height_mm="" if h is None else round(h, 2), height_source=src)
            if ref == "H1503":
                ol, named = fab_rects_local(fp)
                cyc = (ol[1] + ol[3]) / 2
                pcb = (ol[0] + (ol[2] - ol[0] - NUC_W) / 2, cyc - NUC_L / 2, ol[0] + (ol[2] - ol[0] + NUC_W) / 2,
                       cyc + NUC_L / 2)
                top = STACK + NUC_PCB
                parts = [("NucleoH755ZIQ_PCB_box", lbox(pcb, STACK, top), (0.95, 0.95, 0.95))]
                for t, r in named.items():
                    hh = RJ45_H if "RJ45" in t else USB_H
                    tag = "RJ45" if "RJ45" in t else "STLINK_USB"
                    parts.append(("Nucleo_%s_box_%gmm_EST" % (tag, hh), lbox(r, top, top + hh), (0.75, 0.75, 0.75)))
                if variant == "step":
                    parts.append(("Nucleo_TopKeepOut_%gmm_EST" % RJ45_H, lbox(pcb, top, top + RJ45_H), (1.0, 0.6, 0.2)))
                for nm, bx, rgb in parts:
                    fn = os.path.join(boxdir, nm + ".step")
                    write_box_step(fn, *bx, name=nm, rgb=rgb)
                    add_model(fp, fn)
                    if variant == "step":
                        boxes.append(dict(ref="H1503", name=nm, box=[round(v, 3) for v in bx], expect=expect(fp, bx)))
                row.update(model="boxes: Nucleo PCB, RJ45, ST-LINK USB, top keep-out (STEP only)", model_file="")
            elif found:
                row.update(model="real (KiCad library)" if "3DMODEL_DIR" in found[0].m_Filename else "real (project)",
                           model_file=found[0].m_Filename)
            elif any(k in name for k in NO_BOX) or h is None or h <= 0.05:
                row.update(model="none (hole, fiducial or test pad)" if any(k in name for k in NO_BOX) else "none",
                           model_file="")
            else:
                fp.Models().clear()            # kicad-cli's STEP export skips the whole part if any listed file is missing,
                                               # hidden or not, so the missing model goes and the box replaces it
                x0, y0, x1, y1 = courtyard_local_box(fp)
                # short names: kicad-cli drops product names over ~53 characters
                nm = "Box_%s_h%smm%s" % (ref, ("%.2f" % h).rstrip("0").rstrip("."), "_EST" if src.startswith("EST") else "")
                nm = re.sub(r"[^A-Za-z0-9_.-]", "_", nm)
                fn = os.path.join(boxdir, nm + ".step")
                bx = lbox((x0, y0, x1, y1), 0.0, h)
                write_box_step(fn, *bx, name=nm, rgb=(0.85, 0.55, 0.3) if ref.startswith("J") else (0.6, 0.6, 0.65))
                add_model(fp, fn)
                why = "listed model not in this KiCad install" if ms else "no model in the footprint"
                row.update(model="box (%s)" % why, model_file="",
                           box_mm="%.2f x %.2f x %.2f" % (x1 - x0, y1 - y0, h))
                if variant == "step":
                    boxes.append(dict(ref=ref, name=nm, box=[round(v, 3) for v in bx], expect=expect(fp, bx),
                                      height=h, height_source=src, footprint=name, dnp=fp.IsDNP()))
            if variant == "step":
                rows.append(row)
        out_pcb = os.path.join(work, "MainBoardV1-%s.kicad_pcb" % variant)
        p.SaveBoard(out_pcb, b)

    with open(os.path.join(outdir, "MainBoardV1-STEP-parts.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["ref", "value", "footprint", "model", "model_file", "box_mm", "height_mm",
                                          "height_source", "dnp"])
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in w.fieldnames})
    json.dump(dict(rows=rows, boxes=boxes, stack=STACK, nuc_pcb=NUC_PCB, rj45=RJ45_H, usb=USB_H, origin_kicad=org),
              open(os.path.join(outdir, "MainBoardV1-STEP-boxes.json"), "w"), indent=1)

    def run(cmd):
        t = time.time()
        print("$ " + " ".join(cmd))
        r = subprocess.run(cmd, capture_output=True, text=True)
        tail = (r.stdout + r.stderr).strip().splitlines()[-6:]
        print("  exit %d in %.0f s: %s" % (r.returncode, time.time() - t, " | ".join(tail)))
        if r.returncode:
            sys.exit("kicad-cli failed")

    if "--no-step" not in flags:
        run([KCLI, "pcb", "export", "step", "--force", "--subst-models", "--user-origin", "%.4fx%.4fmm" % org, "-o",
             os.path.join(outdir, "MainBoardV1.step"), os.path.join(work, "MainBoardV1-step.kicad_pcb")])
    if "--no-render" not in flags:
        rb = os.path.join(work, "MainBoardV1-render.kicad_pcb")
        run([KCLI, "pcb", "render", "-o", os.path.join(outdir, "MainBoardV1-render-top.png"), "--side", "top",
             "--width", "3200", "--height", "1800", "--quality", "high", "--background", "opaque", rb])
        run([KCLI, "pcb", "render", "-o", os.path.join(outdir, "MainBoardV1-render-iso.png"), "--side", "top",
             "--width", "3200", "--height", "1800", "--quality", "high", "--background", "opaque",
             "--rotate", "-50,0,-30", "--perspective", "--zoom", "0.95", rb])
    print("make_step: %d footprints, %d boxes; work dir %s" % (len(rows), len(boxes), work))


if __name__ == "__main__":
    main()
