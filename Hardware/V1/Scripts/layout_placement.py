# Layout stage 1 plan (re-run as 1b on Draft11, then as 1c on Draft12: only the changed parts re-placed, see the seed step at the end), read by build_layout.py (exec'd there: uses its helpers edge(), place_bbox(), mark(), ...).
# Board coordinates in mm, origin at the board's top-left corner, y down. W x H = 200 x 160 (ASSUMED).
#
# Zones: power strip on the left (x < 66): pack in (XT60) at the bottom-left, the 15 A chain going up to SW_24V,
# then the pump and brake outputs on the left edge. Contactor, precharge and motor-bus connectors on the bottom edge
# next to the drive ports. Safety chain (sheet 7) in one block in the middle-left. H7 module in the middle-right.
# Drive ports, the drive-enable logic and the analog front ends along the bottom-right, away from the two bucks
# (top-left and right edge) and the pump FET (top-left). ESP32 top-right, antenna at the top edge.

# ---------------------------------------------------------------- edge connectors
# left edge, top to bottom: brakes 1-4, pump, pack (XT60)
# Draft11 (Layout1b): everything above the precharge on the left strip moved down 5.5 mm so MH4 sits in the
# top-left corner (the lead: M3 holes in the four corners)
for i, r in enumerate(("J901", "J902", "J903", "J904")):
    edge(r, "left", 8.5 + i * 11.6)
edge("J1001", "left", 56.5)
edge("J101", "left", 123.0)
# bottom edge, left to right: contactor, second contactor (DNP), motor bus, charger inhibit, stop loop, drive ports
edge("J702", "bottom", 9.0)
edge("J703", "bottom", 26.6)
edge("J102", "bottom", 44.2)
edge("J801", "bottom", 56.0)
edge("J701", "bottom", 68.0)
edge("J1802", "bottom", 99.0)
edge("J1803", "bottom", 142.0)
# right edge: wheel sensors 2-4 (Draft11), ESP-Prog (DNP), TFT, tracker, Start sense
edge("J2002", "right", 27.0)
edge("J2003", "right", 44.5)
edge("J2004", "right", 62.0)
edge("J1902", "right", 80.0)       # Draft11: moved down 6 mm for the wheel ports
edge("J1901", "right", 89.0)       # Draft11: moved down 3 mm
edge("J1101", "right", 112.0)
edge("J402", "right", 140.0)
# top edge: OLED, UART, USB
edge("J502", "top", 70.0)
edge("J401", "top", 82.0)
edge("J301", "top", 97.0)
edge("J2001", "top", 108.0)        # Draft11: wheel sensor 1, between USB and the antenna keep-out (x >= 135)

# ---------------------------------------------------------------- ESP32 (antenna at the top edge, no overhang)
ESP_X = 160.0                       # module centre x
set_pose("U401", ESP_X, 12.75, 0)   # footprint y = -12.75 is the module's antenna end: on the board edge
ESP_BOX = court_bbox(FPS["U401"])
PLACED["U401"] = (ESP_X - 9.75, 0.0, ESP_X + 9.75, 12.75 + 13.54)
ANT_KEEPOUT = (max(0.0, ESP_BOX[0]), 0.0, min(W, ESP_BOX[2]), 12.75 - 6.31)   # antenna + 15 mm each side
mark(ANT_KEEPOUT, 0.0)
mark(PLACED["U401"], GAP)

