#!/usr/bin/env python3
"""Cost-down model, 2026-12-23 (ElectricalTeam cost engineer).

Usage: python3 -I 2026-12-23-CostDown-Model.py <design.py dir> <FirstBuildCost-Data.csv> <out dir>
  <design.py dir>: a folder holding a copy of Hardware/V1/Scripts/design.py from branch MainBoardRouting
                   (Draft12c; `git show MainBoardRouting:Hardware/V1/Scripts/design.py > <dir>/design.py`).
Writes 2026-12-23-CostDown-Data.csv and 2026-12-23-CostDown-Chart.svg into <out dir>, and prints the scenarios.

Fees: JLCPCB PCBA price page, "Last updated Oct 22, 2026" (Standard PCBA). Part unit prices: the checked
FirstBuildCost-Data.csv (JLCPCB part pages) where the value matches; otherwise EST. Everything labelled EST is ours.
"""
import sys, csv, collections

DES, DATA, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, DES)
import design as d   # noqa: E402

rows = list(csv.DictReader(open(DATA)))
MAINROWS = {r['item']: r for r in rows if r['section'] == 'part' and r['board'] == 'main'}
EXTRA_UNIT = {'TPS7A4001DGNR': 3.2246,   # power board's C55006 page price (same part)
              '1M': 0.002, 'PTC 1.1A 48V': 0.15, 'PTC 30mA hold 36V': 0.10,
              'BAT41ZFILM (100V Schottky)': 0.05, 'M3 standoff': 0.0}
FINE = ('VSSOP', 'TSSOP', 'SC-70', 'SOT-353', 'SOT-363', 'SSOP-8', 'MSOP', 'SOT-583', 'HTSOP', 'DGN', 'TDSON',
        'TO-277', 'LFPAK', 'ESP32', 'USB_C', '0402')          # stays with JLCPCB: fine pitch or a hidden pad
XRAY_FP = ('TDSON', 'ESP32', 'TO-277')


def tht(fp):
    return any(k in fp for k in ('THT', 'PinHeader', 'PinSocket', 'Micro-Fit', 'MountingHole', 'Mini-Fit', 'XT60'))


def unit(v):
    if v in MAINROWS:
        return float(MAINROWS[v]['unit_usd'])
    if v in EXTRA_UNIT:
        return EXTRA_UNIT[v]
    if '0.1%' in v:
        return 0.0318                     # C862232-class 0.1 % 0603 (EST)
    if v.startswith('J_WS'):
        return 0.60                       # Micro-Fit 1x4 (EST)
    return 0.05                           # EST


def jlc_cost(v, need):
    """JLCPCB buy model from the costing note: small passives carry a 20 minimum / +10 attrition."""
    u = unit(v)
    buy = max(need + 10, 20) if u < 0.05 else need + (1 if u < 0.5 else 0)
    return buy * u


def lcsc_cost(parts):
    """ONE hand-built board's parts at LCSC, with spares (EST): passives 50-piece cut tape at ~1.3x JLCPCB's
    break; everything else need + 1 at 1.15x."""
    q = collections.Counter(p['value'] for p in parts)
    tot = 0.0
    for v, n in q.items():
        u = unit(v)
        tot += max(n + 5, 50) * max(u, 0.002) * 1.3 if u < 0.05 else (n + 1) * u * 1.15
    return tot


def jlc_main(parts, n=2, pcb=55.0, jlc_tht=True, hand=()):
    smt = [p for p in parts if not tht(p['fp']) and (p['value'], p['fp']) not in hand]
    th = [p for p in parts if tht(p['fp'])]
    xr = sum(1 for p in smt if any(k in p['fp'] for k in XRAY_FP)) * n
    fees = dict(setup=25.56, stencil=8.21, fixtures=16.42,
                loading=1.53 * len({(p['value'], p['fp']) for p in smt}),
                smt=sum(len(p['pins']) for p in smt) * n * 0.0016,
                tht=(sum(len(p['pins']) for p in th) * n * 0.0164 + 3.58) if jlc_tht and th else 0.0,
                xray=xr * (1.64 if xr <= 10 else 0.82 if xr <= 50 else 0.49), confirm=0.45, packing=0.52)
    q = collections.Counter(p['value'] for p in smt + (th if jlc_tht else []))
    parts_cost = sum(jlc_cost(v, c * n) for v, c in q.items())
    return dict(fees=sum(fees.values()), loading=fees['loading'], lines=len({(p['value'], p['fp']) for p in smt}),
                parts=parts_cost, pcb=pcb, total=sum(fees.values()) + parts_cost + pcb)


