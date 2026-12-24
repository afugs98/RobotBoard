#!/usr/bin/env python3
"""Robot power board V1, stage 2 routing: a grid maze router for the placed board (Layout3b placement).

Run with KiCad's bundled Python, after build_layout.py:
    route_board.py [--board=PowerBoardV1.kicad_pcb] [--passes=3] [--png=DIR] [--only=NET,NET]
It loads the placed board, routes every unconnected pad with tracks and vias, refills the zones, and saves the board
in place. Nothing is installed: pcbnew for the geometry, numpy (bundled with KiCad) for the grid.

How it works (README "Routing plan"):
- A 0.05 mm grid on three routing layers: F.Cu, In2 (only where In2 is GND fill), B.Cu. In1 is the solid GND
  reference plane and carries no tracks.
- Every copper item is drawn into one occupancy map per width class, grown by the 0.2 mm clearance plus half that
  class's track width (pcbnew TransformShapeToPolygon). A cell holds the net that reaches it, or -2 if two nets do.
- Power pours (VBUS, BUS-, the phases and LSS) are closed to other nets, except within ESCAPE mm of the routed
  net's own pads (gate resistors and Kelvin parts sit inside pours by design). B.Cu mask openings (bare heatsink
  copper) and rule-area keep-outs are closed to tracks; vias also stay out of them.
- A* with 45-degree moves, layer costs and a via cost. A net's islands (KiCad connectivity) are joined one by one:
  each search runs from all the island's copper to all the copper of the main island (zone fills included).
- GND pads join through a via to the In1 plane; VBUS pads to a VBUS pour or the In2 VBUS plane.
- Pairs (the INA240 inputs, the wheel Kelvin lines, gate and its phase return) are drawn together: the second
  net's search is cheaper next to the first net's tracks.
- After each pass the zones are refilled and KiCad's connectivity is read again; what is still open is routed in
  the next pass. DRC (kicad-cli) is the final check.
"""
import array
import heapq
import json
import math
import os
import sys
import time

import numpy as np
import pcbnew as p

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import route_lib as R      # noqa: E402

RES, NX, NY = R.RES, R.NX, R.NY
OPT = dict(a[2:].split("=", 1) if "=" in a else (a[2:], "1") for a in sys.argv[1:] if a.startswith("--"))
BOARD = OPT.get("board", os.path.join(HERE, "..", "PowerBoardV1.kicad_pcb"))
PASSES = int(OPT.get("passes", "3"))
PNG = OPT.get("png")
ONLY = set(OPT["only"].split(",")) if "only" in OPT else None
RIPUP = OPT.get("ripup", "1") == "1"
VERBOSE = "verbose" in OPT

LAYS = [p.F_Cu, p.In2_Cu, p.B_Cu]
LNAME = ["F", "In2", "B"]
LCOST = [1.0, 3.0, 1.25]          # per mm, relative: top preferred, In2 only where needed
CLR = 0.20                        # net-class clearance (Default and Power), mm
EDGE = 0.30                       # JLC board-edge clearance
VIA_D, VIA_DRILL = 0.60, 0.30
VIA_COST = 1.6 / RES              # a via costs like 1.6 mm of top track
ESCAPE = 2.5                      # mm around own pads where a power pour may be crossed
VB_FIELD_Y = 58.85                # the hybrid field (VBUS pours crossable at a cost) is above this y
ESC_LEN = 0.8                     # mm: the escape stub each fine-pitch pin owns
HS_SRC_Y = 64.6                   # In2 phase copper above this y (over the high-side drains) is crossable at a cost
NECK_BOX = (38.3, 59.5, 62.1)     # x0, y0, x1 of the bus necks (VBUS closed on every layer below y0 in x0..x1)
PHASE_NETS = ("SH1_L", "SH2_L", "SH1_R", "SH2_R")
RIP_COST = 25.0                   # cost factor per step across one of this run's tracks (rip-up search)
POUR_COST = [8.0, 6.0, 1.0]       # cost factor per step across the VBUS pour: F, In2 (B: closed)
WIDTH = {"sig": 0.20, "gate": 0.30, "pwr": 0.40}
CLASSES = ["sig", "gate", "pwr", "via"]
CLR_M = CLR + 0.02                # modelled clearance: 0.02 mm of margin for the 0.05 mm raster
RADIUS = {"sig": CLR_M + 0.10, "gate": CLR_M + 0.15, "pwr": CLR_M + 0.20, "via": CLR_M + VIA_D / 2}
POWER_NETS = ("VBUS", "BUS_NEG", "SH1_L", "SH2_L", "SH1_R", "SH2_R", "LSS_L", "LSS_R")
PAIRS = [("BSNS_P", "BSNS_N"), ("SP_L", "SN_L"), ("SP_R", "SN_R"), ("SPK_L", "SNK_L"), ("SPK_R", "SNK_R"),
         ("GH1_L", "SH1_L"), ("GH2_L", "SH2_L"), ("GH1_R", "SH1_R"), ("GH2_R", "SH2_R"),
         ("VREF_F_L", "SO_L"), ("VREF_F_R", "SO_R")]


def short(n):
    return n.split("/")[-1]


def wclass(s):
    if s in ("3V3_PB", "LDO_IN", "VBUS", "GND") or s.startswith(("VM_", "AVDD_", "DVDD_", "VCP_")):
        return "pwr"
    if s.startswith(("GH", "GL", "SH", "CPH", "CPL")):
        return "gate"
    return "sig"


def group(s):
    """Routing order (the pours are already in place): the driver nets (gate loops, the charge pump and the
    driver's own supplies, and the current-sense lines), shortest first so the parts next to each DRV8701E pin field
    get their short links before the long gate runs pass by; then logic, 3V3_PB, then the plane nets."""
    if s.startswith(("GH", "GL")) or s in ("SH1_L", "SH2_L", "SH1_R", "SH2_R"):
        return 0
    if s.startswith(("SP", "SN", "BSNS", "KP", "KN", "SO_", "SC_IN", "VREF_F", "REGEN_I", "REF_")):
        return 0
    if s.startswith(("VM_", "VCP_", "CPH", "CPL", "AVDD", "DVDD", "IDRIVE")):
        return 0
    if s == "3V3_PB":
        return 4
    if s in ("GND", "VBUS", "BUS_NEG", "LSS_L", "LSS_R"):
        return 5
    return 3


def mmv(x, y):
    return p.VECTOR2I(p.FromMM(x), p.FromMM(y))


def cell_xy(j, i):
    return ((i + 0.5) * RES, (j + 0.5) * RES)


