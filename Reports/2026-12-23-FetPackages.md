# Power board FETs: which package (2026-12-23)

*ElectricalTeam, for the Owner via Wags. Checked by our checker (Reviews/2026-12-23-FetPackageThermal-Check.md). Every temperature comes from the same model of the real board copper, not a hand estimate.*

![Hottest FET junction by option](2026-12-23-FetPackages-Chart.svg)

**Recommendation: two small modern FETs in parallel on each high-side switch** (2× onsemi NTMFS5C628NL, 5×6 mm), keeping today's low-side part. It's the cheapest option ($219 for 10 boards), the best stocked at LCSC (5,876), JLCPCB builds it complete, and nothing mechanical changes. The same pads also take the CSD18540Q5B, so if the bench heat run shows less margin than expected, we swap parts, not boards.

| Option | Hottest junction, 50 % / 95 % duty | FETs etc., 10 boards | Builds at JLCPCB? |
|---|---|---|---|
| Today's single SMD + filled vias | 113 / **161 °C** (over the 150 °C limit) | $262 | Yes |
| **2× NTMFS5C628NL per high side (pick)** | 116 / ~120–123 °C (estimate) | **$219** | **Yes, in stock** |
| 2× CSD18540Q5B per high side | 108 / ~111–114 °C (estimate) | $383 | Yes, stock tight (445) |
| Top-cooled TOLT + gap filler | 94 / 105 °C | $474 | Placeable, but 0–17 in stock |
| TO-220 bolted to heatsink (baseline) | 95 / 106 °C | $595 + 3–5 h hand fitting | Solders only; 5 in stock |

All at 40 A per wheel in 40 °C air, with the same 2 °C/W heatsink. "95 % duty" is a long hard climb.

**Why not the others:**
- **The single SMD part** we had can't shed the heat through the board, even with filled vias.
- **Top-cooled** is coolest, but costs about twice as much, is barely stocked, and needs the heatsink moved on top. It's our V2 route if needed.
- **TO-220** is the old part the Owner wanted to avoid. It's also the dearest and hand-built, and its long leads push switching spikes past the 60 V rating.

**What comes with the pick** (already in the power board's next pass):
- **Firmware heat limit:** firmware cuts speed, then current, as the board heats. It stops the robot above about 100 °C. That covers the 95 % case, which every option except top-cooled and TO-220 needs anyway.
- **Short protection:** with paired FETs, a motor lead shorted to the bus return is caught later by the driver's own monitor. We're adding a cheap overcurrent comparator to close that gap.
- **Bench checks:** a heat run, and a scope check of the switching spikes.

**Waiting on the Owner:**
1. **The FET choice:** OK with the pick?
2. **Heatsink (H1):** about 2 °C/W, 100 × 74 mm, clamped with 4 screws.
3. **Current rating (A5):** about 30–35 A continuous with 60 A peaks, until the bench heat run says more.
4. **JLCPCB quote:** filled via-in-pad and 1 oz inner copper, from their account.

*Details: Research/FetPackageThermal-2026-12-23.md (16 options), with the model in Tools/Thermal/.*