P = [p for p in d.PARTS if not p['dnp']]
H7_KEEP = {'R1532', 'R1534', 'R1536', 'R1538', 'R1540', 'R1542', 'R1547', 'R1558'}   # mode-A links stay fitted
PB_ONLY = {'U1603', 'C1604', 'C1605', 'U1604', 'C1617', 'C1618', 'U1605', 'C1619',
           'R1606', 'R1607', 'C1606', 'R1608', 'R1609', 'C1607', 'R1610', 'R1611', 'C1608', 'R1612', 'R1613', 'C1609',
           'R1614', 'R1615', 'C1610', 'R1616', 'R1617', 'C1611',
           'R1618', 'R1619', 'C1612', 'R1620', 'R1621', 'C1613', 'R1622', 'R1623', 'C1614', 'R1624', 'R1625', 'C1615',
           'R1630', 'R1631', 'Q1601', 'R1632', 'R1633', 'Q1602', 'R1634', 'R1635', 'Q1603', 'R1636', 'R1637', 'Q1604'}
CUTS = {'pump': lambda p: p['sheet'] == 'p10',
        'tracker': lambda p: p['sheet'] == 'p11',
        'tft': lambda p: p['sheet'] == 'p19',
        'h7': lambda p: p['sheet'] == 'p15' and p['ref'] not in H7_KEEP,
        'wheel': lambda p: p['sheet'] == 'p20',
        'pbonly': lambda p: p['ref'] in PB_ONLY,
        'brakes': lambda p: p['sheet'] == 'p9'}   # info only: kept fitted in every plan (V1.5 brake test)


def without(parts, names):
    return [p for p in parts if not any(CUTS[k](p) for k in names)]


def hand_lines(parts, below):
    c = collections.Counter((p['value'], p['fp']) for p in parts if not tht(p['fp']))
    return {k for k, q in c.items() if q < below and not any(t in k[1] for t in FINE)}


def main_plan(cuts, below):
    """JLCPCB places everything except the cut blocks, the through-hole parts and lines with < `below` per board."""
    parts = without(P, cuts)
    hs = hand_lines(parts, below) if below else set()
    r = jlc_main(parts, jlc_tht=not below, hand=hs)
    hand = [p for p in parts if (p['value'], p['fp']) in hs] + ([p for p in parts if tht(p['fp'])] if below else [])
    kit = lcsc_cost(hand) if hand else 0.0
    return dict(jlc=r, kit=kit, kit_ship=20.0 if hand else 0.0, hand_smt=sum(1 for p in parts if (p['value'], p['fp']) in hs),
                hand_tht=sum(1 for p in parts if tht(p['fp'])) if below else 0,
                total=r['total'] + kit + (20.0 if hand else 0.0), placed=len(parts))


# ------------------------------------------------------------------ the reported baseline (option B), from the CSV
def csv_sum(board, n, sec=None):
    return sum(float(r['cost_usd']) for r in rows if r['board'] == board and r['assembled_N'] == str(n)
               and (sec is None or r['section'] == sec))


MAIN_B = csv_sum('main', 2)                     # 641.99
PWR2, PWR3 = csv_sum('power', 2), csv_sum('power', 3)   # 363.49, 436.40
SHIP_B = 35.0
B = MAIN_B + PWR3 + SHIP_B                      # 1113.39

ELSE_PWR3, ELSE_PWR2, ELSE_GEN = 125.0, 85.0, 50.0     # EST: heatsinks + gap pads + terminal hardware; cables, fuses
MDDS30, MDDS60, DRV_SHIP, MDDS_FUSES = 79.00, 180.00, 10.0, 20.0   # RobotShop US 2026-12-23; shipping/fuses EST