# ------------------------------------------------------------------ rasterising into local windows
def rings_bbox(rings):
    pts = np.concatenate([o for o, _ in rings])
    return pts[:, 0].min(), pts[:, 1].min(), pts[:, 0].max(), pts[:, 1].max()


def local_mask(rings):
    """(j0, i0, bool mask) covering the rings, even-odd filled at cell centres (vectorised scanline)."""
    if not rings:
        return None
    allr = []
    for o, hs in rings:
        allr.append(o)
        allr.extend(hs)
    pts = np.concatenate(allr)
    x0, y0 = pts.min(0)
    x1, y1 = pts.max(0)
    j0, j1 = max(int(y0 / RES) - 1, 0), min(int(y1 / RES) + 2, NY)
    i0, i1 = max(int(x0 / RES) - 1, 0), min(int(x1 / RES) + 2, NX)
    if j1 <= j0 or i1 <= i0:
        return None
    h, w = j1 - j0, i1 - i0
    E = np.concatenate([np.hstack([r, np.roll(r, -1, axis=0)]) for r in allr])
    E = E[E[:, 1] != E[:, 3]]
    ya = np.minimum(E[:, 1], E[:, 3])
    yb = np.maximum(E[:, 1], E[:, 3])
    ra = np.maximum(np.ceil(ya / RES - 0.5).astype(int), j0)        # rows with ya <= yc < yb
    rb = np.minimum(np.ceil(yb / RES - 0.5).astype(int) - 1, j1 - 1)
    cnt = np.maximum(rb - ra + 1, 0)
    if cnt.sum() == 0:
        return j0, i0, np.zeros((h, w), bool)
    ei = np.repeat(np.arange(len(E)), cnt)
    off = np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt)
    rows = ra[ei] + off
    yc = (rows + 0.5) * RES
    e = E[ei]
    xs = e[:, 0] + (yc - e[:, 1]) * (e[:, 2] - e[:, 0]) / (e[:, 3] - e[:, 1])
    o = np.lexsort((xs, rows))
    rows, xs = rows[o], xs[o]
    a = np.clip(np.ceil(xs[0::2] / RES - 0.5).astype(int), i0, i1)
    b = np.clip(np.floor(xs[1::2] / RES - 0.5).astype(int), i0 - 1, i1 - 1)
    r = rows[0::2]
    keep = b >= a
    diff = np.zeros((h, w + 1), np.int32)
    np.add.at(diff, (r[keep] - j0, a[keep] - i0), 1)
    np.add.at(diff, (r[keep] - j0, b[keep] - i0 + 1), -1)
    return j0, i0, np.cumsum(diff[:, :w], axis=1) > 0


def item_rings(item, layer, grow):
    return R.poly_rings(R.shape_poly(item, layer, grow))


def disc_rings(x, y, r):
    pts = np.array([[x + r * math.cos(2 * math.pi * k / 32), y + r * math.sin(2 * math.pi * k / 32)]
                    for k in range(32)])
    return [(pts, [])]


# ------------------------------------------------------------------ the board model
def or_dilated(arr, lm, k):
    """arr |= the local mask lm grown by k cells (a square-ish disc), clipped to the board."""
    j0, i0, m = lm
    h, w = m.shape
    big = np.zeros((h + 2 * k, w + 2 * k), bool)
    for dj in range(-k, k + 1):
        for di in range(-k, k + 1):
            if dj * dj + di * di <= k * k + k:
                big[k + dj:k + dj + h, k + di:k + di + w] |= m
    a0, b0 = j0 - k, i0 - k
    ja, ia = max(a0, 0), max(b0, 0)
    jb, ib = min(a0 + big.shape[0], NY), min(b0 + big.shape[1], NX)
    arr[ja:jb, ia:ib] |= big[ja - a0:jb - a0, ia - b0:ib - b0]


