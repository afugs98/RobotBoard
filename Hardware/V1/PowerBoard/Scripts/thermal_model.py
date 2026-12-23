"""COPY of the checker's thermal model, Tools/Thermal/thermal-2026-12-23.py (read-only there; copied 2026-12-23 for
Layout2). Physics, defaults and the loss model are unchanged. Builder additions, all at the end and all optional:
  legs=JSON    paired high sides: {"L": [[hs1 dies], ls1, [hs2 dies], ls2], "R": ...} (Draft6)
  mutual=Q401  with basis=1: one more solve, 1 W in that die only (self and mutual resistances)
  basis=1      solve once per loss group (unit watts) and print the responses as JSON, so any current and duty can be
               evaluated by superposition (the network is linear in the losses). Used by thermal_cases.py.
  probe=x,y;.. also report the top-layer temperature at these points (the NTC).
  fets=...     FET refs/nets/RthJC as JSON (default: the checker's table), for a package swap.
Original docstring follows.
Independent steady-state thermal model of the power board (checker). 4 copper layers on a 0.25 mm grid,
FR4 between, plated via barrels, gap pad to an isothermal heatsink, heatsink to ambient. Temperatures are rises
over ambient. Usage: thermal.py geom.json case [options as key=value]."""
import sys, json, math, time, numpy as np
T0=time.time()
def tick(m): print("[%.0fs] %s" % (time.time()-T0, m), file=sys.stderr, flush=True)
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from matplotlib.path import Path

g = json.load(open(sys.argv[1])); case = sys.argv[2]
opt = dict(a.split("=") for a in sys.argv[3:])
f = lambda k, d: float(opt.get(k, d))
DX = f("dx", 0.25); N = int(round(100 / DX))
T_OUT = f("t_out", 0.070); T_IN = f("t_in", 0.035)          # mm copper
K_CU = 385.0; K_FR4 = 0.30
D_OUT = f("d_out", 0.21); D_CORE = f("d_core", 1.07)        # mm dielectric (JLC 7628-type 4L, EST)
PLATE = f("plate", 0.018); VIA_FILL_K = f("fillk", 0.0)      # mm barrel; filled-via core conductivity (W/mK)
GAP_T = f("gap_t", 1.0); GAP_K = f("gap_k", 3.0)            # gap pad
MASK_R = 25e-6 / 0.25                                       # m2K/W, 25 um mask at 0.25 W/mK (EST)
R_HS = f("r_hs", 2.0)
HS_Y = (f("hs_y0", 8.0), f("hs_y1", 82.0))
RJC_HS = 0.8; RJC_LS = 0.4
extra_vias = opt.get("extra", "")      # "inpad" adds vias in the HS drain pads (filled), count via "inpad_n"
layers = ["F", "In1", "In2", "B"]; th = dict(F=T_OUT, In1=T_IN, In2=T_IN, B=T_OUT)
xs = (np.arange(N) + 0.5) * DX
X, Y = np.meshgrid(xs, xs)
pts = np.column_stack([X.ravel(), Y.ravel()])
netid = {}
lab = {l: np.zeros(N * N, dtype=np.int32) for l in layers}   # 0 = no copper
def nid(n):
    if n not in netid: netid[n] = len(netid) + 1
    return netid[n]
for c in g["copper"]:
    o = np.array(c["outer"]);
    if len(o) < 3: continue
    x0, y0 = o.min(0); x1, y1 = o.max(0)
    sel = np.where((pts[:, 0] >= x0) & (pts[:, 0] <= x1) & (pts[:, 1] >= y0) & (pts[:, 1] <= y1))[0]
    if not len(sel): continue
    inside = Path(o).contains_points(pts[sel])
    sp = pts[sel]
    for h in c["holes"]:
        if len(h) < 3: continue
        h = np.array(h); hx0, hy0 = h.min(0); hx1, hy1 = h.max(0)
        sub = np.where((sp[:, 0] >= hx0) & (sp[:, 0] <= hx1) & (sp[:, 1] >= hy0) & (sp[:, 1] <= hy1))[0]
        if len(sub): inside[sub] &= ~Path(h).contains_points(sp[sub])
    lab[c["layer"]][sel[inside]] = nid(c["net"])
