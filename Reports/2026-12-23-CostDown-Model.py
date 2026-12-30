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

# ------------------------------------------------------------------ revision 3: what the first robot needs (MDDS30 mode)
H7_KEEP = {'R1532', 'R1534', 'R1536', 'R1538', 'R1540', 'R1542', 'R1547', 'R1558'}   # the 8 mode-A links stay fitted
PUMP_KEEP = {'R1004', 'D1004', 'D1001', 'C1001', 'C1002'}      # GATE_12V, the brakes' gate supply (checker F1)
LEGS_KEEP = {'R1607', 'R1609', 'R1611', 'R1613', 'R1615', 'R1617'}   # divider bottom legs: U1602 CH0-5 read 0 V (nit 1)
PB_ONLY = {'U1603', 'C1604', 'C1605', 'U1604', 'C1617', 'C1618', 'U1605', 'C1619',
           'R1606', 'C1606', 'R1608', 'C1607', 'R1610', 'C1608', 'R1612', 'C1609', 'R1614', 'C1610', 'R1616', 'C1611',
           'R1618', 'R1619', 'C1612', 'R1620', 'R1621', 'C1613', 'R1622', 'R1623', 'C1614', 'R1624', 'R1625', 'C1615',
           'R1630', 'R1631', 'Q1601', 'R1632', 'R1633', 'Q1602', 'R1634', 'R1635', 'Q1603', 'R1636', 'R1637', 'Q1604'}
BUSLOW = {'U1606', 'C1620', 'R1638'}                           # drives only the VREF clamps
USB_KEEP = {'R308', 'R310'}                                    # USB_3V3 pull-down, U0RXD pull-up (DNP check rev 3)
OLED = {'U502', 'C502', 'U503', 'C503', 'R508', 'R509', 'J502'}
PORTGATES = {'U1801', 'U1802', 'U1803', 'U1804', 'U1805', 'U1806', 'C1802', 'C1803', 'C1804', 'C1809', 'C1810', 'C1811',
             'R1806', 'R1807', 'R1808', 'R1809', 'R1810', 'R1811', 'R1816', 'R1817', 'R1818', 'R1819', 'R1820', 'R1821'}
CUTS = {  # checked by the main checker ("Cost-down DNP check"), with its fixes applied:
        'pump': lambda p: p['sheet'] == 'p10' and p['ref'] not in PUMP_KEEP,
        'tracker': lambda p: p['sheet'] == 'p11',
        'tft': lambda p: p['sheet'] == 'p19',
        'h7': lambda p: p['sheet'] == 'p15' and p['ref'] not in H7_KEEP,
        'pbonly': lambda p: p['ref'] in PB_ONLY,
        # new in revision 3, checked in the checker's "Cost-down DNP check (rev 3)":
        'buslow': lambda p: p['ref'] in BUSLOW,
        'oled': lambda p: p['ref'] in OLED,
        'usb': lambda p: p['sheet'] == 'p3' and p['ref'] not in USB_KEEP,
        'portgates': lambda p: p['ref'] in PORTGATES,
        # information only: kept fitted in every plan
        'wheel': lambda p: p['sheet'] == 'p20',
        'brakes': lambda p: p['sheet'] == 'p9'}
CHECKED = ['pump', 'tracker', 'tft', 'h7', 'pbonly']
NEW = ['buslow', 'oled', 'usb', 'portgates']
MIN = CHECKED + NEW
INFO_ONLY = ['wheel', 'brakes']


def without(parts, names):
    return [p for p in parts if not any(CUTS[k](p) for k in names)]


def hand_lines(parts, below):
    c = collections.Counter((p['value'], p['fp']) for p in parts if not tht(p['fp']))
    return {k for k, q in c.items() if q < below and not any(t in k[1] for t in FINE)}


def main_plan(cuts, below):
    """JLCPCB assembles 2 and places everything except: the cut blocks, the through-hole parts and (below > 0) the
    part types used fewer than `below` times per board, which we hand-solder on the robot's board."""
    parts = without(P, cuts)
    hs = hand_lines(parts, below) if below else set()
    r = jlc_main(parts, jlc_tht=not below, hand=hs)
    hand = [p for p in parts if (p['value'], p['fp']) in hs] + ([p for p in parts if tht(p['fp'])] if below else [])
    kit = lcsc_cost(hand) if hand else 0.0
    return dict(jlc=r, kit=kit, kit_ship=20.0 if hand else 0.0,
                hand_smt=sum(1 for p in parts if (p['value'], p['fp']) in hs),
                hand_tht=sum(1 for p in parts if tht(p['fp'])) if below else 0,
                total=r['total'] + kit + (20.0 if hand else 0.0), placed=len(parts))