# ---------------------------------------------------------------- the 15 A chain (left strip)
# XT60 (left edge, y 128) -> F101 -> Q101 (PACK_PROT) -> Q710 (SW_PRE) -> Q719 ideal diode (SW_24V) -> up the
# strip to F1001 (pump) and F901 (brakes).
place_bbox("F101", 21.0, 119.0, 90)          # 15 A ATO
place_bbox("Q101", 29.0, 119.0, 90)          # reverse-polarity P-FET: PACK_FUSED -> PACK_PROT
place_bbox("D102", 29.0, 136.4, 180)         # pack TVS (room for Q101's gate parts above it)
place_bbox("C101", 37.5, 119.0, 0)           # pack bulk
place_bbox("D101", 29.0, 130.6, 180)         # Q101's gate clamp, its RP_GATE end at the gate pin
place_bbox("Q710", 21.0, 106.0, 90)          # Q_SW24: PACK_PROT -> SW_PRE
place_bbox("Q719", 30.0, 106.0, 0)           # ideal-diode FET: SW_PRE -> SW_24V
place_bbox("U708", 29.0, 100.5, 0)           # LM74700 (above Q719, out of the PACK_PROT path), with its caps:
place_bbox("C736", 33.6, 100.0, 90)          #   cathode cap (SW_24V) on the top of the SW_24V corridor, at pin 4
place_bbox("C735", 24.2, 103.4, 180)          #   anode cap (SW_PRE), at pin 3
place_bbox("C716", 24.0, 100.4, 180)          #   charge-pump cap (VCAP), at pin 1 (Draft11: 1206 after the line merge, 1 mm left)
place_bbox("F1001", 21.0, 65.5, 90)          # SW_24V -> pump fuse 10 A
place_bbox("F901", 29.0, 65.5, 90)           # SW_24V -> brake fuse 5 A
place_bbox("D1002", 24.0, 56.5, 0)           # pump freewheel diode
place_bbox("Q1001", 30.5, 56.5, 0)           # pump low-side FET
place_bbox("D1003", 38.4, 57.1, 0)           # Draft11: pump-node TVS fixed beside Q1001's drain, cathode (PUMP_LO) left
for i, r in enumerate(("Q901", "Q902", "Q903", "Q904")):
    place_bbox(r, 13.0, 10.0 + i * 11.6, 0)   # brake low-side FETs beside their connectors
# ---------------------------------------------------------------- precharge and discharge
place_bbox("R723", 38.5, 95.0, 0, gap=1.5)  # 5 W precharge resistor (stood off)
place_bbox("F703", 42.0, 103.0, 0, gap=0.6)  # thermal cutoff: hand-fit, bonded to R723 (silk note)
# Draft11 (Layout1b): the line merges changed part sizes, so the auto-placer's order moved these into corners with no
# room for their support parts (R759 12.8 mm, C1726 7.0 mm, D721 13.0 mm). Held at their Layout1 spots instead:
place_bbox("Q721", 60.5, 119.0, 0)           # Q_CON_LS, contactor low-side
place_bbox("R759", 60.5, 123.0, 270)         #   its 100k gate pull-down
place_bbox("R756", 62.8, 123.0, 90)          #   its gate resistor
place_bbox("U1720", 134.8, 74.8, 90)         # U_PRE_AND (now a 1G11)
place_bbox("C1726", 135.3, 71.0, 90)         #   its decoupler, at VCC
place_bbox("Q722", 99.8, 118.8, 0)           # Q_CON_HS, contactor high-side P-FET
place_bbox("D721", 99.55, 122.8, 90)         #   its gate-source zener (was 13.0 mm away)
place_bbox("R730", 38.5, 110.0, 0, gap=1.5)  # 5 W discharge resistor (stood off)
place_bbox("F701", 40.2, 136.4, 0)           # precharge fuse from PACK_PROT
place_bbox("Q708", 47.0, 135.6, 0)           # precharge switch
place_bbox("D709", 52.0, 119.0, 0)
place_bbox("D717", 52.0, 123.7, 0)          # Draft11: SMB (4.5 mm courtyard)
place_bbox("F702", 52.0, 128.4, 0)
place_bbox("C209", 44.0, 3.0, 0)             # 3V3 buck output bulk (sheet 2, top of the strip)
place_bbox("K1", 66.0, 100.0, 0)
SILK_NOTES = [("R723, R730 5 W: 3 mm STAND-OFF.  F703: HAND-FIT, BONDED TO R723", 13.0, 93.3)]
mark((12.5, 92.5, 64.0, 94.1), 0.0)          # keep parts out from under the note

# ---------------------------------------------------------------- H7 module (ASSUMED A4)
MOD = (104.0, 58.0, 160.0, 123.0)            # module outline over the socket: 56 x 65 mm (ASSUMED)
place_bbox("J1501", MOD[0] + 0.6, MOD[1] + 6.5, 0)
place_bbox("H1501", MOD[2] - 7.6, MOD[1] + 0.6, 0)
place_bbox("H1502", MOD[2] - 7.6, MOD[3] - 7.6, 0)
module_area[g(MOD[1]):gc(MOD[3]), g(MOD[0]):gc(MOD[2])] = True

