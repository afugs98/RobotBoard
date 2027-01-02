import sys, pcbnew as p
b = p.LoadBoard(sys.argv[1]); p.ZONE_FILLER(b).Fill(b.Zones()); b.Save(sys.argv[2]); print("refilled", sys.argv[2])
