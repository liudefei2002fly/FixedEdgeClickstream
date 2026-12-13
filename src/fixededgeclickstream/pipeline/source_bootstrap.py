import pandas as pd,numpy as np,json,os,time
from pathlib import Path
lang=os.environ['LANG'];root=Path(os.environ.get('EPI_ROOT',Path(__file__).resolve().parents[1]));data=root/'data' if lang=='itwiki' else root/'data'/lang
outdir=data/'monthly_panel';months=[f'2024-{m:02d}' for m in range(1,13)]+[f'2025-{m:02d}' for m in range(1,7)];pre=months[:12]
selected=[f'{y}-{m:02d}' for y in [2024,2025] for m in [1,2,5,6]]
sources=json.loads((outdir/'baseline_sources.json').read_text());keys={tuple(x) for x in json.loads((outdir/'baseline_edges.json').read_text())}
def read_month(m):
 local=Path(f'/tmp/fixed_{lang}_{m}.pkl');p=local if local.exists() else outdir/f'fixed_{m}.pkl'
 for attempt in range(12):
  try:return pd.read_pickle(p)
  except OSError:time.sleep(1)
 raise RuntimeError(m)
def entropy_by_source(d):
 total=d.groupby('prev').n.sum().rename('total');d=d.join(total,on='prev');d=d[d.total>0];p=d.n/d.total;d['plogp']=p*np.log(p);d['p2']=p*p
 return d.groupby('prev').agg(entropy=('plogp',lambda x:-x.sum()),hhi=('p2','sum'),degree=('curr','size'),total=('total','first'))
annual=None;baseline_annual=None
for m in pre:
 d=read_month(m);s=d.groupby('prev').n.sum();annual=s if annual is None else annual.add(s,fill_value=0)
 mask=pd.Series(list(zip(d.prev,d.curr)),index=d.index).isin(keys);s=d[mask].groupby('prev').n.sum();baseline_annual=s if baseline_annual is None else baseline_annual.add(s,fill_value=0)
 del d,s,mask
w=annual.loc[sources];w=w/w.sum();baseline_sources=sorted((baseline_annual/12)[baseline_annual/12>=1000].index);wb=w.loc[baseline_sources];wb=wb/wb.sum();del annual,baseline_annual
rows=[]
for m in selected:
 d=read_month(m);z=entropy_by_source(d).reindex(sources).fillna(0);z.index.name='prev';z=z.reset_index();z['month']=m;z['panel']='all'
 mask=pd.Series(list(zip(d.prev,d.curr)),index=d.index).isin(keys);b=d[mask&d.prev.isin(baseline_sources)]
 zb=entropy_by_source(b).rename(columns={'total':'baseline_total'}).reindex(baseline_sources).fillna(0);zb.index.name='prev';zb=zb.reset_index();zb['month']=m;zb['panel']='baseline'
 rows.extend([z,zb]);print('source metrics',lang,m,flush=True)
a=pd.concat(rows,ignore_index=True);a.to_pickle(outdir/'source_metrics_bootstrap.pkl')
# Keep the exact fixed weights used by the aggregate estimator.
wa=w.rename('weight').reset_index().rename(columns={'index':'prev'});wa['panel']='all'
wba=wb.rename('weight').reset_index().rename(columns={'index':'prev'});wba['panel']='baseline'
pd.concat([wa,wba]).to_pickle(outdir/'source_weights.pkl')
print('saved',lang,len(a),flush=True)