def csv_sum(board, n):
    return sum(float(r['cost_usd']) for r in rows if r['board'] == board and r['assembled_N'] == str(n))


MAIN_B = csv_sum('main', 2)                     # 641.99
PWR2, PWR3 = csv_sum('power', 2), csv_sum('power', 3)   # 363.49, 436.40
SHIP_B = 35.0
B = MAIN_B + PWR3 + SHIP_B                      # 1113.39
ELSE_PWR3, ELSE_PWR2, ELSE_GEN = 125.0, 85.0, 50.0     # checker's bought-elsewhere EST, split (power items / general)
MDDS30, MDDS60 = 79.00, 180.00                  # RobotShop US, 2026-12-23 (optional spare / footnote only)

# EST extras for ONE working main board (central, low, high)
X = {'harness': (45, 30, 60, "Micro-Fit housings + crimps for the board's cables, wire, XT60 plug, blade fuses, thermal fuse, M3 hardware"),
     'mdds_feed': (20, 15, 30, "2 inline fuse holders + fuses, each MDDS30 fed from the contactor's load-side bus (checker F2)"),
     'adapters': (8, 5, 12, "2 adapter cables: Micro-Fit 2x12 housing + crimps, pin 22 + GND only, BOARD_PRESENT_N open"),
     'hall': (21, 15, 28, "6 DRV5023-class Hall switches x $0.40-0.49 = $3; 70 magnets 6x3 mm N35 x ~$0.20-0.25 = $14-18; wire $3"),
     'dongle': (8, 5, 10, "USB-UART dongle for programming (replaces USB-C/CH340), if the Owner has none"),
     'estop': (30, 15, 60, "PLACEHOLDER until designed: e-stop MCU + passives, re-arm FET(s), bumper connector + protection; "
                           "a red momentary e-stop button if the current one latches")}
XTRA = sum(v[0] for v in X.values())
XLO = sum(v[1] for v in X.values())
XHI = sum(v[2] for v in X.values())

PCB_BARE, STENCIL, LCSC_SHIP, JLC_SHIP_BARE, JLC_SHIP = 45.0, 10.0, 20.0, 15.0, 25.0   # all EST
TOOLS = (100, 250)                              # EST, from nothing: hot plate > 200x160 mm (or reflow oven), paste, flux,
                                                # tweezers, magnifier, Micro-Fit crimp tool, fine iron or hot air

base = jlc_main(P)
min_all_jlc = main_plan(MIN, 0)                 # JLCPCB assembles 2 of the minimal list, everything placed
m1 = main_plan(MIN, 3)                          # JLCPCB places fine-pitch + common types; we hand-finish 1
m2 = main_plan(MIN, 99)                         # JLCPCB places only the fine-pitch/hidden-pad types
min_parts = without(P, MIN)
KIT_FULL = lcsc_cost(min_parts)                 # one board from an LCSC kit
M3_MAIN = PCB_BARE + STENCIL + KIT_FULL + LCSC_SHIP
full_m1 = main_plan([], 3)                      # every block fitted, same hand-finish rule

# The Owner's rule (2026-12-23): JLCPCB assembles every SMD part; the Owner hand-solders only big through-hole parts.
ma_jlc = min_all_jlc['jlc']                         # JLCPCB assembles 2: every part, through-hole included
mb_jlc = jlc_main(min_parts, jlc_tht=False)     # JLCPCB assembles 2: every SMD part; the Owner fits the through-hole
THT_KIT = lcsc_cost([p for p in min_parts if tht(p['fp'])] * 2)   # both boards (checker, rev 3b)
full_all = jlc_main(P)                          # every block fitted, all at JLCPCB

opt = {
    'MA': ma_jlc['total'] + JLC_SHIP + XTRA,
    'MB': mb_jlc['total'] + THT_KIT + LCSC_SHIP + JLC_SHIP + XTRA,
    'M3': M3_MAIN + JLC_SHIP_BARE + XTRA,       # ruled out by the Owner (SMD by hand)
    'M2': m2['total'] + JLC_SHIP + XTRA,        # ruled out by the Owner
    'M1': m1['total'] + JLC_SHIP + XTRA,        # ruled out by the Owner (82 SMD parts by hand)
}