ALLCUT = ['pump', 'tracker', 'tft', 'h7', 'pbonly']     # wheel speed and brakes stay fitted in every plan
CUT_NOPB = ['pump', 'tracker', 'tft', 'h7']
WS_SENS, WS_LO, WS_HI = 10.0, 7.0, 14.0   # EST: 4-5 DRV5023-class Hall switches ($0.40-0.49 each, LCSC C2863758 / DigiKey) + magnets
base = jlc_main(P)
lean_mdds = main_plan(ALLCUT, 3)
lean_own = main_plan(CUT_NOPB, 3)
cut_only = main_plan(ALLCUT, 0)

if __name__ == '__main__':
    print(f"B as reported {B:.1f}: main {MAIN_B:.2f} power3 {PWR3:.2f} ship {SHIP_B}")
    print(f"Draft12c main, everything at JLCPCB: {base['total']:.1f} ({base['lines']} SMT types, loading {base['loading']:.1f})")
    for k in CUTS:
        r = jlc_main(without(P, [k]))
        print(f"  cut {k:8}: {sum(1 for p in P if CUTS[k](p)):3} parts/board, {base['lines'] - r['lines']} types, "
              f"saves {base['total'] - r['total']:.1f}")
    for lab, mp in (('cuts only', cut_only), ('lean, MDDS path', lean_mdds), ('lean, own boards', lean_own)):
        print(f"main {lab}: JLC {mp['jlc']['total']:.1f} ({mp['jlc']['lines']} types, loading {mp['jlc']['loading']:.1f}, "
              f"parts {mp['jlc']['parts']:.1f}) + kit {mp['kit']:.1f} + kit ship {mp['kit_ship']:.0f} = {mp['total']:.1f}; "
              f"hand SMT {mp['hand_smt']}, THT {mp['hand_tht']}")

# ------------------------------------------------------------------ waterfall to the recommended plan
JLC_SHIP_LEAN = 25.0
steps = [
    ('start', 'As reported: JLCPCB, option B', B, 'FirstBuildCost-Data.csv'),
    ('add', 'Bought elsewhere, not in the $1,115 (EST)', ELSE_PWR3 + ELSE_GEN, 'checker EST $100-250'),
    ('add', 'Hall wheel sensors and magnets (EST)', WS_SENS, 'DRV5023-class x4-5 + magnets'),
    ('cut', 'Spare power board off: assemble 2, not 3', -(PWR3 - PWR2) - (ELSE_PWR3 - ELSE_PWR2), 'CSV N=2 vs N=3; 2 heatsink sets'),
    ('cut', '2 Cytron MDDS30s instead of our 2 power boards', -PWR2 - ELSE_PWR2 + 2 * MDDS30 + DRV_SHIP + MDDS_FUSES
     - (SHIP_B - JLC_SHIP_LEAN), 'RobotShop $79 each; lighter JLCPCB parcel'),
    ('cut', 'Main board: leave out 5 non-safety blocks', cut_only['total'] - MAIN_B, 'Draft12c model'),
    ('cut', 'Main board: hand-solder through-hole + rare parts', lean_mdds['total'] - cut_only['total'], 'LCSC kit EST'),
]
REC = sum(s[2] for s in steps)
if __name__ == '__main__':
    run = 0
    for k, lab, v, src in steps:
        run += v
        print(f"{k:5} {lab:52} {v:+8.1f} -> {run:8.1f}")

# ------------------------------------------------------------------ the options, one robot set, all-in before tax
opts = [
    ('B', 'As reported + bought elsewhere + sensors', B + ELSE_PWR3 + ELSE_GEN + WS_SENS, 1010 + 100 + WS_LO, 1275 + 250 + WS_HI),
    ('P1', 'Lean main + our 2 power boards', lean_own['total'] + PWR2 + ELSE_PWR2 + ELSE_GEN + SHIP_B + WS_SENS, None, None),
    ('P2', 'Lean main + 2 MDDS60s (pick if A5 must stand)', lean_mdds['total'] + 2 * MDDS60 + DRV_SHIP + MDDS_FUSES + ELSE_GEN + JLC_SHIP_LEAN + WS_SENS, None, None),
    ('P3', 'Lean main + 2 MDDS30s (pick if A5 can bend)', REC, None, None),
]
# ranges (EST): main PCB 40-75; JLCPCB parts +-20 %; LCSC kit +-30 %; kit shipping 10-30; JLCPCB shipping 20-60;
# driver shipping 0-20; bought elsewhere: general 35-75, power (2 boards) 55-140; power PCBA (2) 326-416 (costing note).
def rng(mp, extra_lo, extra_hi):
    j = mp['jlc']
    lo = j['total'] - 15 - 0.2 * j['parts'] + 0.7 * mp['kit'] + 10 + extra_lo
    hi = j['total'] + 20 + 0.2 * j['parts'] + 1.3 * mp['kit'] + 30 + extra_hi
    return lo, hi
