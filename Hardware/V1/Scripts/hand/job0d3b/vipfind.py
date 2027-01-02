import sys, pcbnew as p
b=p.LoadBoard(sys.argv[1])
pts=[(163.38,116.08,'R731'),(128.17,99.84,'U602'),(239.12,134.88,'U1901'),(139.07,128.59,'Q704'),(126.45,112.36,'U702'),(135.60,109.81,'C701')]
for x,y,ref in pts:
    best=None
    for v in b.GetTracks():
        if v.Type()!=p.PCB_VIA_T: continue
        q=v.GetPosition(); d=((p.ToMM(q.x)-x)**2+(p.ToMM(q.y)-y)**2)**.5
        if d<0.05: best=v
    if best is None: print('no via at', x, y); continue
    f=b.FindFootprintByReference(ref)
    q=best.GetPosition(); r=p.ToMM(best.GetWidth())/2
    for pd in f.Pads():
        L=p.F_Cu if pd.IsOnLayer(p.F_Cu) else p.B_Cu
        sh=pd.GetEffectiveShape(L)
        if sh.Collide(q, p.FromMM(r+0.15)):
            pc=pd.GetPosition(); bb=pd.GetBoundingBox()
            touch = sh.Collide(q, p.FromMM(r))
            print(best.GetNetname().split('/')[-1], 'via', round(p.ToMM(q.x),4), round(p.ToMM(q.y),4), 'd',round(2*r,2), ref+'.'+pd.GetNumber(), pd.GetNetname().split('/')[-1], 'TOUCH' if touch else 'near', 'bb', [round(p.ToMM(v),3) for v in (bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())])
