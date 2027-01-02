"""Draft11: symbol-pin-to-pad audit and the explicit no-connect list.  Read by check_netlist.py.

AUDIT: one row per part group whose symbol pins map to package pads non-trivially (diodes, transistors,
regulators and power ICs, the relay, the SC-70 logic, the connectors whose numbering needs care).
  sel     which parts (all keys must match): lib, fp (footprint name), value (prefix), refs
  pads    footprint pad -> what the maker's datasheet says sits on it.  The check compares, pad by pad:
            "K"          the netlist pin function (symbol pin name), after ALIAS
            "OE:input"   the symbol pin is unnamed (74xGxx, logic shapes): the netlist pin type must match
            "=PACK_IN"   the net itself (relay contacts, connectors): an independent copy, not from design.py
          and the footprint's numbered copper pads must be exactly these.
  footprint  (optional) the footprint the package needs, where the package itself was the finding
  src     datasheet file in Jobs/2026-12-RobotBoard/Datasheets/ and PDF page
  result  OK, FIXED (Draft11) or OPEN, with the reason
Datasheet pages are PDF page numbers.  "KiCad" means KiCad 10.0.6's stock footprint library.
"""

ALIAS = {"VI": "VIN", "IN": "VIN", "VO": "VOUT", "OUT": "VOUT", "PAD": "EP", "IO1": "I/O1", "IO2": "I/O2"}

