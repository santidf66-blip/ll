import pickle,sys
for f in sys.argv[1:]:
    R=pickle.load(open(f,'rb'))
    print('=====',f)
    fl=R['flechas']
    for x in fl:
        lim=x['Lref']/400
        if x['tipo']=='centro' or x['nombre'] in('y=7.80','x=7.80'):
            print(f"  flecha {x['tipo']:6s} {x['nombre']:7s} ({x['x']:.1f},{x['y']:.1f}) f_act={x['f_act']:.1f} lim={lim*1000:.1f} -> {x['f_act']/lim/10:.0f}%  f_tot={x['f_tot']:.1f} (L/250={x['Lref']/250*1000:.1f})")
    for k,p in sorted(R['punz'].items()):
        if p['tipo']=='interior' or k==(0,1) or k==(1,0):
            print(f"  punz {k} {p['tipo']} VEd={p['VEd']:.0f} vEd0={p['vEd0']:.2f}/vRdmax={p['vRdmax']:.2f} ({p['vEd0']/p['vRdmax']*100:.0f}%) vEd1={p['vEd1']:.2f}/vRdc={p['vRdc']:.2f}")
    L=R['lineas']
    for key in [('x',10),('x',11),('x',12),('x',13),('x',5)]:
        l=L.get(key)
        if l: print(' ',key,'c=',l['c'],'neg',[ (a['apoyo'],round(a['Mmin'],0)) for a in l['apoyos'] if a],'pos',[ (t['vano'],round(t['Mmax'],0)) for t in l['tramos']])
    vmax=max(R['cortante'],key=lambda r:r['VEd']/r['VRdc'] if r['bw']<0.3 else 0)
    print('  cortante nervio max', {k:(round(v,2) if isinstance(v,float) else v) for k,v in vmax.items()})
