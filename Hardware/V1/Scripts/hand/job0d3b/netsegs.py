import sys, pcbnew as p
b=p.LoadBoard(sys.argv[1]); n=sys.argv[2]
for t in b.GetTracks():
    if t.GetNetname().split('/')[-1]!=n: continue
    s,e=t.GetStart(),t.GetEnd()
    if t.Type()==p.PCB_VIA_T: print("via %.4f,%.4f"%(p.ToMM(s.x),p.ToMM(s.y)))
    else: print("%s %.4f,%.4f %.4f,%.4f w%.2f"%(t.GetLayerName()[0],p.ToMM(s.x),p.ToMM(s.y),p.ToMM(e.x),p.ToMM(e.y),p.ToMM(t.GetWidth())))
for f in b.GetFootprints():
    for pd in f.Pads():
        if pd.GetNetname().split('/')[-1]==n: c=pd.GetPosition(); print("pad %s.%s %.3f,%.3f"%(f.GetReference(),pd.GetNumber(),p.ToMM(c.x),p.ToMM(c.y)))