AUDIT = [
    # ------------------------------------------------------------------ diodes
    dict(sel=dict(refs=["D1002"]), package="TO-277A", footprint="TO-277A", pads={"1": "A", "2": "A", "3": "K"},
         src="Vishay-V10P10.pdf p1 (pinout: anode 1, anode 2, cathode = tab)",
         result="FIXED (Draft11): was 1 = K, 2 = A on a 2-pin symbol, so PUMP_PWR and PUMP_LO met on the "
                "anode pads and the tab (pad 3) had no net. Now project symbol V10P10: 1, 2 = A (PUMP_LO), 3 = K "
                "(PUMP_PWR)."),
    dict(sel=dict(fp="Diode_SMD:D_SOD-123", value="BZT52C"), package="SOD-123", pads={"1": "K", "2": "A"},
         src="Diodes-ds18004-BZT52C.pdf p1 (\"Polarity: Cathode Band\"); KiCad D_SOD-123 pad 1 = cathode",
         result="OK"),
    dict(sel=dict(fp="Diode_SMD:D_SOD-323", value="BAS416"), package="SOD-323", pads={"1": "K", "2": "A"},
         src="Nexperia BAS416 sheet refused (HTTP 403, not worked around); SOD-323 band = cathode, KiCad pad 1 = K",
         result="OK by package convention; maker sheet not read"),
    dict(sel=dict(lib="Diode:BAT54S"), package="SOT-23", pads={"1": "A", "2": "K", "3": "COM"},
         src="Diodes-BAT54-A-C-S.pdf p1 (BAT54S top view: pin 1 anode, pin 2 cathode, pin 3 common)",
         result="OK"),
    dict(sel=dict(refs=["D715", "D803"]), package="SMA", pads={"1": "K", "2": "A"},   # D803: ChargerOpto D_CHG_NEG, same part
         src="onsemi-SS16.pdf p1, p4 (SMA; \"pin 1. cathode (polarity band)\")", result="OK"),
    dict(sel=dict(fp="Diode_SMD:D_SMA", value="SMAZ"), package="SMA", pads={"1": "K", "2": "A"},
         src="Diodes-SMAZ5V1-SMAZ39.pdf p1 (\"Polarity: Cathode Notch or Cathode Band\")", result="OK"),
    dict(sel=dict(value="ES2D"), package="SMB", footprint="D_SMB", pads={"1": "K", "2": "A"},
         src="onsemi-ES2D.pdf p1 (SMB, case 403AF, \"color band denotes cathode\")",
         result="FIXED (Draft11): pin map was right, but the footprint was SMA; now D_SMB. Draft11 line merge: "
                "the S2M pair (D709, D717; also SMB, onsemi-S2M.pdf p1) and the ES1D group (SMA) are now ES2D"),
    dict(sel=dict(fp="Diode_SMD:D_SMB", value="SMBJ"), package="SMB", pads={"1": "K", "2": "A"},
         src="Vishay-SMBJ.pdf p1 (\"for unidirectional types the band denotes cathode\")", result="OK"),
    dict(sel=dict(fp="Diode_SMD:D_SMC", value="SMCJ"), package="SMC", pads={"1": "K", "2": "A"},
         src="Vishay-SMCJ.pdf p1 (\"for unidirectional types the band denotes cathode\")", result="OK"),
    dict(sel=dict(lib="Device:LED"), package="LED 0603", pads={"1": "K", "2": "A"},
         src="no part chosen; KiCad LED_0603_1608Metric pad 1 = cathode",
         result="OK by KiCad convention; check the LED's cathode mark when it is picked"),
    dict(sel=dict(lib="Power_Protection:USBLC6-2SC6"), package="SOT-23-6",
         pads={"1": "I/O1", "2": "GND", "3": "I/O2", "4": "I/O2", "5": "VBUS", "6": "I/O1"},
         src="ST-USBLC6-2.pdf p1 (functional diagram, top view)", result="OK"),
    dict(sel=dict(lib="Power_Protection:NUP2105L"), package="SOT-23", pads={"1": "K", "2": "K", "3": "A"},
         src="onsemi-NUP2105L.pdf p1 (Rev. 13: pins 1, 2 = the two lines, pin 3 = common, to GND)",
         result="OK (MainBoardNucleo)"),
    dict(sel=dict(lib="Device:D_TVS"), package="SOD-523", pads={"1": "A1", "2": "A2"},
         src="bidirectional TVS: no polarity; part TO PICK (MainBoardNucleo fix pass, ESD footprints, DNP)",
         result="OK: either way round"),
    dict(sel=dict(lib="RobotBoardV1:ModeLink3"), package="ModeLink_3Pad_0603_FitA / _FitB (project)",
         pads={"1": "A", "2": "C", "3": "B"},
         src="project footprints RobotBoardV1.pretty/ModeLink_3Pad_0603_FitA and _FitB (same copper: pads 1, 2, 3 in a "
             "row; 1-2 = A, 2-3 = B; paste and origin on the build mode's pair)",
         result="OK (MainBoardNucleo fix pass; fix 2 variants)"),
    # ------------------------------------------------------------------ transistors
    # MainBoardNucleo fix 2: the BSS138 row is gone (Q704 and Q729 moved to the Q_NMOS_GSD 60 V logic-level line)
    dict(sel=dict(lib="Transistor_FET:DMN10H220L"), package="SOT-23", pads={"1": "G", "2": "S", "3": "D"},
         src="Diodes-DMN10H220L.pdf p1 (pin-out, top view)", result="OK"),
    dict(sel=dict(lib="Transistor_FET:Q_NMOS_GSD"), package="SOT-23", pads={"1": "G", "2": "S", "3": "D"},
         src="part TBD; the industry SOT-23 FET pinout, as onsemi-2N7002L.pdf p1 and Diodes-DMN10H220L.pdf p1",
         result="OK; the part picked must be G-S-D"),
    dict(sel=dict(lib="Transistor_BJT:MMBT3904"), package="SOT-23", pads={"1": "B", "2": "E", "3": "C"},
         src="onsemi-MMBT3904.pdf p1 (1 base, 2 emitter, 3 collector)", result="OK"),
    dict(sel=dict(lib="Transistor_FET:BSS84"), package="SOT-23", pads={"1": "G", "2": "S", "3": "D"},
         src="onsemi-BSS84.pdf p1 (marking diagram: 1 gate, 2 source, 3 drain); Nexperia sheet refused (403)",
         result="OK"),
    dict(sel=dict(lib="Transistor_FET:Q_PMOS_GSD", value="P-FET"), package="SOT-23",
         pads={"1": "G", "2": "S", "3": "D"},
         src="Diodes-ZXMP6A13F.pdf p1 (pin-out, top view; the candidate for Q401/Q702/Q722, same pinout assumed "
             "for Q1501 TBD)", result="OK"),
    dict(sel=dict(lib="Transistor_FET:Q_PMOS_GSD", value="AO3401A"), package="SOT-23",
         pads={"1": "G", "2": "S", "3": "D"}, src="AOS-AO3401A.pdf p1 (top view)", result="OK"),
    dict(sel=dict(lib="Transistor_FET:Q_PMOS_GDS", fp="Package_TO_SOT_SMD:TO-252-2"), package="DPAK (TO-252)",
         pads={"1": "G", "2": "D", "3": "S"},
         src="Vishay-SQD50P06-15L.pdf p1 (TO-252 top view G-D-S, drain connected to tab); KiCad TO-252-2 pad 2 "
             "= tab", result="OK; Q708 and Q1101 (TBD) must also be G-D-S with the drain on the tab"),
    dict(sel=dict(lib="Transistor_FET:Q_NMOS_SSSGD_AvalancheRated"), package="PDFN5x6 (TDSON-8-1)",
         pads={"1": "S", "2": "S", "3": "S", "4": "G", "5": "D"},
         src="HUAYI-HYG025N06LS1C2-viaLCSC.pdf p1 (PDFN8L 5x6: S S S G, pin 1 marked; drain pins 5-8 and pad); "
             "KiCad TDSON-8-1 joins 5-8 and the pad as pad 5",
         result="OK (land pattern vs TDSON-8-1 still TO VERIFY)"),
    dict(sel=dict(lib="Transistor_FET:BUK9M120-100EX"), package="LFPAK33",
         pads={"1": "S", "2": "S", "3": "S", "4": "G", "5": "D"},
         src="Nexperia-BUK9M120-100EX-viaLCSC.pdf p2 (pinning: 1-3 S, 4 G, mb D); KiCad LFPAK33 pad 5 = mb",
         result="OK"),
    # ------------------------------------------------------------------ regulators and power ICs
    dict(sel=dict(lib="RobotBoardV1:LMR36520ADDAR"), package="HSOIC-8 (DDA)",
         pads={"1": "PGND", "2": "VIN", "3": "EN", "4": "PG", "5": "FB", "6": "VCC", "7": "BOOT", "8": "SW",
               "9": "EP"}, src="TI-LMR36520.pdf p4 (Table 5-1)", result="OK"),
    dict(sel=dict(lib="Regulator_Linear:AP2112K-3.3"), package="SOT-23-5",
         pads={"1": "VIN", "2": "GND", "3": "EN", "4": "NC", "5": "VOUT"},
         src="Diodes-AP2112.pdf p2 (pin descriptions, SOT25)", result="OK"),
    dict(sel=dict(lib="Regulator_Linear:LM2936-3.3"), package="SOT-223",
         pads={"1": "IN", "2": "GND", "3": "OUT"},
         src="TI-LM2936.pdf p3 (DCY: 1 IN, 2 and 4 (tab) GND, 3 OUT); KiCad SOT-223-3_TabPin2 tab = pad 2",
         result="OK"),
    dict(sel=dict(lib="Regulator_Linear:TPS7A4101DGN", value="TPS7A4001"), package="HVSSOP-8 (DGN0008B)",
         footprint="Texas_DGN0008B_VSSOP-8-1EP_3x3mm_P0.65mm_EP2x3mm_Mask1.88x1.98mm_ThermalVias",
         pads={"1": "OUT", "2": "FB", "3": "NC", "4": "GND", "5": "EN", "6": "NC", "7": "NC", "8": "IN", "9": "GND"},
         src="TI-TPS7A4001.pdf p3 (DGN: 1 OUT, 2 FB, 3/6/7 NC, 4 GND, 5 EN, 8 IN, PowerPAD to GND) and p21-p23 "
             "(package DGN0008B); KiCad's TPS7A4101DGN symbol has the same pins and the DGN0008B footprint",
         result="OK (new in Draft11: the wheel-sensor LDOs)"),
    dict(sel=dict(lib="Power_Management:TPS2116DRL"), package="SOT-583-8",
         pads={"1": "GND", "2": "VOUT", "3": "VIN1", "4": "PR1", "5": "MODE", "6": "VIN2", "7": "VOUT", "8": "ST"},
         src="TI-TPS2116.pdf p3 (pin functions)", result="OK"),
    dict(sel=dict(lib="Power_Management:TPS22917DBV"), package="SOT-23-6",
         pads={"1": "VIN", "2": "GND", "3": "ON", "4": "CT", "5": "QOD", "6": "VOUT"},
         src="TI-TPS22917.pdf p4 (DBV pin functions)", result="OK"),
    dict(sel=dict(lib="Power_Management:LM74700"), package="SOT-23-6",
         pads={"1": "VCAP", "2": "GND", "3": "EN", "4": "CATHODE", "5": "GATE", "6": "ANODE"},
         src="TI-LM74700-Q1.pdf p3 (DBV)", result="OK"),
    dict(sel=dict(lib="Driver_FET:UCC27511ADBV"), package="SOT-23-6",
         pads={"1": "VDD", "2": "OUTH", "3": "OUTL", "4": "GND", "5": "IN-", "6": "IN+"},
         src="TI-UCC27511A.pdf p3 (DBV)", result="OK"),
    dict(sel=dict(lib="Power_Supervisor:TPS3808DBV"), package="SOT-23-6",
         pads={"1": "RESET", "2": "GND", "3": "MR", "4": "CT", "5": "SENSE", "6": "VDD"},
         src="TI-TPS3808.pdf p4 (DBV, Table 5-1)", result="OK"),
    # ------------------------------------------------------------------ relay
    dict(sel=dict(lib="Relay:G5V-2"), package="G5V-2 (DIP-16 grid, 8 pins)",
         pads={"1": "=K1_COIL_HI", "16": "=K1_COIL_LO", "4": "=STOP_RET", "8": "=K1_HOLD", "6": "=NC",
               "13": "=STOP_RET", "9": "=CHAIN_K", "11": "=NC"},
         src="Omron-G5V-2.pdf p4 (bottom view: coil 1, 16; pole A COM 4, NC 6, NO 8; pole B COM 13, NC 11, NO 9)",
         result="OK: the hold (K1_HOLD) and CHAIN_K are on the NO contacts, both COMs on STOP_RET"),
    # ------------------------------------------------------------------ Draft12 additions
    dict(sel=dict(value="BAT41ZFILM"), package="SOD-123", pads={"1": "K", "2": "A"},
         src="ST-BAT41.pdf p1 (SOD123 outline drawing: K at the band end); KiCad D_SOD-123 pad 1 = cathode",
         result="OK (new in Draft12: the wheel LDOs' OUT-to-IN Schottkys)"),
    dict(sel=dict(lib="Transistor_FET:2N7002"), package="SOT-23", pads={"1": "G", "2": "S", "3": "D"},
         src="JSCJ-2N7002-C8545-viaLCSC.pdf p1 (1 GATE, 2 SOURCE, 3 DRAIN; VGS +-20 V)",
         result="OK (Draft12: the 2N7002 line is back for Q711, Q714, Q716, Q717; checker S3)"),
    dict(sel=dict(lib="74xGxx:74LVC1G11"), package="SOT-23-6 (DBV)",
         pads={"1": "A:input", "2": "GND", "3": "B:input", "4": "Y:output", "5": "VCC", "6": "C:input"},
         src="TI-SN74LVC1G11.pdf p3, Table 4-1 (DBV: 1 A, 2 GND, 3 B, 4 Y, 5 VCC, 6 C)",
         result="OK (Draft12, checker nit 7: the 3-input ANDs, and the AND2s built from them)"),
    dict(sel=dict(lib="74xGxx:74LVC2G17"), package="SOT-23-6 (DBV)",
         pads={"1": "1A:input", "2": "GND", "3": "2A:input", "4": "2Y:output", "5": "VCC", "6": "1Y:output"},
         src="TI-SN74LVC2G17.pdf p3, Figure 4-1 and Table 4-1 (DBV: 1 1A, 2 GND, 3 2A, 4 2Y, 5 VCC, 6 1Y; the "
             "table's GND / 2A descriptions are swapped in TI's text, the pin numbers and the figure agree)",
         result="OK (Draft12, checker nit 7)"),
    # ------------------------------------------------------------------ SC-70 logic (Draft9 package swap)
    # Draft12 (checker nit 7): the rest of the safety logic, from the TI sheets in Datasheets/
    dict(sel=dict(lib="Comparator:TLV7031DBV"), package="SOT-23-5 (DBV), \"North West\" pinout",
         pads={"1": "OUT:output", "2": "V-", "3": "+", "4": "-", "5": "V+"},
         src="TI-TLV7031.pdf p3, Figure 4-1 (TLV70x1, not the S option: 1 OUT, 2 VEE, 3 IN+, 4 IN-, 5 VCC)",
         result="OK (Draft12)"),
    dict(sel=dict(lib="74xGxx:74LVC1G14"), package="SOT-23-5 (DBV)",
         pads={"1": "NC", "2": "A:input", "3": "GND", "4": "Y:output", "5": "VCC"},
         src="TI-SN74LVC1G14.pdf p4, Pin Functions (DBV: 1 N.C., 2 A, 3 GND, 4 Y, 5 VCC)", result="OK (Draft12)"),
    dict(sel=dict(lib="74xGxx:74AUP1G14"), package="SOT-23-5 (DBV)",
         pads={"1": "NC", "2": "A:input", "3": "GND", "4": "Y:output", "5": "VCC"},
         src="TI-SN74AUP1G14.pdf p3, Pin Functions (DBV: 1 N.C., 2 A, 3 GND, 4 Y, 5 VCC)", result="OK (Draft12)"),
    dict(sel=dict(lib="74xGxx:74AUP1G74"), package="VSSOP-8 (DCU)",
         pads={"1": "C", "2": "D", "3": "~{Q}", "4": "GND", "5": "Q", "6": "~{CLR}", "7": "~{PRE}", "8": "VCC"},
         src="TI-SN74AUP1G74.pdf p3, Pin Functions (VSSOP: 1 CLK, 2 D, 3 Q-bar, 4 GND, 5 Q, 6 CLR-bar, 7 PRE-bar, "
             "8 VCC). The check ignores the bar, so pads 3 and 5 are told apart only by the symbol's pin types",
         result="OK (Draft12)"),
    dict(sel=dict(lib="74xGxx:74LVC1G123"), package="VSSOP-8 (DCU)",
         pads={"1": "~{A}", "2": "B", "3": "~{CLR}", "4": "GND", "5": "Q", "6": "Cext", "7": "RCext", "8": "VCC"},
         src="TI-SN74LVC1G123.pdf p3, Pin Functions (1 A-bar, 2 B, 3 CLR-bar, 4 GND, 5 Q, 6 Cext, 7 Rext/Cext, 8 VCC)",
         result="OK (Draft12)"),
    dict(sel=dict(lib="74xGxx:74LVC1G0832"), package="SOT-23-6 (DBV)",
         pads={"1": "A:input", "2": "GND", "3": "B:input", "4": "Y:output", "5": "VCC", "6": "C:input"},
         src="TI-SN74LVC1G0832.pdf p3, Pin Functions (1 A, 2 GND, 3 B, 4 Y, 5 VCC, 6 C; Y = (A AND B) OR C)",
         result="OK (Draft12)"),
    dict(sel=dict(lib="74xGxx:74LVC1G32"), package="SOT-23-5 (DBV)",
         pads={"1": "A:input", "2": "B:input", "3": "GND", "4": "Y:output", "5": "VCC"},
         src="TI-SN74LVC1G32.pdf p3, Table 4-1 (DBV: 1 A, 2 B, 3 GND, 4 Y, 5 VCC; downloaded 2026-12-23)",
         result="OK (Draft12: back on U721, U901, U1717)"),
    dict(sel=dict(lib="74xGxx:74LVC1G125"), package="SC-70-5 (DCK)",
         pads={"1": "OE:input", "2": "A:input", "3": "GND", "4": "Y:tri_state", "5": "VCC"},
         src="TI-SN74LVC1G125.pdf p3 (DCK = DBV: 1 OE, 2 A, 3 GND, 4 Y, 5 VCC)", result="OK"),
    dict(sel=dict(refs=["J101"]), package="XT60PW-M", pads={"1": "=PACK_IN", "2": "=GND"},
         src="Amass-XT60PW-M-viaLCSC.pdf p2 (PCB layout: two contacts 7.20 mm apart; polarity not marked)",
         result="OPEN: the drawing doesn't say which contact is +. Pad 1 is + on this board; check the housing's "
                "moulded +/- against pad 1 before the first fit"),
    dict(sel=dict(refs=["J1802", "J1803"]), package="Micro-Fit 3.0 2x12 (43045-2400)",
         pads=dict([(str(i), "PIN%d" % i) for i in range(1, 25)]),
         src="KiCad footprint: pads 1-12 in one row, 13-24 in the other, as the Conn_02x12_Top_Bottom symbol; "
             "Molex sales drawing not reached (molex.com didn't answer)",
         result="OPEN (open item 40): numbering matches symbol to footprint; which row faces the board edge is to "
                "agree with the power board, and the Molex drawing is still to read"),
    dict(sel=dict(lib="Connector_Generic:Conn_01x04", fp="Molex_Micro-Fit_3.0_43650-0400_1x04_P3.00mm_Horizontal"),
         package="Micro-Fit 3.0 1x4 (43650-0400)", pads={"1": "PIN1", "2": "PIN2", "3": "PIN3", "4": "PIN4"},
         src="KiCad footprint: pads 1-4 in one row as the symbol; Molex drawing not reached. Wheel ports: 1 PWR, "
             "2 SIG, 3 spare, 4 GND = the ATS667's own order (Allegro-ATS667.pdf p2: 1 VCC, 2 VOUT, 3 TEST, 4 GND)",
         result="OK (J702 and, new in Draft11, the wheel-sensor port J2001; J2002-J2004 are vertical since "
                "MainBoardPlacement, next row)"),
    dict(sel=dict(lib="Connector_Generic:Conn_01x04", fp="Molex_Micro-Fit_3.0_43650-0415_1x04_P3.00mm_Vertical"),
         package="Micro-Fit 3.0 1x4 vertical (43650-0415)", pads={"1": "PIN1", "2": "PIN2", "3": "PIN3", "4": "PIN4"},
         src="KiCad footprint: pads 1-4 in one row as the symbol, the same row and pitch as the horizontal 43650-0400 "
             "(pad 1 at the origin, 3.00 mm pitch); Molex drawing not reached. Same ATS667 order as J2001",
         result="OK (MainBoardPlacement: wheel-sensor ports J2002-J2004 moved to the vertical part, placement study)"),
    dict(sel=dict(refs=["J1001"]), package="Mini-Fit Jr 2x1 (5569-02A2)", pads={"1": "=PUMP_PWR", "2": "=PUMP_LO"},
         src="KiCad footprint: pad 1 and pad 2 one per row; Molex drawing not reached",
         result="OK for the board; the pump cable must put + on pin 1"),
    dict(sel=dict(refs=["J301"]), package="USB-C 16P (HRO TYPE-C-31-M-12)",
         pads=dict([(n, f) for n, f in (("A1", "GND"), ("B1", "GND"), ("A12", "GND"), ("B12", "GND"),
                                         ("A4", "VBUS"), ("A9", "VBUS"), ("B4", "VBUS"), ("B9", "VBUS"),
                                         ("A5", "CC1"), ("B5", "CC2"), ("A6", "D+"), ("B6", "D+"), ("A7", "D-"),
                                         ("B7", "D-"), ("A8", "SBU1"), ("B8", "SBU2"), ("SH", "SHIELD"))]),
         src="HRO-TYPE-C-31-M-12-viaLCSC.pdf p1 (contact names A1-B12); KiCad pads use the same names",
         result="OK"),
    dict(sel=dict(refs=["J1902"]), package="2x3 2.54 mm (ESP-Prog)",
         pads={"1": "=ESP_EN", "2": "=NC", "3": "=U0RXD", "4": "=GND", "5": "=U0TXD", "6": "=ESP_IO0"},
         src="Espressif ESP-Prog guide (web page, from Draft7: 1 EN, 2 VDD, 3 TXD, 4 GND, 5 RXD, 6 IO0); "
             "KiCad 2x03 odd/even numbering = the guide's", result="OK (ESP-Prog pinout still TO VERIFY, DNP)"),
]

