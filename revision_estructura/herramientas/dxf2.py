import pickle,sys
from collections import Counter,defaultdict
L=[x.rstrip('\r') for x in open(sys.argv[1],encoding='cp1252',errors='replace').read().split('\n')]
P=[]
for i in range(0,len(L)-1,2):
    try:P.append((int(L[i].strip()),L[i+1]))
    except: pass
# block records
br={}; layouts={}
sec=None; tab=None; cur=None; ents=[]
def flush():
    global cur
    if cur: ents.append(cur)
    cur=None
i=0
recs=[]
while i<len(P):
    c,v=P[i]; i+=1
    if c==0 and v=='SECTION': flush(); sec=P[i][1]; i+=1; continue
    if c==0 and v=='ENDSEC': flush(); sec=None; continue
    if c==0:
        flush()
        cur={'t':v,'g':[],'sec':sec}
    elif cur is not None: cur['g'].append((c,v))
flush()
def g(e,c):
    for cc,v in e['g']:
        if cc==c: return v
for e in ents:
    if e['sec']=='TABLES' and e['t']=='BLOCK_RECORD':
        br[g(e,5)]=g(e,2)
    if e['sec']=='OBJECTS' and e['t']=='LAYOUT':
        layouts[g(e,1)]=e
geo=[e for e in ents if e['sec'] in('BLOCKS','ENTITIES')]
own=Counter(g(e,330) for e in geo)
print(len(br),len(geo))
for h,n in own.most_common(40): print(h,br.get(h),n)
print({k:[(c,v) for c,v in e['g'] if c in(330,340)] for k,e in layouts.items()})
pickle.dump((br,layouts,geo),open(sys.argv[2],'wb'))
