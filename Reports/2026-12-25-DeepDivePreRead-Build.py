#!/usr/bin/env python3
"""Deep-dive pre-read (2026-12-26): cost chart + PDF render. ElectricalTeam cost engineer, 2026-12-25.

Usage (from Reports/):
  python3 -I 2026-12-25-DeepDivePreRead-Build.py <design.py dir> <scratch dir> [--pdf]
    <design.py dir>: holds a copy of Hardware/V1/Scripts/design.py from MainBoardRouting (Draft12c), as for
                     2026-12-23-CostDown-Model.py.
    <scratch dir>:   where the throw-away HTML goes (outside the repo).
Writes 2026-12-25-DeepDivePreRead-Chart.svg here; with --pdf, also 2026-12-25-DeepDivePreRead.pdf (python markdown
with tables, then headless Chrome, the same way as the CostDown PDF). Prints the bucket table it charted.

Numbers come from the CostDown model (same JLCPCB fees and part prices) and the checked FirstBuildCost CSV.
Run heavy steps under nice -n 20.
"""
import sys, os, csv, re, subprocess, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
DES, SCRATCH = sys.argv[1], sys.argv[2]
MAKE_PDF = '--pdf' in sys.argv[3:]
DATA = os.path.join(HERE, '2026-12-23-FirstBuildCost-Data.csv')