# ------------------------------------------------------------------ explicit no-connects
# (lib, pad) or (role, pad) -> reason.  Every footprint pad must be on a net unless it is here; every entry must be used.
NC = {
    ("RobotBoardV1:LMR36520ADDAR", "4"): "PG (power-good, open drain) unused (TI-LMR36520.pdf p4)",
    ("Power_Management:TPS2116DRL", "8"): "ST (status, open drain) unused (TI-TPS2116.pdf p3)",
    ("Connector:USB_C_Receptacle_USB2.0_16P", "A8"): "SBU1: sideband, not used by USB 2.0",
    ("Connector:USB_C_Receptacle_USB2.0_16P", "B8"): "SBU2: sideband, not used by USB 2.0",
    ("Regulator_Linear:AP2112K-3.3", "4"): "NC, no connection (Diodes-AP2112.pdf p2)",
    ("Interface_USB:CH340C", "7"): "NC pin (symbol); WCH CH340 datasheet not on file",
    ("Interface_USB:CH340C", "8"): "NC pin (symbol); WCH CH340 datasheet not on file",
    ("Interface_USB:CH340C", "9"): "CTS modem input unused; internal pull-up TO VERIFY (WCH sheet not on file)",
    ("Interface_USB:CH340C", "10"): "DSR modem input unused; internal pull-up TO VERIFY (WCH sheet not on file)",
    ("Interface_USB:CH340C", "11"): "RI modem input unused; internal pull-up TO VERIFY (WCH sheet not on file)",
    ("Interface_USB:CH340C", "12"): "DCD modem input unused; internal pull-up TO VERIFY (WCH sheet not on file)",
    ("RF_Module:ESP32-WROOM-32E", "14"): "IO12 (MTDI strap): left open so its internal pull-down keeps the flash "
                                         "at 3.3 V (Espressif-ESP32-WROOM-32E.pdf p13, p15)",
    ("RF_Module:ESP32-WROOM-32E", "17"): "NC (module flash pins, Espressif-ESP32-WROOM-32E.pdf p11 note 2)",
    ("RF_Module:ESP32-WROOM-32E", "18"): "NC (module flash pins, p11 note 2)",
    ("RF_Module:ESP32-WROOM-32E", "19"): "NC (module flash pins, p11 note 2)",
    ("RF_Module:ESP32-WROOM-32E", "20"): "NC (module flash pins, p11 note 2)",
    ("RF_Module:ESP32-WROOM-32E", "21"): "NC (module flash pins, p11 note 2)",
    ("RF_Module:ESP32-WROOM-32E", "22"): "NC (module flash pins, p11 note 2)",
    ("RF_Module:ESP32-WROOM-32E", "32"): "NC (Espressif-ESP32-WROOM-32E.pdf p12)",
    ("RobotBoardV1:TCA4307", "5"): "READY output unused (TI-TCA4307.pdf p3)",
    ("Interface_Expansion:TCA9535PWR", "1"): "INT unused: firmware polls it (TI-TCA9535.pdf p4)",
    ("74xGxx:74LVC1G14", "1"): "N.C., no internal connection (TI-SN74LVC1G14.pdf p3)",
    ("74xGxx:74AUP1G14", "1"): "NC, no internal connection (TI-SN74AUP1G14.pdf p3)",
    ("74xGxx:74AUP1G74", "3"): "~Q output unused (TI-SN74AUP1G74.pdf p3)",
    ("Power_Supervisor:TPS3808DBV", "4"): "CT open: fixed reset delay (TI-TPS3808.pdf p4)",
    ("Relay:G5V-2", "6"): "pole A NC contact unused (Omron-G5V-2.pdf p4)",
    ("Relay:G5V-2", "11"): "pole B NC contact unused (Omron-G5V-2.pdf p4)",
    ("Connector_Generic:Conn_02x03_Odd_Even", "2"): "ESP-Prog VDD: not connected, the programmer never powers "
                                                    "the board",
    ("Regulator_Linear:TPS7A4101DGN", "3"): "NC: not internally connected, left open (TI-TPS7A4001.pdf p3)",
    ("Regulator_Linear:TPS7A4101DGN", "6"): "NC: not internally connected, left open (TI-TPS7A4001.pdf p3)",
    ("Regulator_Linear:TPS7A4101DGN", "7"): "NC: not internally connected, left open (TI-TPS7A4001.pdf p3)",
    # Draft11: (role, pad) entries, for one part only
    ("U_SW_SCHMITT", "4"): "2Y: spare half of the 2G17 (2A tied low; line merge, was a 74LVC1G17)",
    ("U_SW24_BUF", "4"): "2Y: spare half of the 2G17 (2A tied low; line merge)",
    ("U_BG_SCH", "4"): "2Y: spare half of the 2G17 (2A tied low; line merge)",
    # ChargerSoftware (Owner, 2026-12-30): the charger copy for the Start AND is gone
    ("U_SCHMITT", "4"): "2Y: spare half of the 2G17 (2A tied low; was CHG_OK_BUF, the charger copy for U_AND)",
}
for _w in ("WS1", "WS2", "WS3", "WS4"):
    NC[("J_" + _w, "3")] = "wheel port spare pin: room for a second sensor (direction) later"
