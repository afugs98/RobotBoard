import pcbnew as p, sys
def areas(f):
    b=p.LoadBoard(f); out={}
    for z in b.Zones():
        n=z.GetNetname().rsplit('/',1)[-1]
        if n not in ('3V3','3V3_PERIPH','GND','PUMP_LO','PUMP_PWR','SW_24V'): continue
        for L in z.GetLayerSet().Seq():
            if z.HasFilledPolysForLayer(L):
                ps=z.GetFilledPolysList(L)
                out[(n,z.GetZoneName(),b.GetLayerName(L))]=(ps.Area()/1e12, ps.OutlineCount())
    return out
a=areas(sys.argv[1]); c=areas(sys.argv[2])
for k in sorted(a):
    print("%-10s %-28s %-6s %9.1f -> %9.1f mm2 (%+.1f), islands %d -> %d"%(k[0],k[1],k[2],a[k][0],c[k][0],c[k][0]-a[k][0],a[k][1],c[k][1]))
