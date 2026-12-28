# Layout stage 1 plan (re-run as 1b on Draft11, then as 1c on Draft12: only the changed parts re-placed, see the seed step at the end), read by build_layout.py (exec'd there: uses its helpers edge(), place_bbox(), mark(), ...).
# Board coordinates in mm, origin at the board's top-left corner, y down. W x H = 300 x 160 since MainBoardPlacement
# (2026-12-28; the Owner's yes 2026-12-26): the old 200 mm board plus a 100 mm strip on the right for the new circuits
# (a 22 mm column at x 200-222) and the NUCLEO-H755ZI-Q (x 224-294), per the placement study
# (Jobs/2026-12-RobotBoard/Reports/2026-12-26-NucleoPlacementStudy.md). KiCad absolute = board + 50.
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
# old right edge (x 200): wheel sensors 2-4 (Draft11), ESP-Prog (DNP), TFT, tracker, Start sense.
# MainBoardPlacement: x 200 is mid-board now. These stay at their Layout2 spots (the seed step at the end), and
# J2002-J2004 / J402 are vertical Micro-Fit (same pad row, cable up), so nothing points into the new column.
# The vertical 1x4's courtyard runs 3.85 mm to the latch side of the pad row (the horizontal's ran 1.5 mm), so at their
# Layout2 pad rows (x 190.135, rotation 270) J2002-J2004 would overlap the wheel parts at x <= 188.05. Same rotation and
# pad y; the pad row moves 1.96 mm right, to x 192.1 (courtyard x 188.25-195.1). J402 (1x2) fits its old spot.
for _r, _y in (("J2002", 30.875), ("J2003", 48.375), ("J2004", 65.875)):
    set_pose(_r, 192.1, _y, 270)
    place_bbox(_r, *court_bbox(FPS[_r])[:2], 270)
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

# ---------------------------------------------------------------- MainBoardPlacement: the Nucleo and its four Zio sockets
# H1503 = KiCad's Module:ST_Morpho_Connector_144_STLink_MountingHoles at KiCad (340.75, 155.6), turned 180 deg, on F.Cu
# (pcb_nucleo.py's spot, from the placement study): board (290.75, 105.6). Its stock courtyard is the whole 70 x 133 mm
# Nucleo. On OUR board only the morpho pad strips and the four 2-pin header pads at the ST-LINK end are copper, so the
# courtyard is cut to those, and the Zio sockets under the Nucleo aren't courtyard overlaps. The Nucleo itself (on the
# sockets, 8.5 mm up) is kept clear by NUC_KEEP (marked after the holes) and checked by Scripts/check_placement.py.
# Its F.Fab user-USB (CN13) box is ~4.6 mm off the real MB1363 (Zio research note): not used as a keep-out.
_BYROLE = {q["role"]: r for r, q in PART.items() if q.get("role")}
NUC_AT, NUC_ROT = (290.75, 105.6), 180
def nuc_xy(fx, fy):
    """H1503's own frame (mm, origin morpho pin 1) -> board mm, with KiCad's rotation (y down)."""
    a = math.radians(NUC_ROT)
    return (round(NUC_AT[0] + fx * math.cos(a) + fy * math.sin(a), 6),
            round(NUC_AT[1] - fx * math.sin(a) + fy * math.cos(a), 6))
_h = FPS["H1503"]
_h.SetOrientationDegrees(0); _h.SetPosition(p.VECTOR2I(0, 0))
for _it in list(_h.GraphicalItems()):
    # courtyard: replaced below. Silk: the stock Nucleo outline runs over our pads at the Nucleo's edge (DRC
    # silk_over_copper) and its CN13 notch is ~4.6 mm off the real user USB (study); the sockets' silk marks the spot.
    if _it.GetLayer() == p.F_CrtYd or (_it.GetLayer() == p.F_SilkS and isinstance(_it, p.PCB_SHAPE)):
        _h.Remove(_it)
NUC_STRIPS = ((-1.1, -1.1, 3.64, 90.0), (59.86, -1.1, 64.6, 90.0),        # morpho CN11 / CN12 pad strips
              (-1.1, -29.04, 1.1, -24.3), (62.4, -29.04, 64.6, -24.3))    # pads 145-148 (ST-LINK end)
for _x0, _y0, _x1, _y1 in NUC_STRIPS:
    _s = p.PCB_SHAPE(_h); _s.SetShape(p.SHAPE_T_RECT); _s.SetLayer(p.F_CrtYd); _s.SetWidth(mm(0.05))
    _s.SetStart(p.VECTOR2I(mm(_x0), mm(_y0))); _s.SetEnd(p.VECTOR2I(mm(_x1), mm(_y1)))
    _h.Add(_s)
