"""Reconstruye armadura de refuerzo por nervio en una hoja de armado CYPE (PB)."""
import pickle,re,math,sys
import numpy as np
G=pickle.load(open('GJ.pkl','rb')); T,lay,blk=pickle.load(open('TJ.pkl','rb'))
A={6:28.3,8:50.3,10:78.5,12:113.1,16:201.1,20:314.2,25:490.9}
def hoja(x0,x1,y0,y1,pref,horiz):
    # pref: 'L_I','T_I','L_S','T_S' ; layer bars: ARR_LONG_INF etc.
    bl={'L_I':'ARR_LONG_INF','T_I':'ARR_TRANS_INF','L_S':'ARR_LONG_SUP','T_S':'ARR_TRANS_SUP'}[pref]
    ins=lambda p:x0<p[0]<x1 and y0<p[1]<y1
    bars=[(pts,L) for k,pts,L,o in G if o==0 and k in('p','l') and L==bl and pts and all(ins(p) for p in pts)]
    igl=[pts for k,pts,L,o in G if o==0 and L==f'ARR_{pref}_IG_LINEA' and pts and ins(pts[0])]
    labs=[t for t in T if t['own']==0 and t['L'] in(bl+'_ROT',) and ins(t['p'])]
    out=[]
    for pts,L in bars:
        P=np.array(pts)
        if horiz:
            # main straight part: longest horizontal segment
            segs=[(a,b) for a,b in zip(P[:-1],P[1:]) if abs(a[1]-b[1])<1e-3]
        else:
            segs=[(a,b) for a,b in zip(P[:-1],P[1:]) if abs(a[0]-b[0])<1e-3]
        if not segs: continue
        a,b=max(segs,key=lambda s:np.hypot(*(s[1]-s[0])))
        if horiz: s0,s1,c=min(a[0],b[0]),max(a[0],b[0]),a[1]
        else: s0,s1,c=min(a[1],b[1]),max(a[1],b[1]),a[0]
        # label: nearest text slightly above (horiz) whose span within bar
        best=None
        for t in labs:
            tx,ty=t['p'][:2]
            if horiz: d=abs(ty-c)+ (0 if s0-0.3<tx<s1 else 5)
            else: d=abs(tx-c)+ (0 if s0-0.3<ty<s1 else 5)
            if best is None or d<best[0]: best=(d,t)
        if not best or best[0]>0.3: continue
        lab=best[1]['s']
        parts=re.findall(r'(\d+)%%c(\d+) L=(\d+)',lab)
        # chain of IG lines crossing the bar
        n=1; cmin=cmax=c
        for q in igl:
            Q=np.array(q)
            if horiz:
                if np.ptp(Q[:,0])<1e-3 and s0-0.05<=Q[0,0]<=s1+0.05 and Q[:,1].min()-1e-3<=c<=Q[:,1].max()+1e-3:
                    pass
        # gather vertical IG segments at same coordinate & merge contiguous
        if horiz:
            cand=[np.array(q) for q in igl if np.ptp(np.array(q)[:,0])<1e-3 and s0-0.05<=q[0][0]<=s1+0.05]
            key=lambda Q:(Q[:,1].min(),Q[:,1].max(),Q[0,0])
        else:
            cand=[np.array(q) for q in igl if np.ptp(np.array(q)[:,1])<1e-3 and s0-0.05<=q[0][1]<=s1+0.05]
            key=lambda Q:(Q[:,0].min(),Q[:,0].max(),Q[0,1])
        iv=[key(Q) for Q in cand]
        # find chain containing c, same pos
        grp={}
        for lo,hi,pos in iv: grp.setdefault(round(pos,2),[]).append((lo,hi))
        for pos,lst in grp.items():
            lst.sort(); merged=[]
            for lo,hi in lst:
                if merged and lo<=merged[-1][1]+0.02: merged[-1][1]=max(merged[-1][1],hi)
                else: merged.append([lo,hi])
            for lo,hi in merged:
                if lo-0.02<=c<=hi+0.02:
                    cmin,cmax=min(cmin,lo),max(cmax,hi)
        out.append(dict(s0=s0,s1=s1,c=c,cmin=cmin,cmax=cmax,parts=[(int(n),int(d),int(l)) for n,d,l in parts],lab=lab))
    return out
if __name__=='__main__':
    R={}
    R['L_I']=hoja(110,180,140,192,'L_I',True)
    R['T_I']=hoja(198,268,140,192,'T_I',False)
    R['L_S']=hoja(286,356,140,192,'L_S',True)
    R['T_S']=hoja(374,444,140,192,'T_S',False)
    for k,v in R.items(): print(k,len(v),v[:2])
    pickle.dump(R,open('refPB.pkl','wb'))
