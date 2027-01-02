# mind.py board NET_A NET_B layer [x0,y0,x1,y1]: min edge distance between the two nets' copper (pads, tracks) on layer
import sys, pcbnew as p
b=p.LoadBoard(sys.argv[1]); A,B=sys.argv[2],sys.argv[3]; L=b.GetLayerID(sys.argv[4])
box=[float(v) for v in sys.argv[5].split(",")] if len(sys.argv)>5 and "," in sys.argv[5] else None
def items(n):
    out=[]
    for f in b.GetFootprints():
        for pd in f.Pads():
            if pd.GetNetname().split('/')[-1]==n and pd.IsOnLayer(L): out.append((pd.GetEffectiveShape(L), f.GetReference()+'.'+pd.GetNumber(), pd))
    for t in b.GetTracks():
        if t.GetNetname().split('/')[-1]==n and t.IsOnLayer(L): out.append((t.GetEffectiveShape(L), 'via' if t.Type()==p.PCB_VIA_T else 'trk', t))
    if box:
        x0,y0,x1,y1=box
        out=[o for o in out if p.ToMM(o[2].GetBoundingBox().GetRight())>x0 and p.ToMM(o[2].GetBoundingBox().GetLeft())<x1 and p.ToMM(o[2].GetBoundingBox().GetBottom())>y0 and p.ToMM(o[2].GetBoundingBox().GetTop())<y1]
    return out
res=[]
for sa,na,ia in [o for o in items(A) if not ("--trk" in sys.argv and o[1][0] not in "tv")]:
    for sb,nb,ib in items(B):
        lo,hi=0.0,3.0
        if not sa.Collide(sb,p.FromMM(hi)): continue
        for _ in range(20):
            m=(lo+hi)/2
            if sa.Collide(sb,p.FromMM(m)): hi=m
            else: lo=m
        bb=ib.GetBoundingBox(); c=bb.GetCenter(); ca=ia.GetBoundingBox().GetCenter(); na=na+"@%.3f,%.3f"%(p.ToMM(ca.x),p.ToMM(ca.y))
        res.append((round(hi,3),na,nb,round(p.ToMM(c.x),3),round(p.ToMM(c.y),3)))
for r in sorted(res)[:8]: print(*r)