lo1, hi1 = rng(lean_own, 326 + 55 + 35 + 20 + WS_LO, 416 + 140 + 75 + 60 + WS_HI)
lo2, hi2 = rng(lean_mdds, 2 * MDDS60 + 0 + 10 + 35 + 20 + WS_LO, 2 * MDDS60 + 20 + 30 + 75 + 60 + WS_HI)
lo3, hi3 = rng(lean_mdds, 2 * MDDS30 + 0 + 10 + 35 + 20 + WS_LO, 2 * MDDS30 + 20 + 30 + 75 + 60 + WS_HI)
opts[1] = opts[1][:3] + (lo1, hi1)
opts[2] = opts[2][:3] + (lo2, hi2)
opts[3] = opts[3][:3] + (lo3, hi3)
# P4 (not recommended): we hand-build the whole lean main board from bare boards + a stencil (EST: bare PCB x5 $45,
# stencil $10, LCSC kit + $20 shipping, hot plate and paste $60), with MDDS30s.
DIY_KIT = lcsc_cost(without(P, ALLCUT))
P4 = 45 + 10 + DIY_KIT + 20 + 60 + 2 * MDDS30 + DRV_SHIP + MDDS_FUSES + ELSE_GEN + 20 + WS_SENS
opts.append(('P4', 'Hand-build the whole main board + 2 MDDS30s', P4, P4 - 110, P4 + 150))
if __name__ == '__main__':
    print(f"DIY kit {DIY_KIT:.1f}, {len(without(P, ALLCUT))} parts")
    for o in opts:
        print(f"{o[0]:3} {o[1]:40} {o[2]:7.1f}  ({o[3]:.0f}-{o[4]:.0f})")

