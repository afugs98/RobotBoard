Job 0d.3b work-in-progress tools (hand rework of the safety spots). Not gates; scratch helpers kept so the work can be
repeated. Run with KiCad's bundled Python. Board history from fb4ab96: steps_a.sh (K1A_H7 run, areas 1-2) -> autofix.py
pass 1 -> autofix2.py pass 2 -> router reroutes (KB_S whole net; CHARGER_PRESENT whole net and WDT_RC local, grafted)
-> steps_after_c.txt (nudge.py / offset.py / delseg.py / route_board.py steps, in order).
gscan.py prints RAILGAP and WIDEGAP spots; pairdiff.py lists pairs that got closer between two boards.
