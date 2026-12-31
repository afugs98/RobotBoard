"""stucknets.py STUCK.TSV JOINED_BASE FIRSTLIST: the stuck nets that are joined_base, on the --first list, or floored."""
import sys
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
stuck = {l.split("\t")[0] for l in open(sys.argv[1]).read().splitlines()[1:] if l.strip()}
jb = {l.strip() for l in open(sys.argv[2]) if l.strip() and not l.startswith("#")}
fl = {l.split("#")[0].strip() for l in open(sys.argv[3]) if l.split("#")[0].strip()}
import importlib.util
try:
    sys.argv = [sys.argv[0]]
    import route_width as W
    floored = {n for n in stuck if W.has_floor(n)}
except Exception as e:
    floored = set(); print("# route_width not loaded:", e, file=sys.stderr)
print(",".join(sorted((stuck & (jb | fl)) | floored)))
