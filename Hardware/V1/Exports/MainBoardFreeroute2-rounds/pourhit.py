import pcbnew as p, sys, collections
def key(t):
    if t.Type() == p.PCB_VIA_T:
        c = t.GetPosition(); return ("v", t.GetNetname(), round(c.x / 1000), round(c.y / 1000), round(t.GetWidth(p.F_Cu) / 1000))
    s, e = t.GetStart(), t.GetEnd(); a, c = (round(s.x / 1000), round(s.y / 1000)), (round(e.x / 1000), round(e.y / 1000))
    return ("t", t.GetNetname(), t.GetLayer(), round(t.GetWidth() / 1000), min(a, c), max(a, c))
old={key(t) for t in p.LoadBoard(sys.argv[1]).GetTracks()}
b=p.LoadBoard(sys.argv[2])
zs=[z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname().rsplit('/',1)[-1] in ('PUMP_LO','PUMP_PWR','SW_24V','3V3','3V3_PERIPH','GND') and z.GetLayer() in (p.F_Cu,p.B_Cu) or (not z.GetIsRuleArea() and z.GetNetname().rsplit('/',1)[-1] in ('PUMP_LO','PUMP_PWR','SW_24V') )]
hits=collections.defaultdict(lambda: [0,0.0])
for t in b.GetTracks():
    if key(t) in old: continue
    n=t.GetNetname().rsplit('/',1)[-1]
    for z in zs:
        zn=z.GetNetname().rsplit('/',1)[-1]
        if zn not in ('PUMP_LO','PUMP_PWR','SW_24V'): continue
        for L in z.GetLayerSet().Seq():
            if L not in (p.F_Cu,p.B_Cu) or not t.IsOnLayer(L): continue
            o=z.Outline()
            sh=t.GetEffectiveShape(L)
            if t.Type()==p.PCB_VIA_T:
                inside=o.Contains(t.GetPosition())
            else:
                inside=o.Contains(t.GetStart()) or o.Contains(t.GetEnd()) or o.Collide(sh.GetSegment(0) if False else p.SEG(t.GetStart(),t.GetEnd()),t.GetWidth()//2)
            if inside:
                h=hits[(n,zn,b.GetLayerName(L))]; h[0]+=1; h[1]+=0 if t.Type()==p.PCB_VIA_T else p.ToMM(t.GetLength())
for k,v in sorted(hits.items()): print("%-12s crosses %-9s pour outline on %-5s: %d items, %.1f mm"%(k[0],k[1],k[2],v[0],v[1]))
