# First build cost at JLCPCB (2026-12-23)

*ElectricalTeam, for the Owner via Wags. Checked by our checker (Tools/JlcpcbRules/Review-2026-12-23.md, "Costing check"). These are estimates from JLCPCB's and LCSC's public pages; nothing has been quoted or ordered.*

![First build cost by option](2026-12-23-FirstBuildCost-Chart.svg)

**Recommendation, B:** make 5 bare boards of each design, and have JLCPCB assemble 2 main boards and 3 power boards. That's **about $1,115 (range $1,010–1,275)** before tax and import duty.
- **"5 made, 2 assembled" is JLCPCB's floor.** Their minimum PCB order is 5, and their assembly capabilities page says "Order Volume: 2 - 80000 pcs".
- **One robot needs 1 main board and 2 power boards.** So 2 main boards gives the robot plus a spare. 3 power boards gives the robot's two plus one spare.
- **The spare power board is cheap now and dear later.** It adds about $73 now. Assembling one later would need a new order, likely with new bare boards: about $330–480. It's also the board most likely to be damaged first.
- **The unassembled bare boards are the other spares:** 3 main and 2 power.

| Option | Assembled | Gives | Total (est.) |
|---|---|---|---|
| A | 2 main + 2 power | Robot, no spare power board | ≈ $1,040 |
| **B (pick)** | **2 main + 3 power** | **Robot + 1 spare power board** | **≈ $1,115** |
| C | 2 main + 4 power | Robot + a full spare set | ≈ $1,170 (+$55) |

**Where the money goes (B):**
- Main-board part loading: $245, at $1.53 per part type. Merging similar part types could save about $30–45.
- Setup, stencils and fixtures: $100.
- Parts: about $460.
- The power board's bare PCB: about $98. That's an estimate, because JLCPCB doesn't publish the 2 oz or via-in-pad price.

**Not in the total yet:**
- **Tax and import duty.** These depend on the country and can add 20 % or more.
- **Parts bought elsewhere:**
  - 3 heatsinks and gap pads;
  - terminal bolts, lugs and washers;
  - the cable halves: Micro-Fit housings and crimps, the XT60 plug, wire;
  - the precharge thermal fuse;
  - blade fuses and M3 mounting hardware;
  - a crimp tool, if needed: about $30 generic, $300+ for a genuine Molex;
  - the H7 module. It's optional for V1, which runs on the ESP32.
- **Rough size of the bought-elsewhere items:** about $100–250. That's our estimate, not from JLCPCB: heatsinks $45–120, gap pads $15–45, terminal hardware $15–30, cable halves and wire $30–60, thermal fuses under $10. We'll firm it up from real listings before the order.
- **Pre-orders:** if a part is out of JLCPCB stock on the day, it costs about $10 or more per line. The worst case is about +$290.

**What waits on the Owner:**
1. **Pick B?** Or A, or C.
2. **A live quote from their JLCPCB account,** with these choices:
   - "Require Full Quantity" in the shortage setting, so the bare spares ship;
   - the power board two ways: 4 layers with 2 oz copper and filled via-in-pad, and 6 layers, where via-in-pad is free;
   - 1 oz inner copper;
   - whether 2 oz copper and 4-layer filled via-in-pad can be ordered together.
3. **The order remark:** we ask JLCPCB to keep the power board's capacitor tops at or below 245 °C, and under 40 s above 217 °C. It's a request, not something they've confirmed.

*Details: Tools/JlcpcbRules/Costing-MinQty-2026-12-23.md and .csv (every part line), copied here as 2026-12-23-FirstBuildCost-Detail.md and -Data.csv.*