set_pose("H1503", NUC_AT[0], NUC_AT[1], NUC_ROT)
PLACED["H1503"] = court_bbox(_h); PGAP["H1503"] = GAP
for _x0, _y0, _x1, _y1 in NUC_STRIPS:                     # occupancy: the strips only, not their 66 x 119 mm bounding box
    _a, _b = nuc_xy(_x0, _y0), nuc_xy(_x1, _y1)
    mark((min(_a[0], _b[0]), min(_a[1], _b[1]), max(_a[0], _b[0]), max(_a[1], _b[1])), GAP)
# Zio sockets (Research/2026-12-28-ZioPositionsFromUM2408.md, checked; H1503's frame): odd-pin column x, first row y.
# Footprint RobotBoardV1:NucleoZio_Socket_2xNN (Scripts/make_zio_sockets.py): pad 1 at its origin, pad 2 at +2.54 mm x,
# pad 3 at +2.54 mm y, the same axes as H1503's frame, so each socket takes H1503's rotation and pad n lands on Zio pin n.
# build_layout.py and check_placement.py check every pad against an independent copy of the table.
ZIO_AT = {"J_CN7": (53.34, 1.016), "J_CN8": (7.62, 10.16), "J_CN9": (7.62, 33.02), "J_CN10": (53.34, 27.94)}
for _role, (_fx, _fy) in sorted(ZIO_AT.items()):
    _r = _BYROLE[_role]
    _x, _y = nuc_xy(_fx, _fy)
    set_pose(_r, _x, _y, NUC_ROT)
    PLACED[_r] = court_bbox(FPS[_r]); PGAP[_r] = GAP; mark(PLACED[_r], GAP)
# Keep-outs marked after the holes (build_layout.py): the corner hole at (296, 4) sits 2 mm off the Nucleo's edge, and
# its screw head is on our board, under nothing but a 0.75 x 1.85 mm corner of the Nucleo 8.5 mm up.
NUC_BOX = nuc_xy(66.8, 101.71) + nuc_xy(-3.3, -31.79)          # the Nucleo's F.Fab outline: x 223.95-294.05, y 3.89-137.39
USB_CORRIDOR = (235.0, NUC_BOX[3], 251.0, H)                   # ST-LINK micro-B plug (study risk 6; KiCad x 285-301)
RJ45_OVERHANG = (242.5, 0.0, 256.7, NUC_BOX[1])                # the jack runs past the Nucleo's edge to the board edge
NUC_HOLES = [nuc_xy(*_hxy) for _hxy in ((7.62, -3.81), (8.89, 72.39), (40.55, 48.3), (54.6, 72.4), (55.9, -2.5))]
STANDOFF_KEEP = 3.6                                            # mm round each Nucleo hole: standoff and nut (study)
NUC_KEEP = [(USB_CORRIDOR, 0.0), (RJ45_OVERHANG, 0.0)] + \
           [((_x - STANDOFF_KEEP, _y - STANDOFF_KEEP, _x + STANDOFF_KEEP, _y + STANDOFF_KEEP), 0.0) for _x, _y in NUC_HOLES]
# Under the Nucleo (8.5 mm sockets, ~5.5 mm clear under it, ASSUMED in the study; parts <= 4.5 mm): only low passives
# (module_area + build_layout.small_smt), so the pull-ups and series parts that serve a Zio pin can sit at it. No ICs,
# nothing over ~1.1 mm, nothing in the standoff spots.
LOW_UNDER_NUCLEO = ("R_0402", "R_0603", "R_0805", "C_0402", "C_0603", "C_0805", "D_SOD-523", "D_SOD-323", "ModeLink_3Pad")
module_area[g(NUC_BOX[1]):gc(NUC_BOX[3]), g(NUC_BOX[0]):gc(NUC_BOX[2])] = True
ANCHOR_TARGET = {}