def rng_jlc(mp, ship_lo=20, ship_hi=60):
    j = mp['jlc']
    lo = j['total'] - 15 - 0.2 * j['parts'] + 0.7 * mp['kit'] + (10 if mp['kit'] else 0) + ship_lo + XLO
    hi = j['total'] + 20 + 0.2 * j['parts'] + 1.3 * mp['kit'] + (30 if mp['kit'] else 0) + ship_hi + XHI
    return lo, hi


RNG = {'MA': rng_jlc(dict(jlc=ma_jlc, kit=0.0)), 'MB': rng_jlc(dict(jlc=mb_jlc, kit=THT_KIT)),
       'M3': (35 + 7 + 0.7 * KIT_FULL + 10 + 10 + XLO, 60 + 20 + 1.3 * KIT_FULL + 30 + 30 + XHI),
       'M2': rng_jlc(m2), 'M1': rng_jlc(m1)}

# ladder, from the cheapest option with every SMD part assembled at JLCPCB
ladder = [
    ('Lean main board, JLCPCB assembles 2 (every part); reuse the 2 MDDS30s', opt['MA'], RNG['MA']),
    ('Every main-board block fitted (pump, tracker, H7, OLED/TFT, USB-C, power-board inputs)',
     full_all['total'] - ma_jlc['total'] - X['dongle'][0], None),
    ('Our own 2 power boards (A5 met, per-wheel current cap); the MDDS30s become spares',
     PWR2 + ELSE_PWR2 + 10.0, None),
]

steps = [
    ('start', 'As reported: JLCPCB, option B', B, 'FirstBuildCost-Data.csv'),
    ('add', 'Bought elsewhere, not in the $1,115 (EST)', ELSE_PWR3 + ELSE_GEN, 'first report / checker EST $100-250'),
    ('cut', "Reuse the Owner's 2 MDDS30s: no power boards", -PWR3 - ELSE_PWR3 + X['mdds_feed'][0] + X['adapters'][0],
     'power PCBA x3 and heatsinks out; MDDS30 fuses and adapter cables in'),
    ('cut', 'Main board: only what the first robot needs', min_all_jlc['total'] - MAIN_B, 'Draft12c model, 9 blocks left off'),
    ('cut', 'Shipping and harness for one robot', (JLC_SHIP - SHIP_B) + (X['harness'][0] - ELSE_GEN) + X['dongle'][0],
     'one JLCPCB parcel; main-board harness; USB dongle'),
    ('add', 'Hall wheel sensors and magnets (EST)', X['hall'][0], X['hall'][3]),
    ('add', 'E-stop MCU and bumpers (EST placeholder)', X['estop'][0], X['estop'][3]),
]
REC = sum(s[2] for s in steps)
assert abs(REC - opt['MA']) < 0.01, (REC, opt['MA'])

# ------------------------------------------------------------------ deep-dive pre-read scenarios (2026-12-25), all assembled
# Option 0: bare-minimum main board (NOT DESIGNED; EST). From the lean list, also leave off these blocks:
BARE_BLOCKS = {
    'brakes (sheets 9, 10)': lambda p: p['sheet'] in ('p9', 'p10'),
    'charge-inhibit interlock (sheet 8)': lambda p: p['sheet'] == 'p8',
    'ADC U1602 + its caps, CHG3 divider and bottom legs': lambda p: p['ref'] in {
        'U1602', 'C1602', 'C1603', 'C1616', 'R1626', 'R1627', 'R1607', 'R1609', 'R1611', 'R1613', 'R1615', 'R1617'},
    'expander U504 + C504': lambda p: p['ref'] in {'U504', 'C504'},
}
bare_parts = [p for p in min_parts if not any(f(p) for f in BARE_BLOCKS.values())]
bare_jlc = jlc_main(bare_parts)
BARE_CUT = {k: (ma_jlc['total'] - jlc_main([p for p in min_parts if not f(p)])['total'],
                ma_jlc['lines'] - jlc_main([p for p in min_parts if not f(p)])['lines'],
                sum(1 for p in min_parts if f(p))) for k, f in BARE_BLOCKS.items()}
