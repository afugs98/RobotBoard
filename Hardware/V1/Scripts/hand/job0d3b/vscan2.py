# vscan2.py board off : like vscan, but the 1.0 mm track ends stop 'off' mm inside the 0.8 via (toward where each goes)
import sys, math, pcbnew as p
b=p.LoadBoard(sys.argv[1]); FM=p.FromMM; off=float(sys.argv[2])
def nm(i): return i.GetNetname().split('/')[-1]
HZ={'K_BUF','TMR_HI'}
box=(141.5,115.5,147.5,123.0)
def inb(it):
    bb=it.GetBoundingBox(); return p.ToMM(bb.GetRight())>box[0] and p.ToMM(bb.GetLeft())<box[2] and p.ToMM(bb.GetBottom())>box[1] and p.ToMM(bb.GetTop())<box[3]
obs={p.F_Cu:[],p.B_Cu:[]}
for L in obs:
    for f in b.GetFootprints():
        for pd in f.Pads():
            if pd.IsOnLayer(L) and inb(pd) and nm(pd)!='CHAIN_K': obs[L].append((nm(pd),pd.GetEffectiveShape(L)))
    for t in b.GetTracks():
        if t.IsOnLayer(L) and inb(t) and nm(t)!='CHAIN_K': obs[L].append((nm(t),t.GetEffectiveShape(L)))
def P(x,y): return p.VECTOR2I(FM(x),FM(y))
A=(144.55,118.1); Z=(141.775,125.775); W=(143.475,118.375); W0=(133.67,116.499)
def toward(V,T,d):
    dx,dy=T[0]-V[0],T[1]-V[1]; L=math.hypot(dx,dy); return (V[0]+dx/L*d, V[1]+dy/L*d)
def segd(Pt,S,E):
    dx,dy=E[0]-S[0],E[1]-S[1]; L=dx*dx+dy*dy; u=max(0,min(1,((Pt[0]-S[0])*dx+(Pt[1]-S[1])*dy)/L)); return math.hypot(S[0]+u*dx-Pt[0],S[1]+u*dy-Pt[1])
def worst(x,y):
    V=(x,y); fa=toward(V,A,off); bz=toward(V,Z,off)
    circ=p.SHAPE_SEGMENT(P(x,y),P(x,y),FM(0.8))
    fs=[circ,p.SHAPE_SEGMENT(P(*A),P(*fa),FM(1.0))]
    bs=[circ,p.SHAPE_SEGMENT(P(*bz),P(*Z),FM(1.0)),p.SHAPE_SEGMENT(P(*W0),P(*W),FM(1.0))]
    if segd(V,W0,W)>0.45: return None
    m=9
    for L,shs in ((p.F_Cu,fs),(p.B_Cu,bs)):
        for n,o in obs[L]:
            lim=1.0 if n in HZ else (0.0 if n=='GND' else 0.25)
            for s in shs:
                if s.Collide(o,FM(lim)-1): return None
    return 1
res=[]
for i in range(0,41):
    for j in range(0,41):
        x=143.55+i*0.01; y=118.0+j*0.015
        if worst(x,y): res.append((round(x,3),round(y,3)))
print(len(res)); print(res[:60])
import collections
d=collections.defaultdict(list)
for x,y in res: d[x].append(y)
for x in sorted(d): print(x, min(d[x]), max(d[x]), len(d[x]))
