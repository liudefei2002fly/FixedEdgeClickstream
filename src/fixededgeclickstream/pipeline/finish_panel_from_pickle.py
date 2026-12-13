import pandas as pd,numpy as np,json,os,time
from pathlib import Path
lang=os.environ['LANG'];root=Path(os.environ.get('EPI_ROOT',Path(__file__).resolve().parents[1]));data=root/'data' if lang=='itwiki' else root/'data'/lang
outdir=data/'monthly_panel';months=[f'2024-{m:02d}' for m in range(1,13)]+[f'2025-{m:02d}' for m in range(1,7)];pre=months[:12]
sources=json.loads((outdir/'baseline_sources.json').read_text());keys={tuple(x) for x in json.loads((outdir/'baseline_edges.json').read_text())}
def read_month(m):
 local=Path(f'/tmp/fixed_{lang}_{m}.pkl');p=local if local.exists() else outdir/f'fixed_{m}.pkl'
 for attempt in range(12):
  try:return pd.read_pickle(p)
  except OSError as e:
   print('read retry',m,attempt,str(e),flush=True);time.sleep(1)
 raise RuntimeError(f'Unable to read {m}')
def entropy_by_source(d):
 total=d.groupby('prev').n.sum().rename('total');d=d.join(total,on='prev');d=d[d.total>0];p=d.n/d.total;d['plogp']=p*np.log(p);d['p2']=p*p
 return d.groupby('prev').agg(entropy=('plogp',lambda x:-x.sum()),hhi=('p2','sum'),degree=('curr','size'),total=('total','first'))
annual=None
for m in pre:
 d=read_month(m);s=d.groupby('prev').n.sum();annual=s if annual is None else annual.add(s,fill_value=0)
 del d,s
w=annual.loc[sources];w=w/w.sum();del annual
baseline_annual=None
for m in pre:
 d=read_month(m);mask=pd.Series(list(zip(d.prev,d.curr)),index=d.index).isin(keys)
 s=d[mask].groupby('prev').n.sum();baseline_annual=s if baseline_annual is None else baseline_annual.add(s,fill_value=0)
 del d,s,mask
baseline_totals=baseline_annual/12;del baseline_annual
baseline_sources=sorted(baseline_totals[baseline_totals>=1000].index);wb=w.loc[baseline_sources];wb=wb/wb.sum()
rows=[]
for m in months:
 d=read_month(m)
 z=entropy_by_source(d).reindex(sources).fillna(0)
 mask=pd.Series(list(zip(d.prev,d.curr)),index=d.index).isin(keys);b=d[mask&d.prev.isin(baseline_sources)]
 zb=entropy_by_source(b).rename(columns={'total':'baseline_total'}).reindex(baseline_sources).fillna(0)
 rows.append({'month':m,'all_sources_n':len(sources),'all_active_sources_n':int((z.total>0).sum()),'all_entropy':np.sum(z.entropy*w),'all_hhi':np.sum(z.hhi*w),'all_degree':np.sum(z.degree*w),'all_clicks':int(z.total.sum()),'baseline_sources_n':len(baseline_sources),'baseline_active_sources_n':int((zb.baseline_total>0).sum()),'baseline_entropy':np.sum(zb.entropy*wb),'baseline_hhi':np.sum(zb.hhi*wb),'baseline_degree':np.sum(zb.degree*wb),'baseline_clicks':int(zb.baseline_total.sum())})
 print('finished',m,flush=True)
a=pd.DataFrame(rows);a.to_csv(outdir/'monthly_metrics.csv',index=False);print(a.to_string(index=False))