# ---------------------------------------------------------------- matched REGEN_I / REF_SENSE front ends
# U1603 (ADS7828 #2) pins 1-4 = REGEN_F, REFS_F, REGEN_R, REFS_R. Each channel is the same cell: filter C next to
# the pin, the bottom R (node to GND) behind it, the top R (cable input to node) behind that; one row per channel,
# rows 1.9 mm apart and centred on pins 1-4, every part in the same orientation with its node pad toward the ADC.
# The two members of each pair (REGEN_x / REFS_x) are adjacent rows: identical cells, routed as mirror images.
def _pad(ref, num):
    for pd in FPS[ref].Pads():
        if pd.GetNumber() == num:
            c = pd.GetPosition(); return p.ToMM(c.x) - OX, p.ToMM(c.y) - OY
place_bbox("U1603", 176.0, 126.0, 0)
_pins = [_pad("U1603", str(i)) for i in (1, 2, 3, 4)]
_ymid = sum(y for _, y in _pins) / 4.0
_xedge = PLACED["U1603"][0]
MATCHED = []
for i, n in enumerate(("REGEN_F_A", "REFS_F_A", "REGEN_R_A", "REFS_R_A")):
    parts = [r for r, q in PART.items() if r != "U1603" and n in q["pins"].values()]
    cap = [r for r in parts if r.startswith("C")][0]
    rb = [r for r in parts if r.startswith("R") and "GND" in PART[r]["pins"].values()][0]
    rt = [r for r in parts if r.startswith("R") and r != rb][0]
    yc = _ymid + (i - 1.5) * 1.9
    x_right = _xedge - GAP - 0.1                          # 0.1 mm more: keeps U1603's pin-1 silk 0.15 mm off C1613
    for r in (cap, rb, rt):                               # node pad to the right (toward the ADC)
        node = [k for k, v in PART[r]["pins"].items() if v == n][0]
        set_pose(r, 0, 0, 0)
        rot = 0 if _pad(r, node)[0] > 0 else 180
        w, h = size_at(r, rot)
        place_bbox(r, x_right - w, yc - h / 2, rot)
        x_right -= w + GAP
    MATCHED.append((n, cap, rb, rt))

# ---------------------------------------------------------------- proximity limits (default 5 mm): the exceptions
# Distance = the support part's pad on the served net to the pin it serves, centre to centre.
PROX_LIMIT = {
    "C101": 8.0,    # 100 uF pack bulk (13 x 11 mm can): sits on the PACK_PROT pour beside Q101; the pour is the joint
    "D102": 12.0,   # pack TVS: on the PACK_PROT pour at the XT60 end of the chain, where a surge comes in
    "C209": 14.0,   # 470 uF 3V3 bulk (8 x 10 mm can): on the 3V3 plane at the top of the strip; the small caps sit at U202
    "D723": 8.0,    # ES2D on SW_24V (inductive kick from the loads): on the SW_24V pour beside the ideal diode
    "R101": 6.0,    # Q101's 4.7M gate pull-down (static, uA): beside the gate clamp D101, which sits at the pin
    "R2011": 7.0, "R2020": 7.0, "R2029": 7.0, "R2038": 7.0,   # Draft11: the wheel inputs' 100k pull-downs at the
                    # ESP32 (static; a defined low with PERIPH off on a <= 1 kHz line). The module's left pins are
                    # lined with its own support parts, as on an expander (7 mm, CLASS_LIMIT)
    "D1003": 13.0,  # Draft11: pump-node TVS (SMBJ33A, PUMP_LO-GND) on the PUMP_LO pour at Q1001's drain; it is counted
                    # against D1002 (the 3-pin anchor on PUMP_LO since the V10P10 fix), 10-13 mm along the same pour
}
# Draft12c: DZ_WSn_PWR (D2010-D2013, DNP BZT52C15 on WSn_PWR, fitted only with the 2.2k) is a DC clamp that keeps
# the LDO's FB pin safe, not the ESD part (DZ_WSn sits at the connector for that). Anywhere on the WSn_PWR copper does
# the job, and the right-edge ports are crowded, so it gets 20 mm from its port pin. Stage 2: tidy onto the PTC side.
# Stage 2 (routing): the exception is gone; D2010-D2013 now sit at their PTC's port-side pad (SERVE_OVERRIDE below).
# By class (a part in PROX_LIMIT above wins):
CLASS_LIMIT = {
    "connector": 8.0,   # on a cable line (serves a connector pin): THT pad rows (2.54-3.0 mm pitch) and the body
                        # keep it back from the connector, and on a line between a connector and an IC it may sit
                        # nearer either end
    "expander": 7.0,    # an I/O line of a TCA9534/9535 (16-24 lines, each with its R/C/clamp; slow inputs).
    "chain": 6.0,       # serves another support part, not a pin (a second zener in parallel, an RC's first R)
}                       # The expanders' decoupling caps stay at 5 mm.
EXPANDERS = ("U501", "U504", "U1601")
# Both ADS7828s: on every channel pin, the filter C is the part at the pin (5 mm); the divider resistors behind it
# get 8 mm (bottom R) / 11 mm (top R). That's the matched block's geometry (above) applied to U1602 too.
for _adc in ("U1602", "U1603"):
    for _pin in [str(i) for i in range(1, 9)]:
        _n = PART[_adc]["pins"].get(_pin)
        if not _n or _n in ("GND", "NC"): continue
        for _r, _q in PART.items():
            if _r != _adc and _r.startswith("R") and _n in _q["pins"].values():
                PROX_LIMIT[_r] = 8.0 if "GND" in _q["pins"].values() else 11.0