tick("raster done")
# nodes: 4 layers x N*N, + heatsink node + junction nodes
NL = N * N
def idx(l, k): return layers.index(l) * NL + k
rows, cols, vals = [], [], []
def G(a, b, gval):
    rows.extend([a, b, a, b]); cols.extend([a, b, b, a]); vals.extend([gval, gval, -gval, -gval])
# lateral copper
for l in layers:
    gl = K_CU * th[l] * 1e-3          # W/K per square
    L2 = lab[l].reshape(N, N)
    for (da, db) in ((0, 1), (1, 0)):
        A = L2[:N - da, :N - db]; B = L2[da:, db:]
        m = (A > 0) & (A == B)
        ii = np.argwhere(m)
        a = ii[:, 0] * N + ii[:, 1]; b = (ii[:, 0] + da) * N + ii[:, 1] + db
        rows.extend(np.concatenate([idx(l, 0) + a, idx(l, 0) + b, idx(l, 0) + a, idx(l, 0) + b]).tolist())
        cols.extend(np.concatenate([idx(l, 0) + a, idx(l, 0) + b, idx(l, 0) + b, idx(l, 0) + a]).tolist())
        vals.extend([gl] * (2 * len(a)) + [-gl] * (2 * len(a)))
# vertical FR4
A_cell = (DX * 1e-3) ** 2
for (la, lb, d) in (("F", "In1", D_OUT), ("In1", "In2", D_CORE), ("In2", "B", D_OUT)):
    gv = K_FR4 * A_cell / (d * 1e-3)
    k = np.arange(NL)
    rows.extend(np.concatenate([idx(la, 0) + k, idx(lb, 0) + k, idx(la, 0) + k, idx(lb, 0) + k]).tolist())
    cols.extend(np.concatenate([idx(la, 0) + k, idx(lb, 0) + k, idx(lb, 0) + k, idx(la, 0) + k]).tolist())
    vals.extend([gv] * (2 * NL) + [-gv] * (2 * NL))
def cell(x, y): return min(N - 1, int(y / DX)) * N + min(N - 1, int(x / DX))
def add_via(x, y, hole, fillk=0.0):
    k = cell(x, y)
    area = math.pi * hole * PLATE * 1e-6 + (math.pi / 4 * (hole - 2 * PLATE) ** 2 * 1e-6 * fillk / K_CU)
    for (la, lb, d) in (("F", "In1", D_OUT + (T_OUT + T_IN) / 2), ("In1", "In2", D_CORE + T_IN), ("In2", "B", D_OUT + (T_OUT + T_IN) / 2)):
        G(idx(la, k), idx(lb, k), K_CU * area / (d * 1e-3))
for (x, y, n, h) in g["vias"]:
    add_via(x, y, h)
