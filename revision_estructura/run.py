import sys,pickle,os
sys.path.insert(0,'.')
from pb import calculo as C, datos as D
R=C.ejecutar()
pickle.dump({k:R[k] for k in ('flechas','flechas_par','punz','reacciones','cortante','estribos','lineas','fisuracion','equilibrio')},open(f"R_{os.environ.get('ABACO')}_{os.environ.get('QUSO')}.pkl",'wb'))
print('equilibrio',R['equilibrio'])
fl=R['flechas']; print('flechas', fl if not isinstance(fl,dict) else {k:fl[k] for k in list(fl)[:12]})
