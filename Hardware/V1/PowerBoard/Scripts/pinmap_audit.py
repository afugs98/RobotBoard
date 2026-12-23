"""Draft6 symbol-to-pad audit table (lead, after the main board's TO-277A anode/cathode swap). Read by check_netlist.py
(sections G and H) and mirrored in the README's "Pin-map audit" table.

For each audited part:
  names: symbol pin number -> (datasheet pin name, the KiCad symbol's own name for that pin). check_netlist compares
         the symbol's names (from the netlist's libparts) with the second field, so a symbol whose pins are numbered
         differently from the datasheet fails.
  pads:  footprint pad number -> where the datasheet puts that pin, as a box the pad's copper centre must sit in
         (footprint coordinates, mm, top view, y down, as KiCad draws it, pin 1 top-left). This catches a footprint
         whose pads are numbered differently from the datasheet (the TO-277A failure). Boxes come from the datasheet's
         pinout drawing (pin order and side) and its land/package drawing (pitch), not from the footprint.
  doc:   datasheet and page.
refs may name a design.py role as "ROLE:<role>" (parts added in Draft6, whose refs are assigned by the script).
NC_OK: pads allowed to have no net, each with its reason. Every other numbered pad must be on a real net (section G).
"""


def _dual_row(n, pitch, tol=None):
    """SOIC/TSSOP/SOT-23 style top view: 1..n/2 down the left side, then up the right side."""
    tol = tol if tol is not None else pitch / 3
    half = n // 2
    out = {}
    for i in range(half):
        y = (i - (half - 1) / 2) * pitch
        out[str(i + 1)] = (-9, -0.3, y - tol, y + tol)
        out[str(n - i)] = (0.3, 9, y - tol, y + tol)
    return out


def _sot23_5():
    # SOT-23-5 (DBV): 1, 2, 3 down the left at 0.95 mm; 4 bottom right, 5 top right (no pin opposite 2)
    t = 0.3
    return {"1": (-9, -0.3, -0.95 - t, -0.95 + t), "2": (-9, -0.3, -t, t), "3": (-9, -0.3, 0.95 - t, 0.95 + t),
            "4": (0.3, 9, 0.95 - t, 0.95 + t), "5": (0.3, 9, -0.95 - t, -0.95 + t)}


def _qfn(per_side, pitch, edge, tol=0.15):
    """QFN top view, pin 1 at the top of the left side, counter-clockwise; last pad = exposed pad at the centre."""
    out = {}
    span = (per_side - 1) / 2 * pitch
    for i in range(per_side):
        d = -span + i * pitch
        out[str(1 + i)] = (-edge - 0.6, -edge + 0.6, d - tol, d + tol)                     # left, top to bottom
        out[str(1 + per_side + i)] = (d - tol, d + tol, edge - 0.6, edge + 0.6)            # bottom, left to right
        out[str(1 + 2 * per_side + i)] = (edge - 0.6, edge + 0.6, -d - tol, -d + tol)      # right, bottom to top
        out[str(1 + 3 * per_side + i)] = (-d - tol, -d + tol, -edge - 0.6, -edge + 0.6)    # top, right to left
    out[str(4 * per_side + 1)] = (-0.3, 0.3, -0.3, 0.3)
    return out


SON_PADS = {"1": (-4, -2, -1.905 - 0.3, -1.905 + 0.3), "2": (-4, -2, -0.635 - 0.3, -0.635 + 0.3),
            "3": (-4, -2, 0.635 - 0.3, 0.635 + 0.3), "4": (-4, -2, 1.905 - 0.3, 1.905 + 0.3),
            "5": (-0.5, 3.5, -0.5, 0.5)}        # drain: the whole right side, centred
HSOF_PADS = {"1": (-6.5, -4.5, -4.6, -3.8),      # gate: the end lead of the lead row
             "2": (-6.5, -3.0, -0.5, 1.5),       # source: leads 2-8 merged (centre of the comb)
             "3": (0.5, 6.0, -1.0, 1.0)}         # drain tab: opposite side
SMC_PADS = {"1": (-5, -2, -0.5, 0.5), "2": (2, 5, -0.5, 0.5)}