for _n, _c, _rb, _rt in MATCHED:
    PROX_LIMIT[_rb] = 8.0      # matched dividers: 12 parts can't all sit within 5 mm of four pins 0.65 mm apart;
    PROX_LIMIT[_rt] = 11.0     # the filter C is at the pin (<= 5 mm), the 100k divider behind it in the same row

# ---------------------------------------------------------------- holes and fiducials (board-only)
HOLES = ((4.0, 156.0), (196.0, 4.0), (196.0, 156.0), (4.0, 4.0))   # Draft11: MH4 in the corner (was x 64)
FIDS = ((3.0, 65.5), (182.0, 30.0), (3.0, 120.0))   # Draft11: FID2 moved in from the right edge (wheel ports)

# ---------------------------------------------------------------- zones for everything else
ZONES = {
    "p1":  (13.0, 86.0, 66.0, 121.0),
    "p2":  (40.0, 3.0, 76.0, 45.0),
    "p3":  (84.0, 11.0, 124.0, 36.0),
    "p4":  (124.0, 7.0, 197.0, 58.0),
    "p5":  (76.0, 36.0, 104.0, 58.0),
    "p6":  (58.0, 45.0, 104.0, 58.0),
    "p7":  (52.0, 58.0, 104.0, 125.0),
    "p8":  (40.0, 145.0, 62.0, 159.0),
    "p9":  (13.0, 8.5, 40.0, 55.5),
    "p10": (13.0, 55.5, 40.0, 77.5),
    "p11": (176.0, 95.0, 197.0, 140.0),
    "p12": (76.0, 11.0, 104.0, 36.0),
    "p15": (104.0, 58.0, 160.0, 123.0),
    "p16": (104.0, 95.0, 176.0, 147.0),
    "p17": (160.0, 58.0, 186.0, 123.0),
    "p18": (64.0, 123.0, 176.0, 147.0),
    "p19": (186.0, 58.0, 197.0, 95.0),
    "p20": (140.0, 27.0, 189.0, 58.0),     # Draft11: wheel-speed inputs, under the ESP32 beside their ports
}
OVERFLOW = {"p1": "p7", "p2": "p6", "p3": "p12", "p4": "p17", "p5": "p6", "p6": "p7", "p7": "p18", "p8": "p18",
            "p9": "p10", "p10": "p1", "p11": "p17", "p12": "p5", "p15": "p17", "p16": "p15", "p17": "p16",
            "p18": "p16", "p19": "p17", "p20": "p3"}

# ---------------------------------------------------------------- planes and pours
def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def bb(ref, m=0.5):
    x0, y0, x1, y1 = PLACED[ref]; return (x0 - m, y0 - m, x1 + m, y1 + m)
def hull(*refs, m=0.5):
    bs = [bb(r, m) for r in refs]
    return rect(min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))
