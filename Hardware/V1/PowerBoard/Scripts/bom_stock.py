#!/usr/bin/env python3
"""Grouped BOM from design.py, with LCSC stock read from LCSC's public product-detail endpoint.

Usage: python3 Hardware/V1/PowerBoard/Scripts/bom_stock.py <out.tsv> [--offline]
Writes one row per (value, footprint, LCSC): qty per board, qty for 5 robots (10 boards), stock, date, refs.
Only reads https://wmsc.lcsc.com/ftps/wm/product/detail?productCode=Cxxxx (no account, no search API;
LCSC's search endpoint refused automated access on 2026-12-23, so C-numbers were found by web search).
"""
import datetime
import json
import os
import re
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design  # noqa: E402

ALTERNATES = {  # stocked alternates named in the README (checked the same way)
    "C114178": "DRV8701PRGER (P variant, pin-compatible, IN1/IN2 interface)",
    "C329955": "4.7uF 100V X7S 1210, TDK CGA6M3X7S2A475KT0Y0N (alt for C694475)",
    "C6843593": "EEH-ZU1H221P (standard, not vibration-proof: the noted alternative to the fitted ZS)",
    "C2994123": "MDD SMDJ30A (out of stock: JKSEMI fitted)",
    "C438162": "Jingdao SMDJ30A (second source for the fitted TVS)",
    "C2994125": "MDD SMDJ33A (Draft1's TVS)",
    "C7182696": "EEH-ZU1H221V (the spec's vibration-proof suffix)",
    "C224074": "Littelfuse SMDJ33A (the spec's maker)",
    "C2073667": "CSS2H-2512R-L500F 0.5 mOhm (for a 2-part bus shunt)",
}

OFF_BOARD = [  # bought separately, not at LCSC: listed so the order isn't missed (Draft7 / Layout3)
    ("GAP PAD: 0.5 mm thick, >= 5 W/m.K, electrically insulating (the bare bottom copper is at VBUS and phase "
     "potential), cut to 100 x 74 mm, one per board under the heatsink (Layout3 spec, checker B1). Part number still to pick, before ordering", 1),
]


def stock(code):
    req = urllib.request.Request("https://wmsc.lcsc.com/ftps/wm/product/detail?productCode=" + code,
                                 headers={"User-Agent": "Mozilla/5.0"})
    r = (json.load(urllib.request.urlopen(req, timeout=20)).get("result") or {})
    return r.get("productModel"), r.get("stockNumber")


def main():
    out = sys.argv[1]
    offline = "--offline" in sys.argv
    today = datetime.date.today().isoformat()
    groups = {}
    for p in design.PARTS:
        key = (p["value"], p["fp"], p["lcsc"], p["dnp"])
        groups.setdefault(key, []).append(p["ref"])
    rows = []
    cache = {}
    for (value, fp, lcsc, dnp), refs in sorted(groups.items(), key=lambda kv: kv[1][0]):
        code = lcsc if re.fullmatch(r"C\d+", lcsc or "") else None
        model, st = ("", "")
        if code and not offline:
            if code not in cache:
                try:
                    cache[code] = stock(code)
                except Exception as e:  # report, don't hide
                    cache[code] = ("ERROR " + str(e), "")
                time.sleep(0.4)
            model, st = cache[code]
        qty = 0 if dnp else len(refs)
        flag = ""
        if code and st != "" and isinstance(st, int):
            if st == 0:
                flag = "OUT OF STOCK"
            elif st < qty * 10:
                flag = "LOW (under 10 boards)"
        rows.append([value + (" (DNP)" if dnp else ""), fp.split(":")[-1], lcsc, model or "", str(st),
                     str(qty), str(qty * 10), flag, today, " ".join(refs)])
    for code, desc in ALTERNATES.items():
        model, st = ("", "") if offline else stock(code)
        rows.append(["ALTERNATE: " + desc, "", code, model or "", str(st), "0", "0",
                     "OUT OF STOCK" if st == 0 else "", today, ""])
    for desc, n in OFF_BOARD:
        rows.append(["OFF-BOARD: " + desc, "", "n/a", "", "", str(n), str(n * 10), "NOT LCSC: part to pick", today, ""])
    with open(out, "w") as f:
        f.write("value\tfootprint\tlcsc\tlcsc_model\tlcsc_stock\tqty_per_board\tqty_10_boards\tflag\tdate\trefs\n")
        for r in rows:
            f.write("\t".join(r) + "\n")
    print("wrote %s: %d lines" % (out, len(rows)))


if __name__ == "__main__":
    main()