class Model:
    def __init__(self, board):
        self.b = board
        self.nets = {}                                  # netcode -> short name
        for nc, ni in board.GetNetsByNetcode().items():
            if nc > 0:
                self.nets[nc] = short(ni.GetNetname())
        self.code = {v: k for k, v in self.nets.items()}
        self.power = {self.code[n] for n in POWER_NETS if n in self.code}
        self.gnd = self.code["GND"]
        self.vbus = self.code["VBUS"]
        t0 = time.time()
        self.occ = {c: [np.full((NY, NX), -1, np.int16) for _ in LAYS] for c in CLASSES}
        self.occ_s = None                                          # static copy (no rip-up candidates), below
        self.kt = [np.zeros((NY, NX), bool) for _ in LAYS]        # track keep-out
        self.kv = np.zeros((NY, NX), bool)                         # via keep-out
        self.hole = np.zeros((NY, NX), bool)                       # via centres too near a drill
        self.eff = [np.full((NY, NX), 0, np.int16) for _ in LAYS]  # effective pour net (0 = none)
        self.eff1 = np.full((NY, NX), 0, np.int16)                 # In1
        self.mine = [np.zeros((NY, NX), np.int16) for _ in LAYS]   # tracks this script drew (net), for pairs
        self._edges()
        self._keepouts()
        self._pours()
        for fp in board.GetFootprints():
            for pad in fp.Pads():
                self.add_item(pad, pad.GetNetCode())
        self._escapes()
        mine = []
        for t in board.GetTracks():
            u = t.m_Uuid.AsString()
            if (u in NEW_TRACKS and NEW_TRACKS[u] != "gate") or u in NEW_VIAS:
                mine.append(t)
            else:
                self.add_item(t, t.GetNetCode())
        self.occ_s = {c: [a.copy() for a in self.occ[c]] for c in CLASSES}
        for t in mine:
            self.add_item(t, t.GetNetCode())
        print("model: %.1f s" % (time.time() - t0))

    def rebuild_tracks(self):
        """Occupancy again from the static copy plus this run's tracks and vias still on the board."""
        self.occ = {c: [a.copy() for a in self.occ_s[c]] for c in CLASSES}
        for t in self.b.GetTracks():
            u = t.m_Uuid.AsString()
            if (u in NEW_TRACKS and NEW_TRACKS[u] != "gate") or u in NEW_VIAS:
                self.add_item(t, t.GetNetCode())

    # occupancy
    def _mark(self, arr, lm, net):
        if lm is None:
            return
        j0, i0, m = lm
        w = arr[j0:j0 + m.shape[0], i0:i0 + m.shape[1]]
        cur = w[m]
        new = np.where(cur == -1, net, np.where(cur == net, net, -2)).astype(np.int16)
        w[m] = new

    def add_item(self, item, net):
        net = net if net > 0 else -2
        is_via = item.Type() == p.PCB_VIA_T
        is_pad = item.Type() == p.PCB_PAD_T
        for li, L in enumerate(LAYS):
            if not item.IsOnLayer(L):
                continue
            if is_pad and not item.FlashLayer(L):
                continue
            for c in CLASSES:
                self._mark(self.occ[c][li], local_mask(item_rings(item, L, RADIUS[c])), net)
        # drills: via centres keep hole-to-hole (0.20 mm to via holes, 0.45 mm to pad holes)
        if is_via or (is_pad and item.GetDrillSize().x > 0):
            pos = item.GetPosition()
            r = p.ToMM(item.GetDrillSize().x if is_pad else item.GetDrillValue()) / 2
            gap = 0.47 if is_pad else 0.22
            if is_pad and item.GetAttribute() == p.PAD_ATTRIB_NPTH:
                for li in range(len(LAYS)):          # JLC hole to copper 0.2 mm (+ margin)
                    for c in CLASSES:
                        wc = VIA_D / 2 if c == "via" else WIDTH[c] / 2
                        self._mark(self.occ[c][li], local_mask(disc_rings(p.ToMM(pos.x), p.ToMM(pos.y),
                                                                          r + 0.22 + wc)), -2)
            lm = local_mask(disc_rings(p.ToMM(pos.x), p.ToMM(pos.y), r + gap + VIA_DRILL / 2))
            if lm:
                j0, i0, m = lm
                self.hole[j0:j0 + m.shape[0], i0:i0 + m.shape[1]] |= m

    def _escapes(self):
        """Fine-pitch parts (pin pitch <= 0.65 mm): each signal pin owns a stub ESC_LEN long straight out from its
        pad, so a net routed early can't run along the pin row and shut its neighbours in."""
        for fp in self.b.GetFootprints():
            pads = [pd for pd in fp.Pads() if pd.IsOnLayer(p.F_Cu) and pd.GetNetCode() > 0]
            if len(pads) < 8:
                continue
            xy = np.array([[p.ToMM(pd.GetPosition().x), p.ToMM(pd.GetPosition().y)] for pd in pads])
            d = np.sqrt(((xy[:, None, :] - xy[None, :, :]) ** 2).sum(-1)) + np.eye(len(pads)) * 99
            if d.min() > 0.66:
                continue
            c = p.ToMM(fp.GetPosition().x), p.ToMM(fp.GetPosition().y)
            for pd, (x, y) in zip(pads, xy):
                bb = pd.GetBoundingBox()
                w_, h_ = p.ToMM(bb.GetWidth()), p.ToMM(bb.GetHeight())
                if max(w_, h_) > 1.5:                  # the exposed pad
                    continue
                dx, dy = x - c[0], y - c[1]
                if abs(dx) >= abs(dy):
                    sx = 1 if dx > 0 else -1
                    x0, x1 = sorted((x + sx * w_ / 2, x + sx * (w_ / 2 + ESC_LEN)))
                    y0, y1 = y - h_ / 2, y + h_ / 2
                else:
                    sy = 1 if dy > 0 else -1
                    y0, y1 = sorted((y + sy * h_ / 2, y + sy * (h_ / 2 + ESC_LEN)))
                    x0, x1 = x - w_ / 2, x + w_ / 2
                ring = np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]])
                for cl in CLASSES:
                    if cl == "via":
                        continue
                    r = RADIUS[cl]
                    rr = np.array([[x0 - r, y0 - r], [x1 + r, y0 - r], [x1 + r, y1 + r], [x0 - r, y1 + r]])
                    lm = local_mask([(rr, [])])
                    if lm is None:
                        continue
                    # other nets keep clear of the stub; the pin's own net keeps whatever it had
                    j0, i0, m = lm
                    w = self.occ[cl][0][j0:j0 + m.shape[0], i0:i0 + m.shape[1]]
                    cur = w[m]
                    w[m] = np.where((cur == -1) | (cur == pd.GetNetCode()), pd.GetNetCode(), -2).astype(np.int16)

    def _edges(self):
        for c in CLASSES:
            r = EDGE + (VIA_D / 2 if c == "via" else WIDTH[c] / 2)
            k = int(math.ceil(r / RES))
            for a in self.occ[c]:
                a[:k, :] = -2
                a[-k:, :] = -2
                a[:, :k] = -2
                a[:, -k:] = -2

    def _keepouts(self):
        # rule areas: never crossed, inflated by the track half-width (0.2 mm, the widest) or the via radius
        kt_in = int(math.ceil((WIDTH["pwr"] / 2 + 0.02) / RES))
        kv_in = int(math.ceil((VIA_D / 2 + 0.02) / RES))
        for z in self.b.Zones():
            if not z.GetIsRuleArea():
                continue
            rings = R.poly_rings(z.Outline())
            lm = local_mask(rings)
            if lm is None:
                continue
            for li, L in enumerate(LAYS):
                if z.IsOnLayer(L) and z.GetDoNotAllowTracks():
                    or_dilated(self.kt[li], lm, kt_in)
            if z.GetDoNotAllowVias():
                or_dilated(self.kv, lm, kv_in)
        # B.Cu mask openings (bare heatsink copper against the gap pad): no foreign track there; a via only near
        # its own pads (escape), and then it is tented (tent_vias)
        self.kvm = np.zeros((NY, NX), bool)
        for d in self.b.GetDrawings():
            if d.GetLayer() == p.B_Mask and d.GetShape() == p.SHAPE_T_POLY:
                lm = local_mask(R.poly_rings(d.GetPolyShape()))
                if lm:
                    or_dilated(self.kt[2], lm, kt_in)
                    or_dilated(self.kvm, lm, kv_in + 2)

    def _pours(self):
        """Effective pour net per cell from the zone OUTLINES in priority order, less the no-fill rule areas."""
        for li, L in enumerate(LAYS + [p.In1_Cu]):
            tgt = self.eff[li] if li < 3 else self.eff1
            zs = sorted([z for z in self.b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(L)],
                        key=lambda z: z.GetAssignedPriority())
            for z in zs:
                lm = local_mask(R.poly_rings(z.Outline()))
                if lm:
                    j0, i0, m = lm
                    w = tgt[j0:j0 + m.shape[0], i0:i0 + m.shape[1]]
                    w[m] = z.GetNetCode()
            for z in self.b.Zones():
                if z.GetIsRuleArea() and z.GetDoNotAllowZoneFills() and z.IsOnLayer(L):
                    lm = local_mask(R.poly_rings(z.Outline()))
                    if lm:
                        j0, i0, m = lm
                        tgt[j0:j0 + m.shape[0], i0:i0 + m.shape[1]][m] = 0