opt['O0'] = bare_jlc['total'] + JLC_SHIP + XTRA
RNG['O0'] = rng_jlc(dict(jlc=bare_jlc, kit=0.0))
opt['O3'] = opt['MA'] + 2 * MDDS60 + 10.0                       # lean board + 2 MDDS60s + RobotShop shipping (EST)
pb_ready = jlc_main(without(P, [c for c in MIN if c not in ('pbonly', 'portgates', 'buslow')]))
opt['O4'] = pb_ready['total'] + JLC_SHIP + XTRA + PWR2 + ELSE_PWR2 + 10.0
# The small safety-only board, carried over from today's circuits (NOT DESIGNED; EST): power input (p1), watchdog (p6),
# K1/contactor/start/precharge/bleed (p7), MDDS30 link (p12), driver enable/trip latch/BUS_GOOD/interlock (p17) and
# the drive-port connectors (p18), on a small 2-layer PCB (EST $15 for 5), with an ESP32 dev board plugged on.
DEVBOARD = 6.0                                                   # EST per ESP32 dev board
FIXED_NO_DONGLE = XTRA - X['dongle'][0] + JLC_SHIP               # harness, feeds, adapters, Hall, e-stop, shipping
SMALL_CORE = ['p1', 'p6', 'p7', 'p12', 'p17', 'p18']
small_core = jlc_main([p for p in min_parts if p['sheet'] in SMALL_CORE], pcb=15.0)
small_full = jlc_main([p for p in min_parts if p['sheet'] in SMALL_CORE + ['p8', 'p20']], pcb=15.0)
opt['S0'] = small_core['total'] + 2 * DEVBOARD + FIXED_NO_DONGLE
opt['S1'] = small_full['total'] + 2 * DEVBOARD + FIXED_NO_DONGLE
SMALL_TARGET = (140.0, 190.0)    # board pair needed for a $300-350 set: ~$50 setup, 30-40 types, ~$40 parts, 2L PCB, dev boards

if __name__ == '__main__':
    print(f"B {B:.2f}; Draft12c main all at JLCPCB {base['total']:.1f} ({base['lines']} types)")
    for k in CUTS:
        r = jlc_main(without(P, [k]))
        print(f"  cut {k:9}: {sum(1 for p in P if CUTS[k](p)):3} parts/board, {base['lines'] - r['lines']} types, saves {base['total'] - r['total']:.1f}")
    smt = [p for p in min_parts if not tht(p['fp'])]
    print(f"minimal list: {len(min_parts)} parts/board ({len(smt)} SMT, {len(min_parts) - len(smt)} THT), "
          f"{len({(p['value'], p['fp']) for p in smt})} SMT types, {sum(len(p['pins']) for p in smt)} SMT pads")
    print(f"  all at JLCPCB: {min_all_jlc['total']:.1f}")
    for lab, mp in (('M1', m1), ('M2', m2)):
        print(f"  {lab}: JLC {mp['jlc']['total']:.1f} ({mp['jlc']['lines']} types, parts {mp['jlc']['parts']:.1f}) + kit {mp['kit']:.1f}"
              f" + 20 = {mp['total']:.1f}; hand {mp['hand_smt']} SMT + {mp['hand_tht']} THT")
    print(f"  M3 main: PCB {PCB_BARE} + stencil {STENCIL} + kit {KIT_FULL:.1f} + LCSC ship {LCSC_SHIP} = {M3_MAIN:.1f}")
    print(f"  extras {XTRA} ({XLO}-{XHI}); full-feature all at JLCPCB {full_all['total']:.1f}; MB: JLC {mb_jlc['total']:.1f} + THT kit {THT_KIT:.1f}")
    print(f"O0 {opt['O0']:.2f} {RNG['O0']} types {bare_jlc['lines']} loading {bare_jlc['loading']:.2f}; cuts {BARE_CUT}")
    print(f"O3 {opt['O3']:.2f}; O4 {opt['O4']:.2f}; S0 {opt['S0']:.2f} (pair {small_core['total']:.2f}, {small_core['lines']} types); "
          f"S1 {opt['S1']:.2f} (pair {small_full['total']:.2f}, {small_full['lines']} types); fixed {FIXED_NO_DONGLE}")
    for k in ('MA', 'MB', 'M1', 'M2', 'M3'):
        print(f"OPTION {k}: {opt[k]:.1f} ({RNG[k][0]:.0f}-{RNG[k][1]:.0f})")
    run = 0
    for lab, v, r in ladder:
        run += v
        print(f"LADDER {v:+8.1f} -> {run:8.1f}  {lab}")
    run = 0
    for k, lab, v, src in steps:
        run += v
        print(f"STEP {k:5} {lab:48} {v:+8.1f} -> {run:8.1f}")

