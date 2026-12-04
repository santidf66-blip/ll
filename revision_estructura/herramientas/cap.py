import pickle,numpy as np
R=pickle.load(open('refPB.pkl','rb'))
G=pickle.load(open('GJ.pkl','rb'))
A={6:28.3,8:50.3,10:78.5,12:113.1,16:201.1,20:314.2,25:490.9}
fyd=434.8; fcd=16.67
def mrd(As,b=780,d=310):
    T=As*fyd; y=T/(b*fcd); return T*(d-y/2)/1e6
def ribs(x0,x1,y0,y1,horiz):
    s=set()
    for k,pts,L,o in G:
        if o==0 and L=='PA_NERV_RETI':
            for a,b in zip(pts[:-1],pts[1:]):
                if x0<a[0]<x1 and y0<a[1]<y1:
                    if horiz and abs(a[1]-b[1])<1e-3: s.add(round(a[1],3))
                    if not horiz and abs(a[0]-b[0])<1e-3: s.add(round(a[0],3))
    return np.array(sorted(s))
def asign(bars,rl):
    out=[]
    for b in bars:
        sel=rl[(rl>=b['cmin']-0.1)&(rl<=b['cmax']+0.1)]
        if len(sel)==0 or b['cmin']==b['cmax']:
            sel=[rl[np.argmin(abs(rl-b['c']))]]
        out.append((b,set(np.round(sel,3))))
    return out