# ---------------------------------------------------------------- MainBoardPlacement: the new column (x 200-223)
# Top to bottom, as the placement study's column plan: CAN-FD (auto, at the top), expansion header J2104 2x13,
# display header J2105 2x7, the NUC_VIN buck (U2101), the 5V_AUX buck (U2102), the relay-board connector J2106 on the
# bottom edge. Box headers on the column's left side, so the ribbon plugs have finger room away from the Nucleo; their
# ESD footprints, buffers and series parts fill the right side toward the sockets. Everything else on sheet 21 is
# auto-placed in the column, then below the Nucleo right of the ST-LINK corridor (p21b), then the old module area.
COL = (200.0, 223.0)
place_bbox("J2104", 200.5, 17.0, 0)          # expansion 2x13 box header (cable up)
place_bbox("J2105", 200.5, 61.0, 0)          # display 2x7 box header (cable up)
place_bbox("U2101", 200.5, 95.0, 0)          # NUC_VIN buck, 7.67 V into CN8-15; SW (pin 8) top right
place_bbox("L2101", 209.5, 92.0, 0)          #   inductor beside the SW pin, output caps to its right
place_bbox("U2102", 200.5, 122.0, 0)         # 5V_AUX buck
place_bbox("L2102", 209.5, 119.0, 0)
edge("J2106", "bottom", 200.4)               # relay board, Micro-Fit 6, mating face at the bottom edge
# bumpers (study: left edge, KiCad y 117-143): Micro-Fit 2, mating face at the left edge, under FID1, above D1004
edge("J2102", "left", 68.0)
edge("J2103", "left", 80.5)
SILK_NOTES.append(("NUCLEO JP2 ON 3-4 (VIN)", 252.0, 139.6))   # open item 10: below the ST-LINK end, right of the corridor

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
HOLES = ((4.0, 156.0), (196.0, 4.0), (196.0, 156.0), (4.0, 4.0),   # Draft11: MH4 in the corner (was x 64)
         (296.0, 4.0), (296.0, 156.0))   # MainBoardPlacement: the new right-hand corners (KiCad (346, 54), (346, 206));
                                         # MH2 / MH3 at x 196 stay as interior chassis holes (study)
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
    "p21": (200.0, 0.4, 223.5, 159.6),    # MainBoardPlacement: the new column, x 200-223 (Nucleo at 223.95)
    "p21b": (251.0, 137.4, 299.6, 159.6),  # below the Nucleo, right of the ST-LINK corridor (study's spare edge)
    "p8b": (100.0, 60.0, 135.0, 125.0),    # MainBoardPlacement: the old J1501 area, beside R801 / C801 / D802
}
OVERFLOW = {"p1": "p7", "p2": "p6", "p3": "p12", "p4": "p17", "p5": "p6", "p6": "p7", "p7": "p18", "p8": "p8b",
            "p9": "p10", "p10": "p1", "p11": "p17", "p12": "p5", "p15": "p17", "p16": "p15", "p17": "p16",
            "p18": "p16", "p19": "p17", "p20": "p3", "p21": "p21b", "p21b": "p15", "p8b": "p18"}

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
    "ROBOT MAIN BOARD V1 - MAINBOARDPLACEMENT (placement only, no tracks) on schematic MainBoardPlacement - NOT FOR FAB - 2026-12-28",
    "4 layers, 1.6 mm, 1 oz outer / 0.5 oz inner, JLC04161H-7628 (JLCPCB default). Rules: JLCPCB V3 1 oz (RobotBoardV1.kicad_dru).",
    "Standard PCBA, every SMT part on top. JLCPCB fits the THT parts except F703 (hand-fit, bonded to R723). JLCPCB adds the panel rails.",
    "ASSUMED A1: two power boards, J1802 front / J1803 rear. One board: delete J1803 and the rear parts (bottom right).",
    "H7 = NUCLEO-H755ZI-Q (H1503) on four Zio sockets J1502-J1505 (hand-fit, 8.5 mm; Nucleo as the jig). Nothing else under it. JP2 ON 3-4 (VIN).",
    "ASSUMED A7: BRAKE_RELEASE on TCA9535 P03. A8: e-stop wiring as Draft6 on J701. A9: the 2.5in TFT on J1901 (another display: J1901 pinout only).",
    "A2, A3, A5, A6: no effect on this board's layout (the contactor, bus bars and wheel current are off the board).",
    "Board 300 x 160 mm (the Owner's yes, 2026-12-26). MH1-MH6: M3, unplated, no copper (chassis bonding not decided); MH2/MH3 interior. Keep the ST-LINK plug corridor clear.",
    "Builder ASSUMED: ESP32 antenna on the board at the top edge (no overhang); no copper under it or 15 mm each side, any layer.",
    "Star ground is OFF the board, at the pack-negative bus bar (spec): J101 pin 2 is this board's return to it.",
    "Draft11: D1002 (V10P10, TO-277A) pads 1, 2 = anode (PUMP_LO), 3 = tab = cathode (PUMP_PWR). ES2D (SMB) for the S2M/ES1D/ES2D group.",
    "Draft11: wheel-sensor ports J2001 (top) and J2002-J2004 (vertical since MainBoardPlacement), Micro-Fit 1x4: 1 PWR, 2 SIG, 3 spare, 4 GND. F101/F1001 ATO holders HAND-FIT.",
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
# MainBoardPlacement: Layout2's own board (layout2_seed.json, read at 90d4029, the MainBoardNucleo commit). Every part
# that still exists keeps its Layout2 spot, including the stage-2 moves; new parts and new footprints that don't fit
# their old spot are auto-placed.
SEED_FILE = os.path.join(HERE, "layout2_seed.json")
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
# MainBoardPlacement: the stage-2 parts above are already at their Layout2 spots in layout2_seed.json: keep them there
# (SERVE_OVERRIDE still sets what the proximity check measures them against).
SEED_SKIP = set()
# MainBoardPlacement (checker, MainBoardNucleo fix pass): U1201's output network close to its OUT pin (pin 3):
# R1212 (1R ESR) at the pin, and both 22 uF caps (C1202, now 1210; C1205, new) at R1212's 3V3M_ESR end.
_U1201 = _BYROLE["U_3V3_MOTOR"] if "U_3V3_MOTOR" in _BYROLE else "U1201"
SERVE_OVERRIDE[_BYROLE["R_3V3M_ESR"]] = ("3V3_MOTOR", _U1201, ["3"])
for _c in ("C1202", "C1205"):
    SERVE_OVERRIDE[_c] = ("3V3M_ESR", _BYROLE["R_3V3M_ESR"], ["2"])