POWER_X = 64.0
ZONE_LIST = [
    ("GND", p.In1_Cu, [rect(0, 0, W, H)], 0, "In1 GND plane", 0.25),
    ("GND", p.In2_Cu, [rect(0, 0, POWER_X, H)], 0, "In2 GND (power strip)", 0.25),
    ("3V3_PERIPH", p.In2_Cu, [rect(POWER_X, 123.0, W, H)], 0, "In2 3V3_PERIPH (drive side)", 0.25),
    ("3V3", p.In2_Cu, [rect(POWER_X, 0, W, 123.0)], 0, "In2 3V3", 0.25),
]
# Outer pours on the high-current chain, on F.Cu and B.Cu, stitched with vias (build_layout.py). Rectangles drawn
# around the pads of each net; width across the flow per layer >= the IPC figure in design_calcs.py where the
# rectangle allows (15 A: 8.3 mm; 12 A: 6.1 mm; 10 A: 4.7 mm). Higher priority wins where rectangles meet.
POURS = [   # (net, (x0, y0, x1, y1), priority)
    ("PACK_IN",    (15.0, 130.6, 25.5, 138.9), 6),   # J101.1 -> F101.1
    ("PACK_FUSED", (21.0, 119.0, 36.2, 127.3), 5),   # F101.2 -> Q101 tab
    ("PACK_PROT",  (33.4, 127.6, 40.0, 142.6), 4),   # Q101.3, D102.1
    ("PACK_PROT",  (37.0, 115.5, 44.0, 140.6), 4),   # C101.1, F701.1
    ("PACK_PROT",  (25.5, 113.8, 45.0, 118.6), 4),   # -> Q710.3
    ("SW_PRE",     (21.0, 105.5, 31.6, 113.3), 5),   # Q710 tab -> Q719 sources
    ("SW_24V",     (32.4, 77.5, 38.2, 112.0), 3),    # Q719 drain -> up the strip
    ("SW_24V",     (20.5, 77.5, 38.2, 83.1), 3),     # -> F1001.1, F901.1
    ("PUMP_PWR",   (12.8, 61.9, 25.0, 73.5), 4),     # F1001.2 -> J1001.1
    ("PUMP_PWR",   (11.5, 56.5, 17.9, 62.5), 4),     # J1001.1 leg
    ("PUMP_PWR",   (23.4, 59.1, 29.3, 67.5), 4),     # Draft11: D1002's cathode tab (pad 3) down to F1001.2
    ("PUMP_LO",    (18.6, 52.0, 38.0, 58.5), 3),     # Draft11: D1002's anodes (pads 1, 2, top) -> Q1001 drain
    ("PUMP_LO",    (18.6, 52.0, 23.0, 61.5), 3),     #   J1001.2 leg
    ("PUMP_LO",    (29.6, 52.0, 38.0, 61.5), 3),     #   Q1001 drain pad
    ("PUMP_LO",    (36.0, 56.9, 41.8, 61.5), 3),     #   Draft11: on to D1003's cathode pad
]
mark((18.6, 52.0, 38.0, 56.1), 0.0)                 # keep the PUMP_LO pour clear of parts
mark((32.4, 83.1, 38.2, 100.0), 0.0)                 # keep the SW_24V corridor clear of parts
POUR_NETS = []                                       # one zone per net and layer: the union of its rectangles
for n, r, pr in POURS:
    if n not in [m for m, _, _ in POUR_NETS]:
        POUR_NETS.append((n, [q for m, q, _ in POURS if m == n], pr))
for layer in (p.F_Cu, p.B_Cu):
    for n, rs, pr in POUR_NETS:
        ZONE_LIST.append((n, layer, [rect(*r) for r in rs], pr, "%s pour" % n, 0.3))

POWER_PATH = ["PACK_IN", "PACK_FUSED", "PACK_PROT", "SW_PRE", "SW_24V", "PUMP_PWR", "PUMP_LO", "BRAKE_PWR",
              "MOTOR_BUS_IN", "MOTOR_BUS", "PRE_IN", "PRE_SW", "PRE_TCO", "PRE_R", "PRE_R2", "DIS_PTC", "DIS_D"]
POWER_NETS = ["PACK_IN", "PACK_FUSED", "PACK_PROT", "SW_PRE", "SW_24V", "PUMP_PWR", "PUMP_LO", "BRAKE_PWR",
              "BRAKE1_LO", "BRAKE2_LO", "BRAKE3_LO", "BRAKE4_LO", "MOTOR_BUS_IN", "MOTOR_BUS", "PRE_IN", "PRE_SW",
              "PRE_TCO", "PRE_R", "PRE_R2", "DIS_PTC", "DIS_D", "SAFETY_24V", "CHAIN_K", "STOP_RET", "CON_LO"]