for pd in g["pads"]:
    if pd["drill"] > 0 and not pd["smd"]:
        bx = pd["box"]; add_via((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2, pd["drill"])
# gap pad to heatsink
HSN = 4 * NL; nodes = 4 * NL + 1
opens = g["mask"]
k = np.arange(NL); px, py = pts[:, 0], pts[:, 1]
incontact = (py >= HS_Y[0]) & (py <= HS_Y[1])
bare = np.zeros(NL, bool)
for (x0, y0, x1, y1) in opens: bare |= (px >= x0) & (px <= x1) & (py >= y0) & (py <= y1)
r = GAP_T * 1e-3 / GAP_K + np.where(bare, 0.0, MASK_R)
gk = np.where(incontact, A_cell / r, 0.0)
sel = k[gk > 0]
rows.extend(np.concatenate([idx("B", 0) + sel, np.full(len(sel), HSN), idx("B", 0) + sel, np.full(len(sel), HSN)]).tolist())
cols.extend(np.concatenate([idx("B", 0) + sel, np.full(len(sel), HSN), np.full(len(sel), HSN), idx("B", 0) + sel]).tolist())
vals.extend(np.concatenate([gk[sel], gk[sel], -gk[sel], -gk[sel]]).tolist())
rows.append(HSN); cols.append(HSN); vals.append(1.0 / R_HS)    # heatsink to ambient (0)
# sources
pads = {(p["ref"], p["num"]): p for p in g["pads"]}
def bigpad(ref, net):
    c = [p for p in g["pads"] if p["ref"] == ref and p["net"] == net and p["smd"]]
    return max(c, key=lambda p: (p["box"][2] - p["box"][0]) * (p["box"][3] - p["box"][1]))
FET = {"Q401": ("VBUS", RJC_HS), "Q403": ("VBUS", RJC_HS), "Q402": ("SH1_L", RJC_LS), "Q404": ("SH2_L", RJC_LS),
       "Q501": ("VBUS", RJC_HS), "Q503": ("VBUS", RJC_HS), "Q502": ("SH1_R", RJC_LS), "Q504": ("SH2_R", RJC_LS)}
if opt.get("fets"):
    FET = {k: tuple(v) for k, v in json.loads(opt["fets"]).items()}
if opt.get("toll_hs"):    # what-if: a TOLL on the high side is not placed; this option only changes RthJC
    pass
junc = {}
def cells_in(box, lay="F"):
    x0, y0, x1, y1 = box
    m = (px >= x0) & (px <= x1) & (py >= y0) & (py <= y1) & (lab[lay] > 0)
    return k[m]
for q, (net, rjc) in FET.items():
    pb = bigpad(q, net); cs = cells_in(pb["box"])
    j = nodes; nodes += 1; junc[q] = j
    for c in cs: G(j, idx("F", c), 1.0 / (rjc * len(cs)))
    if extra_vias == "inpad" and net == "VBUS":
        x0, y0, x1, y1 = pb["box"]; n = int(opt.get("inpad_n", 16)); s = int(math.sqrt(n))
        for a in range(s):
            for b_ in range(s):
                add_via(x0 + (a + 0.5) * (x1 - x0) / s, y0 + (b_ + 0.5) * (y1 - y0) / s, 0.3, f("fillk", 0.0))
P = np.zeros(nodes)
I = f("i", 40.0); D = f("duty", 0.5); V = 29.4; F_PWM = 20e3
hot = f("hot", 1.5)
hs_r = 2.2e-3 * hot; ls_r = 0.75e-3 * f("hot_ls", 1.33)
p_sw = 0.5 * V * I * F_PWM * 9.2e-9 * (1 / 0.15 + 1 / 0.30) if D < 0.999 else 0.0   # same model as design_calcs
p_sw = f("p_sw", p_sw)
p_rec = (144e-9 + 227e-9) * V * F_PWM if D < 0.999 else 0.0
p_hs = D * I * I * hs_r + p_sw + p_rec
p_lssw = (1 - D) * I * I * ls_r + (0.85 * I * 0.79e-6 * F_PWM if D < 0.999 else 0.0)
p_lson = I * I * ls_r
p_shunt = D * I * I * 1e-3
drive = opt.get("drive", "hs1")   # which leg PWMs on both wheels: hs1 -> Q401/Q501 hot, hs2 -> Q403/Q503 hot
legs = {"L": (["Q401"], "Q402", ["Q403"], "Q404"), "R": (["Q501"], "Q502", ["Q503"], "Q504")}
if opt.get("legs"):      # builder: paired high sides, {"L": [[hs1 dies], ls1, [hs2 dies], ls2], "R": [...]}
    legs = {k: tuple(v) for k, v in json.loads(opt["legs"]).items()}
for w, (h1, l1, h2, l2) in legs.items():
    hd = h1 if drive == "hs1" else h2
    for q in hd:
        P[junc[q]] += p_hs / len(hd)      # (the checker's single-die loss split evenly; use basis=1 for pairs)
    if drive == "hs1":
        P[junc[l1]] += p_lssw; P[junc[l2]] += p_lson
    else:
        P[junc[l2]] += p_lssw; P[junc[l1]] += p_lson
for (ref, frac) in (("R415", 1), ("R515", 1)):
    for pd in [p for p in g["pads"] if p["ref"] == ref]:
        cs = cells_in(pd["box"]); P[idx("F", 0) + cs] += p_shunt / 2 / len(cs)
ibus = 2 * I * D
for ref in ("R101", "R102", "R103"):
    for pd in [p for p in g["pads"] if p["ref"] == ref]:
        cs = cells_in(pd["box"]); P[idx("F", 0) + cs] += (ibus ** 2 * 0.333e-3) / 3 / 2 / len(cs)
for ref in ("U401", "U501"):
    pd = max([p for p in g["pads"] if p["ref"] == ref], key=lambda p: p["area"])
    cs = cells_in(pd["box"]); P[idx("F", 0) + cs] += f("p_drv", 0.6) / len(cs)
tick("assembling")
Gm = coo_matrix((vals, (rows, cols)), shape=(nodes, nodes)).tocsr()
# tiny leak to keep isolated FR4 nodes defined (top-surface convection, 5 W/m2K)
from scipy.sparse import diags
leak = np.zeros(nodes); leak[idx("F", 0):idx("F", 0) + NL] = 5.0 * A_cell
Gm = Gm + diags(leak)
tick("solving %d nodes" % nodes)
from scipy.sparse.linalg import cg, LinearOperator
Gm = Gm.tocsr(); dinv = 1.0 / Gm.diagonal()
M = LinearOperator(Gm.shape, matvec=lambda v: dinv * v)
if opt.get("only_step"):      # Draft6: transient-only run (the steady cases come from the basis runs)
    T, info = np.zeros(nodes), 0
else:
    T, info = cg(Gm, P, M=M, tol=1e-9, maxiter=200000)
    tick("cg info %d, residual %.2e" % (info, np.linalg.norm(Gm @ T - P) / np.linalg.norm(P)))
tick("solved")
tot = P.sum()
print("case %s: I %.0f A duty %.2f; HS %.2f W, LS(sw) %.2f W, LS(on) %.2f W, wheel shunt %.2f W, total %.1f W; heatsink +%.1f C"
      % (case, I, D, p_hs, p_lssw, p_lson, p_shunt, tot, T[HSN]))
for q in sorted(junc):
    cs = cells_in(bigpad(q, FET[q][0])["box"])
    tc = T[idx("F", 0) + cs].mean(); tb = T[idx("B", 0) + cs].mean()
    print("  %s Tj +%.1f C (over ambient) = %.1f C over the heatsink; drain-pad copper %.1f, bottom below it %.1f"
          % (q, T[junc[q]], T[junc[q]] - T[HSN], tc - T[HSN], tb - T[HSN]))

# ---------------------------------------------------------------- builder additions
probes = []
if opt.get("probe"):
    for s_ in opt["probe"].split(";"):
        a_, b_ = s_.split(","); probes.append((float(a_), float(b_)))
for (a_, b_) in probes:
    print("  probe (%.1f, %.1f): top +%.1f C, In1 +%.1f, bottom +%.1f" % (a_, b_, T[idx("F", cell(a_, b_))],
          T[idx("In1", cell(a_, b_))], T[idx("B", cell(a_, b_))]))
if opt.get("basis"):
    # unit-watt responses per loss group, for this drive mode; T = sum(p_group * resp_group)
    groups = {}
    def unit(fn):
        Pu = np.zeros(nodes); fn(Pu); return Pu
    def g_hs(Pu):       # 1 W in EVERY PWMing die (each die's own loss multiplies this response)
        for w, (h1, l1, h2, l2) in legs.items():
            for q in (h1 if drive == "hs1" else h2): Pu[junc[q]] += 1.0
    def g_lssw(Pu):
        for w, (h1, l1, h2, l2) in legs.items(): Pu[junc[l1 if drive == "hs1" else l2]] += 1.0
    def g_lson(Pu):
        for w, (h1, l1, h2, l2) in legs.items(): Pu[junc[l2 if drive == "hs1" else l1]] += 1.0
    def g_shunt(Pu):
        for ref in ("R415", "R515"):
            for pd in [p for p in g["pads"] if p["ref"] == ref]:
                cs = cells_in(pd["box"]); Pu[idx("F", 0) + cs] += 1.0 / 2 / len(cs)
    def g_bus(Pu):
        for ref in ("R101", "R102", "R103"):
            for pd in [p for p in g["pads"] if p["ref"] == ref]:
                cs = cells_in(pd["box"]); Pu[idx("F", 0) + cs] += 1.0 / 3 / 2 / len(cs)
    def g_drv(Pu):
        for ref in ("U401", "U501"):
            pd = max([p for p in g["pads"] if p["ref"] == ref], key=lambda p: p["area"])
            cs = cells_in(pd["box"]); Pu[idx("F", 0) + cs] += 1.0 / len(cs)
    out = dict(drive=drive, junc={}, hs={}, probes={})
    for name, fn in (("hs", g_hs), ("lssw", g_lssw), ("lson", g_lson), ("shunt", g_shunt), ("bus", g_bus), ("drv", g_drv)):
        if opt.get("only_step"):
            break
        Tu, inf = cg(Gm, unit(fn), M=M, tol=1e-9, maxiter=200000)
        tick("basis %s info %d" % (name, inf))
        out["junc"][name] = {q: float(Tu[junc[q]]) for q in junc}
        out["hs"][name] = float(Tu[HSN])
        out["probes"][name] = {"%.2f,%.2f" % pr: float(Tu[idx("F", cell(*pr))]) for pr in probes}
    if opt.get("step"):     # Draft6 (A5 DECIDED): transient response to a step of extra watts per loss group
        # Implicit Euler on (C/dt + G) dT' = C/dt dT + dP, from dT = 0 (the 35 A steady state is added outside: the
        # network is linear). Heat capacities (EST): copper 3.45 MJ/m3K per layer cell; each dielectric's FR4
        # (2.0 MJ/m3K, EST) split half to each layer node beside it; die + package per FET (cj_hs, cj_ls J/K, EST);
        # the heatsink node c_hs J/K (~0.3 kg aluminium, EST).
        dP = json.loads(open(opt["step"]).read())
        fns = dict(hs=g_hs, lssw=g_lssw, lson=g_lson, shunt=g_shunt, bus=g_bus, drv=g_drv)
        Pstep = sum(dP[name] * unit(fns[name]) for name in dP)
        Cv = np.zeros(nodes)
        CU, FR = 3.45e6, f("c_fr4", 2.0e6)
        diel = {"F": D_OUT / 2, "In1": D_OUT / 2 + D_CORE / 2, "In2": D_CORE / 2 + D_OUT / 2, "B": D_OUT / 2}
        for l in layers:
            has = lab[l] > 0
            Cv[idx(l, 0):idx(l, 0) + NL] = A_cell * (diel[l] * 1e-3 * FR + np.where(has, th[l] * 1e-3 * CU, 0.0))
        for q, jn in junc.items():
            Cv[jn] = f("cj_hs", 0.04) if FET[q][1] > 1.0 else f("cj_ls", 0.25)
        Cv[HSN] = f("c_hs", 270.0)
        t_end = f("t_end", 2.0); dts = []
        tt, dt = 0.0, f("dt0", 0.005)
        while tt < t_end - 1e-9:
            dt = min(dt, t_end - tt); dts.append(dt); tt += dt; dt *= 1.35
        dT = np.zeros(nodes); tt = 0.0; hist = []
        for dt in dts:
            A_ = (Gm + diags(Cv / dt)).tocsr(); di = 1.0 / A_.diagonal()
            Mi = LinearOperator(A_.shape, matvec=lambda v, di=di: di * v)
            dT, inf = cg(A_, Cv / dt * dT + Pstep, x0=dT, M=Mi, tol=1e-8, maxiter=200000)
            tt += dt
            hot = max(junc, key=lambda q: dT[junc[q]])
            hist.append((round(tt, 4), {q: round(float(dT[junc[q]]), 2) for q in junc}, round(float(dT[HSN]), 3)))
            tick("step t %.3f s: hottest %s +%.1f K, heatsink +%.2f K (cg %d)" % (tt, hot, dT[junc[hot]], dT[HSN], inf))
        out["step"] = {"dP": dP, "hist": hist}
    if opt.get("mutual"):   # 1 W in one die only: its self and mutual resistances (pair coupling)
        Pu = np.zeros(nodes); Pu[junc[opt["mutual"]]] = 1.0
        Tu, inf = cg(Gm, Pu, M=M, tol=1e-9, maxiter=200000)
        out["mutual"] = {"die": opt["mutual"], "junc": {q: float(Tu[junc[q]]) for q in junc}, "hs": float(Tu[HSN])}
    print("BASIS " + json.dumps(out))
