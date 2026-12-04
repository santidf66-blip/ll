import pickle,re,json,math
import numpy as np
from collections import defaultdict
T,lay,blk=pickle.load(open('TJ.pkl','rb'))
DB={tuple(k.split('|')):v for k,v in json.load(open('pil.json')).items()}
# expand grouped references
def names(r): return r.split('=')
P={}
for (r,f),v in DB.items():
    for n in names(r): P[(n,f)]=v
def parse(v):
    c=v.get('CUADRO_TEXTOS_DE_LA_TABLA_DE_DATOS_DE_LOS_PILARES',[])
    arm=[s for s in c if s.startswith('Arm. Long.')]
    if not arm: return None
    bars=re.findall(r'(\d+)Ø(\d+)',arm[0])
    dims=[int(x) for x in v.get('ARM_TRANSVERSAL_DIMENSIONES_DE_LOS_ESTRIBOS',[]) if x.isdigit() and int(x)>5]
    est=[s for s in c if s.startswith('Estribos')]
    est=int(re.findall(r'Ø(\d+)',est[0])[0]) if est else None
    # intervals: triples after '(cm)'
    seps=[]
    for i,s in enumerate(c):
        if re.fullmatch(r'\d+ a \d+',s) and i+2<len(c):
            a,b=map(int,s.split(' a ')); seps.append((a,b,int(c[i+1]),int(c[i+2])))
    return dict(bars=[(int(n),int(d)) for n,d in bars],dims=dims,est=est,seps=seps,raw=v)
R={k:parse(v) for k,v in P.items()}
R={k:v for k,v in R.items() if v}
pickle.dump(R,open('pilR.pkl','wb'))
from collections import Counter
print(len(R),Counter(k[1] for k in R))
print(Counter(tuple(v['dims'][:2]) for v in R.values()).most_common(20))
