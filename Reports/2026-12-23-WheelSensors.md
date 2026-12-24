# Wheel-speed sensors (2026-12-23)

*ElectricalTeam, for the Owner via Wags. Checked by our checker. Prices from public listings on 2026-12-23; nothing has been ordered.*

![Wheel-speed sensor cost per robot](2026-12-23-WheelSensors-Chart.svg)

**Recommendation:** use ready-made **ZF GS100502** Hall sensors on the first robot. Buy 5 (one spare), about $150. Pair them with a coarser tone ring of about **24 teeth**.

| Option | Rated speed | At 10 mph, 40 teeth (≈ 380 Hz) | 4 sensors | Fitting |
|---|---|---|---|---|
| LJ12A3 (cheap inductive) | 500 Hz, on a coarse test target | Marginal to failing | $16–28 | Easy |
| ATS667 chip in our own holder | 12 kHz | Works easily | $32–48 + about 4 h work | We design, seal and orient it |
| **ZF GS100502, ready-made** | **15 kHz** | **Works easily** | **$118–139** | **Easy: M12 thread, sealed** |
| Autonics PR12-2DN | 1.5 kHz | Likely works (discontinued at one seller) | ≈ $164 | Easy, but must sit 0–1.4 mm from the ring |

**Why not the cheap LJ12A3?**
- Sellers rate it at 500 Hz. No source we found says 400 Hz.
- That rating is measured on teeth 12 mm wide with 24 mm gaps. A 40-tooth ring on a 15 cm wheel has teeth about 6 mm wide with 6 mm gaps, or smaller on a hub-sized ring.
- On teeth that small, the sensor can still "see" the next tooth across the gap, so its real top speed is lower. At 10 mph it's marginal to failing.
- Its "on" voltage isn't stated anywhere, so it may not read cleanly on our board.

**Why about 24 teeth?**
- **The sensor fit:** ZF's guideline wants gaps of at least 10 mm between teeth. 24 teeth meets that on any ring about 100 mm across or larger. 40 teeth doesn't.
- **The speed it needs:** 228 Hz at 10 mph, well within every option.
- **The cost:** one count per about 20 mm of travel instead of 12 mm.
  - That's fine for speed and distance; grass slip is bigger than that.
  - When creeping at 0.1 m/s, a stop is noticed after about 200 ms instead of about 120 ms.
- **Flexible:** tooth count is a firmware setting, so a different ring needs no board change.

**Good to know:**
- **The ZF is marked "no longer made",** though about 2,000 are in stock and more are on order. If it becomes the long-term pick, buy spares.
- **Later robots** could use the ATS667 for about a third of the sensor cost (plus a one-off potting kit, about $60), if the housing work is worth it.
- **Not in the prices above:** 4 tone rings (our estimate $10–30 each), 4 brackets ($1–5 each), connectors and crimps, an extension cable for any run past the ZF's fixed 1 m lead, and shipping and tax.
- **The board powers any of these.** Each wheel channel supplies 5 V or 11 V and is current-limited on its own; the ZF runs on 11 V. The ZF and ATS667 read cleanly. The two inductive sensors need a bench check of their "on" voltage first.
- **Bench check before the first run:** the air gap on the real ring, with the wheel's wobble.

**What waits on the Owner:** pick the sensor (ZF is ours) and the ring (about 24 teeth).

*Detail and 21 sources: Reports/2026-12-23-WheelSensors-Detail.md (a copy of ElectricalTeam's Jobs/2026-12-RobotBoard/Research/2026-12-23-WheelSensorOptions.md), with the checker's corrections at its top.*