SEED_SKIP |= {"C1202"}                    # its 0805 spot is too small for the 1210 and not on 3V3M_ESR's end
PROX_LIMIT.update({"C1202": 6.0, "C1205": 6.0})   # two 1210s on one 0603 pad: the chain limit
# MainBoardPlacement: the H7Main charger window (U802-U804, new to the board) goes beside the CHG_INH_N parts that are
# already placed (R801, C801, D802 in the old module area), not in sheet 8's zone at the J801 edge
for _u in ("U802", "U803", "U804"):
    ANCHOR_TARGET[_u] = (121.0, 100.0)
# Parts whose served pin is gone (as Draft12's seed did for moved nets): re-placed by the placer, not seeded.
# - R802 (CHG_INH_N pull-up): H7Main moved its reader from U703 to the new window U802/U803.
# - The series parts that served only J1501 (J1501 is gone): R1504-R1510, R1521, R1522. Their only anchor now is a
#   Zio socket, so they go to the socket pin (low 0603s at the Nucleo's edge or under it).
SEED_SKIP |= {"R802", "R801", "C801", "D802"}     # CHG_INH_N's pull-up, filter R and C, clamp: with U802/U803
for _r, _q in PART.items():
    if len(_q["pins"]) != 2 or _r[0] not in "RC":
        continue
    _anch = {_a for _n in set(_q["pins"].values()) - {"GND", "NC", "MOD_3V3", "3V3", "3V3_PERIPH"}
             for _a, _qa in PART.items() if len(_qa["pins"]) >= 3 and not _a.startswith(("H", "TP"))
             and not _qa["fp"].split(":")[-1].startswith("ModeLink") and _n in _qa["pins"].values()}
    if _anch and _anch <= {_BYROLE[k] for k in ZIO_AT}:
        SEED_SKIP.add(_r)
# ... and the parts that only hang off those (no anchor on their nets): R1530/R1531 (1M across MB_M / PACK_M) and the
# strap pair R1558/R1559 on H7_STRAP go with their series resistor to the socket end
_moved = set(SEED_SKIP)
for _r, _q in PART.items():
    if len(_q["pins"]) != 2 or _r in SEED_SKIP:
        continue
    _loc = set(_q["pins"].values()) - {"GND", "NC", "MOD_3V3", "3V3", "3V3_PERIPH"}
    if any(_n in _qa["pins"].values() for _n in _loc for _a, _qa in PART.items()
           if len(_qa["pins"]) >= 3 and not _qa["fp"].split(":")[-1].startswith("ModeLink")):
        continue
    if any(_n in PART[_m]["pins"].values() for _n in _loc for _m in _moved if _m[0] in "RC" and len(PART[_m]["pins"]) == 2
           and not set(PART[_m]["pins"].values()) & {"CHG_INH_N"}):
        SEED_SKIP.add(_r)