# ------------------------------------------------------------------ CSV
if __name__ == '__main__':
    with open(f'{OUT}/2026-12-23-CostDown-Data.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['section', 'item', 'usd', 'low', 'high', 'basis', 'estimate'])
        run = 0
        for k, lab, v, src in steps:
            run += v
            w.writerow(['waterfall_' + k, lab, f'{v:.2f}', '', '', f'running total {run:.2f}; {src}', 'no' if k == 'start' else 'yes'])
        for o in opts:
            w.writerow(['option', f'{o[0]}: {o[1]}', f'{o[2]:.2f}', f'{o[3]:.0f}', f'{o[4]:.0f}',
                        'one robot set, all-in incl. bought-elsewhere EST, before tax/duty', 'yes'])
        drivers = [('main', 'loading, 160 types x $1.53', 244.80), ('main', 'setup + stencil + fixtures', 50.19),
                   ('main', 'joints, through-hole, X-ray, confirm, packing', 29.78), ('main', 'bare PCB x5 (EST)', 55.0),
                   ('main', 'parts for 2 boards', 262.22), ('power', 'loading, 32 types x $1.53', 48.96),
                   ('power', 'setup + stencil + fixtures', 50.19), ('power', 'X-ray, 42 parts x $0.82', 34.44),
                   ('power', 'joints, through-hole, confirm, packing', 9.14), ('power', 'bare PCB x5, 4L 2 oz VIP (EST)', 98.0),
                   ('power', 'parts for 3 boards', 195.67), ('both', 'shipping (EST)', 35.0)]
        for b, lab, v in drivers:
            w.writerow(['driver_B', f'{b}: {lab}', f'{v:.2f}', '', '', 'FirstBuildCost-Data.csv', 'EST' in lab])
        for k in CUTS:
            r = jlc_main(without(P, [k]))
            w.writerow(['main_cut', k, f'{base["total"] - r["total"]:.2f}', '', '',
                        f'{sum(1 for p in P if CUTS[k](p))} parts/board, {base["lines"] - r["lines"]} part types; Draft12c model'
                        + ('' if k in ALLCUT else '; KEPT FITTED in every plan (saving shown for information only)'),
                        'yes'])
        for lab, mp in (('cuts only', cut_only), ('lean, MDDS path', lean_mdds), ('lean, own power boards', lean_own)):
            w.writerow(['main_plan', lab, f'{mp["total"]:.2f}', '', '',
                        f'JLCPCB {mp["jlc"]["total"]:.2f} ({mp["jlc"]["lines"]} types, loading {mp["jlc"]["loading"]:.2f}, '
                        f'parts {mp["jlc"]["parts"]:.2f}, PCB 55 EST); LCSC kit {mp["kit"]:.2f} + ship {mp["kit_ship"]:.0f} EST; '
                        f'hand SMT {mp["hand_smt"]}, THT {mp["hand_tht"]}', 'yes'])
        w.writerow(['main_plan', 'Draft12c, everything at JLCPCB', f'{base["total"]:.2f}', '', '',
                    f'{base["lines"]} SMT types (report: 160 on an earlier draft)', 'yes'])

# ------------------------------------------------------------------ chart (static SVG, waterfall)
if __name__ == '__main__':
    INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
    C_TOT, C_ADD, C_CUT = '#257de0', '#f47230', '#00b894'
    W, H = 860, 78 + (len(steps) + 1) * 40 + 62
    x0, x1, vmax = 330, 800, 1400
    X = lambda v: x0 + v / vmax * (x1 - x0)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica,Arial,sans-serif" font-size="13">',
         '<rect width="100%" height="100%" fill="#ffffff"/>',
         f'<text x="20" y="28" font-size="17" font-weight="bold" fill="{INK}">From $1,115 to about ${5 * round(REC / 5):,}: one robot set</text>',
         f'<text x="20" y="48" fill="{INK2}">US$, before tax and import duty. Central values; most are EST. Ranges in the table.</text>']
    top, rowh = 78, 40
    bars = steps + [('total', 'Recommended plan (P3)', REC, '')]
    nrows = len(bars)
    for v in range(0, vmax + 1, 200):
        o.append(f'<line x1="{X(v):.0f}" y1="{top - 6}" x2="{X(v):.0f}" y2="{top + nrows * rowh}" stroke="{GRID}"/>')
        o.append(f'<text x="{X(v):.0f}" y="{top + nrows * rowh + 16}" text-anchor="middle" fill="{INK2}" font-size="12">${v:,}</text>')
    o.append(f'<line x1="{X(300):.0f}" y1="{top - 10}" x2="{X(300):.0f}" y2="{top + nrows * rowh}" stroke="{INK}" stroke-dasharray="4 3"/>')
    o.append(f'<text x="{X(300) + 4:.0f}" y="{top - 12}" fill="{INK}" font-size="12">$300 target</text>')
    run = 0
    for i, (k, lab, v, src) in enumerate(bars):
        y = top + i * rowh
        if k in ('start', 'total'):
            a, b, col = 0, v, C_TOT
            run = v
            txt = f'${5 * round(v / 5):,}'
        else:
            a, b = (run, run + v) if v >= 0 else (run + v, run)
            col = C_ADD if v > 0 else C_CUT
            run += v
            txt = f'{"+" if v > 0 else "−"}${abs(5 * round(v / 5)):,}'
        bold = ' font-weight="bold"' if k in ('start', 'total') else ''
        o.append(f'<text x="20" y="{y + 20}" fill="{INK}"{bold}>{lab}</text>')
        o.append(f'<rect x="{X(a):.1f}" y="{y + 6}" width="{max(X(b) - X(a), 2):.1f}" height="22" rx="3" fill="{col}"/>')
        o.append(f'<text x="{X(b) + 6:.0f}" y="{y + 22}" fill="{INK}"{bold}>{txt}</text>')
    ly = H - 22
    for n, c, lx in (('Total', C_TOT, 20), ('Added (not in the $1,115)', C_ADD, 110), ('Saving', C_CUT, 320)):
        o.append(f'<rect x="{lx}" y="{ly - 11}" width="12" height="12" rx="2" fill="{c}"/>'
                 f'<text x="{lx + 17}" y="{ly}" font-size="12" fill="{INK}">{n}</text>')
    o.append('</svg>')
    open(f'{OUT}/2026-12-23-CostDown-Chart.svg', 'w').write('\n'.join(o))
