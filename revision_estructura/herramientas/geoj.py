import json,pickle,math
D=json.load(open('est.json',encoding='utf-8',errors='replace'))
O=D['OBJECTS']
lay={}
for o in O:
    if o.get('object')=='LAYER': lay.setdefault(o['handle'][-1],o.get('name'))
G=[]  # (kind, pts, layer, own)
i=0;n=len(O)
while i<n:
    o=O[i]; t=o.get('entity'); i+=1
    if not t: continue
    L=lay.get((o.get('layer') or [0])[-1],'?'); own=(o.get('ownerhandle') or [0])[-1]
    if t=='LINE': G.append(('l',[o['start'][:2],o['end'][:2]],L,own))
    elif t=='SOLID': G.append(('s',[o['corner1'][:2],o['corner2'][:2],o['corner4'][:2],o['corner3'][:2],o['corner1'][:2]],L,own)) if 'corner1' in o else None
    elif t in('POLYLINE_2D',):
        pts=[]
        while i<n and O[i].get('entity') in('VERTEX_2D',):
            pts.append(O[i]['point'][:2]); i+=1
        if i<n and O[i].get('entity')=='SEQEND': i+=1
        if o.get('flag',0)&1 and pts: pts.append(pts[0])
        G.append(('p',pts,L,own))
    elif t=='LWPOLYLINE':
        pts=[p[:2] for p in o.get('points',[])]; G.append(('p',pts,L,own))
    elif t=='CIRCLE': G.append(('c',[o['center'][:2],[o['radius'],0]],L,own))
    elif t=='ARC':
        cx,cy=o['center'][:2]; r=o['radius']; a0,a1=o['start_angle'],o['end_angle']
        if a1<a0: a1+=2*math.pi
        k=max(4,int((a1-a0)/0.2)); G.append(('p',[[cx+r*math.cos(a0+(a1-a0)*j/k),cy+r*math.sin(a0+(a1-a0)*j/k)] for j in range(k+1)],L,own))
    elif t=='INSERT': G.append(('i',[o['ins_pt'][:2]],L,own))
pickle.dump(G,open('GJ.pkl','wb'))
from collections import Counter
print(len(G),Counter(g[0] for g in G),Counter(g[3] for g in G).most_common(8))