# R602 (the heartbeat 3-pad) keeps its Layout2 spot at the watchdog's AC coupling: as a support part its nearest anchor
# pin would be the ESP32's GPIO4, its DNP mode-A side, 78 mm away. Measured against C601's HEARTBEAT_SEL pad instead.
SERVE_OVERRIDE["R602"] = ("HEARTBEAT_SEL", "C601", [k for k, v in PART["C601"]["pins"].items() if v == "HEARTBEAT_SEL"])
# Buck output caps: at their inductor's output pad (NUC_VIN's only anchor is the Nucleo's VIN pin; 5V_AUX's are the
# CAN chip and the LDO), so the power loop stays short
for _c, _l in (("C2105", "L2101"), ("C2106", "L2101"), ("C2111", "L2102"), ("C2112", "L2102")):
    SERVE_OVERRIDE[_c] = ([v for v in PART[_c]["pins"].values() if v != "GND"][0], _l, ["2"])
# J2002-J2004 sit 1.96 mm right of their Layout2 pad row (vertical part, above): the stage-2 cable-side parts that stay
# put end up a little past the 8 mm connector limit. Measured on this build; the parts are where stage 2 put them.
PROX_LIMIT.update({"D2003": 10.0, "D2004": 10.0, "D2012": 10.0, "R2034": 10.0})
PROX_LIMIT[_BYROLE["DZ_WS4_PWR"]] = 20.0
# MainBoardPlacement: the bumper pull-ups (10k to MOD_3V3) sit at the Nucleo end, beside the 10k series R, not at the
# left-edge connector: BUMPn_IN is one node either way, and MOD_3V3 then needn't cross the board (report, open question)
for _k in (1, 2):
    _pu = [r for r, q in PART.items() if set(q["pins"].values()) == {"BUMP%d_IN" % _k, "MOD_3V3"}][0]
    _ser = [r for r, q in PART.items() if set(q["pins"].values()) == {"BUMP%d_IN" % _k, "N_BUMP%d" % _k}][0]
    SERVE_OVERRIDE[_pu] = ("BUMP%d_IN" % _k, _ser, [k for k, v in PART[_ser]["pins"].items() if v == "BUMP%d_IN" % _k])
# Stage 2: one exception. D2013, the DNP 15 V clamp on WS4_PWR, can't get within 8 mm of J2004's pin 1: that edge holds
# R2035 / C2016 / D2005 (WS4's cable-side parts, now within limits) and the U1902 / J1902 programming cluster, which the
# lead keeps where it is. Measured 17.4 mm on the Layout2 build. (D2005's exception, accepted by the lead because R2035,
# the 10k at J2004, takes the ESD hit, wasn't needed in the end: with the PTCs back at their LDOs it sits at 2.9 mm.)
PROX_LIMIT[_BYROLE["DZ_WS4_PWR"]] = max(18.0, PROX_LIMIT.get(_BYROLE["DZ_WS4_PWR"], 0))   # MainBoardPlacement: 20, above
SEEDED, SAME_SPOT, RESEATED = [], [], []
# MainBoardPlacement: parts with an unchanged footprint first, then the ones with a new footprint (a bigger new
# footprint seeded first could block an unchanged neighbour: R1541's 3-pad did, against U501)
_seed = json.load(open(SEED_FILE))
for _r, (_x, _y, _rot, _fp) in sorted(_seed.items(), key=lambda kv: (kv[0] in PART and PART[kv[0]]["fp"].split(":")[-1]
                                                                    != kv[1][3], kv[0])):
    if _r not in PART or _r in PLACED or _r in _matched_cells or _r in SEED_SKIP:
        continue
    set_pose(_r, _x, _y, _rot)
    _box = court_bbox(FPS[_r])
    _clash = occ[g(_box[1]) + 1:gc(_box[3]) - 1, g(_box[0]) + 1:gc(_box[2]) - 1].any()
    if PART[_r]["fp"].split(":")[-1] != _fp and _clash:
        RESEATED.append(_r)                       # new footprint that doesn't fit the old spot: auto-placed
        continue
    if _clash:
        raise SystemExit("seed: %s overlaps a placed part at its seed spot: %s" % (_r, [k for k, b in PLACED.items()
                         if b[0] < _box[2] and _box[0] < b[2] and b[1] < _box[3] and _box[1] < b[3]]))
    PLACED[_r] = _box
    PGAP[_r] = gap_of(_r)
    mark(_box, PGAP[_r])
    (SEEDED if PART[_r]["fp"].split(":")[-1] == _fp else SAME_SPOT).append(_r)
print("MainBoardPlacement: not seeded, re-placed: %s" % sorted(SEED_SKIP))
print("MainBoardPlacement seed (from Layout2): %d parts at their seed spots; new footprint on the same centre: %s; re-placed: %s; "
      "new parts: %s" % (len(SEEDED), SAME_SPOT, sorted(RESEATED + list(SEED_SKIP)),
      sorted(r for r in PART if r not in PLACED and r not in RESEATED and r not in SEED_SKIP
             and r not in _matched_cells)))
