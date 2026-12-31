"""cmp.py OLD_STUCK NEW_STUCK JOINED_BASE: the power and safety list (32 nets) and JOINED, old vs new; stuck nets by sheet and area."""
import sys, re, collections
def load(f):
    d = {}
    for l in open(f).read().splitlines()[1:]:
        if not l.strip(): continue
        c = l.split("\t"); d.setdefault(c[0], []).append(c)
    return d
O, N = load(sys.argv[1]), load(sys.argv[2])
jb = {l.strip() for l in open(sys.argv[3]) if l.strip() and not l.startswith("#")}
REG = "BRAKE4_SNS HOLD_IN NF_OK NUC_VIN PUMP_ON SW_DRV2 TRIP_CLR_N MB_DIV CHG_OK_BUF".split()
OPEN03 = ("BRAKE1_SNS BRAKE2_SNS BRAKE3_SNS SAFE_SCL SAFE_SDA PRE_G QST_G BRAKE_RELEASE START_RAW START_RAW2 START_SUP2 "
          "SW24_BUF TRIP_A SHORT_OK ONB_SNS MDD MDD_N PR_NFAULT_N SHF_S MB_SEL DSE_INT CK_DIV RS_D").split()
L32 = REG + OPEN03
print("power and safety list: open on cff772c %d, open now %d" % (sum(n in O for n in L32), sum(n in N for n in L32)))
print("  joined now (open on cff772c):", " ".join(n for n in L32 if n in O and n not in N))
print("  open now (joined on cff772c):", " ".join(n for n in L32 if n not in O and n in N))
print("  open on both:", " ".join(n for n in L32 if n in O and n in N))
jo, jn = sorted(n for n in O if n in jb), sorted(n for n in N if n in jb)
print("JOINED: cff772c %d, now %d; fixed %s; new %s" % (len(jo), len(jn), " ".join(n for n in jo if n not in jn), " ".join(n for n in jn if n not in jo)))
SHEET = dict(p2="Logic3V3", p3="UsbProgramming", p4="Esp32", p5="IoExpander", p6="Watchdog", p7="SafetyChain",
             p8="ChargeInhibit", p9="Brakes", p10="Pump", p11="Tracker", p12="MotorPorts", p15="H7Module",
             p16="SafetyBus", p17="DriveEnable", p18="DrivePorts", p19="TftProg", p20="WheelSpeed", p21="NucleoIo")
# area: by the island box centre, a 4 x 3 grid over the board (x 0-300, y 0-140 board mm, EST from the stuck boxes)
def area(box):
    m = re.match(r"\(([-0-9.]+), ([-0-9.]+)\)-\(([-0-9.]+), ([-0-9.]+)\)", box)
    x0, y0, x1, y1 = map(float, m.groups()); x, y = (x0 + x1) / 2, (y0 + y1) / 2
    return x, y
for name, D in (("cff772c", O), ("now", N)):
    pts = [(n, area(c[4])) for n, cs in D.items() for c in cs]
    xs = [p_[1][0] for p_ in pts]; ys = [p_[1][1] for p_ in pts]
    print("%s: %d islands on %d nets; x %.0f-%.0f y %.0f-%.0f" % (name, len(pts), len(D), min(xs), max(xs), min(ys), max(ys)))
    g = collections.Counter(("x%03d" % (int(x // 50) * 50), "y%03d" % (int(y // 35) * 35)) for _, (x, y) in pts)
    print("  by 50 x 35 mm cell:", ", ".join("%s%s %d" % (a, b, k) for (a, b), k in sorted(g.items(), key=lambda t: -t[1])))
    sh = collections.Counter(s for cs in D.values() for c in cs[:1] for s in c[2].split(","))
    print("  nets by sheet:", ", ".join("%s %d" % (SHEET.get(s, s), k) for s, k in sh.most_common()))