# ------------------------------------------------------------------ the search
STATS = []
DIRS = [(0, 1, 1.0), (0, -1, 1.0), (1, 0, 1.0), (-1, 0, 1.0),
        (1, 1, math.sqrt(2)), (1, -1, math.sqrt(2)), (-1, 1, math.sqrt(2)), (-1, -1, math.sqrt(2))]


def astar(M, net, cls, win, src, tgt_mask, own_pads, partner, via_target=None, rip=False):
    """src: list of (li, j, i) global; tgt_mask: (3, h, w) bool in window coords; returns list of (li, j, i)."""
    j0, j1, i0, i1 = win
    h, w = j1 - j0, i1 - i0
    N = h * w
    sl = (slice(j0, j1), slice(i0, i1))
    # escape area: within ESCAPE mm of the net's own pads
    esc = np.zeros((h, w), bool)
    for (x, y, rr) in own_pads:
        lm = local_mask(disc_rings(x, y, rr + ESCAPE))
        if lm:
            a, b, m = lm
            ja, ia = a - j0, b - i0
            jb, ib = ja + m.shape[0], ia + m.shape[1]
            ca, cb = max(ja, 0), max(ia, 0)
            cc, cd = min(jb, h), min(ib, w)
            if cc > ca and cd > cb:
                esc[ca:cc, cb:cd] |= m[ca - ja:cc - ja, cb - ia:cd - ia]
    # pours. Closed to other nets: BUS-, LSS, the phases below the high-side source row, VBUS on B.Cu (bare heatsink
    # copper) and VBUS in the bus necks. Open at a cost: VBUS on F.Cu and In2 in the hybrid field (the driver columns
    # are GND islands inside it, so their signals must cross it somewhere), and on In2 the VBUS plane and the phase
    # copper above the high-side source row (where it carries little current; the gate resistors standing between
    # paired dies get out this way). Within ESCAPE of the net's own pads everything but other pads and tracks is open.
    ys = (np.arange(j0, j1) + 0.5) * RES
    xs = (np.arange(i0, i1) + 0.5) * RES
    field = (ys <= VB_FIELD_Y)[:, None] & np.ones((1, w), bool)
    upper = (ys <= HS_SRC_Y)[:, None] & np.ones((1, w), bool)
    neck = (ys >= NECK_BOX[1])[:, None] & ((xs >= NECK_BOX[0]) & (xs <= NECK_BOX[2]))[None, :]
    # lead, 2026-12-23: only a half-bridge's own gate line may run over its phase on In2 (the switching node);
    # sense, logic and other channels stay off the phase copper
    nm = M.nets.get(net, "")
    own = [ph for ph in PHASE_NETS if nm.startswith("GH" + ph[2]) and nm.endswith(ph[-2:])]
    phases = [M.code[n] for n in own if n in M.code and M.code[n] != net]
    hard = list(M.power - {M.vbus, net})
    free, cost = [], []
    soft_l = []
    for li in range(3):
        o = M.occ[cls][li][sl]
        f = ((o == -1) | (o == net)) & ~M.kt[li][sl]
        rp = np.zeros((h, w), bool)
        if rip:                                       # this run's tracks may be crossed, at a price, and ripped up
            os_ = M.occ_s[cls][li][sl]
            fs = ((os_ == -1) | (os_ == net)) & ~M.kt[li][sl]
            rp = fs & ~f
            f = fs
        e = M.eff[li][sl]
        hp = np.isin(e, hard)
        vb = (e == M.vbus) if net != M.vbus else np.zeros((h, w), bool)
        if li == 0:
            soft = vb & field
        elif li == 1:
            soft = ((vb & ~neck) | (np.isin(e, phases) & upper & ~neck)) & upper
        else:
            soft = np.zeros((h, w), bool)
        f &= ~((hp | vb) & ~soft) | esc
        if li == 1:                                   # In2: its GND fill, the net's own pour, or a crossing
            f &= (e == M.gnd) | (e == net) | (e == 0) | soft | esc
        free.append(f)
        cost.append(((soft & ~esc) * 1 + rp * 2).astype(np.uint8))
        soft_l.append(soft)
    ov = [(M.occ_s if rip else M.occ)["via"][li][sl] for li in range(3)]
    vf = ~M.hole[sl] & ~M.kv[sl] & (~M.kvm[sl] | esc)
    for li in range(3):
        vf &= (ov[li] == -1) | (ov[li] == net)
    # vias: only through pours that are open on that layer (or in the escape area); never through B.Cu VBUS or a
    # phase on B.Cu outside the escape area
    for li in range(3):
        e = M.eff[li][sl]
        hp = np.isin(e, hard)
        vb = (e == M.vbus) if net != M.vbus else np.zeros((h, w), bool)
        vf &= ~((hp | vb) & ~soft_l[li]) | esc
    # pair affinity: cheaper next to the partner net's tracks
    cheap = None
    if partner is not None:
        cheap = np.zeros((3, h, w), bool)
        k = int(0.8 / RES)
        for li in range(3):
            cm = M.mine[li][sl] == partner
            if cm.any():
                for dj in range(-k, k + 1, 2):
                    for di in range(-k, k + 1, 2):
                        cheap[li] |= np.roll(np.roll(cm, dj, 0), di, 1)
    free = np.array(free)
    vt = (via_target & vf) if via_target is not None else None
    srcl = []
    for (li, j, i) in src:
        jj, ii = j - j0, i - i0
        if 0 <= jj < h and 0 <= ii < w and free[li, jj, ii]:
            srcl.append((li, jj, ii))
    if not srcl:
        STATS.append((N, 0, False))
        return None
    # coarse pass (4 x 4 cells, optimistic: a coarse cell is open if any fine cell is), then the fine search
    # inside a corridor around the coarse path; without a corridor if that fails
    F = 4
    hc, wc = (h + F - 1) // F, (w + F - 1) // F

    def coarse(a):
        pad = np.zeros(a.shape[:-2] + (hc * F, wc * F), bool)
        pad[..., :h, :w] = a
        return pad.reshape(a.shape[:-2] + (hc, F, wc, F)).any(axis=(-3, -1))
    cfree = coarse(free)
    ctgt = coarse(tgt_mask & free)
    cvf = coarse(vf)
    cvt = coarse(vt) if vt is not None else None
    csrc = list({(li, jj // F, ii // F) for (li, jj, ii) in srcl})
    ccost = coarse(np.array(cost))
    cpath = search(cfree, cvf, ctgt, cvt, csrc, None, VIA_COST / F, 400000, ccost)
    found = None
    if cpath is not None:
        corr = np.zeros((hc, wc), bool)
        for (li, jj, ii) in cpath:
            corr[max(jj - 3, 0):jj + 4, max(ii - 3, 0):ii + 4] = True
        cf = np.repeat(np.repeat(corr, F, 0), F, 1)[:h, :w]
        found = search(free & cf, vf & cf, tgt_mask, vt, srcl, cheap, VIA_COST, 1500000, np.array(cost))
    if found is None:
        found = search(free, vf, tgt_mask, vt, srcl, cheap, VIA_COST, 1500000 if cpath is not None else 300000,
                       np.array(cost))
    STATS.append((N, LAST_EXP[0], found is not None))
    if found is None:
        return None
    found = smooth(found, free, np.array(cost))
    return [(li, jj + j0, ii + i0) for (li, jj, ii) in found]


def smooth(path, free, cost):
    """Greedy line-of-sight pulling on each layer run: a segment may replace a stretch of the path if every cell
    under it is open and it crosses no more costly (pour-crossing) cells than the stretch did."""
    def los(a, b, budget):
        li, ja, ia = a
        _, jb, ib = b
        n = int(max(abs(jb - ja), abs(ib - ia)) * 2) + 1
        js = np.rint(np.linspace(ja, jb, n)).astype(int)
        is_ = np.rint(np.linspace(ia, ib, n)).astype(int)
        if not free[li, js, is_].all():
            return False
        return cost[li, js, is_].sum() <= budget
    out = [path[0]]
    i = 0
    L = len(path)
    while i < L - 1:
        if path[i + 1][0] != path[i][0]:           # a via: keep both cells
            out.append(path[i + 1])
            i += 1
            continue
        end = i + 1
        while end + 1 < L and path[end + 1][0] == path[i][0]:
            end += 1
        best = i + 1
        k = i + 1
        while k <= end:
            seg = path[i:k + 1]
            budget = sum(cost[c[0], c[1], c[2]] for c in seg) * 2
            if los(path[i], path[k], budget):
                best = k
                k += 1 if k - i < 8 else 4
            else:
                break
        if best < end and k > end:
            best = end
        out.append(path[best])
        i = best
    return out


LAST_EXP = [0]


def search(free, vf, tgt, vt, src, cheap, via_cost, cap, cost=None):
    """A* on (3, h, w) bool maps; src (li, j, i) local; returns the local path or None."""
    _, h, w = free.shape
    N = h * w
    freeb = [bytearray(free[li].astype(np.uint8).tobytes()) for li in range(3)]
    vfb = bytearray(vf.astype(np.uint8).tobytes())
    tb = [bytearray((tgt[li] & free[li]).astype(np.uint8).tobytes()) for li in range(3)]
    vtb = bytearray(vt.astype(np.uint8).tobytes()) if vt is not None else None
    chb = [bytearray(cheap[li].astype(np.uint8).tobytes()) for li in range(3)] if cheap is not None else None
    cob = [bytearray(cost[li].astype(np.uint8).tobytes()) for li in range(3)] if cost is not None else None
    anyt = np.any(tgt & free, axis=0)
    if vt is not None:
        anyt = anyt | vt
    tj, ti = np.nonzero(anyt)
    if len(tj) == 0:
        LAST_EXP[0] = 0
        return None
    tj0, tj1, ti0, ti1 = int(tj.min()), int(tj.max()), int(ti.min()), int(ti.max())
    INF = float("inf")
    g = [array.array("d", [INF]) * N for _ in range(3)]
    par = [array.array("i", [-1]) * N for _ in range(3)]
    pq = []
    for (li, jj, ii) in src:
        k = jj * w + ii
        if freeb[li][k] and g[li][k] > 0:
            g[li][k] = 0.0
            pq.append((0.0, 0.0, li, k))
    heapq.heapify(pq)
    sq2 = math.sqrt(2)
    WT = 1.4
    found = None
    nexp = 0
    while pq:
        f_, gc, li, k = heapq.heappop(pq)
        if gc > g[li][k]:
            continue
        nexp += 1
        if nexp > cap:
            break
        if tb[li][k] or (vtb is not None and vtb[k]):
            found = (li, k)
            break
        jj, ii = divmod(k, w)
        lc = LCOST[li]
        fb = freeb[li]
        gl = g[li]
        pl = par[li]
        ch = chb[li] if chb is not None else None
        co = cob[li] if cob is not None else None
        pc = POUR_COST[li]
        for dj, di, st in DIRS:
            nj = jj + dj
            ni = ii + di
            if nj < 0 or nj >= h or ni < 0 or ni >= w:
                continue
            nk = nj * w + ni
            if not fb[nk]:
                continue
            c = st * lc
            if ch is not None and ch[nk]:
                c *= 0.55
            if co is not None and co[nk]:
                cv = co[nk]
                if cv & 1:
                    c *= pc
                if cv & 2:
                    c *= RIP_COST
            ng = gc + c
            if ng < gl[nk]:
                gl[nk] = ng
                pl[nk] = li * N + k
                dy = tj0 - nj if nj < tj0 else (nj - tj1 if nj > tj1 else 0)
                dx = ti0 - ni if ni < ti0 else (ni - ti1 if ni > ti1 else 0)
                hh = (dx + (sq2 - 1) * dy if dx > dy else dy + (sq2 - 1) * dx) * WT
                heapq.heappush(pq, (ng + hh, ng, li, nk))
        if vfb[k]:
            for l2 in range(3):
                if l2 != li and freeb[l2][k]:
                    ng = gc + via_cost
                    if ng < g[l2][k]:
                        g[l2][k] = ng
                        par[l2][k] = li * N + k
                        heapq.heappush(pq, (ng + (f_ - gc), ng, l2, k))
    LAST_EXP[0] = nexp
    if found is None:
        return None
    path = []
    li, k = found
    while True:
        jj, ii = divmod(k, w)
        path.append((li, jj, ii))
        pk = par[li][k]
        if pk < 0:
            break
        li, k = divmod(pk, N)
    path.reverse()
    return path


# ------------------------------------------------------------------ islands
def island_rings(M, items, layer):
    """Copper rings of a connected group on one layer. A zone counts only with the fill fragments that hold one of
    the group's own pads, vias or track ends: KiCad reports the zone as one item, but after a cut its fill can lie
    in several fragments, and a join to a fragment that is not connected would be a false join."""
    out = []
    pts = []
    for it in items:
        if it.Type() == p.PCB_ZONE_T or not it.IsOnLayer(layer):
            continue
        if it.Type() == p.PCB_TRACE_T:
            pts += [it.GetStart(), it.GetEnd()]
        else:
            pts.append(it.GetPosition())
    for it in items:
        if not it.IsOnLayer(layer):
            continue
        if it.Type() == p.PCB_ZONE_T:
            fp_ = it.GetFilledPolysList(layer)
            for k in range(fp_.OutlineCount()):
                ol = fp_.COutline(k)
                if not any(ol.PointInside(q) for q in pts):
                    continue
                one = p.SHAPE_POLY_SET()
                one.AddOutline(ol)
                for hh in range(fp_.HoleCount(k)):
                    one.AddHole(fp_.CHole(k, hh))
                out.extend(R.poly_rings(one))
        else:
            out.extend(item_rings(it, layer, 0))
    return out


def islands_of(M, net):
    """Groups of connected items of a net (KiCad connectivity, zone fills included)."""
    conn = M.b.GetConnectivity()
    pads = [pd for fp in M.b.GetFootprints() for pd in fp.Pads() if pd.GetNetCode() == net]
    seen = set()
    groups = []
    for pd in pads:
        if pd.m_Uuid.AsString() in seen:
            continue
        items = [pd] + list(conn.GetConnectedItems(pd))
        ids = set()
        keep = []
        for it in items:
            u = it.m_Uuid.AsString()
            if u in ids:
                continue
            ids.add(u)
            keep.append(it)
        for it in keep:
            if it.Type() == p.PCB_PAD_T:
                seen.add(it.m_Uuid.AsString())
        groups.append(keep)
    return groups


def cells_of(M, items, win, layers=(0, 1, 2)):
    j0, j1, i0, i1 = win
    h, w = j1 - j0, i1 - i0
    t = np.zeros((3, h, w), bool)
    for li in layers:
        for rings in [island_rings(M, items, LAYS[li])]:
            if not rings:
                continue
            for ring in rings:
                lm = local_mask([ring])
                if lm is None:
                    continue
                a, b, m = lm
                ja, ia = a - j0, b - i0
                jb, ib = ja + m.shape[0], ia + m.shape[1]
                ca, cb = max(ja, 0), max(ia, 0)
                cc, cd = min(jb, h), min(ib, w)
                if cc > ca and cd > cb:
                    t[li, ca:cc, cb:cd] |= m[ca - ja:cc - ja, cb - ia:cd - ia]
    return t


def bbox_items(items):
    xs, ys = [], []
    for it in items:
        if it.Type() == p.PCB_ZONE_T:
            continue
        bb = it.GetBoundingBox()
        xs += [p.ToMM(bb.GetX()), p.ToMM(bb.GetRight())]
        ys += [p.ToMM(bb.GetY()), p.ToMM(bb.GetBottom())]
    return min(xs), min(ys), max(xs), max(ys)


def window(x0, y0, x1, y1, margin):
    return (max(int((y0 - margin) / RES), 0), min(int((y1 + margin) / RES) + 1, NY),
            max(int((x0 - margin) / RES), 0), min(int((x1 + margin) / RES) + 1, NX))


# ------------------------------------------------------------------ committing a path
def commit(M, net, cls, path):
    """Turn the cell path into tracks and vias on the board and in the model."""
    wd = WIDTH[cls] if cls != "via" else WIDTH["pwr"]
    new = []

    def seg(a, b, li):
        if a == b:
            return
        t = p.PCB_TRACK(M.b)
        t.SetStart(mmv(*cell_xy(*a)))
        t.SetEnd(mmv(*cell_xy(*b)))
        t.SetWidth(p.FromMM(wd))
        t.SetLayer(LAYS[li])
        t.SetNetCode(net)
        M.b.Add(t)
        NEW_TRACKS[t.m_Uuid.AsString()] = cls
        new.append((t, li))

    def via(a):
        v = p.PCB_VIA(M.b)
        NEW_VIAS.add(v.m_Uuid.AsString())
        v.SetPosition(mmv(*cell_xy(*a)))
        v.SetDrill(p.FromMM(VIA_DRILL))
        v.SetWidth(p.FromMM(VIA_D))
        v.SetLayerPair(p.F_Cu, p.B_Cu)
        v.SetViaType(p.VIATYPE_THROUGH)
        v.SetNetCode(net)
        M.b.Add(v)
        new.append((v, None))

    run_start = path[0]
    prev = path[0]
    d_prev = None
    for cur in path[1:]:
        if cur[0] != prev[0]:                          # layer change at the same cell: a via
            seg((run_start[1], run_start[2]), (prev[1], prev[2]), prev[0])
            via((prev[1], prev[2]))
            run_start = cur
            d_prev = None
        else:
            d = (cur[1] - prev[1], cur[2] - prev[2])
            if d_prev is not None and d != d_prev:
                seg((run_start[1], run_start[2]), (prev[1], prev[2]), prev[0])
                run_start = prev
            d_prev = d
        prev = cur
    seg((run_start[1], run_start[2]), (prev[1], prev[2]), prev[0])
    for it, li in new:
        M.add_item(it, net)
        if it.Type() == p.PCB_TRACE_T:
            lm = local_mask(item_rings(it, LAYS[li], 0))
            if lm:
                j0, i0, m = lm
                M.mine[li][j0:j0 + m.shape[0], i0:i0 + m.shape[1]][m] = net
    return new


NEW_VIAS = set()
NEW_TRACKS = {}          # uuid -> width class of every track this run drew (rip-up candidates)
RIPPED = {}              # island key -> rip-ups spent on it


def add_via_at(M, net, li, j, i):
    v = p.PCB_VIA(M.b)
    NEW_VIAS.add(v.m_Uuid.AsString())
    v.SetPosition(mmv(*cell_xy(j, i)))
    v.SetDrill(p.FromMM(VIA_DRILL))
    v.SetWidth(p.FromMM(VIA_D))
    v.SetLayerPair(p.F_Cu, p.B_Cu)
    v.SetViaType(p.VIATYPE_THROUGH)
    v.SetNetCode(net)
    M.b.Add(v)
    M.add_item(v, net)
    return v


# ------------------------------------------------------------------ routing a net
def route_net(M, net, log):
    name = M.nets[net]
    cls = wclass(name)
    groups = islands_of(M, net)
    if len(groups) <= 1:
        return 0, 0
    partner = None
    for a, b_ in PAIRS:
        if name == b_ and a in M.code:
            partner = M.code[a]
        if name == a and b_ in M.code:
            partner = M.code[b_]
    has_zone = any(it.Type() == p.PCB_ZONE_T for g in groups for it in g)
    ok = fail = 0
    if net in (M.gnd,):
        # GND: each island without the In1 plane gets a via down to In1 (through its own short track)
        main = [g for g in groups if any(it.Type() == p.PCB_ZONE_T and it.IsOnLayer(p.In1_Cu) for it in g)]
        others = [g for g in groups if g not in main]
        for g in others:
            if route_to_plane(M, net, "sig", g, log, plane="In1"):
                ok += 1
            else:
                fail += 1
        return ok, fail
    # main island: the one with a zone (for pour nets), else the largest
    groups.sort(key=lambda g: (-(any(it.Type() == p.PCB_ZONE_T for it in g)), -len(g)))
    main = list(groups[0])
    rest = groups[1:]
    while rest:
        # the nearest island to the main one first
        def dist(g):
            x0, y0, x1, y1 = bbox_items(g)
            mx0, my0, mx1, my1 = bbox_items(main) if any(it.Type() != p.PCB_ZONE_T for it in main) else (x0, y0, x1, y1)
            return max(mx0 - x1, x0 - mx1, 0) + max(my0 - y1, y0 - my1, 0)
        rest.sort(key=dist)
        g = rest.pop(0)
        path = None
        gx0, gy0, gx1, gy1 = bbox_items(g)
        if has_zone:
            # pour nets: aim at the nearest copper of the main island (zone fills included), not all of it
            big = window(gx0, gy0, gx1, gy1, 25.0)
            tb = np.argwhere(np.any(cells_of(M, main, big), axis=0))
            if len(tb):
                cx, cy = (gx0 + gx1) / 2, (gy0 + gy1) / 2
                yy = (tb[:, 0] + big[0] + 0.5) * RES
                xx = (tb[:, 1] + big[2] + 0.5) * RES
                k = int(np.argmin((xx - cx) ** 2 + (yy - cy) ** 2))
                gx0, gy0, gx1, gy1 = min(gx0, xx[k]), min(gy0, yy[k]), max(gx1, xx[k]), max(gy1, yy[k])
        for margin in (4.0, 10.0, 30.0):
            x0, y0, x1, y1 = gx0, gy0, gx1, gy1
            if any(it.Type() != p.PCB_ZONE_T for it in main) and not has_zone:
                mx0, my0, mx1, my1 = bbox_items(main)
                x0, y0, x1, y1 = min(x0, mx0), min(y0, my0), max(x1, mx1), max(y1, my1)
            win = window(x0, y0, x1, y1, margin)
            src = np.argwhere(cells_of(M, g, win))
            src = [(int(a), int(b) + win[0], int(c) + win[2]) for a, b, c in src]
            tgt = cells_of(M, main, win)
            via_t = None
            if name == "VBUS":
                e2 = M.eff[1][win[0]:win[1], win[2]:win[3]]
                via_t = (e2 == net)
            pads = own_pads(M, net)
            for use in ([cls, "sig"] if cls != "sig" else ["sig"]):   # neck down to 0.2 mm if the wide track fails
                t0 = time.time()
                path = astar(M, net, use, win, src, tgt, pads, partner, via_target=via_t)
                if VERBOSE:
                    print("  %-14s %-4s margin %4.1f win %dx%d src %d exp %s %.1f s %s" % (
                        name, use, margin, win[1] - win[0], win[3] - win[2], len(src),
                        STATS[-1][1] if STATS else "-", time.time() - t0, "ok" if path else "no"))
                if path:
                    break
            if path:
                break
        if path is None and RIPUP:
            # rip-up: search again with this run's (non-gate) tracks crossable at a price; rip what the path crosses
            key = (name, fmt_bbox(g))
            if RIPPED.get(key, 0) < 2:
                RIPPED[key] = RIPPED.get(key, 0) + 1
                win = window(x0, y0, x1, y1, 6.0)
                src = np.argwhere(cells_of(M, g, win))
                src = [(int(a), int(b) + win[0], int(c) + win[2]) for a, b, c in src]
                tgt = cells_of(M, main, win)
                use = "sig" if cls != "pwr" else cls
                path = astar(M, net, use, win, src, tgt, own_pads(M, net), partner, rip=True)
                if path:
                    n_r = rip_up(M, net, use, path)
                    log.append("RIPUP %s at %s: %d items ripped" % (name, fmt_bbox(g), n_r))
                    if VERBOSE:
                        print("  %-14s rip-up, %d items ripped" % (name, n_r))
        if path is None:
            fail += 1
            log.append("FAILED %s: island at %s" % (name, fmt_bbox(g)))
            continue
        new = commit(M, net, use, path)
        if name == "VBUS" and not tgt[path[-1][0], path[-1][1] - win[0], path[-1][2] - win[2]]:
            new.append((add_via_at(M, net, *path[-1]), None))
        main += g + [it for it, _ in new]
        ok += 1
    return ok, fail


def rip_up(M, net, cls, path):
    """Remove this run's tracks and vias (other nets, not gate tracks) whose clearance the path needs, then rebuild
    the model's occupancy so the path can be committed; the ripped nets are rejoined later in the pass or the next."""
    cells = {}
    for li, j, i in path:
        cells.setdefault(li, set()).add((j, i))
    vcells = {(a[1], a[2]) for a, b in zip(path, path[1:]) if a[0] != b[0]}     # via sites: every layer
    gone = []
    for t in list(M.b.GetTracks()):
        u = t.m_Uuid.AsString()
        if t.GetNetCode() == net or not ((u in NEW_TRACKS and NEW_TRACKS[u] != "gate") or u in NEW_VIAS):
            continue
        hit = False
        for li, L in enumerate(LAYS):
            if not t.IsOnLayer(L):
                continue
            for grow, cs in ((RADIUS[cls], cells.get(li, ())), (RADIUS["via"], vcells)):
                if not cs:
                    continue
                lm = local_mask(item_rings(t, L, grow))
                if lm is None:
                    continue
                j0, i0, m = lm
                for (j, i) in cs:
                    jj, ii = j - j0, i - i0
                    if 0 <= jj < m.shape[0] and 0 <= ii < m.shape[1] and m[jj, ii]:
                        hit = True
                        break
                if hit:
                    break
            if hit:
                break
        if hit:
            gone.append(t)
    for t in gone:
        M.b.Remove(t)
    M.rebuild_tracks()
    return len(gone)


def own_pads(M, net):
    out = []
    for fp in M.b.GetFootprints():
        for pd in fp.Pads():
            if pd.GetNetCode() == net:
                bb = pd.GetBoundingBox()
                r = max(p.ToMM(bb.GetWidth()), p.ToMM(bb.GetHeight())) / 2
                out.append((p.ToMM(pd.GetPosition().x), p.ToMM(pd.GetPosition().y), r))
    return out


def fmt_bbox(g):
    x0, y0, x1, y1 = bbox_items(g)
    refs = sorted({it.GetParentFootprint().GetReference() + "." + it.GetNumber() for it in g
                   if it.Type() == p.PCB_PAD_T})
    return "(%.1f, %.1f)-(%.1f, %.1f) %s" % (x0, y0, x1, y1, " ".join(refs[:6]))


def route_to_plane(M, net, cls, g, log, plane):
    """Join an island to a plane through one via (GND to In1). The via goes where the plane is this net."""
    x0, y0, x1, y1 = bbox_items(g)
    for margin in (2.0, 5.0, 10.0):
        win = window(x0, y0, x1, y1, margin)
        sl = (slice(win[0], win[1]), slice(win[2], win[3]))
        src = np.argwhere(cells_of(M, g, win))
        src = [(int(a), int(b) + win[0], int(c) + win[2]) for a, b, c in src]
        vt = M.eff1[sl] == net
        tgt = np.zeros((3,) + vt.shape, bool)
        path = astar(M, net, cls, win, src, tgt, own_pads(M, net), None, via_target=vt)
        if path:
            commit(M, net, cls, path)
            add_via_at(M, net, *path[-1])
            return True
    log.append("FAILED %s: no via to %s for %s" % (M.nets[net], plane, fmt_bbox(g)))
    return False


# ------------------------------------------------------------------ debug picture
def png(M, path):
    img = np.full((NY, NX, 3), 255, np.uint8)
    img[np.isin(M.eff[0], list(M.power))] = (255, 200, 200)
    img[M.occ["sig"][0] != -1] = (190, 190, 190)
    img[M.kt[2]] = (230, 230, 150)
    for li, colr in ((2, (40, 90, 230)), (1, (40, 180, 60)), (0, (220, 40, 40))):
        img[M.mine[li] > 0] = colr
    R.write_png(path, img[::2, ::2])


# ------------------------------------------------------------------ tenting
def tent_vias(board, vias):
    """Each new via inside a bottom mask opening (bare heatsink copper) gets a tented hole in the opening, as
    build_layout.py does for its own vias (via radius + 0.3 mm)."""
    n = 0
    shapes = [d for d in board.GetDrawings() if d.GetLayer() == p.B_Mask and d.GetShape() == p.SHAPE_T_POLY]
    for d in shapes:
        ps = d.GetPolyShape()
        changed = False
        for v in vias:
            if ps.Collide(v.GetPosition(), p.FromMM(VIA_D / 2 + 0.1)):
                vx, vy = p.ToMM(v.GetPosition().x), p.ToMM(v.GetPosition().y)
                r_ = VIA_D / 2 + 0.3
                hs_ = p.SHAPE_POLY_SET()
                hs_.NewOutline()
                for k in range(12):
                    a_ = 2 * math.pi * k / 12
                    hs_.Append(p.FromMM(vx + r_ * math.cos(a_)), p.FromMM(vy + r_ * math.sin(a_)))
                ps.BooleanSubtract(hs_)
                changed = True
                n += 1
        if changed:
            ps.Fracture()
            d.SetPolyShape(ps)
    return n


# ------------------------------------------------------------------ main
def unconnected(board):
    board.BuildConnectivity()
    return board.GetConnectivity().GetUnconnectedCount(True)


# GND pads whose thermal relief the routing leaves with one spoke (DRC starved_thermal, zone minimum 2): connected
# solid to the pour instead. Small passives only; solid joints on 2 oz are a reflow-balance watch item, listed in
# the README for JLCPCB's DFM.
SOLID_PADS = [a for a in OPT.get("solid", "").split(",") if a]


def apply_solid(board):
    n = 0
    for fp in board.GetFootprints():
        for pd in fp.Pads():
            if "%s.%s" % (fp.GetReference(), pd.GetNumber()) in SOLID_PADS:
                pd.SetLocalZoneConnection(p.ZONE_CONNECTION_FULL)
                n += 1
    return n


def span(M, net):
    xs, ys = [], []
    for fp in M.b.GetFootprints():
        for pd in fp.Pads():
            if pd.GetNetCode() == net:
                xs.append(p.ToMM(pd.GetPosition().x))
                ys.append(p.ToMM(pd.GetPosition().y))
    return (max(xs) - min(xs) + max(ys) - min(ys)) if xs else 0


def registry_path():
    return os.path.splitext(BOARD)[0] + ".routed.json"


def main():
    board = p.LoadBoard(BOARD)
    # what earlier runs of this script drew on this board (so a later run may rip it up); a board rebuilt by
    # build_layout.py has new uuids, so a stale registry matches nothing
    if os.path.exists(registry_path()):
        reg = json.load(open(registry_path()))
        NEW_TRACKS.update(reg.get("tracks", {}))
        NEW_VIAS.update(reg.get("vias", []))
    if SOLID_PADS:
        print("solid zone connection on %d pads" % apply_solid(board))
    filler = p.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    print("unconnected before: %d" % unconnected(board))
    M = Model(board)
    log = []
    for ps in range(PASSES):
        board.BuildConnectivity()
        nets = sorted(M.nets, key=lambda n: (group(M.nets[n]), span(M, n), M.nets[n]))   # short nets first
        if ONLY:
            nets = [n for n in nets if M.nets[n] in ONLY]
        tok = tfail = 0
        t0 = time.time()
        for n in nets:
            ok, fail = route_net(M, n, log)
            tok += ok
            tfail += fail
            if ok or fail:
                board.BuildConnectivity()
        filler.Fill(board.Zones())
        u = unconnected(board)
        print("pass %d: %d joined, %d failed, %.0f s; unconnected now %d" % (ps + 1, tok, tfail, time.time() - t0, u))
        if u == 0 or (tok == 0):
            break
        # zones refilled: rebuild the model so the pours and the new fills are current
        M = Model(board) if ps + 1 < PASSES else M
    mine = [t for t in board.GetTracks() if t.Type() == p.PCB_VIA_T and t.m_Uuid.AsString() in NEW_VIAS]
    print("vias added %d; tented in the bottom mask openings: %d" % (len(mine), tent_vias(board, mine)))
    filler.Fill(board.Zones())
    print("unconnected after: %d" % unconnected(board))
    for line in log:
        print(line)
    if PNG:
        png(M, os.path.join(PNG, "routed.png"))
    p.SaveBoard(BOARD, board)
    live = {t.m_Uuid.AsString() for t in board.GetTracks()}
    json.dump(dict(note="Written by Scripts/route_board.py: the tracks and vias it drew on this board.",
                   tracks={u: c for u, c in NEW_TRACKS.items() if u in live},
                   vias=sorted(u for u in NEW_VIAS if u in live)), open(registry_path(), "w"), indent=0)
    print("saved %s; tracks %d" % (BOARD, len([t for t in board.GetTracks() if t.Type() == p.PCB_TRACE_T])))


if __name__ == "__main__":
    main()
