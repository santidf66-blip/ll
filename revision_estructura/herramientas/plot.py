import pickle,sys,re,matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
G=pickle.load(open('GJ.pkl','rb')); T,lay,blk=pickle.load(open('TJ.pkl','rb'))
x0,x1,y0,y1=map(float,sys.argv[1:5]); out=sys.argv[5]; own=int(sys.argv[6]) if len(sys.argv)>6 else 0
skip=set(sys.argv[7].split(',')) if len(sys.argv)>7 else set()
col={'PILAR_HORMIGON':'k','PILAR_DIM':'k','VIG_CARAS':'b','PA_NERV_RETI':'0.7','PA_NERV_UNI':'g','PA_GRAF_LOSAS':'m','PA_GRAF_HUEC':'r','Muros':'brown','MUR_CARAS_HORMIGON':'brown','PILAR_HORMIGON_APEADO':'r'}
def inb(p): return x0<=p[0]<=x1 and y0<=p[1]<=y1
fig,ax=plt.subplots(figsize=(24,16))
for k,pts,L,o in G:
    if o!=own or L in skip: continue
    if not pts or not any(inb(p) for p in pts): continue
    c=col.get(L,'0.85'); lw=1.2 if L in col else 0.3
    if k=='c': ax.add_patch(plt.Circle(pts[0],pts[1][0],fill=False,color=c,lw=lw))
    elif k=='i': pass
    else: ax.plot([p[0] for p in pts],[p[1] for p in pts],color=c,lw=lw)
for t in T:
    if t['own']!=own or not t['p'] or not inb(t['p']) : continue
    s=re.sub(r'\\[A-Za-z][^;\\]*;','',t['s']).replace('{','').replace('}','').replace('%%c','Ø').replace('%%C','Ø')
    c='r' if t['L'] in('PILAR_REF','PA_NUM_CANTO') else ('b' if t['L'].startswith('VIG') else '0.4')
    if t['L'] in ('PILAR_REF','PA_NUM_CANTO','VIG_DIM_VIGAS','VIG_REF_PORTICOS','POR_DEFECTO','TABLAS','0-CYPE1') or 'COTA' in t['L'].upper():
        ax.text(t['p'][0],t['p'][1],s[:30],fontsize=6,color=c)
ax.set_aspect('equal'); ax.set_xlim(x0,x1); ax.set_ylim(y0,y1)
plt.savefig(out,dpi=110,bbox_inches='tight')