sys.argv = [sys.argv[0], DES, DATA, SCRATCH]          # the model reads these; it writes nothing when imported
spec = importlib.util.spec_from_file_location('costdown', os.path.join(HERE, '2026-12-23-CostDown-Model.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

BUCKETS = ['Bare PCB', 'Assembly and setup fees', 'Costly parts (≥ $0.50 each)', 'Modules (ESP32)',
           'Connectors and harness', 'Small parts', 'Off-board hardware, sensors, shipping']
COLORS = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2']   # fixed slot order, validated


def bucket_of(p):
    v, fp = p['value'], p['fp']
    if 'ESP32' in fp:
        return 3
    if m.tht(fp) or v.startswith('J_') or 'USB_C' in fp:
        return 4
    return 2 if m.unit(v) >= 0.5 else 5


def main_buckets(parts, jlc):
    import collections
    q = collections.Counter((p['value'], bucket_of(p)) for p in parts)
    b = [0.0] * 7
    b[0], b[1] = jlc['pcb'], jlc['fees']
    for (v, k), n in q.items():
        b[k] += m.jlc_cost(v, n * 2)
    assert abs(sum(b) - jlc['total']) < 0.01
    return b


lean = main_buckets(m.min_parts, m.ma_jlc)
full = main_buckets(m.P, m.full_all)
blocks = [f - l for f, l in zip(full, lean)]

prow = [r for r in csv.DictReader(open(DATA)) if r['board'] == 'power' and r['assembled_N'] == '2']
pw = [0.0] * 7
for r in prow:
    c = float(r['cost_usd'])
    if r['section'] == 'pcb':
        pw[0] += c
    elif r['section'] == 'fee':
        pw[1] += c
    elif 'Micro-Fit' in r['item']:
        pw[4] += c
    else:
        pw[2 if float(r['unit_usd']) >= 0.5 else 5] += c
assert abs(sum(pw) - m.PWR2) < 0.01

X = m.X
pw_off = [0, 0, 0, 0, 0, 0, m.ELSE_PWR2 + 10.0]                     # heatsinks, gap pads, lugs (EST) + shipping
extras = [0, 0, 0, 0, X['harness'][0] + X['mdds_feed'][0] + X['adapters'][0], 0,
          X['hall'][0] + X['estop'][0] + m.JLC_SHIP]

ROWS = [('Main board ×2, lean part', lean, True),
        ('Main board ×2, blocks the lean board leaves off', blocks, False),
        ('Our power boards ×2', pw, False),
        ('Power-board heatsinks, pads, lugs, shipping', pw_off, False),
        ('Harness, feeds, sensors, e-stop (EST), shipping', extras, True)]
LEAN = sum(lean) + sum(extras) + X['dongle'][0]
FULL = sum(sum(r[1]) for r in ROWS)
assert abs(LEAN - m.opt['MA']) < 0.01, (LEAN, m.opt['MA'])

print('row | ' + ' | '.join(BUCKETS) + ' | total')
for lab, b, _ in ROWS:
    print(f"{lab} | " + ' | '.join(f'{v:.2f}' for v in b) + f' | {sum(b):.2f}')
print(f'LEAN SET {LEAN:.2f} (+ dongle {X["dongle"][0]}); FULL SET {FULL:.2f}')

# ------------------------------------------------------------------ chart (static SVG: stacked bars by bucket)
INK, INK2, GRID, SURF = '#191919', '#666666', '#e6e6e6', '#ffffff'
W, top, rowh = 900, 70, 46
x0, x1, vmax = 330, 800, 550
H = top + len(ROWS) * rowh + 112
Xp = lambda v: x0 + v / vmax * (x1 - x0)
o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica,Arial,sans-serif" font-size="13">',
     f'<rect width="100%" height="100%" fill="{SURF}"/>',
     f'<text x="20" y="26" font-size="17" font-weight="bold" fill="{INK}">What one robot\'s controller set costs, every SMD part assembled at JLCPCB</text>',
     f'<text x="20" y="46" fill="{INK2}">US$ EST, before tax and duty. Rows marked ● make the lean set (≈ ${5 * round(LEAN / 5):,} with an $8 USB dongle); all rows make our full design (≈ ${5 * round(FULL / 5):,}).</text>']
for v in range(0, vmax + 1, 100):
    o.append(f'<line x1="{Xp(v):.0f}" y1="{top - 4}" x2="{Xp(v):.0f}" y2="{top + len(ROWS) * rowh}" stroke="{GRID}"/>')
    o.append(f'<text x="{Xp(v):.0f}" y="{top + len(ROWS) * rowh + 16}" text-anchor="middle" fill="{INK2}" font-size="12">${v}</text>')
for i, (lab, b, inlean) in enumerate(ROWS):
    y = top + i * rowh
    bold = ' font-weight="bold"' if inlean else ''
    mark = '● ' if inlean else ''
    o.append(f'<text x="20" y="{y + 24}" fill="{INK}"{bold}>{mark}{lab}</text>')
    run = 0.0
    segs = [(k, v) for k, v in enumerate(b) if v > 0.005]
    for j, (k, v) in enumerate(segs):
        xa, xb = Xp(run), Xp(run + v)
        gap = 2 if j < len(segs) - 1 else 0                      # 2px surface gap between fills
        o.append(f'<rect x="{xa:.1f}" y="{y + 9}" width="{max(xb - xa - gap, 1):.1f}" height="24" fill="{COLORS[k]}"/>')
        run += v
    o.append(f'<text x="{Xp(run) + 6:.0f}" y="{y + 26}" fill="{INK}" font-weight="bold">${sum(b):,.0f}</text>')
ly = top + len(ROWS) * rowh + 40
for k, name in enumerate(BUCKETS):
    lx, yy = 20 + (k % 4) * 215, ly + (k // 4) * 22
    o.append(f'<rect x="{lx}" y="{yy - 11}" width="12" height="12" rx="2" fill="{COLORS[k]}"/>'
             f'<text x="{lx + 17}" y="{yy}" font-size="12" fill="{INK}">{name}</text>')
o.append('</svg>')
open(os.path.join(HERE, '2026-12-25-DeepDivePreRead-Chart.svg'), 'w').write('\n'.join(o))

# ------------------------------------------------------------------ PDF (same pipeline as the CostDown PDF)
if MAKE_PDF:
    import markdown
    src = os.path.join(HERE, '2026-12-25-DeepDivePreRead.md')
    html = os.path.join(SCRATCH, '2026-12-25-DeepDivePreRead.html')
    pdf = os.path.join(HERE, '2026-12-25-DeepDivePreRead.pdf')
    t = open(src).read()
    t = re.sub(r'(?m)^  (- )', r'    \1', t)                       # 2-space nesting -> 4
    t = re.sub(r'([^\n])\n(\s*(?:[-*]|\d+\.) )', r'\1\n\n\2', t)   # blank line before lists
    body = markdown.markdown(t, extensions=['tables'])
    body = body.replace('src="2026-12-25-DeepDivePreRead-Chart.svg"',
                        'src="file://' + os.path.join(HERE, '2026-12-25-DeepDivePreRead-Chart.svg') + '"')
    css = ("@page{size:Letter;margin:0.5in 0.6in}body{font-family:Helvetica,Arial,sans-serif;font-size:10pt;line-height:1.3;"
           "color:#191919}h1{font-size:16pt;margin:0 0 4px}h2{font-size:12.5pt;margin:10px 0 4px;break-after:avoid}img{width:100%;display:block;"
           "margin:4px auto}table{border-collapse:collapse;width:100%;font-size:8.4pt;margin:4px 0}th,td{border:1px solid #ccc;"
           "padding:2px 4px;text-align:left;vertical-align:top}th{background:#f2f2f2}p{margin:5px 0}ul,ol{margin:3px 0 5px;"
           "padding-left:20px}li{margin:1px 0}li p{margin:0}em{color:#555}")
    open(html, 'w').write(f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{css}</style></head><body>{body}</body></html>')
    chrome = os.environ.get('CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
    subprocess.run(['nice', '-n', '20', chrome, '--headless=new', f'--user-data-dir={os.path.join(SCRATCH, "chromeprof")}',
                    '--no-pdf-header-footer', f'--print-to-pdf={pdf}', html],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print('PDF', pdf)