PARTS = [
    dict(refs="U401 U501", part="DRV8701E", pkg="VQFN-24 RGE (4 x 4)",
         fp="Texas_RGE0024H_VQFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm",
         doc="TI SLVSCX5B p3 (pinout, DRV8701E) and p4 (Pin Functions)",
         names={"1": ("VM", "VM"), "2": ("VCP", "VCP"), "3": ("CPH", "CPH"), "4": ("CPL", "CPL"), "5": ("GND", "GND"),
                "6": ("VREF", "VREF"), "7": ("AVDD", "AVDD"), "8": ("DVDD", "DVDD"), "9": ("nFAULT", "nFAULT"),
                "10": ("SNSOUT", "SNSOUT"), "11": ("SO", "SO"), "12": ("IDRIVE", "IDRIVE"),
                "13": ("nSLEEP", "nSLEEP"), "14": ("EN", "EN"), "15": ("PH", "PH"), "16": ("GND", "GND"),
                "17": ("GH1", "GH1"), "18": ("SH1", "SH1"), "19": ("GL1", "GL1"), "20": ("SN", "SN"),
                "21": ("SP", "SP"), "22": ("GL2", "GL2"), "23": ("SH2", "SH2"), "24": ("GH2", "GH2"),
                "25": ("PPAD (GND)", "PAD")},
         pads=_qfn(6, 0.5, 1.962)),
    dict(refs="U101", part="INA240A1", pkg="TSSOP-8 PW", fp="TSSOP-8_4.4x3mm_P0.65mm",
         doc="TI SBOS662C p3 (Figure 6-1, Table 6-1, PW column)",
         names={"1": ("NC (to GND or open)", "GND"), "2": ("IN+", "+"), "3": ("IN-", "-"), "4": ("GND", "GND"),
                "5": ("VS", "V+"), "6": ("REF2", "REF2"), "7": ("REF1", "REF1"), "8": ("OUT", "")},
         pads=_dual_row(8, 0.65)),
    dict(refs="U201", part="TPS7A4001", pkg="MSOP-8 PowerPAD DGN", fp="TI_DGN0008B_Land",
         doc="TI SBVS162B p3 (pinout, Pin Functions); land p22",
         names={"1": ("OUT", "OUT"), "2": ("FB", "FB"), "3": ("NC", "NC"), "4": ("GND", "GND"), "5": ("EN", "EN"),
                "6": ("NC", "NC"), "7": ("NC", "NC"), "8": ("IN", "IN"), "9": ("PowerPAD (GND)", "GND")},
         pads=dict(_dual_row(8, 0.65), **{"9": (-0.3, 0.3, -0.3, 0.3)})),
    dict(refs="U102 U204 U402 U502", part="TLV7021", pkg="SOT-23-5 DBV", fp="SOT-23-5",
         doc="TI SLVSDM5F p3 (Pin Functions, SOT-23 column)",
         names={"1": ("OUT", ""), "2": ("VEE", "V-"), "3": ("IN+", "+"), "4": ("IN-", "-"), "5": ("VCC", "V+")},
         pads=_sot23_5()),
    dict(refs="U103 U202 U203", part="SN74LVC1G07", pkg="SOT-23-5 DBV", fp="SOT-23-5",
         doc="TI SCES296AG p3 (Pin Functions, DBV column)",
         names={"1": ("NC", "NC"), "2": ("A", ""), "3": ("GND", "GND"), "4": ("Y", ""), "5": ("VCC", "VCC")},
         pads=_sot23_5()),
    dict(refs="ROLE:U_LIM_MONO", part="SN74LVC1G123 (AT_LIMIT_N stretcher)", pkg="VSSOP-8 DCU", fp="TI_DCU0008A_Land",
         doc="TI SCES586E p3 (Figure 4-2 DCU, Table 4-1); land p27",
         names={"1": ("A", "~{A}"), "2": ("B", "B"), "3": ("CLR", "~{CLR}"), "4": ("GND", "GND"), "5": ("Q", "Q"),
                "6": ("Cext", "Cext"), "7": ("Rext/Cext", "RCext"), "8": ("VCC", "VCC")},
         pads=_dual_row(8, 0.5)),
    dict(refs="ROLE:U_LIM_BUF", part="SN74LVC1G06 (AT_LIMIT_N)", pkg="SOT-23-5 DBV", fp="SOT-23-5",
         doc="TI SCES295AB p3 (Pin Functions, DBV column)",
         names={"2": ("A", ""), "3": ("GND", "GND"), "4": ("Y", ""), "5": ("VCC", "VCC")},   # KiCad's symbol has no pin 1 (NC)
         pads=_sot23_5()),
    dict(refs="Q401 Q403 Q405 Q406 Q501 Q503 Q505 Q506", part="NTMFS5C628NL (ASSUMED H2b) / CSD18540Q5B fallback",
         pkg="SON 5 x 6 (onsemi DFN5 488AA / TI Q5B), dual land", fp="SON5x6_DualLand_NTMFS5C628NL_CSD18540Q5B",
         doc="onsemi NTMFS5C628NL/D Rev 3 p1 (S 1,2,3; G 4; D 5) and p6 (488AA land); "
             "TI SLPS488B p1 (Top View: S 1-3, G 4, D 5-8 and pad) and p9 (land)",
         names={"1": ("S", "S"), "2": ("S", "S"), "3": ("S", "S"), "4": ("G", "G"), "5": ("D (pad; CSD pins 5-8)", "D")},
         pads=SON_PADS),
    dict(refs="Q402 Q404 Q502 Q504", part="IPT007N06N", pkg="TOLL PG-HSOF-8-1", fp="Infineon_PG-HSOF-8-1",
         doc="Infineon IPT007N06N Rev 2.3 p1 (Gate pin 1, Source pins 2-8, Drain tab)",
         names={"1": ("G (pin 1)", "G"), "2": ("S (pins 2-8)", "S"), "3": ("D (tab)", "D")},
         pads=HSOF_PADS),
    dict(refs="D101 D102", part="SMDJ30A (TVS, unidirectional)", pkg="SMC DO-214AB", fp="D_SMC",
         doc="JKSEMI SMDJ series p1 (symbol: cathode, anode) and p5 (DO-214AB outline). Cathode = banded end is the "
             "DO-214 convention; JKSEMI's drawing shows no band: TO CONFIRM on the reel",
         names={"1": ("K (cathode, to VBUS)", "K"), "2": ("A (anode, to GND)", "A")},
         pads=SMC_PADS, mark="cathode bar on pad 1's side (F.SilkS and F.Fab)"),
    dict(refs="J301", part="Micro-Fit 3.0 43045-2412", pkg="2 x 12 vertical, 3.00 mm", fp="MicroFit3_43045-2412_2x12_JLC2oz",
         doc="Molex 43045 drawing NOT in our set (molex.com did not serve it 2026-12-23): numbering is KiCad's stock "
             "Molex footprint's (1-12 on the row away from the pegs, 13 under 1). TO CONFIRM",
         names={str(i): ("circuit %d" % i, "Pin_%d" % i) for i in range(1, 25)},
         pads=dict({str(i + 1): (3 * i - 0.3, 3 * i + 0.3, -0.3, 0.3) for i in range(12)},
                   **{str(i + 13): (3 * i - 0.3, 3 * i + 0.3, 2.7, 3.3) for i in range(12)})),
]

NC_OK = {
    ("ROLE:U_LIM_BUF", "1"): "SN74LVC1G06 NC (SCES295AB p3: not connected; KiCad's symbol has no pin 1)",
    ("U103", "1"): "SN74LVC1G07 NC (SCES296AG p3: not connected)",
    ("U202", "1"): "SN74LVC1G07 NC (SCES296AG p3: not connected)",
    ("U203", "1"): "SN74LVC1G07 NC (SCES296AG p3: not connected)",
    ("U201", "3"): "TPS7A4001 NC (SBVS162B p3: leave open or tie to GND)",
    ("U201", "6"): "TPS7A4001 NC (SBVS162B p3: leave open or tie to GND)",
    ("U201", "7"): "TPS7A4001 NC (SBVS162B p3: leave open or tie to GND)",
}