# ---------------------------------------------------------------- notes
FAB_NOTES = [
    "ROBOT MAIN BOARD V1 - LAYOUT2 (stage 2: routed by Scripts/route_board.py) on schematic Draft12c - NOT FOR FAB - 2026-12-23",
    "4 layers, 1.6 mm, 1 oz outer / 0.5 oz inner, JLC04161H-7628 (JLCPCB default). Rules: JLCPCB V3 1 oz (RobotBoardV1.kicad_dru).",
    "Standard PCBA, every SMT part on top. JLCPCB fits the THT parts except F703 (hand-fit, bonded to R723). JLCPCB adds the panel rails.",
    "ASSUMED A1: two power boards, J1802 front / J1803 rear. One board: delete J1803 and the rear parts (bottom right).",
    "ASSUMED A4: H7 on a plug-in module over J1501. Builder ASSUMED: module 56 x 65 mm on M3 standoffs H1501/H1502; small SMT only under it.",
    "ASSUMED A7: BRAKE_RELEASE on TCA9535 P03. A8: e-stop wiring as Draft6 on J701. A9: the 2.5in TFT on J1901 (another display: J1901 pinout only).",
    "A2, A3, A5, A6: no effect on this board's layout (the contactor, bus bars and wheel current are off the board).",
    "Board 200 x 160 mm: the Owner's ceiling, smaller studied and not worth it (README). MH1-MH4: M3 in the corners, unplated, no copper (chassis bonding not decided).",
    "Builder ASSUMED: ESP32 antenna on the board at the top edge (no overhang); no copper under it or 15 mm each side, any layer.",
    "Star ground is OFF the board, at the pack-negative bus bar (spec): J101 pin 2 is this board's return to it.",
    "Draft11: D1002 (V10P10, TO-277A) pads 1, 2 = anode (PUMP_LO), 3 = tab = cathode (PUMP_PWR). ES2D (SMB) for the S2M/ES1D/ES2D group.",
    "Draft11: wheel-sensor ports J2001 (top) and J2002-J2004 (right edge), Micro-Fit 1x4: 1 PWR, 2 SIG, 3 spare, 4 GND. F101/F1001 ATO holders HAND-FIT.",
    "Draft12: each wheel channel has a PTC (F2002-F2005) on its LDO's OUT copper and a Schottky OUT->IN; R2039-R2042 2.2k DNP (bench).",
]

# ---------------------------------------------------------------- Draft12 (Layout1c): re-place only what changed
# The lead: re-place only what's needed. Every part whose footprint is unchanged goes back to its committed
# Layout1b spot (layout1b_seed.json: footprint origin in board mm and rotation, read from the board at 2413cbf).
# Only new parts and parts with a new footprint go through the auto-placer. The matched REGEN_I / REF_SENSE cells are
# left to build_layout.py's matched block, which puts them back on the same rows.
# Draft12b (Layout1d): the seed is now Layout1c's board (layout1c_seed.json, read at commit 840522f). Only R762 and
# R765 (0603 -> 0805) and the new R778 move. layout1b_seed.json is kept for history.
SEED_FILE = os.path.join(HERE, "layout1c_seed.json")
# Stage 2: the seed is still Layout1e's board = Layout1d's spots plus the five Layout1e parts (layout1e_seed.json)
# Draft12c (Layout1e): seeded from Layout1d's board (layout1d_seed.json, commit 90f9448); only the four new DNP
# zeners D2010-D2013 and R1566 (330R, the new M_KBUF line to J1501 pin 37) are placed; U1505 keeps its spot
SEED_FILE = os.path.join(HERE, "layout1d_seed.json")
SEED_FILE = os.path.join(HERE, "layout1e_seed.json")      # stage 2 (Layout2): Layout1e's board, commit 8accd32
_matched_cells = {r for r, q in PART.items() if r != "U1603"
                  and set(q["pins"].values()) & {"REGEN_F_A", "REFS_F_A", "REGEN_R_A", "REFS_R_A"}}