# 2026-12-30 (Wags, Owner approved): the SD header's pin 5 is open
NC[("J_SD", "5")] = "spare (2026-12-30 SD header: CS, MOSI, MISO, SCK, NC)"
# MainBoardNucleo (2026-12-26): J1501 is gone. The unused Zio socket contacts (reasons in design.ZIO_NC), the Nucleo
# footprint's 2 x 72 morpho pads (no morpho headers on the Nucleo: UM2408 p.46) and U_EXPBUF1's spare output
import design as _design  # noqa: E402
for (_cn, _k), _why in _design.ZIO_NC.items():
    NC[("J_" + _cn, str(_k))] = "Zio %s-%d: %s" % (_cn, _k, _why)
# MainBoardPlacement fix pass: the Nucleo footprint (H1503) has no pads and, since fix pass 2, no symbol (board-only, added
# by build_layout.py), so its 148 NC entries are gone.
# (fix pass: U_EXPBUF1 ch4 now carries UART A TX; no spare left)


def selected(entry, part):
    s = entry["sel"]
    return (("lib" not in s or part["lib"] == s["lib"])
            and ("fp" not in s or part["fp"] == s["fp"] or part["fp"].split(":")[-1] == s["fp"])
            and ("value" not in s or part["value"].startswith(s["value"]))
            and ("refs" not in s or part["ref"] in s["refs"]))


def in_scope(part):
    """Parts the audit must cover: every diode, transistor and relay, the regulators and power ICs, the SC-70
    logic and the connectors listed in AUDIT."""
    return (part["ref"][0] in "DQK" or "SC-70" in part["fp"]
            or part["lib"].startswith(("Power_Management:", "Regulator_", "Power_Protection:", "Power_Supervisor:",
                                       "Driver_FET:"))
            or part["lib"] == "RobotBoardV1:LMR36520ADDAR")
