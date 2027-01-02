#!/usr/bin/env python3
"""The pour gate's rules in one place (2027-01-01, CheckPourGate MUSTs 2-4 and W2). Plain python3, no KiCad, so
check_pours.py prints its rule header from here and gate_check.py holds a log's header to the same lines: a run with a
loosened threshold (any --option that changes a rule) prints a different line, and gate_check fails it.

- DEFAULTS: every threshold check_pours.py takes as an option.
- HIGH_CURRENT: the nets where a new neck is a MISS, not a WARN (the lead, 2027-01-01). rail_rule.py has no
  high-current list of its own (its POWER_CLASS includes mA nets such as CHAIN_K), so these are listed here by hand
  from the README's power-path table: the pack (15 A), the switched 24 V (12 A), the pump (10 A), the motor feed,
  and BRAKE_PWR (about 5 A, fused 5 A; the re-check of 6f069e3: too-thin copper can make a spring brake drag or bite).
  A new high-current pour net goes here in a reviewed commit.
- SIGNAL_POURS: zone nets exempt from the gate (reported as "info", never gated). Every other zone is gated
  (CheckPourGate MUST 4). Empty today; a net goes here only in a reviewed commit that says why.
- GND_PLANES: the plane nets whose joined holes WARN (In1 GND is the F.Cu signals' return path).
- STRICT_PLANES: plane zones (net, layer) whose WARNs gate_check treats like an outer layer's: each needs an
  allow-file row. In2 GND is the power strip, the power block's return (the lead, after the re-check of 6f069e3).
"""

DEFAULTS = {
    "miss-pct": 5.0, "miss-mm2": 20.0, "warn-pct": 1.0, "warn-mm2": 5.0,           # outer layers (F.Cu, B.Cu)
    "plane-miss-pct": 2.0, "plane-warn-pct": 0.5,                                  # inner layers, spread-out loss
    "void-miss-mm2": 10.0, "void-warn-mm2": 4.0,                                   # inner layers, one void
    "join-warn-mm2": 10.0,                                                         # GND planes, a joined hole
    "neck-warn-pct": 25.0, "neck-warn-mm": 2.0, "neck-area": 2.0,                  # outer layers, necks
}
NECK_LADDER = [0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0]   # mm, then bisected to 0.05 mm
VOID_MIN = 0.01        # mm2: smaller pieces of lost plane copper are ignored

HIGH_CURRENT = (
    "PACK_IN", "PACK_FUSED", "PACK_PROT",        # 15 A (F101)
    "SW_PRE", "SW_24V",                          # 12 A (spec budget)
    "PUMP_PWR", "PUMP_LO",                       # 10 A (F1001)
    "MOTOR_BUS", "MOTOR_BUS_IN",                 # the motor feed (F103)
    "BRAKE_PWR",                                 # about 5 A, fused 5 A (F901; four brake coils)
)
SIGNAL_POURS = ()
GND_PLANES = ("GND",)
STRICT_PLANES = (("GND", "In2.Cu"),)


def header_lines(v, necks=True):
    """The rule header check_pours.py prints for thresholds v (a dict like DEFAULTS)."""
    g = lambda k: "%g" % v[k]  # noqa: E731
    return [
        "rule outer (F.Cu, B.Cu): MISS on a split, a loss over %s %% or over %s mm2; WARN on a loss over %s %% or "
        "%s mm2" % (g("miss-pct"), g("miss-mm2"), g("warn-pct"), g("warn-mm2")),
        "rule plane (inner layers): MISS on a split, a loss over %s %% or one new void over %s mm2; WARN on a loss "
        "over %s %% or one new void over %s mm2" % (g("plane-miss-pct"), g("void-miss-mm2"), g("plane-warn-pct"),
                                                    g("void-warn-mm2")),
        "void: one connected piece of plane copper lost (pieces under %g mm2 ignored); a void that joins two or more "
        "holes is an info line, and a WARN on %s when the joined hole is over %s mm2" % (
            VOID_MIN, ", ".join(GND_PLANES), g("join-warn-mm2")),
        "neck (outer layers): pieces of at least %s mm2 left after eroding by half of each width %s mm, before vs "
        "after; a rise is a new neck. WARN when it narrows the copper by more than %s %% to under %s mm; MISS on a "
        "high-current net%s" % (g("neck-area"), ",".join("%g" % w for w in NECK_LADDER), g("neck-warn-pct"),
                                g("neck-warn-mm"), "" if necks else " (off: --no-necks)"),
        "high-current nets (a neck MISSes): %s" % ", ".join(HIGH_CURRENT),
        "gated: every zone; signal pours (exempt, info only): %s" % (", ".join(SIGNAL_POURS) or "none"),
        "plane zones whose WARNs need an allow row, as an outer layer's do: %s" % ", ".join(
            "%s %s" % z for z in STRICT_PLANES),
    ]


HEADER_PREFIXES = ("rule outer", "rule plane", "void:", "neck", "high-current nets", "gated:", "plane zones whose")