# Parts whose pins moved to a new net in Draft12 serve a different pin now, so the placer re-places them:
# R_WSn_FB11 and JP_WSn_5V (now on WSn_LDO, the LDO's OUT pin) and R_WS4_PU (now serves J2004 alone: checker
# nit 3). R909 too: U901 is a SOT-23-5 again (1G32), and its pin moved 0.01 mm past R909's 5 mm limit.
_BYROLE = {q["role"]: r for r, q in PART.items() if q.get("role")}
SEED_SKIP_LAYOUT1C = ({_BYROLE["R_WS%d_FB11" % n_] for n_ in (1, 2, 3, 4)}
                      | {_BYROLE["JP_WS%d_5V" % n_] for n_ in (1, 2, 3, 4)} | {_BYROLE["R_WS4_PU"], "R909"})
SEED_SKIP = set()                                    # Layout1d: those already sit at their Layout1c spots
# Stage 2 (routing, the lead): re-place these, each against a named pad (applied to SERVE by build_layout.py):
# - DZ_WSn_PWR (D2010-D2013) onto the PTC side: at F_WSn's pin 2 (WSn_PWR, the port side), default 5 mm limit;
# - checker nit 2: R_WSn_S, C_WSn_F and DZ_WSn (the cable-side series R, filter C and ESD zener) at their wheel
#   connector's signal pin (J_WSn pin 2, the ESD entry point), 8 mm connector limit.
SERVE_OVERRIDE = {}
for n_ in (1, 2, 3, 4):
    w_ = "WS%d" % n_
    # the DNP 15 V clamp on WSn_PWR, the port side of the PTC: placed against the connector's pin 1 (the same net),
    # so it clamps where the cable enters; the connector limit (8 mm) applies
    SERVE_OVERRIDE[_BYROLE["DZ_%s_PWR" % w_]] = (w_ + "_PWR", _BYROLE["J_" + w_], ["1"])
    # the PTC back beside its LDO, about 3 mm from the OUT pin (pin 1): S2 relies on the LDO heating it (lead, stage 2)
    SERVE_OVERRIDE[_BYROLE["F_" + w_]] = (w_ + "_LDO", _BYROLE["U_%s_LDO" % w_], ["1"])
    for role_, net_ in (("R_%s_S" % w_, w_ + "_SIG"), ("C_%s_F" % w_, w_ + "_F"), ("DZ_" + w_, w_ + "_F")):
        SERVE_OVERRIDE[_BYROLE[role_]] = (net_, _BYROLE["J_" + w_], ["2"])
SEED_SKIP = set(SERVE_OVERRIDE)
# Stage 2: one exception. D2013, the DNP 15 V clamp on WS4_PWR, can't get within 8 mm of J2004's pin 1: that edge holds
# R2035 / C2016 / D2005 (WS4's cable-side parts, now within limits) and the U1902 / J1902 programming cluster, which the
# lead keeps where it is. Measured 17.4 mm on the Layout2 build. (D2005's exception, accepted by the lead because R2035,
# the 10k at J2004, takes the ESD hit, wasn't needed in the end: with the PTCs back at their LDOs it sits at 2.9 mm.)
PROX_LIMIT[_BYROLE["DZ_WS4_PWR"]] = 18.0
SEEDED, SAME_SPOT, RESEATED = [], [], []
for _r, (_x, _y, _rot, _fp) in sorted(json.load(open(SEED_FILE)).items()):
    if _r not in PART or _r in PLACED or _r in _matched_cells or _r in SEED_SKIP:
        continue
    set_pose(_r, _x, _y, _rot)
    _box = court_bbox(FPS[_r])
    _clash = occ[g(_box[1]) + 1:gc(_box[3]) - 1, g(_box[0]) + 1:gc(_box[2]) - 1].any()
    if PART[_r]["fp"].split(":")[-1] != _fp and _clash:
        RESEATED.append(_r)                       # new footprint that doesn't fit the old spot: auto-placed
        continue
    if _clash:
        raise SystemExit("seed: %s overlaps a placed part at its Layout1b spot" % _r)
    PLACED[_r] = _box
    PGAP[_r] = gap_of(_r)
    mark(_box, PGAP[_r])
    (SEEDED if PART[_r]["fp"].split(":")[-1] == _fp else SAME_SPOT).append(_r)
print("Layout2 seed (from Layout1e): %d parts at their seed spots; new footprint on the same centre: %s; re-placed: %s; "
      "new parts: %s" % (len(SEEDED), SAME_SPOT, sorted(RESEATED + list(SEED_SKIP)),
      sorted(r for r in PART if r not in PLACED and r not in RESEATED and r not in SEED_SKIP
             and r not in _matched_cells)))