# ------------------------------------------------------------------ CSV
if __name__ == '__main__':
    with open(f'{OUT}/2026-12-23-CostDown-Data.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['section', 'item', 'usd', 'low', 'high', 'basis', 'estimate'])
        run = 0
        for k, lab, v, src in steps:
            run += v
            w.writerow(['waterfall_' + k, lab, f'{v:.2f}', '', '', f'running total {run:.2f}; {src}', 'no' if k == 'start' else 'yes'])
        run = 0
        for lab, v, r in ladder:
            run += v
            w.writerow(['ladder', lab, f'{v:.2f}', f'{r[0]:.0f}' if r else '', f'{r[1]:.0f}' if r else '',
                        f'running total {run:.2f}', 'yes'])
        names = {'MA': 'JLCPCB assembles 2 lean boards, every part (headline)',
                 'MB': 'JLCPCB assembles every SMD part on 2; the Owner fits the through-hole on both',
                 'M1': 'RULED OUT by the Owner: JLCPCB assembles 2, we hand-solder 82 SMD + through-hole on 1',
                 'M2': 'RULED OUT by the Owner: JLCPCB places fine-pitch only; the rest by hand',
                 'M3': 'RULED OUT by the Owner: hand-build 1 from an LCSC kit (5 bare boards + stencil)'}
        for k in ('MA', 'MB', 'M1', 'M2', 'M3'):
            w.writerow(['main_option', f'{k}: {names[k]}', f'{opt[k]:.2f}', f'{RNG[k][0]:.0f}', f'{RNG[k][1]:.0f}',
                        'one working main board, all-in (harness, MDDS30 feed, adapters, Hall sensors, dongle, e-stop placeholder); '
                        'MDDS30s, motors, battery, contactor reused; tools and pre-order risk excluded', 'yes'])
        for k, v in X.items():
            w.writerow(['extra', k, f'{v[0]:.2f}', v[1], v[2], v[3], 'yes'])
        w.writerow(['tools', 'hand-build tools if not owned (ruled-out options only)', '', TOOLS[0], TOOLS[1], 'hot plate larger than the board (or reflow oven), paste, flux, tweezers, magnifier, Micro-Fit crimp tool, fine iron or hot air', 'yes'])
        w.writerow(['scrap', 'a second hand-build attempt (ruled-out M3 only)', f'{KIT_FULL:.2f}', '', '', 'another LCSC kit; spare bare boards and stencil cover the rest', 'yes'])
        w.writerow(['optional', 'spare MDDS30', f'{MDDS30:.2f}', '', '', 'RobotShop US, on backorder 2026-12-23', 'no'])
        w.writerow(['preread_option', '0: bare-minimum main board x2, MDDS30s reused (NOT DESIGNED; EST)', f"{opt['O0']:.2f}",
                    f"{RNG['O0'][0]:.0f}", f"{RNG['O0'][1]:.0f}",
                    f"{len(bare_parts)} parts, {bare_jlc['lines']} SMT types, loading {bare_jlc['loading']:.2f}; JLCPCB {bare_jlc['total']:.2f} + shipping + extras; 4-layer", 'yes'])
        for k, (sv, ty, n) in BARE_CUT.items():
            w.writerow(['bare_cut', k, f'{sv:.2f}', '', '', f'{n} parts/board, {ty} types, vs the lean board at JLCPCB', 'yes'])
        w.writerow(['preread_option', '3: lean main board x2 + 2 new MDDS60s', f"{opt['O3']:.2f}", '', '',
                    'option MA + 2 x $180 (RobotShop US) + $10 shipping (EST); MDDS60 commands TO VERIFY', 'yes'])
        w.writerow(['preread_option', '4: power-board-ready main x2 + our 2 power boards', f"{opt['O4']:.2f}", '', '',
                    f"main {pb_ready['total']:.2f} ({pb_ready['lines']} types) + shipping + extras + power PCBA x2 + $85 hardware + $10", 'yes'])
        w.writerow(['preread_option', 'small safety board x2 from today\'s circuits (NOT DESIGNED; EST)', f"{opt['S0']:.2f}", '', '',
                    f"sheets {'/'.join(SMALL_CORE)}; {small_core['lines']} types; JLCPCB {small_core['total']:.2f} (2L PCB $15 EST) + 2 dev boards + fixed", 'yes'])
        w.writerow(['preread_option', 'small safety board x2 + charger lock-out + 4 wheel inputs (NOT DESIGNED; EST)', f"{opt['S1']:.2f}", '', '',
                    f"adds sheets p8/p20; {small_full['lines']} types; JLCPCB {small_full['total']:.2f} + 2 dev boards + fixed", 'yes'])
        w.writerow(['optional', '2 MDDS60s (if A5 must stand)', f'{2 * MDDS60:.2f}', '', '', 'RobotShop US $180 each', 'no'])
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
            tag = ('checked (with fixes)' if k in CHECKED else 'checked (DNP check rev 3)' if k in NEW
                   else 'KEPT FITTED in every plan (information only)')
            w.writerow(['main_cut', k, f'{base["total"] - r["total"]:.2f}', '', '',
                        f'{sum(1 for p in P if CUTS[k](p))} parts/board, {base["lines"] - r["lines"]} types, at JLCPCB; {tag}', 'yes'])

# ------------------------------------------------------------------ chart (static SVG, waterfall)
if __name__ == '__main__':
    INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
    C_TOT, C_ADD, C_CUT = '#257de0', '#f47230', '#00b894'
    bars = steps + [('total', 'Cheapest with every SMD part at JLCPCB', REC, '')]
    nrows = len(bars)
    top, rowh = 78, 38
    W, H = 880, top + nrows * rowh + 62
    x0, x1, vmax = 350, 820, 1400
    Xp = lambda v: x0 + v / vmax * (x1 - x0)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica,Arial,sans-serif" font-size="13">',
         '<rect width="100%" height="100%" fill="#ffffff"/>',
         f'<text x="20" y="28" font-size="17" font-weight="bold" fill="{INK}">From $1,115 to about ${5 * round(REC / 5):,}: one working robot set</text>',
         f'<text x="20" y="48" fill="{INK2}">US$, before tax and duty. Reuses the Owner\'s MDDS30s. Central values, rounded to $5; most are EST. </text>']
    for v in range(0, vmax + 1, 200):
        o.append(f'<line x1="{Xp(v):.0f}" y1="{top - 6}" x2="{Xp(v):.0f}" y2="{top + nrows * rowh}" stroke="{GRID}"/>')
        o.append(f'<text x="{Xp(v):.0f}" y="{top + nrows * rowh + 16}" text-anchor="middle" fill="{INK2}" font-size="12">${v:,}</text>')
    o.append(f'<line x1="{Xp(300):.0f}" y1="{top - 10}" x2="{Xp(300):.0f}" y2="{top + nrows * rowh}" stroke="{INK}" stroke-dasharray="4 3"/>')
    o.append(f'<text x="{Xp(300) + 4:.0f}" y="{top - 12}" fill="{INK}" font-size="12">$300 target</text>')
    run = 0
    for i, (k, lab, v, src) in enumerate(bars):
        y = top + i * rowh
        if k in ('start', 'total'):
            a, b, col, run = 0, v, C_TOT, v
            txt = f'${5 * round(v / 5):,}'
        else:
            a, b = (run, run + v) if v >= 0 else (run + v, run)
            col = C_ADD if v > 0 else C_CUT
            dv = 5 * round((run + v) / 5) - 5 * round(run / 5)     # labels add up to the rounded total
            run += v
            txt = f'{"+" if dv > 0 else "−"}${abs(dv):,}'
        bold = ' font-weight="bold"' if k in ('start', 'total') else ''
        o.append(f'<text x="20" y="{y + 20}" fill="{INK}"{bold}>{lab}</text>')
        o.append(f'<rect x="{Xp(a):.1f}" y="{y + 6}" width="{max(Xp(b) - Xp(a), 2):.1f}" height="22" rx="3" fill="{col}"/>')
        o.append(f'<text x="{Xp(b) + 6:.0f}" y="{y + 22}" fill="{INK}"{bold}>{txt}</text>')
    ly = H - 22
    for n, c, lx in (('Total', C_TOT, 20), ('Added', C_ADD, 110), ('Saving', C_CUT, 200)):
        o.append(f'<rect x="{lx}" y="{ly - 11}" width="12" height="12" rx="2" fill="{c}"/>'
                 f'<text x="{lx + 17}" y="{ly}" font-size="12" fill="{INK}">{n}</text>')
    o.append('</svg>')
    open(f'{OUT}/2026-12-23-CostDown-Chart.svg', 'w').write('\n'.join(o))
