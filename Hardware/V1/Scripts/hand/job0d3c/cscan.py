# cscan.py board [thr] : charger-line victims against every other net (not GND), each pair's min gap under thr
import sys
sys.path.insert(0, "/private/tmp/claude-501/s/859286711241/scratchpad/RobotBoardMerge5/Hardware/V1/Scripts")
import pcbnew as p, rail_rule as RG
b=p.LoadBoard(sys.argv[1]); thr=float(sys.argv[2]) if len(sys.argv)>2 else 0.3; FM=p.FromMM
V=set((sys.argv[3] if len(sys.argv)>3 else "CHG_INH_RAW,CHG_INH_N,CHG_VLO,CHG_NOT_IN,CHG_OK,CHG_INV,CHARGER_PRESENT,CHG_E").split(","))
def nm(i): return i.GetNetname().split('/')[-1]
items={p.F_Cu:[],p.B_Cu:[]}
for L in items:
    for f in b.GetFootprints():
        for pd in f.Pads():
            if pd.IsOnLayer(L) and pd.FlashLayer(L) and pd.GetNetCode()>0: items[L].append((nm(pd),pd.GetEffectiveShape(L),f.GetReference()+'.'+pd.GetNumber(),pd.GetBoundingBox()))
    for t in b.GetTracks():
        if t.IsOnLayer(L) and t.GetNetCode()>0: items[L].append((nm(t),t.GetEffectiveShape(L),'via' if t.Type()==p.PCB_VIA_T else 'trk',t.GetBoundingBox()))
best={}
for L,ln in ((p.F_Cu,'F'),(p.B_Cu,'B')):
    vs=[x for x in items[L] if x[0] in V]
    for n,s,w,bb in vs:
        bb2=p.BOX2I(bb.GetPosition(),bb.GetSize()); bb2.Inflate(FM(thr+0.05))
        for n2,s2,w2,bbo in items[L]:
            if n2 in V and (n2==n or RG.same_node(n,n2)) : continue
            if n2=='GND' or n2==n: continue
            if not bb2.Intersects(bbo): continue
            if not s2.Collide(s,FM(thr)): continue
            lo,hi=0.0,thr
            for _ in range(18):
                m=(lo+hi)/2
                if s2.Collide(s,FM(m)): hi=m
                else: lo=m
            c=bbo.GetCenter() if w2.startswith('v') or '.' in w2 else bb.GetCenter()
            k=(n,n2)
            if k not in best or hi<best[k][0]: best[k]=(hi,ln,w,w2,p.ToMM(c.x),p.ToMM(c.y))
for (n,n2),(g,ln,w,w2,x,y) in sorted(best.items(), key=lambda kv:kv[1][0]):
    drv = "rail" if (n2 in RG.RAILS or n2 in getattr(RG,'LOGIC_RAILS',set())) else ("pp" if n2 in RG.PUSH_PULL else "-")
    print("%-16s %-16s %.3f %s %-4s %s/%s (%.2f,%.2f)"%(n,n2,g,ln,drv,w,w2,x,y))
